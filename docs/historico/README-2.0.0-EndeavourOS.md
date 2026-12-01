# Bestel Monitor 2 — Guía de despliegue (EndeavourOS + Docker + Portainer)

Notas personales de despliegue para migrar el monitor de Bestel de Windows (v1) a contenedor en mi laptop con EndeavourOS. El paquete no incluye contraseñas y mantiene los cinco enlaces originales.

**Consideraciones importantes antes de arrancar:**
* **Calibración pendiente:** Esta versión aún no está validada contra el portal autenticado; hay que ajustar los selectores CSS de las tablas antes de dejarlo en producción.
* **Empezar en limpio:** No importar la base de datos de la v1 porque cambió la estructura de los IDs de eventos. Dejar un respaldo aparte del proyecto viejo.

---

## 1. Preparar el entorno en la laptop

Todos los comandos van directo en la terminal de la laptop (no en la consola de Portainer). Requisitos previos: Docker Engine corriendo en modo *Standalone*, Portainer conectado al mismo Engine, arquitectura compatible con la imagen de Playwright y acceso autorizado a Bestel. No hace falta instalar Python en el host porque corre dentro del contenedor Ubuntu.

Verificar arquitectura y activar Docker:

```bash
uname -m
sudo systemctl enable --now docker.service
sudo docker version
sudo docker compose version
```

Si falta `docker-compose`, `unzip`, `curl` o `nano`, actualizar todo el sistema e instalar (evitar actualizaciones parciales en Arch/EndeavourOS):

```bash
sudo pacman -Syu --needed docker-compose unzip curl nano
```

**Notas de configuración:**
* **Permisos:** No agregar mi usuario al grupo `docker`; usar `sudo` deja explícito el acceso administrativo. Portainer también tiene privilegios altos: mantenerlo solo en red interna/VPN, por HTTPS, con contraseña exclusiva y nunca expuesto a Internet.
* **Energía y tapa:** En los ajustes de energía del entorno de escritorio, desactivar la suspensión automática con corriente y al cerrar la tapa, pero mantener la protección por batería crítica. Dejar la laptop bien ventilada y conectada por Ethernet de preferencia. Probar cerrar la tapa y verificar que el contenedor siga corriendo (no hace falta tocar `systemd-logind` ni activar auto-login gráfico).

---

## 2. Extraer el paquete y crear estructura

Descargar `BestelMonitor_Docker_v2.zip` (ajustar la ruta si el navegador descarga en `~/Descargas`). Si ya existe algo en `/opt/bestel-monitor`, detenerme y respaldarlo antes para no pisar nada.

```bash
cd ~/Downloads
unzip BestelMonitor_Docker_v2.zip
sudo mkdir -p /opt/bestel-monitor
sudo cp -a BestelMonitor_Docker/. /opt/bestel-monitor/
cd /opt/bestel-monitor
sudo install -d -m 700 -o 1000 -g 1000 data logs diagnostico secrets
sudo install -m 600 -o 1000 -g 1000 secrets.example secrets/bestel.env
```

*Nota:* El UID/GID `1000` corresponde al usuario interno del contenedor. Los permisos `700`/`600` restringen el acceso a otros usuarios sin privilegios, pero `root` del host sigue teniendo lectura, así que conviene mantener cifrado de disco y respaldos protegidos.

---

## 3. Configurar credenciales

```bash
sudo nano /opt/bestel-monitor/secrets/bestel.env
```

Cambiar `CAMBIAR_USUARIO` y `CAMBIAR_PASSWORD`. Dejar vacío el webhook por ahora. Guardar con `Ctrl+O` + `Enter` y salir con `Ctrl+X`.

* Nunca mandar este archivo por chat ni subirlo a Git.
* Se lee como `dotenv` (no se ejecuta como shell ni interpola variables). Si la contraseña lleva comillas simples, hay que escaparlas según la sintaxis *dotenv*. Evitar pasar contraseñas por línea de comandos para no ensuciar el historial.

---

## 4. Descargar perfil seccomp y construir imagen

