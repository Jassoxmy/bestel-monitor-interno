# Bestel 2.1.20 · Registro de vulnerabilidades pendientes

**Corte:** 30 de noviembre de 2026 · **Sistema evaluado:** imagen Docker de Bestel (Ubuntu 24.04), desplegada en la VM 103. **Decisión operativa:** mantener 2.1.20; no hay un parche identificado en los repositorios consultados ni evidencia para justificar un retiro masivo. Esto no es una aceptación formal del riesgo.

## Resultado y alcance

| Medida | Resultado |
|---|---:|
| CVE distintos | 40 |
| Combinaciones de paquete e identificador | 71 |
| Registros medios / bajos | 49 / 22 |
| Registros altos / críticos detectados | 0 / 0 |
| Hallazgos con versión corregida indicada por Trivy | 0 |
| Paquetes Ubuntu afectados con candidata APT más reciente al corte | 0 |

El paso de 2.1.19 a 2.1.20 eliminó los avisos de GStreamer CVE-2026-125040 y CVE-2026-125712: 77 → 71 registros y 42 → 40 identificadores. La candidata pasó las cinco lecturas y entregó la notificación tanto a Teams como al correo. Producción completó otra lectura tras arrancar. Estas pruebas acreditan funcionamiento, no ausencia de vulnerabilidades. No se evaluaron Proxmox, el kernel de la VM, el portal Bestel ni Microsoft 365.

## Por qué se mantienen los hallazgos

Trivy compara paquetes y versiones con avisos de seguridad; no observa qué funciones alcanza el monitor. Ubuntu puede aplicar correcciones propias sin cambiar la versión principal del proyecto. Por eso se compara la revisión Ubuntu completa y no se declara vulnerable o corregido un binario basándose solo en el número upstream. La ausencia de versión corregida es una observación del reporte y de los repositorios configurados al corte, no una afirmación sobre todas las distribuciones o actualizaciones futuras.

Todos los registros siguientes permanecen por el mismo motivo de inventario: **el paquete y la versión indicados siguen instalados y reportados**. En cada ficha se distingue esa razón de la exposición operativa. Un requisito no observado no equivale a un requisito imposible. Tampoco hay evidencia de explotación. La simulación de retirar 114 paquetes afectaba ocho registros, pero no eliminaba ninguno de los 40 CVE por completo.

## Evidencia usada para valorar exposición

- **Base local:** Python carga SQLite; se encontraron 15 llamadas directas a execute con SQL literal (ocho con parámetros separados). En los scripts revisados no hubo referencias directas a tablas virtuales, carga de extensiones, deserialización ni autorizador. FTS3/4/5, R-Tree y Session sí están compilados. La revisión estática no cubre todas las dependencias ni el contenido de las bases.
- **Escritura:** en la muestra, /app/data era 0700 y las bases 0600, propiedad de UID 1000. Solo bestel-monitor montaba ese directorio entre los contenedores activos. El usuario del monitor, su cuenta equivalente en el host y root conservan acceso; esos modos no validan la integridad de una base importada.
- **Navegador:** libXi apareció en las dependencias de arranque de Chromium. El flujo funcionó en modo headless sin Xvfb. Cargar la biblioteca no demuestra uso de un servidor X no confiable ni de las funciones específicas.
- **TLS:** las conexiones HTTPS funcionaron; no se trazó el motor criptográfico utilizado en cada enlace (navegador–portal, Python–webhook). No atribuir todos los avisos GnuTLS a ambos enlaces. Para los cinco avisos el extracto recoge reservas del proveedor sobre su modelo de confianza; no equivalen a una corrección de Ubuntu.
- **Límite temporal:** parte de estas comprobaciones procede de 2.1.18. Los inventarios de las candidatas posteriores verificaron que solo se retiraron libevent y tres paquetes GStreamer, sin cambiar versiones de los demás. Revalidar la exposición si cambia el código, los permisos, la red o la imagen base.

## Inventario individual

Las severidades y versiones son las del escaneo; los impactos describen consecuencias condicionales, no incidentes observados. Cada enlace de «Aviso» procede del extracto suministrado.


## SQLite

### CVE-2026-119371 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Consultas con expresiones comunes de tabla muy anidadas, incluso en una vista de una base externa, pueden agotar la pila. El proceso del monitor podría cerrarse antes de guardar la lectura.

**Aplicabilidad en Bestel:** Las consultas directas son literales; no se observó ingreso de SQL desde Bestel. Conservar el control de procedencia de las bases.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119371)

