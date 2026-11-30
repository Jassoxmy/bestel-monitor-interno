# Monitor Bestel

Monitor de alertas de red que consulta el portal Bestel mediante Chromium
headless y Playwright, conserva el estado en SQLite y envía notificaciones
a Microsoft Teams y correo mediante un webhook.

## Versión operativa: 2.1.20

Al 30 de noviembre de 2026, la imagen `bestel-monitor:2.1.20` se validó
en Ubuntu con Docker Compose. La candidata completó el inicio de sesión
HTTPS, las cinco lecturas y la entrega de una notificación de prueba en
ambos canales. Después del despliegue, el contenedor quedó `healthy` y
registró una lectura completa nueva.

| Categoría del portal | Qué vigila |
|---|---|
| Down Nodes | Nodos sin respuesta |
| Nodes with High Packet Loss | Pérdida de paquetes |
| Nodes with High Average CPU Load | Carga de CPU |
| Nodes with High Memory Utilization | Uso de memoria |
| Interfaces with High Percent Usage | Utilización de interfaces |

## Configuración y datos

La configuración real, las credenciales del portal, la URL del webhook,
las bases SQLite, los logs y los respaldos se administran fuera de Git.
La aceptación del webhook confirma la recepción por el flujo; la prueba
de entrega se confirma por separado en Teams y correo.

## Seguridad y construcción

El escaneo de la imagen 2.1.20 registró 40 CVE distintos: 71 hallazgos
por paquete e identificador (49 medios, 22 bajos, ninguno alto ni crítico).
Estos resultados corresponden al escaneo del 30 de noviembre de 2026.

La imagen de producción incorporó cambios de paquetes mediante recetas
sucesivas. Todavía no se ha comprobado que el Dockerfile de este repositorio,
por sí solo, reproduzca esa imagen. No sustituir el despliegue activo por
una reconstrucción sin validar.

## Documentación histórica

La [guía de 2.0.0 para EndeavourOS y Portainer](docs/historico/README-2.0.0-EndeavourOS.md)
se conserva como antecedente. Sus comandos y etiquetas corresponden a esa versión.

## Registro de vulnerabilidades

[Consultar las 40 fichas de Bestel 2.1.20](docs/registro-vulnerabilidades-2.1.20.md).