Playwright necesita este perfil oficial para habilitar los *namespaces* del sandbox de Chromium sin relajar seguridad. Descargarlo exactamente para la misma versión de la imagen (`1.63.0`). **Si falla la descarga, frenar aquí:** no usar `privileged`, `seccomp=unconfined` ni `--no-sandbox`.

```bash
cd /opt/bestel-monitor
sudo curl --fail --location --proto '=https' --proto-redir '=https' https://raw.githubusercontent.com/microsoft/playwright/v1.63.0/utils/docker/seccomp_profile.json -o seccomp_profile.json
sudo chmod 644 seccomp_profile.json
sudo docker build --pull -t bestel-monitor:2.0.0 .
sudo docker compose -p bestel-monitor -f compose.yaml config --quiet
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --browser-test
```

* **Resultado esperado:** `Sandbox OK`. La primera construcción baja varios cientos de MB y no toca el portal de Bestel. Si la etiqueta `1.63.0` ya no está disponible, actualizar tanto la imagen como el perfil a la misma versión; nunca mezclar versiones.
* La imagen queda guardada localmente y Portainer la reutiliza directo (el Stack no lleva `build:` ni requiere Docker Hub). Si `read_only` o el sandbox dan problemas por diferencias de kernel/AppArmor, guardar el log de error para revisarlo antes de bajar el nivel de aislamiento.

---

## 5. Diagnóstico inicial (sin alertas)

```bash
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --diagnostic
sudo ls -lh /opt/bestel-monitor/diagnostico
```

El navegador corre en *headless* (no abre ventana). Inicia sesión y guarda HTML y capturas PNG de los cinco recursos.

* Si falla el login, revisar el portal con el inspector del navegador y ajustar `username`, `password` o `submit` en `config.json`. Si llega a pedir MFA o CAPTCHA, no intentar saltarlo; requeriría un flujo autorizado distinto.
* **Cuidado con los archivos generados:** Los HTML y PNG pueden traer nombres de campus, IPs y tokens. Mantenerlos privados y no compartir HTML completo sin limpiarlo antes. El monitor no guarda cookies en disco: mantiene la sesión en RAM y vuelve a autenticarse al reiniciar.

---

## 6. Calibrar selectores de tablas (Obligatorio)

```bash
sudo nano /opt/bestel-monitor/config.json
```

Entrar al portal autenticado, abrir DevTools (`F12` → Inspector) y configurar cada recurso:

* **`table_selector`:** Selector CSS que apunte a **una sola** tabla del recurso.
* **`row_selector`:** Filas de datos dentro de esa tabla, excluyendo encabezados, pies y mensajes de tabla vacía (no usar un `table tr` genérico).
* **`empty_selector`:** Selector CSS de un mensaje visible que indique explícitamente que no hay problemas (no el título ni una tabla vacía).
* **`identity_columns`:** Índices base cero de las columnas que identifican al nodo (en interfaces debe incluir nodo + interfaz). No usar porcentajes ni estados. Las columnas vacías también cuentan para el índice.
* **`validated`:** Poner en `true` solo después de verificar los cuatro puntos anteriores.

> **Ejemplo ilustrativo (no probado):**
> `table_selector = "#tablaDown"`, `row_selector = "tbody tr.filaDato"`, `empty_selector = "#sinNodos"`, `identity_columns = [1]`.
> *Nota:* Si el portal oculta por completo la tabla cuando no hay eventos, el script se detendrá de forma segura y habrá que adaptar `extract_resource` en el código (no inventar selectores). Lo mismo si hay *iframes*, paginación o carga virtualizada, ya que necesita leer todo el listado antes de dar algo por recuperado.

Probar una ejecución única después de calibrar:

```bash
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --once
```

* **Éxito:** Cada recurso reporta su cantidad de eventos y sale con código `0`. Si falla, devuelve código `1` y mantiene el estado anterior del recurso afectado.
* La primera lectura válida arma una línea base silenciosa. Para alertar incidentes que ya estén activos desde el arranque, poner `notify_on_first_run=true` **antes** de esa primera lectura. Cuando un evento desaparece de la lista significa que ya no cumple el filtro del portal, aunque no garantiza por sí solo que el servicio esté 100% recuperado.