### CVE-2026-119372 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Una búsqueda de texto completo FTS3/4 que genera fragmentos de resultados puede acceder a memoria liberada y cerrar el proceso.

**Aplicabilidad en Bestel:** La función está compilada, pero no se identificó uso de tablas virtuales en los scripts revisados. Verificar de nuevo si se incorpora búsqueda de texto.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119372)

### CVE-2026-119373 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Una búsqueda por prefijo en determinados índices FTS5 puede corromper memoria e interrumpir el ciclo.

**Aplicabilidad en Bestel:** FTS5 está disponible. No se documentó creación ni consulta de ese tipo de índice por el monitor.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119373)

### CVE-2026-119374 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Borrar entradas de un índice FTS5 dañado bajo la modalidad afectada puede corromper memoria. El aviso contempla posible ejecución de código; no se demostró en Bestel.

**Aplicabilidad en Bestel:** Requiere además acceso a una base alterada y la operación de borrado pertinente. Mantener restringida la escritura y validar el origen de copias.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119374)

### CVE-2026-119375 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Un archivo WAL manipulado junto con su base puede devolver fragmentos de memoria ajena a la consulta; podrían exponerse datos internos del proceso.

**Aplicabilidad en Bestel:** Es relevante aun con SQL fijo. La barrera observada son los permisos de los archivos y del directorio; no garantizan integridad frente al propietario o root.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119375)

### CVE-2026-119376 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Ciertas expresiones de ordenación encadenadas en SQL o en una vista no confiable pueden agotar la pila. Una lectura podría abortar.

**Aplicabilidad en Bestel:** No se identificó SQL directo construido con texto del portal; sigue siendo relevante el origen de la base.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119376)

### CVE-2026-119377 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Al combinar tablas, ciertas comprobaciones de autorización por columna pueden omitirse y exponer datos que debían denegarse.

**Aplicabilidad en Bestel:** No apareció una llamada directa a set_authorizer en el análisis. No hay evidencia de que Bestel base una frontera de permisos en esa función.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119377)

### CVE-2026-119378 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Un índice espacial R-Tree alterado puede provocar acceso a memoria liberada y caída al modificar sus nodos.

**Aplicabilidad en Bestel:** R-Tree está compilado; no se observó uso directo de tablas virtuales ni ingestión de índices espaciales.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119378)

### CVE-2026-119379 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Aplicar un conjunto de cambios de sesión no confiable puede corromper memoria y potencialmente ejecutar código con los permisos del proceso.

**Aplicabilidad en Bestel:** La extensión está compilada. No se ha documentado un flujo que importe esos cambios; comprobarlo si se implementa sincronización entre bases.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119379)

### CVE-2026-119591 · Media

**Paquetes y versión:** `libsqlite3-0 3.45.1-1ubuntu2.11`.

**Condición e impacto:** Una consulta de conteo sobre un conjunto grande de valores, incluso mediante una vista no confiable, puede agotar la pila y cerrar el proceso.

**Aplicabilidad en Bestel:** El monitor usa SQL literal. No se identificó la entrada de SQL externo; una base sustituida sigue siendo otra vía.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-119591)

## X11

### CVE-2026-93541 · Media

**Paquetes y versión:** `libxi6 2:1.8.1-1ubuntu0.1`.

**Condición e impacto:** La consulta de estado de dispositivos X puede leer fuera del búfer. El extracto termina a mitad de la descripción: no permite afirmar una consecuencia más específica.

**Aplicabilidad en Bestel:** La biblioteca se carga, pero no se observó esta función ni se demostró exposición a un servidor X no confiable.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-93541)

### CVE-2026-93544 · Media

**Paquetes y versión:** `libxi6 2:1.8.1-1ubuntu0.1`.

**Condición e impacto:** Una respuesta inválida al consultar dispositivos XI2 puede cerrar el cliente X. Si fuese el navegador, se perdería la lectura en curso.

**Aplicabilidad en Bestel:** El modo headless pasó las pruebas sin Xvfb. No se acreditó intercambio XI2 con un servidor externo.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-93544)

### CVE-2026-93545 · Media

**Paquetes y versión:** `libxi6 2:1.8.1-1ubuntu0.1`.

**Condición e impacto:** Una respuesta inválida al enumerar dispositivos de entrada puede causar una lectura fuera de límites y cerrar el cliente.

