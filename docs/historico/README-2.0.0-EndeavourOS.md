# Bestel Monitor 2 — EndeavourOS, Docker y Portainer

Conversión del ZIP Windows v1. No incluye contraseñas. Se conservan los cinco enlaces
originales. NO está validado contra el portal autenticado: los selectores de tablas
requieren calibración antes de producción. No importe la base v1: las identidades
de eventos cambiaron. Conserve un respaldo independiente del proyecto anterior.

## 1. Preparar la laptop

Ejecute los comandos en la terminal de SU laptop, no en la consola de Portainer.
Supuestos: Docker Engine local, Portainer conectado al mismo Engine, modo Standalone
(no Swarm), arquitectura compatible con la imagen de Playwright y acceso autorizado a Bestel.
No es necesario instalar Python en EndeavourOS: se ejecuta dentro del contenedor Ubuntu.

```bash
uname -m
sudo systemctl enable --now docker.service
sudo docker version
sudo docker compose version
```

Si falta Compose, unzip, curl o nano, realice la actualización completa en una ventana
de mantenimiento (EndeavourOS/Arch no recomienda actualizaciones parciales):

```bash
sudo pacman -Syu --needed docker-compose unzip curl nano
```

No agregamos su usuario al grupo Docker; usar sudo mantiene explícito el acceso
administrativo. Portainer también tiene privilegios elevados: solo red interna/VPN,
HTTPS, contraseña exclusiva y sin publicar su interfaz en Internet.

En configuración de energía de KDE/GNOME/Xfce, desactive la suspensión automática
con corriente y la suspensión al cerrar tapa. No bloquee las protecciones por
batería crítica. Mantenga ventilación y preferiblemente Ethernet. Pruebe el cierre
de tapa verificando después que el monitor continuó funcionando. No se necesita
reiniciar systemd-logind ni configurar inicio automático de sesión gráfica.

## 2. Extraer el paquete

Descargue BestelMonitor_Docker_v2.zip. Este ejemplo supone ~/Downloads;
si el navegador usa ~/Descargas, cambie la ruta. Si /opt/bestel-monitor ya contiene
otro proyecto, DETÉNGASE y respáldelo: no sobrescriba su configuración.

```bash
cd ~/Downloads
unzip BestelMonitor_Docker_v2.zip
sudo mkdir -p /opt/bestel-monitor
sudo cp -a BestelMonitor_Docker/. /opt/bestel-monitor/
cd /opt/bestel-monitor
sudo install -d -m 700 -o 1000 -g 1000 data logs diagnostico secrets
sudo install -m 600 -o 1000 -g 1000 secrets.example secrets/bestel.env
```

El UID 1000 es el usuario del contenedor, no una suposición sobre su usuario Linux.
Los administradores/root del host pueden acceder a secretos: estos permisos no
equivalen a cifrado. Use cifrado del disco y copias de seguridad protegidas.

## 3. Configurar credenciales

```bash
sudo nano /opt/bestel-monitor/secrets/bestel.env
```

Cambie CAMBIAR_USUARIO y CAMBIAR_PASSWORD. Deje el webhook vacío por ahora.
Guarde Ctrl+O, Enter; salga Ctrl+X. No envíe este archivo por chat ni lo suba a Git.
El archivo se lee como dotenv (no se ejecuta como shell), con interpolación desactivada.
Si su contraseña contiene comillas simples, escape esas comillas dentro del valor
según la sintaxis dotenv. No escriba contraseñas directamente en comandos/historial.

## 4. Obtener el perfil seccomp y construir

El perfil oficial de Playwright permite los namespaces necesarios para el sandbox
de Chromium. Descárguelo de la misma versión que la imagen y revíselo. Si falla la
descarga, deténgase: no use privileged, seccomp=unconfined ni --no-sandbox.

```bash
cd /opt/bestel-monitor
sudo curl --fail --location --proto '=https' --proto-redir '=https' https://raw.githubusercontent.com/microsoft/playwright/v1.63.0/utils/docker/seccomp_profile.json -o seccomp_profile.json
sudo chmod 644 seccomp_profile.json
sudo docker build --pull -t bestel-monitor:2.0.0 .
sudo docker compose -p bestel-monitor -f compose.yaml config --quiet
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --browser-test
```

Resultado esperado: Sandbox OK. La imagen y el paquete Playwright usan 1.63.0.
Si esa etiqueta no está disponible, no mezcle versiones: cambie ambas a la misma
versión publicada. La primera construcción descarga varios cientos de MB o más.
No se descarga ni ejecuta código del portal durante browser-test.

El perfil seccomp es una ruta del host Docker. La imagen se construye en la laptop
y Portainer la reutiliza; el Stack no contiene build: ni necesita Docker Hub.
Con read_only y sandbox activado puede haber diferencias entre kernels/AppArmor:
si falla, conserve el error y diagnostíquelo antes de reducir el aislamiento.

## 5. Diagnosticar Bestel, todavía sin enviar alertas

