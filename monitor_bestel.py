from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import logging
import os
import sqlite3
import sys
import time
import uuid
from logging.handlers import RotatingFileHandler
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from playwright.sync_api import BrowserContext, Page, TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
DIAGNOSTIC_DIR = BASE_DIR / "diagnostico"
DB_PATH = DATA_DIR / "bestel_monitor_v21.db"
CONFIG_PATH = BASE_DIR / "config.json"


def prepare_directories() -> None:
    for directory in (DATA_DIR, LOG_DIR, DIAGNOSTIC_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            RotatingFileHandler(LOG_DIR / "monitor.log", maxBytes=2000000, backupCount=3, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def load_config() -> dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def connect_db() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            event_key TEXT PRIMARY KEY,
            resource_id TEXT NOT NULL,
            resource_title TEXT NOT NULL,
            details_json TEXT NOT NULL,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            resolved_at TEXT,
            active INTEGER NOT NULL DEFAULT 1
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    connection.commit()
    connection.execute("CREATE TABLE IF NOT EXISTS outbox (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    connection.commit()
    return connection


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def normalize(value: str) -> str:
    return " ".join(value.split()).strip()


def event_key(resource_id: str, values: list[str]) -> str:
    # El primer valor suele ser el nodo. En interfaces se añade la interfaz.
    identity_values = values[:2] if resource_id == "high_interface_usage" else values[:1]
    identity = "|".join(normalize(value).lower() for value in identity_values)
    return hashlib.sha256(f"{resource_id}|{identity}".encode("utf-8")).hexdigest()


def page_looks_like_login(page: Page) -> bool:
    return page.locator("input[type='password']").count() > 0 or "login" in page.url.lower()


def login(page: Page, config: dict[str, Any], username: str, password: str) -> None:
    logging.info("Abriendo inicio de sesión")
    page.goto(config["login_url"], wait_until="domcontentloaded")
    if not page_looks_like_login(page):
        logging.info("La sesión ya estaba iniciada")
        return

    selectors = config["selectors"]
    user_field = page.locator(selectors["username"]).first
    password_field = page.locator(selectors["password"]).first
    user_field.wait_for(state="visible")
    password_field.wait_for(state="visible")
    user_field.fill(username)
    password_field.fill(password)

    submit = page.locator(selectors["submit"]).first
    if submit.count() > 0:
        submit.click()
    else:
        password_field.press("Enter")

    page.wait_for_timeout(config["post_login_wait_ms"])
    if page_looks_like_login(page):
        raise RuntimeError("El portal continuó en la pantalla de inicio de sesión")
    logging.info("Inicio de sesión correcto")


def extract_resource(page, resource, config):
    if not config.get("extractor_v21_approved", False):
        raise RuntimeError("Primero ejecute verificar_lectura.py y apruebe extractor_v21_approved")
    from extractor_bestel import extract_resource as extract
    return extract(page, resource, config)


def webhook_payload(status: str, resource: dict[str, str], item: dict[str, Any], detected_at: str) -> dict[str, Any]:
    return {
        "source": "Bestel SolarWinds",
        "status": status,
        "severity": "critical" if resource["id"] == "down_nodes" else "warning",
        "resource_id": resource["id"],
        "category": resource["title"],
        "summary": item["summary"],
        "values": item["values"],
        "detected_at": detected_at,
        "portal_url": resource["url"],
    }


def send_notification(webhook: str, payload: dict[str, Any]) -> None:
    if not webhook:
        logging.warning("No se configuró POWER_AUTOMATE_WEBHOOK; no se envió la alerta")
        return
    if not webhook.startswith("https://"):
        raise RuntimeError("El webhook requiere HTTPS")
    payload = dict(payload)
    payload["type"] = "message"
    payload["attachments"] = [{"contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None,
        "content": {"$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "type": "AdaptiveCard", "version": "1.2", "body": [
            {"type": "TextBlock", "text": "BESTEL — " + payload["status"], "weight": "Bolder"},
            {"type": "TextBlock", "text": payload["category"], "wrap": True},
            {"type": "TextBlock", "text": payload["summary"], "wrap": True},
            {"type": "TextBlock", "text": payload["detected_at"], "wrap": True}]}}]
    response = requests.post(webhook, json=payload, timeout=20, allow_redirects=False)
    if not 200 <= response.status_code < 300:
        raise RuntimeError("Webhook rechazado: HTTP " + str(response.status_code))
    response.raise_for_status()
    logging.info("Webhook aceptó la notificación (entrega final no confirmada): %s - %s", payload["status"], payload["summary"])


def enqueue(connection, payload):
    payload["event_id"] = str(uuid.uuid4())
    connection.execute("INSERT INTO outbox VALUES (?, ?)", (payload["event_id"], json.dumps(payload)))


def acquire_monitor_lock():
    handle = (DATA_DIR / "monitor.lock").open("a")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        raise SystemExit("Ya existe un monitor activo; no se inició otra instancia") from None
    return handle


def write_delivery_status(connection, webhook, failed=False):
    rows = connection.execute("SELECT payload FROM outbox").fetchall()
    ages = []
    for row in rows:
        try:
            ages.append(time.time() - datetime.fromisoformat(json.loads(row[0])["detected_at"]).timestamp())
        except (ValueError, KeyError, TypeError):
            ages.append(601)
    status = {"checked_at": time.time(), "webhook_configured": bool(webhook),
              "failed": failed, "pending": len(rows),
              "oldest_age": max(ages, default=0)}
    path = DATA_DIR / "delivery_status.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(status), encoding="utf-8")
    temporary.replace(path)


def flush_outbox(connection, webhook):
    failed = False
    if webhook:
        for row in connection.execute("SELECT * FROM outbox ORDER BY rowid LIMIT 20").fetchall():
            try:
                send_notification(webhook, json.loads(row["payload"]))
            except Exception as exc:
                logging.error("Envío pendiente; se reintentará (%s)", type(exc).__name__)
                failed = True
                break
            connection.execute("DELETE FROM outbox WHERE id = ?", (row["id"],))
            connection.commit()
    write_delivery_status(connection, webhook, failed)


def reconcile(
    connection: sqlite3.Connection,
    resource: dict[str, str],
    current_items: list[dict[str, Any]],
    webhook: str,
    notify: bool,
) -> None:
    timestamp = now_iso()
    current_by_key = {item["key"]: item for item in current_items}
    active_rows = connection.execute(
        "SELECT * FROM events WHERE resource_id = ? AND active = 1", (resource["id"],)
    ).fetchall()
    active_by_key = {row["event_key"]: row for row in active_rows}

    for key, item in current_by_key.items():
        if key not in active_by_key:
            connection.execute(
                """
                INSERT INTO events(event_key, resource_id, resource_title, details_json, first_seen, last_seen, active)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(event_key) DO UPDATE SET
                    details_json=excluded.details_json,
                    first_seen=excluded.first_seen,
                    last_seen=excluded.last_seen,
                    resolved_at=NULL,
                    active=1
                """,
                (key, resource["id"], resource["title"], json.dumps(item, ensure_ascii=False), timestamp, timestamp),
            )
            logging.warning("ALTA | %s | %s", resource["title"], item["summary"])
            if notify:
                enqueue(connection, webhook_payload("ALTA", resource, item, timestamp))
        else:
            connection.execute(
                "UPDATE events SET details_json = ?, last_seen = ? WHERE event_key = ?",
                (json.dumps(item, ensure_ascii=False), timestamp, key),
            )

    for key, row in active_by_key.items():
        if key not in current_by_key:
            item = json.loads(row["details_json"])
            connection.execute(
                "UPDATE events SET active = 0, resolved_at = ?, last_seen = ? WHERE event_key = ?",
                (timestamp, timestamp, key),
            )
            logging.info("RECUPERACIÓN | %s | %s", resource["title"], item["summary"])
            if notify:
                enqueue(connection, webhook_payload("RECUPERACIÓN", resource, item, timestamp))

    # El llamador gestiona la transacción para persistir estado, cola y línea base juntos.


def is_initialized(connection: sqlite3.Connection) -> bool:
    row = connection.execute("SELECT value FROM metadata WHERE key = 'initialized'").fetchone()
    return row is not None and row["value"] == "1"


def mark_initialized(connection: sqlite3.Connection) -> None:
    connection.execute("INSERT OR REPLACE INTO metadata(key, value) VALUES ('initialized', '1')")
    connection.commit()


def save_diagnostic(page: Page, name: str) -> None:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    page.screenshot(path=str(DIAGNOSTIC_DIR / f"{name}_{timestamp}.png"), full_page=True)
    (DIAGNOSTIC_DIR / f"{name}_{timestamp}.html").write_text(page.content(), encoding="utf-8")


def run_cycle(page: Page, config: dict[str, Any], connection: sqlite3.Connection, webhook: str) -> None:
    initialized = is_initialized(connection)
    notify = initialized or config.get("notify_on_first_run", False)
    successful = 0

    for resource in config["resources"]:
        try:
            items = extract_resource(page, resource, config)
            logging.info("%s: %d evento(s) visible(s)", resource["title"], len(items))
            baseline_key = "baseline:" + resource["id"]
            ready = connection.execute("SELECT 1 FROM metadata WHERE key=?", (baseline_key,)).fetchone()
            with connection:
                reconcile(connection, resource, items, webhook, bool(ready) or config.get("notify_on_first_run", False))
                connection.execute("INSERT OR REPLACE INTO metadata VALUES (?, '1')", (baseline_key,))
            successful += 1
        except Exception:
            connection.rollback()
            logging.error("No fue posible revisar %s; estado conservado. Ejecute diagnóstico.", resource["title"])

    if successful == len(config["resources"]) and not initialized:
        mark_initialized(connection)
        logging.info("Línea base terminada; las siguientes altas y recuperaciones generarán alertas")
    flush_outbox(connection, webhook)
    if successful == len(config["resources"]):
        (DATA_DIR / "last_success").write_text(str(time.time()))
    return successful == len(config["resources"])


def open_context(playwright: Any, config: dict[str, Any], headless_override: bool | None) -> BrowserContext:
    from urllib.parse import urlsplit, parse_qsl

    host = "monitor.bestel.com.mx"
    paths = {
        "/Orion/Login.aspx",
        "/Orion/View.aspx",
        "/Orion/SummaryView.aspx",
        "/Orion/DetachResource.aspx",
    }

    def signature(url):
        p = urlsplit(url)
        if (
            p.scheme != "https"
            or p.hostname != host
            or p.port not in (None, 443)
            or p.username is not None
            or p.password is not None
        ):
            raise ValueError("Destino no autorizado")
        return (
            p.path,
            tuple(sorted(parse_qsl(p.query, keep_blank_values=True)))
        )

    documents = {
        ("/Orion/Login.aspx", ()),
        ("/Orion/View.aspx", ()),
        ("/Orion/SummaryView.aspx", (("ViewID", "220"),)),
    }

    def collect(value):
        if isinstance(value, dict):
            for child in value.values():
                collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)
        elif isinstance(value, str):
            try:
                sig = signature(value)
                query = dict(sig[1])
                if (
                    sig[0] == "/Orion/DetachResource.aspx"
                    and query.get("ViewID") == "220"
                    and query.get("ResourceID") in {
                        "1693", "1694", "1695", "1696", "1697"
                    }
                    and len(query) == len(sig[1])
                ):
                    documents.add(sig)
            except ValueError:
                pass

    collect(config)

    resources = {
        dict(query).get("ResourceID")
        for path, query in documents
        if path == "/Orion/DetachResource.aspx"
    }
    if resources != {"1693", "1694", "1695", "1696", "1697"}:
        raise ValueError("Faltan URL autorizadas de recursos Bestel.")

    headless = config.get("headless", True) if headless_override is None else headless_override
    browser = playwright.chromium.launch(
        headless=headless,
        chromium_sandbox=True
    )

    try:
        context = browser.new_context(
            ignore_https_errors=False,
            locale="es-MX",
            accept_downloads=False,
            service_workers="block"
        )
        context.set_default_timeout(config["navigation_timeout_ms"])
        sessions = []
        reported = set()

        def prepare_page(page):
            if sessions:
                page.close()
                return

            session = context.new_cdp_session(page)
            sessions.append(session)

            def intercept(event):
                ident = event["requestId"]
                request = event["request"]
                kind = event.get("resourceType", "")
                allowed = False

                try:
                    sig = signature(request["url"])
                    allowed = True

                    if kind == "Document":
                        allowed = (
                            sig[0] in paths
                            and sig in documents
                            and (
                                request["method"] == "GET"
                                or (
                                    sig == ("/Orion/Login.aspx", ())
                                    and request["method"] == "POST"
                                )
                            )
                        )

                    if kind == "Media":
                        allowed = False
                except ValueError:
                    allowed = False

                if allowed:
                    session.send("Fetch.continueRequest", {
                        "requestId": ident
                    })
                else:
                    # No registrar parámetros, cookies ni credenciales.
                    try:
                        p = urlsplit(request["url"])
                        key = (p.hostname, p.path, kind)
                    except ValueError:
                        key = ("URL inválida", "", kind)

                    if key not in reported and len(reported) < 100:
                        reported.add(key)
                        print("BLOQUEADO", *key, sep=" | ", flush=True)

                    session.send("Fetch.failRequest", {
                        "requestId": ident,
                        "errorReason": "BlockedByClient"
                    })

            def safe_intercept(event):
                from playwright.sync_api import Error
                try:
                    intercept(event)
                except Error:
                    # Ignorar únicamente errores durante el cierre.
                    if page.is_closed() or not browser.is_connected():
                        return
                    raise

            session.on("Fetch.requestPaused", safe_intercept)
            session.send("Fetch.enable", {
                "patterns": [{
                    "urlPattern": "*",
                    "requestStage": "Request"
                }]
            })

        original_new_page = context.new_page

        def guarded_new_page():
            page = original_new_page()
            try:
                # Instalar Fetch y esperar su confirmación antes de navegar.
                prepare_page(page)
                return page
            except Exception:
                page.close()
                raise

        context.new_page = guarded_new_page

        def reject_popup(page):
            if page.opener() is not None:
                page.close()

        context.on("page", reject_popup)
        context.route_web_socket("**/*", lambda socket: socket.close())
        return context
    except Exception:
        browser.close()
        raise


def close_context(context):
    if context is None:
        return
    browser = context.browser
    try:
        context.close()
    except Exception:
        pass
    if browser is not None:
        try:
            browser.close()
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor de alertas del portal Bestel")
    parser.add_argument("--once", action="store_true", help="Ejecuta una sola revisión")
    parser.add_argument("--visible", action="store_true", help="Muestra el navegador para diagnóstico")
    parser.add_argument("--diagnostic", action="store_true", help="Abre el portal, guarda captura/HTML y termina")
    parser.add_argument("--test-notification", action="store_true")
    parser.add_argument("--browser-test", action="store_true")
    args = parser.parse_args()

    os.umask(0o077)
    prepare_directories()
    configure_logging()
    os.umask(0o077)
    load_dotenv("/run/secrets/bestel.env", interpolate=False)
    config = load_config()
    username = os.getenv("BESTEL_USERNAME", "").strip()
    password = os.getenv("BESTEL_PASSWORD", "")
    webhook = os.getenv("POWER_AUTOMATE_WEBHOOK", "").strip()
    if args.test_notification:
        if not webhook:
            raise SystemExit("Configure POWER_AUTOMATE_WEBHOOK")
        try:
            send_notification(webhook, webhook_payload("PRUEBA", config["resources"][0], {"summary": "Prueba controlada, no es una caída real", "values": []}, now_iso()))
        except Exception as exc:
            raise SystemExit("Falló la prueba de notificación (" + type(exc).__name__ + "); revise conexión y autenticación") from None
        return
    if args.browser_test:
        with sync_playwright() as p:
            context = open_context(p, config, True)
            page = context.new_page()
            page.set_content("<title>Sandbox OK</title>")
            print(page.title())
            context.browser.close()
        return
    if not username or not password:
        raise SystemExit("Faltan BESTEL_USERNAME y BESTEL_PASSWORD en el archivo .env")

    monitor_lock = None if args.diagnostic else acquire_monitor_lock()
    connection = connect_db()
    with sync_playwright() as playwright:
        context = None
        try:
            if args.diagnostic:
                context = open_context(playwright, config, False if args.visible else None)
                page = context.new_page()
                login(page, config, username, password)
                for resource in config["resources"]:
                    page.goto(resource["url"], wait_until="domcontentloaded")
                    page.wait_for_timeout(3000)
                    save_diagnostic(page, resource["id"])
                logging.info("Diagnóstico guardado en %s", DIAGNOSTIC_DIR)
                return 0

            while True:
                ok = False
                try:
                    if context is None:
                        context = open_context(playwright, config, False if args.visible else None)
                        page = context.new_page()
                        login(page, config, username, password)
                    elif page_looks_like_login(page):
                        login(page, config, username, password)
                    ok = run_cycle(page, config, connection, webhook)
                except Exception as exc:
                    connection.rollback()
                    logging.error("Falló el ciclo (%s); se reconstruirá el navegador", type(exc).__name__)

                if not ok:
                    # No se cambia el estado de los recursos que fallaron.
                    close_context(context)
                    context = None
                if args.once:
                    return 0 if ok else 1
                time.sleep(max(120, float(config["poll_seconds"])))
        finally:
            close_context(context)
            connection.close()
            if monitor_lock is not None:
                monitor_lock.close()


if __name__ == "__main__":
    sys.exit(main())