**Aplicabilidad en Bestel:** No hay evidencia de que el flujo headless enumere esos dispositivos frente a un servidor X no confiable.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-93545)

### CVE-2026-94281 · Media

**Paquetes y versión:** `libxi6 2:1.8.1-1ubuntu0.1`.

**Condición e impacto:** Al interpretar las clases de dispositivos de entrada X11, una respuesta malformada puede cerrar el cliente; se interrumpiría la lectura.

**Aplicabilidad en Bestel:** Es un ID distinto del anterior, aunque afecta a la misma operación. No se verificó su invocación.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-94281)

### CVE-2026-94282 · Media

**Paquetes y versión:** `libxi6 2:1.8.1-1ubuntu0.1`.

**Condición e impacto:** El procesamiento de ciertos eventos de foco o entrada XI2 puede leer fuera de límites y cerrar el cliente conectado.

**Aplicabilidad en Bestel:** No hay evidencia de recepción de esos eventos en la prueba de las cinco categorías. Mantener la biblioteca por su dependencia de arranque.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-94282)

## TLS

### CVE-2026-67693 · Media

**Paquetes y versión:** `libgnutls30t64 3.8.3-1.1ubuntu3.6`.

**Condición e impacto:** Un certificado con usos de clave contradictorios podría aceptarse para un propósito indebido, si el cliente valida con GnuTLS bajo esas condiciones.

**Aplicabilidad en Bestel:** Revisar qué cliente consume GnuTLS antes de atribuirlo al portal o al webhook.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-67693)

### CVE-2026-88647 · Media

**Paquetes y versión:** `libgnutls30t64 3.8.3-1.1ubuntu3.6`.

**Condición e impacto:** En un caso particular de nombres de certificado, la comprobación de identidad podría aceptar un nombre que no corresponde al servicio.

**Aplicabilidad en Bestel:** El éxito del inicio de sesión no identifica el motor TLS. No se demostró suplantación del portal ni del destinatario.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-88647)

### CVE-2026-88648 · Media

**Paquetes y versión:** `libgnutls30t64 3.8.3-1.1ubuntu3.6`.

**Condición e impacto:** Una exclusión de nombre en una cadena de certificados podría no aplicarse, ampliando indebidamente los dominios aceptados.

**Aplicabilidad en Bestel:** Depende de la cadena de confianza, la clase de nombre y el cliente que valide con GnuTLS.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-88648)

### CVE-2026-95184 · Media

**Paquetes y versión:** `libgnutls30t64 3.8.3-1.1ubuntu3.6`.

**Condición e impacto:** Discrepancia: el título local habla de rechazo de certificados válidos; la descripción y Ubuntu señalan aceptación fuera de un subárbol de nombres permitido. Se conserva esta última interpretación, sin atribuir una caída al monitor.

**Aplicabilidad en Bestel:** Ubuntu marca gnutls28 en Noble como vulnerable con corrección diferida. No se confirmó que el cliente del monitor valide con esta biblioteca.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-95184)

### CVE-2026-95210 · Media

**Paquetes y versión:** `libgnutls30t64 3.8.3-1.1ubuntu3.6`.

**Condición e impacto:** Una extensión crítica de uso de clave que no puede interpretarse podría no causar el rechazo del certificado. El riesgo es confiar en una identidad no validada correctamente.

**Aplicabilidad en Bestel:** Requiere una cadena y un cliente con las condiciones descritas; no hay evidencia de aceptación indebida en producción.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-95210)

## Gráficos y documentos

### CVE-2017-7475 · Baja

**Paquetes y versión:** `libcairo-gobject2 1.18.0-3build1`; `libcairo-script-interpreter2 1.18.0-3build1`; `libcairo2 1.18.0-3build1`.

**Condición e impacto:** Al renderizar una fuente malformada mediante Cairo, un acceso nulo puede cerrar la aplicación. La lectura del portal podría interrumpirse si usa esa ruta.

**Aplicabilidad en Bestel:** No se identificó qué motor procesa las fuentes del portal. Retirar el intérprete Cairo solo deja el mismo aviso en otros paquetes.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2017-7475)

### CVE-2018-10126 · Baja

**Paquetes y versión:** `libjpeg-turbo8 2.1.5-2ubuntu2`.

**Condición e impacto:** En una conversión de imagen como TIFF a PDF, una operación JPEG puede cerrar el conversor por un acceso nulo.