```bash
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --diagnostic
sudo ls -lh /opt/bestel-monitor/diagnostico
```

El navegador es headless: no se verá una ventana. El diagnóstico inicia sesión y
guarda HTML/PNG de los cinco recursos. Si falla el inicio, ajuste username/password/
submit en config.json usando el inspector del navegador de su laptop. No intente
sortear MFA/CAPTCHA si aparecen; requerirán un flujo autorizado distinto.

Los HTML/capturas pueden contener nombres de campus, IP y tokens del portal.
Manténgalos privados, no los publique ni comparta HTML completo sin revisarlo.
El monitor no persiste cookies: mantiene la sesión en memoria y vuelve a iniciar
sesión al reiniciar. Evita almacenar un archivo de sesión reutilizable en disco.

## 6. Calibrar las tablas (obligatorio)

```bash
sudo nano /opt/bestel-monitor/config.json
```

En cada recurso configure:

* table_selector: selector CSS que encuentre UNA tabla del recurso.
* row_selector: filas de datos dentro de esa tabla, excluyendo encabezados, pies y
  mensaje de vacío. No use table tr genérico.
* empty_selector: selector CSS de UN mensaje visible que explícitamente indique
  que no hay problemas; no el título ni una tabla vacía.
* identity_columns: índices desde cero de las columnas que identifican el nodo;
  para interfaces debe identificar nodo + interfaz. No use porcentajes ni estado.
  Las columnas vacías cuentan: no se eliminan antes de calcular estos índices.
* validated: true, solo tras revisar los cuatro puntos anteriores.

Use F12 → inspector en el portal autenticado. Ejemplo SOLO ilustrativo, no probado:
table_selector = "#tablaDown", row_selector = "tbody tr.filaDato",
empty_selector = "#sinNodos", identity_columns = [1].
Si la vista no conserva tabla cuando está vacía, esta versión se detendrá de forma
segura: hará falta ajustar extract_resource a ese HTML, no inventar un selector.
También requiere ajuste si hay iframes, paginación o carga virtualizada; debe leer
el conjunto completo antes de inferir recuperaciones.

```bash
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --once
```

Éxito: cada recurso informa su número de eventos y termina con código 0.
Error: código 1 y conserva el estado previo del recurso que falló. La primera
lectura válida de cada recurso crea una línea base silenciosa. Para alertar también
incidentes existentes configure notify_on_first_run=true ANTES de esa primera lectura.
Desaparición del listado significa que ya no cumple el filtro del portal; no prueba
por sí sola que el servicio esté totalmente recuperado.

## 7. Teams y correo mediante Workflows/Power Automate

La existencia de Microsoft 365 no garantiza todos los conectores/permisos. Verifique
con TI que Workflows, Teams y Office 365 Outlook estén habilitados.

1. En Teams abra Workflows y cree un flujo con el disparador
   "When a Teams webhook request is received".
2. Este paquete envía una URL secreta sin token OAuth. Si la política de su empresa
   permite "Anyone", esa modalidad es compatible. Si exige identidad del tenant,
   DETÉNGASE: debe añadirse OAuth al script; no debilite la política para continuar.
3. Configure la acción de publicar tarjeta adaptativa en el canal elegido. Para
   la tarjeta use la expresión:
   triggerBody()?['attachments']?[0]?['content']
   Si la plantilla ya itera attachments y publica su content, conserve esa acción.
4. Agregue Office 365 Outlook → Send an email (V2) a los destinatarios que usted
   confirme. Asunto con expresión:
   concat('[BESTEL][', triggerBody()?['status'], '] ', triggerBody()?['category'])
   Cuerpo con expresión:
   concat('Evento: ', triggerBody()?['summary'], ' | Fecha: ', triggerBody()?['detected_at'])
5. Preferiblemente use ramas paralelas para Teams y correo; configure tratamiento
   de fallos y revise el historial del flujo. Añada un copropietario autorizado.
6. Guarde y copie la URL del webhook al archivo secreto:

```bash
sudo nano /opt/bestel-monitor/secrets/bestel.env
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --test-notification
```

Este último comando SÍ envía una prueba: espere una tarjeta y un correo, ambos
marcados PRUEBA. Una respuesta HTTP 2xx solo confirma aceptación del webhook,
no la entrega final; compruebe ambos destinos y el historial de Power Automate.
No publique la URL en capturas. El script usa HTTPS y no sigue redirecciones del webhook.

## 8. Desplegar en Portainer

1. Seleccione el entorno Docker local de la laptop.
2. Entre en Stacks → Add stack → nombre bestel-monitor → Web editor.
3. Copie TODO compose.yaml en el editor (puede abrirlo con nano o un editor gráfico).
4. No active descargar siempre la imagen: bestel-monitor:2.0.0 es local.
5. Deploy the stack. No ejecute también compose up: elija un solo administrador.
6. Abra Containers → bestel-monitor → Logs. Tras ciclos válidos debe verse healthy.

