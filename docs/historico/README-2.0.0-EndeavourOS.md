# Bestel Monitor 2 — Despliegue en EndeavourOS, Docker y Portainer

Esta versión adapta el paquete original de Windows (v1) para ejecutarse en contenedor. No incluye contraseñas y conserva los cinco enlaces originales de monitoreo.

**Antes de empezar, ten en cuenta:**
* **Calibración pendiente:** El proyecto aún no ha sido probado contra el portal real, por lo que deberás ajustar los selectores de las tablas antes de pasarlo a producción.
* **No migres la base de datos v1:** La estructura de los IDs de eventos cambió. Haz un respaldo aparte de tu proyecto anterior y empieza con una base limpia.

---

## 1. Preparar el equipo

Ejecuta estos comandos directamente en la **terminal de tu laptop** (no dentro de la consola de Portainer). Partimos de la base de que ya tienes Docker Engine funcionando en modo *Standalone* (no Swarm), Portainer conectado a ese mismo motor, una arquitectura compatible con Playwright y credenciales válidas de Bestel. No necesitas instalar Python en tu sistema operativo; todo correrá dentro del contenedor Ubuntu.

Verifica tu arquitectura y asegura que el servicio de Docker esté activo:

```bash
uname -m
sudo systemctl enable --now docker.service
sudo docker version
sudo docker compose version
```

Si te falta `docker-compose`, `unzip`, `curl` o `nano`, actualiza el sistema completo e instálalos en una ventana de mantenimiento (en EndeavourOS/Arch conviene evitar actualizaciones parciales):

```bash
sudo pacman -Syu --needed docker-compose unzip curl nano
```

> **Notas de seguridad y energía:**
> * **Permisos:** No agregaremos tu usuario al grupo `docker`; usar `sudo` mantiene explícito cuándo ejecutas acciones administrativas. Por su parte, Portainer maneja privilegios altos: úsalo solo en red local o VPN, bajo HTTPS, con contraseña única y nunca lo expongas a Internet.
> * **Suspensión:** En los ajustes de energía de tu entorno (KDE, GNOME o Xfce), desactiva la suspensión automática cuando esté conectada a la corriente y al cerrar la tapa, pero mantén activas las protecciones por batería crítica. Procura dejarla bien ventilada y conectada por Ethernet. Haz una prueba cerrando la tapa para confirmar que el monitor sigue corriendo (no hace falta tocar `systemd-logind` ni configurar auto-login gráfico).

---

## 2. Extraer el paquete y preparar carpetas

Descarga `BestelMonitor_Docker_v2.zip` (el ejemplo asume que está en `~/Downloads`, ajústalo si usas `~/Descargas`). Si ya existe algo en `/opt/bestel-monitor`, **detente y respáldalo** para no sobrescribir tu configuración anterior.

```bash
cd ~/Downloads
unzip BestelMonitor_Docker_v2.zip
sudo mkdir -p /opt/bestel-monitor
sudo cp -a BestelMonitor_Docker/. /opt/bestel-monitor/
cd /opt/bestel-monitor
sudo install -d -m 700 -o 1000 -g 1000 data logs diagnostico secrets
sudo install -m 600 -o 1000 -g 1000 secrets.example secrets/bestel.env
```

El UID/GID `1000` corresponde al usuario interno del contenedor, independientemente de cuál sea tu ID en EndeavourOS. Ten en cuenta que los permisos `700`/`600` protegen contra otros usuarios sin privilegios, pero el usuario `root` del equipo sigue teniendo acceso; asegúrate de usar cifrado de disco y respaldos protegidos.

---

## 3. Configurar credenciales

Abre el archivo de entorno recién creado:

```bash
sudo nano /opt/bestel-monitor/secrets/bestel.env
```

Reemplaza `CAMBIAR_USUARIO` y `CAMBIAR_PASSWORD` con tus datos de acceso y deja el campo del webhook vacío por ahora. Guarda con `Ctrl+O` (`Enter`) y sal con `Ctrl+X`.

* **Precaución:** Nunca compartas este archivo por chat ni lo subas a Git. El script lo lee como un archivo `dotenv` estándar (sin ejecutarlo como shell ni interpolar variables); si tu contraseña lleva comillas simples, escápalas según la sintaxis *dotenv*. Evita escribir contraseñas directamente en la terminal para no dejarlas en el historial.

---

## 4. Descargar el perfil seccomp y construir la imagen

Chromium necesita ciertos permisos de *namespaces* para correr su *sandbox* de forma segura. Descarga el perfil oficial correspondiente a la versión de Playwright que usa el proyecto (`1.63.0`) y revísalo. **Si la descarga falla, detente:** no uses banderas como `privileged`, `seccomp=unconfined` ni `--no-sandbox` para salir del paso.