**Aplicabilidad en Bestel:** No se documentó conversión TIFF a PDF. Ubuntu distingue tiff (no afectado en Noble) de libjpeg-turbo (vulnerable, corrección diferida); Trivy señaló el segundo.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2018-10126)

### CVE-2018-18064 · Baja

**Paquetes y versión:** `libcairo-gobject2 1.18.0-3build1`; `libcairo-script-interpreter2 1.18.0-3build1`; `libcairo2 1.18.0-3build1`.

**Condición e impacto:** Una ruta de dibujo de Cairo al procesar un documento con WebKitGTK puede escribir fuera de los límites de memoria.

**Aplicabilidad en Bestel:** Bestel se probó con Chromium headless; no se demostró procesamiento mediante WebKitGTK. No se extrapola esto a todos los usuarios posibles de Cairo.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2018-18064)

### CVE-2023-37769 · Media

**Paquetes y versión:** `libpixman-1-0 0.42.2-1build1`.

**Condición e impacto:** El informe describe una excepción aritmética en una operación de composición de Pixman observada en una prueba de estrés. Podría cerrar al consumidor si alcanza esa ruta.

**Aplicabilidad en Bestel:** No se acreditó que el portal active la operación ni que el caso de prueba represente una entrada del monitor.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2023-37769)

### CVE-2025-50422 · Baja

**Paquetes y versión:** `libcairo-gobject2 1.18.0-3build1`; `libcairo-script-interpreter2 1.18.0-3build1`; `libcairo2 1.18.0-3build1`.

**Condición e impacto:** Un documento malformado procesado por Poppler con Cairo puede disparar una aserción y cerrar el proceso de renderizado.

**Aplicabilidad en Bestel:** No se documentó un flujo PDF/Poppler en las cinco lecturas. Cairo sigue inventariado en tres paquetes.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2025-50422)

### CVE-2025-5222 · Baja

**Paquetes y versión:** `libicu74 74.2-1ubuntu3.1`.

**Condición e impacto:** El compilador de recursos de ICU (genrb) puede corromper memoria con una entrada manipulada; el aviso contempla ejecución local de código.

**Aplicabilidad en Bestel:** Instalar la biblioteca ICU no demuestra presencia ni ejecución del compilador. Verificar el binario y los flujos de compilación antes de atribuir exposición.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2025-5222)

### CVE-2026-22693 · Baja

**Paquetes y versión:** `libharfbuzz-icu0 8.3.0-2build2`; `libharfbuzz0b 8.3.0-2build2`.

**Condición e impacto:** Si falla una reserva de memoria al procesar fuentes con HarfBuzz, el renderizador puede cerrarse e interrumpir una lectura.

**Aplicabilidad en Bestel:** No se observó ese fallo. La presión de memoria o el uso de un asignador especial son condiciones relevantes para investigar.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-22693)

## XML y archivos

### CVE-2025-66382 · Media

**Paquetes y versión:** `libexpat1 2.6.1-2ubuntu0.7`.

**Condición e impacto:** Un documento XML adverso puede mantener ocupado al analizador Expat y retrasar un ciclo de monitoreo.

**Aplicabilidad en Bestel:** Se observó esta biblioteca cargada en una versión anterior, no la procedencia de sus entradas en 2.1.20. Inventariar fuentes XML y límites de tamaño.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2025-66382)

### CVE-2026-7210 · Media

**Paquetes y versión:** `libpython3.12-minimal 3.12.3-1ubuntu0.17`; `libpython3.12-stdlib 3.12.3-1ubuntu0.17`; `python3.12 3.12.3-1ubuntu0.17`; `python3.12-minimal 3.12.3-1ubuntu0.17`.

**Condición e impacto:** Los analizadores XML de Python que usan Expat pueden consumir CPU excesiva ante ciertas entradas. Lecturas o notificaciones podrían retrasarse.

**Aplicabilidad en Bestel:** Usar Python no demuestra que se procese XML no confiable. El aviso requiere revisar tanto Python como Expat; actualizar solo un componente no demostraría la mitigación completa.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-7210)

### CVE-2026-86469 · Media

**Paquetes y versión:** `libglib2.0-0t64 2.80.0-6ubuntu3.10`.

**Condición e impacto:** En una ruta de reemplazo de archivos de GLib, otro escritor del directorio podría redirigir una escritura. Quedarían expuestos archivos accesibles al proceso.

**Aplicabilidad en Bestel:** No se demostró uso de esa API. El control de /app/data está comprobado; falta revisar cualquier otro destino compartido antes de generalizar.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-86469)

## Shell y archivos comprimidos

### CVE-2026-102473 · Media

**Paquetes y versión:** `dash 0.5.12-6ubuntu5`.

**Condición e impacto:** Ciertas coincidencias de nombres en dash pueden consumir CPU excesiva si está desactivada la función de comparación de libc.

**Aplicabilidad en Bestel:** No se verificó esa opción de compilación ni un flujo que entregue nombres externos al intérprete. La lectura usa Python.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-102473)

### CVE-2026-102474 · Media

**Paquetes y versión:** `dash 0.5.12-6ubuntu5`.

**Condición e impacto:** Al convertir ciertas secuencias de texto, las funciones internas de salida de dash pueden escribir fuera de la memoria reservada.

**Aplicabilidad en Bestel:** No se identificó que campos del portal se pasen a esas operaciones. Revisar cualquier script auxiliar que procese argumentos externos.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-102474)

### CVE-2026-105712 · Baja

**Paquetes y versión:** `gpg 2.4.4-2ubuntu17.6`; `gpgconf 2.4.4-2ubuntu17.6`; `gpgv 2.4.4-2ubuntu17.6`.

**Condición e impacto:** La extracción de un archivo no confiable con gpgtar en un directorio existente puede sobrescribir archivos fuera del destino, según permisos.

**Aplicabilidad en Bestel:** El reporte enumera tres paquetes GnuPG, no una ejecución de gpgtar. No se documentó esa extracción en el flujo Bestel.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-105712)

### CVE-2026-18477 · Media

**Paquetes y versión:** `tar 1.35+dfsg-3ubuntu0.4`.

**Condición e impacto:** Una restauración incremental con GNU tar en presencia de escrituras concurrentes no confiables podría modificar rutas ajenas al destino.

**Aplicabilidad en Bestel:** No se documentó restauración incremental GNU tar dentro del contenedor. El respaldo VMA de Proxmox es un procedimiento distinto.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-18477)

### CVE-2026-18508 · Media

**Paquetes y versión:** `tar 1.35+dfsg-3ubuntu0.4`.

**Condición e impacto:** Al extraer archivos con enlaces, una modalidad de GNU tar puede permitir sobrescribir archivos fuera del directorio previsto.

**Aplicabilidad en Bestel:** No se documentó extracción de archivos externos en el monitor. Evaluar por separado si se incorpora esa función.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-18508)

## Servicios y privilegios

### CVE-2024-56433 · Baja

**Paquetes y versión:** `login 1:4.13+dfsg1-4ubuntu3.2`; `passwd 1:4.13+dfsg1-4ubuntu3.2`.

**Condición e impacto:** Rangos subordinados de UID superpuestos con identidades administradas en red podrían dar acceso a archivos de otra cuenta.

**Aplicabilidad en Bestel:** El monitor usa UID 1000; eso no demuestra superposición. Revisar rangos y mapeos solo si hay cuentas de red, espacios de usuario o almacenamiento compartido relevantes.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2024-56433)

### CVE-2026-120749 · Media

**Paquetes y versión:** `dbus 1.14.10-4ubuntu4.1`; `dbus-bin 1.14.10-4ubuntu4.1`; `dbus-daemon 1.14.10-4ubuntu4.1`; `dbus-session-bus-common 1.14.10-4ubuntu4.1`; `dbus-system-bus-common 1.14.10-4ubuntu4.1`; `libdbus-1-3 1.14.10-4ubuntu4.1`.

**Condición e impacto:** Un bus D-Bus con un cliente privilegiado de monitoreo y un fallo de entrega puede terminar abruptamente, afectando a sus clientes.

**Aplicabilidad en Bestel:** No se acreditó ese servicio ni un cliente de monitoreo en el contenedor. Seis paquetes comparten el aviso; no representan seis caídas.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-120749)

### CVE-2026-121876 · Media

**Paquetes y versión:** `libsystemd-shared 255.4-1ubuntu8.19`; `libsystemd0 255.4-1ubuntu8.19`; `libudev1 255.4-1ubuntu8.19`; `systemd-dev 255.4-1ubuntu8.19`.

**Condición e impacto:** En el escenario de máquinas confidenciales de OpenShift descrito, el montaje automático de particiones del invitado puede exponer datos a un hipervisor hostil.