No necesita puertos abiertos ni un navegador remoto. Los bind mounts deben existir
en el host Docker (la laptop), no dentro de Portainer. Este Stack es para Standalone.
Si Portainer rechaza el perfil seccomp, compruebe la ruta en el host y la versión,
sin quitar la protección como solución automática.

Alternativa SOLO si no usa Stacks de Portainer:

```bash
sudo docker compose -p bestel-monitor -f /opt/bestel-monitor/compose.yaml up -d
```

Puede ver contenedores creados con Compose desde Portainer, aunque la administración
del Stack quedará en la terminal.

## 9. Comprobar operación

```bash
sudo docker ps --filter name=bestel-monitor
sudo docker logs --tail 80 bestel-monitor
sudo docker inspect --format '{{.State.Health.Status}}' bestel-monitor
sudo docker stats --no-stream bestel-monitor
```

El chequeo healthy exige una lectura válida de TODOS los recursos durante los
últimos diez minutos. unhealthy no reinicia automáticamente un contenedor:
restart: unless-stopped actúa cuando el proceso sale, no cuando falla un healthcheck.
Las excepciones fatales hacen salir al proceso; errores de lectura preservan estado
y se reintentan. No hay reiniciador externo ni alerta de latido implementados.
Para detectar laptop apagada/Internet caído se necesita supervisión en otra máquina
o un flujo remoto que detecte ausencia de latidos (fase posterior).

La cola SQLite conserva envíos fallidos y reintenta hasta 20 por ciclo. Entrega
"al menos una vez": si el receptor acepta pero se pierde la respuesta, puede haber
duplicados. El campo event_id permite deduplicar en el receptor. Con webhook vacío
las transiciones posteriores a la línea base quedan pendientes, no se descartan.
No hay recordatorios periódicos, escalamiento ni alerta por cada cambio numérico.

## 10. Reinicio, configuración y respaldo

Después de editar secretos o configuración reinicie desde Portainer, o:

```bash
sudo docker restart bestel-monitor
```

Pruebe un reinicio de la laptop en una ventana de mantenimiento; cuando vuelva:

```bash
sudo systemctl is-active docker
sudo docker ps --filter name=bestel-monitor
sudo docker logs --tail 40 bestel-monitor
```

Respaldo consistente con el monitor detenido. Contiene secretos: guárdelo cifrado,
fuera de Git y con acceso limitado. No cambie manualmente monitor.db durante operación.

```bash
sudo install -d -m 700 /opt/bestel-backups
sudo docker stop bestel-monitor
sudo tar -czf /opt/bestel-backups/bestel-respaldo.tar.gz -C /opt/bestel-monitor data secrets config.json compose.yaml
sudo chmod 600 /opt/bestel-backups/bestel-respaldo.tar.gz
sudo docker start bestel-monitor
```

El nombre fijo sobrescribe la copia anterior: cámbielo por una fecha antes de cada
respaldo si quiere conservar versiones. Si tar falla, reinicie igualmente el monitor
y atienda el error. La restauración se hace detenido y conservando primero la copia
actual; no se incluye un comando destructivo automático.

## 11. Problemas frecuentes

* Permission denied: revise dueño UID/GID 1000 en data/logs/diagnostico/secrets;
  no aplique chmod 777. La imagen ya declara usuario no root.
* Chromium sandbox error: guarde error, versión de Docker/kernel y perfil; no use
  --no-sandbox, SYS_ADMIN o privileged para ocultarlo.
* Recurso pendiente / sin lectura válida: calibre selectores. No indica ausencia
  de incidentes. Repita diagnóstico detenido para evitar procesos simultáneos.
* 401/403 webhook: permisos/autenticación/URL incorrectos, no es un fallo de Docker.
* 429/5xx: se conservará la cola. Revise límites y disponibilidad del flujo.
* Teams llega y correo no: revise la acción Outlook, destinatarios y conexiones.
* Memoria insuficiente: revise docker stats antes de aumentar mem_limit.
* Cambios de login: use cuenta de lectura autorizada, no eluda controles del portal.

## 12. Pruebas y límites de esta entrega

El paquete incluye tests de estado/cola. Puede ejecutarlos con dependencias reales
dentro de la imagen (no contactan Bestel ni envían mensajes):

```bash
cd /opt/bestel-monitor
sudo docker run --rm --network none --entrypoint python -v /opt/bestel-monitor/test_monitor.py:/app/test_monitor.py:ro bestel-monitor:2.0.0 -m unittest -v test_monitor
```

La validación realizada durante la preparación cubre sintaxis y lógica SQLite con
dependencias de red simuladas. No se pudo construir/ejecutar Docker en ese entorno.
El browser-test, acceso real, selectores y entrega Teams/correo deben validarse aquí.
No se declara producción lista hasta completar esos pasos.

## Referencias

* https://playwright.dev/python/docs/docker
* https://docs.portainer.io/user/docker/stacks/add
* https://docs.docker.com/engine/containers/start-containers-automatically/
* https://learn.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook
