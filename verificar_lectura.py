"""Prueba real de solo lectura: no importa DB, no crea línea base, no envía avisos."""
import os
import sys
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from monitor_bestel import load_config, login, open_context
from extractor_bestel import extract_resource, ExtractionError

def main():
    load_dotenv('/run/secrets/bestel.env', interpolate=False)
    user, password = os.getenv('BESTEL_USERNAME'), os.getenv('BESTEL_PASSWORD')
    if not user or not password:
        raise SystemExit('Faltan credenciales')
    config = load_config()
    failed = False
    with sync_playwright() as p:
        context = open_context(p, config, True)
        try:
            page = context.new_page()
            login(page, config, user, password)
            for resource in config['resources']:
                try:
                    items = extract_resource(page, resource, config)
                    print(f"OK | {resource['title']} | {len(items)} evento(s)", flush=True)
                    for item in items:
                        print('  ' + item['summary'], flush=True)
                except ExtractionError as exc:
                    failed = True
                    print(f"ERROR | {resource['title']} | {exc}", flush=True)
                except Exception as exc:
                    failed = True
                    print(f"ERROR | {resource['title']} | {type(exc).__name__}", flush=True)
        finally:
            context.browser.close()
    return int(failed)

if __name__ == '__main__':
    sys.exit(main())