**Aplicabilidad en Bestel:** Bestel corre en Docker dentro de Ubuntu en Proxmox y el PID 1 observado fue docker-init. Ese escenario no corresponde al despliegue documentado; persiste el aviso en bibliotecas y paquetes de systemd.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-121876)

### CVE-2026-40228 · Baja

**Paquetes y versión:** `libsystemd-shared 255.4-1ubuntu8.19`; `libsystemd0 255.4-1ubuntu8.19`; `libudev1 255.4-1ubuntu8.19`; `systemd-dev 255.4-1ubuntu8.19`.

**Condición e impacto:** Una configuración concreta de journald puede reenviar secuencias de terminal a sesiones de otros usuarios y modificar lo que ven.

**Aplicabilidad en Bestel:** Se retiró el paquete systemd del contenedor; persisten componentes asociados. No se documentó journald con reenvío a terminales dentro del contenedor. El host no forma parte del escaneo.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-40228)

### CVE-2026-76642 · Media

**Paquetes y versión:** `bsdutils 1:2.39.3-9ubuntu6.6`; `libblkid1 2.39.3-9ubuntu6.6`; `libfdisk1 2.39.3-9ubuntu6.6`; `libmount1 2.39.3-9ubuntu6.6`; `libsmartcols1 2.39.3-9ubuntu6.6`; `libuuid1 2.39.3-9ubuntu6.6`; `mount 2.39.3-9ubuntu6.6`; `util-linux 2.39.3-9ubuntu6.6`.

**Condición e impacto:** Ciertos montajes mediante asistentes externos pueden ejecutar operaciones privilegiadas después de un fallo y alterar permisos o acceso a sistemas de archivos.

**Aplicabilidad en Bestel:** Los bind mounts observados los proporciona Docker. No se demostró que el monitor invoque el asistente con privilegios; verificar capacidades y permisos antes de cerrar el caso.

[Aviso del reporte](https://avd.aquasec.com/nvd/cve-2026-76642)

## Seguimiento y cierre

| Prioridad operativa | Acción propuesta | Evidencia para actualizar el dictamen |
|---|---|---|
| Primero: datos persistentes | Conservar los permisos de la base y su directorio. En la restauración aislada, utilizar la copia propia y verificar integridad sobre la copia. | Registrar procedencia, propietario, permisos y resultado de integridad; una comprobación correcta no elimina un CVE. |
| Después: TLS, XML y navegador | Identificar el cliente TLS de cada conexión, si se analiza XML externo y si existen servidores X o motores de documentos adicionales. | Registrar biblioteca, proceso, entrada y frontera de confianza; no se requieren pruebas ofensivas. |
| En la próxima publicación de seguridad | Consultar avisos Ubuntu Noble y APT. Probar las correcciones en una candidata, conservando el sandbox, las cinco lecturas y ambos canales de notificación. | Comparar producción y candidata con la misma base de Trivy. Cerrar como corregido solo con evidencia de la revisión aplicable y del nuevo inventario. |
| Ante cambios de configuración | Reevaluar hallazgos contextuales si se incorporan cuentas, directorios compartidos, analizadores, importaciones o privilegios. | Para declarar «no aplicable», documentar el requisito excluido, la prueba y las condiciones que invalidarían el dictamen. No ocultar el aviso sin justificación. |

## Fuentes y trazabilidad

1. Extracto entregado por el operador: **Texto pegado(8).txt**. Reporte de origen: `/root/bestel-auditoria/reportes/trivy-bestel-2.1.20-rc1-20261130-143807.json`. La etiqueta final se asignó a la misma imagen candidata examinada. SHA-256 de configuración: `75fe347c6720586cba6fd80e371c5ee98e08d22e0d33556189ae508dd69452ac`.
2. Evidencia operacional de la sesión: consultas directas y opciones SQLite, montajes y permisos, dependencias de Chromium, pruebas de lectura y entrega, simulaciones APT y despliegue. Los avisos se interpretaron desde el extracto; no se certificó independientemente el estado de cada uno de los 40 ante el proveedor.
3. [Trivy: detección de vulnerabilidades y selección de avisos](https://trivy.dev/docs/latest/scanner/vulnerability/). [SQLite: SQL y archivos de base no confiables](https://sqlite.org/security.html).
4. Contrastes puntuales: [Ubuntu: CVE-2018-10126 por paquete fuente](https://ubuntu.com/security/CVE-2018-10126) y [Ubuntu: CVE-2026-95184, descripción y estado en Noble](https://ubuntu.com/security/CVE-2026-95184).