```bash
cd /opt/bestel-monitor
sudo curl --fail --location --proto '=https' --proto-redir '=https' https://raw.githubusercontent.com/microsoft/playwright/v1.63.0/utils/docker/seccomp_profile.json -o seccomp_profile.json
sudo chmod 644 seccomp_profile.json
sudo docker build --pull -t bestel-monitor:2.0.0 .
sudo docker compose -p bestel-monitor -f compose.yaml config --quiet
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --browser-test
```

* **¿Qué esperar?** El comando final debe devolver `Sandbox OK` (esta prueba no se conecta al portal de Bestel). La primera construcción descargará varios cientos de megabytes. Si la etiqueta `1.63.0` llegara a faltar en el futuro, actualiza tanto la imagen como el perfil a la misma versión publicada; nunca mezcles versiones.
* **Sobre Portainer:** La imagen se construye localmente en tu laptop y Portainer simplemente la reutiliza (el `compose.yaml` no requiere subir nada a Docker Hub). Si el contenedor falla por restricciones de `read_only` o AppArmor en tu kernel, guarda el registro del error para diagnosticarlo antes de relajar las medidas de aislamiento.

---

## 5. Ejecutar diagnóstico inicial (sin alertas)

Corre el script en modo diagnóstico para comprobar el inicio de sesión y capturar la estructura actual del portal:

```bash
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --diagnostic
sudo ls -lh /opt/bestel-monitor/diagnostico
```

Como el navegador corre en modo *headless*, no verás ninguna ventana abrirse; el script iniciará sesión y guardará capturas (PNG) y código fuente (HTML) de los cinco recursos monitoreados.

* Si falla el login, inspecciona el portal desde el navegador de tu laptop y ajusta los selectores `username`, `password` o `submit` en `config.json`. Si aparece algún reto de MFA o CAPTCHA, detente: requerirá un flujo de autenticación distinto y autorizado.
* **Privacidad:** Los archivos generados en `/opt/bestel-monitor/diagnostico` pueden contener nombres de sedes, direcciones IP o tokens de sesión. Mantenlos privados y revisa su contenido antes de compartirlos. Por seguridad, el monitor mantiene la sesión únicamente en memoria RAM y vuelve a autenticarse cada vez que se reinicia, sin guardar cookies en el disco.

---

## 6. Calibrar los selectores de las tablas (Obligatorio)

Abre el archivo de configuración principal:

```bash
sudo nano /opt/bestel-monitor/config.json
```

Revisa el portal autenticado con las herramientas de desarrollo de tu navegador (`F12` → Inspector) y ajusta estos parámetros para cada uno de los cinco recursos:

* **`table_selector`:** Selector CSS que apunte a **una sola** tabla del recurso.
* **`row_selector`:** Selector para las filas de datos dentro de esa tabla, excluyendo encabezados, pies de página y mensajes de "sin datos" (evita usar un `table tr` genérico).
* **`empty_selector`:** Selector CSS de un mensaje visible que indique explícitamente que no hay fallas o eventos (no apuntes al título ni a una tabla vacía).
* **`identity_columns`:** Lista de índices (empezando en `0`) de las columnas que identifican de forma única al nodo (para interfaces, debe incluir nodo + interfaz). No uses columnas dinámicas como porcentajes o estados. **Nota:** Las columnas vacías también cuentan en el índice.
* **`validated`:** Cámbialo a `true` únicamente después de verificar los cuatro puntos anteriores.

> **Ejemplo ilustrativo (no probado en producción):**
> `table_selector = "#tablaDown"`, `row_selector = "tbody tr.filaDato"`, `empty_selector = "#sinNodos"`, `identity_columns = [1]`.
> *Nota:* Si el portal oculta por completo la tabla cuando no hay eventos, no inventes un selector; habrá que adaptar la función `extract_resource` en el código para interpretar ese HTML. Lo mismo aplica si el portal usa *iframes*, paginación o carga virtualizada, ya que el monitor necesita leer el listado completo para no asumir falsas recuperaciones.

Una vez calibrado, ejecuta una lectura única de prueba:

```bash
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --once
```

* **Si todo sale bien:** Cada recurso reportará cuántos eventos encontró y el comando terminará con código `0`. Si algo falla (código `1`), el recurso afectado conservará su estado anterior.
* **Comportamiento inicial:** La primera lectura válida crea una línea base silenciosa sin enviar alertas. Si quieres que te notifique sobre los incidentes que ya estén activos en esa primera pasada, configura `notify_on_first_run=true` **antes** de ejecutarla. Ten en cuenta que cuando un evento desaparece de la tabla significa que ya no cumple el filtro del portal, lo cual no garantiza necesariamente que el servicio esté 100% restablecido.

---

## 7. Configurar notificaciones (Teams y Correo con Power Automate)