---

## 7. Configurar notificaciones (Teams y Correo con Power Automate)

Verificar primero que la cuenta tenga habilitados **Workflows**, **Teams** y **Office 365 Outlook**.

1. En Teams, abrir **Workflows** y crear un flujo con el disparador **"When a Teams webhook request is received"**.
2. **Validación de política:** El script manda la petición a una URL secreta sin token OAuth. Si la política del tenant permite *"Anyone"*, funciona directo. Si exige identidad del tenant, **frenar aquí**: habría que agregar OAuth al script, nunca debilitar políticas para hacerlo pasar.
3. Configurar la acción para publicar tarjeta adaptativa en el canal destino usando la expresión:
   `triggerBody()?['attachments']?[0]?['content']`
   *(Si la plantilla ya trae un bucle iterando `attachments` y publicando su `content`, dejarla así).*
4. Agregar **Office 365 Outlook → Send an email (V2)** hacia los destinatarios definidos:
   * **Asunto:** `concat('[BESTEL][', triggerBody()?['status'], '] ', triggerBody()?['category'])`
   * **Cuerpo:** `concat('Evento: ', triggerBody()?['summary'], ' | Fecha: ', triggerBody()?['detected_at'])`
5. Poner Teams y correo en **ramas paralelas**, configurar manejo de fallos y agregar un copropietario autorizado al flujo.
6. Guardar, copiar la URL del webhook al `.env` y mandar una prueba:

```bash
sudo nano /opt/bestel-monitor/secrets/bestel.env
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --test-notification
```

Este comando **sí dispara una alerta real** etiquetada como `PRUEBA`. Un HTTP `2xx` solo confirma que el webhook recibió el payload; revisar que realmente lleguen tanto la tarjeta en Teams como el correo y checar el historial en Power Automate. No mostrar la URL en capturas (el script usa HTTPS y bloquea redirecciones).

---

## 8. Desplegar en Portainer

1. Entrar al entorno Docker local de la laptop en Portainer.
2. Ir a **Stacks → Add stack** → nombre `bestel-monitor` → **Web editor**.
3. Pegar todo el contenido de `/opt/bestel-monitor/compose.yaml`.
4. Dejar desactivada la descarga forzada de imagen (*Pull latest image*), porque `bestel-monitor:2.0.0` es local.
5. Dar clic en **Deploy the stack** (no levantar también con `docker compose up` por terminal; usar un solo gestor).
6. Revisar **Containers → bestel-monitor → Logs**. Tras completar ciclos válidos debe marcar `healthy`.

No requiere puertos abiertos ni acceso externo. Los *bind mounts* deben existir previamente en `/opt/bestel-monitor/` en la laptop. Si Portainer rechaza el perfil seccomp, verificar la ruta en el host y la versión antes de tocar opciones de seguridad.

*(Alternativa si no se usa Portainer Stacks)*:
```bash
sudo docker compose -p bestel-monitor -f /opt/bestel-monitor/compose.yaml up -d
```

---

## 9. Verificación y operación diaria

Comandos rápidos para revisar estado:

```bash
sudo docker ps --filter name=bestel-monitor
sudo docker logs --tail 80 bestel-monitor
sudo docker inspect --format '{{.State.Health.Status}}' bestel-monitor
sudo docker stats --no-stream bestel-monitor
```