Antes de empezar, confirma con tu equipo de TI que tienes habilitados **Workflows**, **Microsoft Teams** y **Office 365 Outlook** en tu cuenta de Microsoft 365.

1. En Microsoft Teams, abre la aplicación **Workflows** y crea un flujo nuevo usando el disparador **"When a Teams webhook request is received"**.
2. **Importante sobre políticas:** Este monitor envía la petición a una URL secreta sin token OAuth. Si la política de tu organización permite que *"Anyone"* (cualquier usuario con el enlace) dispare el flujo, puedes continuar. Si exige autenticación del tenant, **detente**: habría que implementar OAuth en el script; nunca debilites las políticas de seguridad de tu empresa para hacerlo funcionar.
3. Agrega la acción para publicar una tarjeta adaptativa (*Adaptive Card*) en el canal deseado. En el contenido de la tarjeta usa la expresión:
   `triggerBody()?['attachments']?[0]?['content']`
   *(Si la plantilla que elegiste ya incluye un bucle que recorre `attachments` y publica `content`, déjala tal cual).*
4. Agrega la acción **Office 365 Outlook → Send an email (V2)** dirigida a los destinatarios correspondientes:
   * **Asunto:** `concat('[BESTEL][', triggerBody()?['status'], '] ', triggerBody()?['category'])`
   * **Cuerpo:** `concat('Evento: ', triggerBody()?['summary'], ' | Fecha: ', triggerBody()?['detected_at'])`
5. Te recomiendo poner las acciones de Teams y Correo en **ramas paralelas** para que el fallo de una no bloquee la otra, configurar el manejo de errores y agregar a un compañero autorizado como copropietario del flujo.
6. Guarda el flujo, copia la URL generada del webhook y pégala en tu archivo de secretos para hacer una prueba real:

```bash
sudo nano /opt/bestel-monitor/secrets/bestel.env
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --test-notification
```

Este comando **sí enviará una alerta real** etiquetada como `PRUEBA`. Que la terminal muestre una respuesta HTTP `2xx` solo significa que Microsoft recibió la petición; verifica que tanto la tarjeta en Teams como el correo lleguen correctamente y revisa el historial de ejecución en Power Automate. No expongas la URL del webhook en capturas de pantalla (el script usa HTTPS y bloquea redirecciones por seguridad).

---

## 8. Desplegar el servicio en Portainer

1. Abre Portainer y selecciona el entorno **local** de tu laptop.
2. Ve a **Stacks → Add stack**, asígnale el nombre `bestel-monitor` y selecciona el **Web editor**.
3. Pega el contenido completo de `/opt/bestel-monitor/compose.yaml`.
4. Asegúrate de **no** activar la opción de descargar siempre la imagen (*Pull latest image*), ya que `bestel-monitor:2.0.0` existe solo localmente.
5. Haz clic en **Deploy the stack**. *(No ejecutes `docker compose up` por terminal al mismo tiempo; elige un solo método para administrar el contenedor).*
6. Ve a **Containers → bestel-monitor → Logs**. Tras completar los primeros ciclos válidos, el estado del contenedor debería cambiar a `healthy`.

No necesitas abrir puertos entrantes ni exponer nada a la red. Verifica que los volúmenes (*bind mounts*) existan en la ruta de tu laptop (`/opt/bestel-monitor/...`). Si Portainer rechaza el archivo `seccomp_profile.json`, revisa que la ruta en el `compose.yaml` coincida exactamente con la del host antes de tocar opciones de seguridad.

*(Alternativa si prefieres no usar Portainer Stacks)*:
```bash
sudo docker compose -p bestel-monitor -f /opt/bestel-monitor/compose.yaml up -d
```

---

## 9. Monitoreo y operación diaria

Puedes revisar el estado del contenedor en cualquier momento con estos comandos:

```bash
sudo docker ps --filter name=bestel-monitor
sudo docker logs --tail 80 bestel-monitor
sudo docker inspect --format '{{.State.Health.Status}}' bestel-monitor
sudo docker stats --no-stream bestel-monitor
```

**Cómo funciona la resiliencia del monitor:**
* **Estado `healthy`:** Requiere que los cinco recursos hayan tenido una lectura exitosa en los últimos 10 minutos. Si pasa a `unhealthy`, Docker **no** lo reiniciará solo (`restart: unless-stopped` actúa únicamente si el proceso principal muere por un error fatal). Los fallos temporales de lectura se registran, conservan el estado previo y se reintentan en el siguiente ciclo.
* **Cortes de energía o red:** Si la laptop se apaga o pierde Internet, el monitor dejará de reportar. Para detectar estas caídas necesitarás una supervisión externa en otro equipo o un flujo remoto que alerte por ausencia de actividad (*heartbeat*).
* **Cola de mensajes:** Las notificaciones fallidas se guardan en una base SQLite local y se reintentan hasta 20 por ciclo con garantía de entrega *"al menos una vez"* (si el servidor de Microsoft acepta el mensaje pero se corta la conexión antes de confirmar, podrías recibir un duplicado; puedes usar el campo `event_id` para filtrar repetidos). Si dejas el webhook vacío, los eventos nuevos se acumulan en la cola sin perderse. No hay recordatorios periódicos ni escalamientos automáticos.

---

## 10. Reinicios y respaldos

Cada vez que modifiques `config.json` o `bestel.env`, reinicia el contenedor desde Portainer o desde la terminal:

```bash
sudo docker restart bestel-monitor
```

Te sugiero probar un reinicio completo de la laptop durante una ventana de mantenimiento para confirmar que el servicio levanta solo:

```bash
sudo systemctl is-active docker
sudo docker ps --filter name=bestel-monitor
sudo docker logs --tail 40 bestel-monitor
```

### Cómo hacer un respaldo seguro
Para evitar corrupción en la base de datos SQLite (`monitor.db`), **detén siempre el contenedor** antes de respaldar y nunca edites la base manualmente en caliente. Como el respaldo incluye contraseñas y webhooks, guárdalo cifrado y fuera de repositorios Git:

```bash
sudo install -d -m 700 /opt/bestel-backups
sudo docker stop bestel-monitor
sudo tar -czf /opt/bestel-backups/bestel-respaldo-$(date +%F).tar.gz -C /opt/bestel-monitor data secrets config.json compose.yaml
sudo chmod 600 /opt/bestel-backups/bestel-respaldo-*.tar.gz
sudo docker start bestel-monitor
```
*(Incluí la fecha automática en el nombre del archivo para que no sobrescribas respaldos anteriores; si `tar` llega a fallar, asegúrate de volver a arrancar el contenedor antes de revisar el error).*

---

## 11. Solución de problemas frecuentes

* **`Permission denied` en logs o datos:** Verifica que las carpetas `data`, `logs`, `diagnostico` y `secrets` pertenezcan al UID/GID `1000`. Nunca uses `chmod 777`; el contenedor corre intencionalmente sin privilegios de `root`.
* **Error en el sandbox de Chromium:** Guarda el mensaje exacto junto con tu versión de kernel y Docker para diagnosticar compatibilidad con `seccomp` o AppArmor. No uses `--no-sandbox` ni `privileged`.
* **Recurso marcado como pendiente o sin lectura válida:** Revisa y calibra los selectores CSS de ese recurso en `config.json`. Un recurso sin lectura válida no significa que no haya fallas. Detén el contenedor principal antes de volver a correr `--diagnostic` para evitar procesos duplicados.
* **Errores HTTP `401` o `403` en el webhook:** La URL del flujo de Power Automate es incorrecta, expiró o requiere permisos del tenant. No es un fallo de Docker.
* **Errores HTTP `429` o `5xx`:** Microsoft está limitando peticiones o tiene fallas temporales. El monitor guardará las alertas en SQLite y las reintentará después.
* **Llega la tarjeta a Teams pero no el correo:** Revisa los permisos del conector de Office 365 Outlook, los destinatarios y el historial de ejecución dentro de Power Automate.
* **Consumo alto de memoria:** Revisa el uso real con `docker stats` antes de modificar `mem_limit` en el archivo Compose.
* **Cambios en el inicio de sesión del portal:** Usa una cuenta de lectura autorizada y adapta los selectores; no intentes evadir controles de seguridad del sitio.

---

## 12. Pruebas unitarias y alcance de esta versión

El paquete incluye pruebas automatizadas para validar la lógica de estados y la cola de SQLite. Puedes correrlas de forma aislada dentro de la imagen (sin conexión a Internet ni envío de alertas):

```bash
cd /opt/bestel-monitor
sudo docker run --rm --network none --entrypoint python -v /opt/bestel-monitor/test_monitor.py:/app/test_monitor.py:ro bestel-monitor:2.0.0 -m unittest -v test_monitor
```

> **Estado de validación:** La lógica interna y la sintaxis fueron verificadas previamente con dependencias simuladas, pero la construcción de la imagen, la prueba del navegador (`--browser-test`), la lectura real del portal y el envío hacia Teams/Outlook deben validarse directamente en este entorno antes de dar el sistema por listo para producción.

---

## Referencias útiles
* [Documentación oficial de Playwright en Docker (Python)](https://playwright.dev/python/docs/docker)
* [Crear Stacks en Portainer](https://docs.portainer.io/user/docker/stacks/add)
* [Políticas de reinicio automático en Docker](https://docs.docker.com/engine/containers/start-containers-automatically/)
* [Webhooks entrantes y Workflows en Microsoft Teams](https://learn.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook)