**Notas sobre el comportamiento del servicio:**
* **`healthy`:** Exige una lectura válida de los cinco recursos en los últimos 10 minutos. Si pasa a `unhealthy`, Docker **no** lo reinicia solo (`restart: unless-stopped` solo actúa si el proceso sale por un error fatal). Los fallos temporales de lectura conservan el estado previo y reintentan en el siguiente ciclo.
* **Caídas externas:** Si se apaga la laptop o se va el Internet, no habrá alertas. Para monitorear eso haría falta un servicio externo o un flujo remoto que detecte falta de latidos (*heartbeat*).
* **Cola SQLite:** Guarda envíos fallidos y reintenta hasta 20 por ciclo bajo entrega *"al menos una vez"* (si el receptor acepta pero se corta la respuesta, puede haber duplicados; `event_id` sirve para deduplicar). Si el webhook queda vacío, las transiciones posteriores a la línea base se acumulan en cola sin perderse. No envía recordatorios periódicos ni escalamientos.

---

## 10. Reinicios y respaldos

Después de tocar `config.json` o `bestel.env`, reiniciar desde Portainer o con:

```bash
sudo docker restart bestel-monitor
```

Conviene probar un reinicio completo de la laptop en ventana de mantenimiento y verificar al volver:

```bash
sudo systemctl is-active docker
sudo docker ps --filter name=bestel-monitor
sudo docker logs --tail 40 bestel-monitor
```

### Respaldo en frío
Detener siempre el contenedor antes de respaldar para no corromper `monitor.db` y nunca editar la base en caliente. Como incluye secretos, mantener el archivo cifrado, fuera de Git y con permisos restringidos:

```bash
sudo install -d -m 700 /opt/bestel-backups
sudo docker stop bestel-monitor
sudo tar -czf /opt/bestel-backups/bestel-respaldo-$(date +%F).tar.gz -C /opt/bestel-monitor data secrets config.json compose.yaml
sudo chmod 600 /opt/bestel-backups/bestel-respaldo-*.tar.gz
sudo docker start bestel-monitor
```
*(Si `tar` llega a fallar, volver a arrancar el contenedor igual antes de revisar qué pasó. Para restaurar, hacerlo siempre con el contenedor detenido y respaldando primero la carpeta actual).*

---

## 11. Troubleshooting rápido

* **`Permission denied`:** Verificar dueño UID/GID `1000` en `data`, `logs`, `diagnostico` y `secrets`. Nunca usar `chmod 777` (el contenedor corre sin `root`).
* **Error en sandbox de Chromium:** Guardar el error completo, versión de Docker/kernel y perfil seccomp; no usar `--no-sandbox`, `SYS_ADMIN` ni `privileged`.
* **Recurso pendiente / sin lectura válida:** Calibrar los selectores de ese recurso en `config.json` (no significa que no haya incidentes). Detener el contenedor principal antes de volver a correr `--diagnostic` para no empalmar procesos.
* **HTTP `401`/`403` en webhook:** URL incorrecta, expirada o bloqueo de permisos en el tenant; no es problema de Docker.
* **HTTP `429`/`5xx`:** Se queda en la cola SQLite; revisar límites y disponibilidad del flujo en Power Automate.
* **Llega Teams pero no correo:** Revisar la acción de Outlook, destinatarios y conexiones dentro del flujo.
* **Memoria alta:** Checar consumo real con `docker stats` antes de subir `mem_limit`.
* **Cambios en login:** Usar cuenta de lectura autorizada y actualizar selectores; no evadir controles del portal.

---

## 12. Tests unitarios y alcance actual

Para correr las pruebas de lógica de estados y cola SQLite de forma aislada (sin red ni envío de alertas):

```bash
cd /opt/bestel-monitor
sudo docker run --rm --network none --entrypoint python -v /opt/bestel-monitor/test_monitor.py:/app/test_monitor.py:ro bestel-monitor:2.0.0 -m unittest -v test_monitor
```

> **Estado actual:** La sintaxis y la lógica SQLite ya pasaron pruebas con red simulada, pero falta validar directamente en esta laptop la construcción de la imagen, el `--browser-test`, la lectura real del portal y la entrega hacia Teams/Outlook antes de darlo por listo en producción.

---

## Referencias

* https://playwright.dev/python/docs/docker
* https://docs.portainer.io/user/docker/stacks/add
* https://docs.docker.com/engine/containers/start-containers-automatically/
* https://learn.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook
