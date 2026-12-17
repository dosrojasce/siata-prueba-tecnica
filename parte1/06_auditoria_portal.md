# 6. Auditoría del repositorio y portal de datos de SIATA (Pregunta 1.9)

**Fecha de la revisión:** 16 de diciembre de 2026, con un navegador sin sesión iniciada (no se registró cuenta). **Alcance:** sitio institucional (`siata.gov.co/sitio_web`), geoportal (`siata.gov.co/siata_nuevo`) y repositorio de datos geotécnicos DAGRD–SIATA (`siata.gov.co/geotecnia/DAGRD/datos_sensores/`). **Perspectivas:** ciudadano, investigador y desarrollador. **Límites:** no se creó una cuenta (el registro pide cédula y otros datos personales), así que **no se sabe** si la sección de descarga (deshabilitada sin sesión, H1) se comporta distinto con una; no se evaluó nada tras el registro (ver la última subsección). Los hallazgos con evidencia verificable están separados de las inferencias.

## Hallazgos con evidencia

| ID | Hallazgo | Evidencia reproducible | Estándar o principio |
|---|---|---|---|
| **H1** | **La descarga de datos históricos está deshabilitada.** En el geoportal, el menú de usuario → *Descargar información* abre el aviso "Página deshabilitada. Esta sección ha sido deshabilitada temporalmente." (sin fecha ni alternativa). La ruta antigua (`/descarga_siata/…`, aún comentada en el HTML del menú) responde **404**. | Abrir `https://siata.gov.co/siata_nuevo/` → icono de usuario → *Descargar información*. Verificar: `curl -sI https://siata.gov.co/descarga_siata/index.php/index2/login/cerrar_sesion` → `404`. | FAIR **A1** (accesible por protocolo estándar); Ley 1712 de 2014 (acceso a información pública); ISO/IEC 25012 *Accessibility* y *Availability*. |
| **H2** | **La página que describe cada red responde con error 500.** Los ítems del menú *Pluviómetros, Meteorológicas, Nivel, Piranómetros…* apuntan a `sitio_web/index.php/monitoreo#…`; esa página devuelve **HTTP 500**. El ciudadano no puede saber qué mide cada red ni dónde está. | `curl -sI https://siata.gov.co/sitio_web/index.php/monitoreo` → `500`. | FAIR **F2/R1** (metadatos ricos); ISO 19115 (descripción del conjunto). |
| **H3** | **La descarga y los datos "adicionales" se piden por correo.** La guía de usuario del sitio indica que el portal de descarga contiene los registros históricos y que "para datos adicionales" se escriba a `solicitud.datos@siata.gov.co`. No localicé catálogo, API documentada, ni estado de la solicitud. | `https://siata.gov.co/sitio_web/index.php/tutoriales` (sección Geoportal → *Descargar información*). | FAIR **F4/A1**; ISO 8000 (metadatos y acceso). |
| **H4** | **El repositorio geotécnico está desactualizado respecto a su propia documentación.** El `Instructivo.pdf` promete actualización automática diaria a las 8:00 a. m.; el archivo `LaPalma/LaPalma.csv` figura modificado el **2026-09-10 06:26**, **97 días** antes de esta revisión. Los datos que el CSV contiene terminan en `2026-09-10 06:00`. | Listado `…/datos_sensores/LaPalma/` (fecha de modificación) y última fila del CSV. | ISO/IEC 25012 *Currentness*; DAMA *Timeliness*; FAIR **R1** (procedencia). |
| **H5** | **Los CSV geotécnicos son difíciles de interpretar y de citar.** La primera columna no tiene nombre; no hay identificador de estación ni unidades ni banderas dentro del archivo; las columnas están muy dispersas (series con celdas vacías); el instructivo no da unidades del acelerómetro y no indica licencia; el archivo **se sobrescribe**, así que no hay versiones ni forma de citar un estado concreto. | Descargar `…/LaPalma/LaPalma.csv`; leer `Instructivo.pdf`. | FAIR **I1/R1.2**; ISO/IEC 25012 *Understandability*; OMM/WIGOS (metadatos de estación). |
| **H6** | **No hay licencia, términos de uso ni política de datos visibles; el formulario de registro pide datos sensibles.** En el geoportal no hay enlaces de licencia, términos ni política de tratamiento de datos; el modal "Quiénes somos" muestra "Última actualización: Junio 2019". El formulario de registro incluye campos de **cédula** y **ocupación** (no verifiqué si son obligatorios). El instructivo geotécnico sí incluye una exoneración de responsabilidad pero ninguna licencia. | Geoportal → usuario → *Registrarse*; inspeccionar enlaces del pie de página. | FAIR **R1.1**; Ley 1581 de 2012 (finalidad y minimización); ISO/IEC 25012 *Confidentiality*. |
| **H7** | **El estado del servicio no se comunica con fechas.** El aviso del radar ("proceso de transformación… no estará disponible temporalmente") y el de la descarga no dicen desde cuándo ni hasta cuándo, ni hay una página de estado. | Geoportal, panel de capas (aviso del radar). | ISO/IEC 25012 *Credibility*; principios de comunicación de incertidumbre (1.10d). |
| **H8** | **Los archivos de la prueba no traen diccionario ni códigos de `calidad` documentados** (valores como 1, 2, 151, 1502, 2502 y un centinela `-999`); el propio enunciado lo reconoce. Es evidencia **indirecta**: la prueba es una extracción, no el portal. | Perfil de los CSV de la Parte 2 (conteo de códigos y mínimo de `p1` = −999). | DAMA (metadatos); ISO/IEC 25012 *Understandability*. |

### Qué cambiaría, qué falta y qué sobra

* **¿Qué cambiaría?** Rehabilitar o reemplazar la descarga (H1); corregir el error 500 (H2); reparar la automatización del repositorio geotécnico y publicar un **estado** del servicio (H4, H7); dar nombre a todas las columnas y añadir identificador y unidades al CSV (H5); pedir solo los datos personales estrictamente necesarios para descargar (H6).
* **¿Qué falta?** Catálogo de conjuntos con descripción y responsable; **diccionario de variables y de banderas** de calidad; licencia (p. ej., CC BY 4.0) y cita sugerida; **API** documentada (OpenAPI) y versionado de archivos; metadatos de estación (coordenadas, altitud, sensor, historial); indicadores de calidad por estación publicados; una vía de retroalimentación ("reportar un error en un dato").
* **¿Qué sobra o confunde?** La coexistencia de varios puntos de entrada no conectados (sitio institucional, geoportal, ruta antigua `descarga_siata`, un listado Apache de la carpeta geotécnica que no encontré enlazado en el menú); duplicación del texto "Quiénes somos" en varios sitios, con fecha de 2019; enlaces `http://` mezclados con `https://`; solicitud de cédula para un servicio de datos ambientales abiertos.
* **Lo que ya funciona (para conservar):** el `Instructivo.pdf` es una buena práctica de partida (frecuencia de actualización, variables con unidades, interpretación de gráficas y advertencia de uso). Falta llevarlo a todas las redes.

## Plan priorizado: matriz impacto frente a esfuerzo

| | **Esfuerzo bajo** | **Esfuerzo medio** | **Esfuerzo alto** |
|---|---|---|---|
| **Impacto alto** | **A:** corregir `monitoreo` 500 (H2); aviso de la descarga con fecha, motivo y alternativa (H1, H7); sustituir la descarga por la solicitud con formulario y número de seguimiento (H3). | **B:** reabrir la descarga con datos de uso mínimos (H1, H6); automatizar y vigilar la actualización del repositorio geotécnico con alerta si el archivo tiene > 24 h (H4). | **C:** API documentada y catálogo con metadatos (H3). |
| **Impacto medio** | **D:** licencia y política de datos visibles; fecha de actualización real en el sitio (H6). | **E:** diccionario de variables y banderas; encabezados e unidades en los CSV; identificador de estación (H5, H8). | **F:** versionado y citación (DOI/Zenodo) de los conjuntos; indicadores de calidad publicados. |

### Horizonte

| Plazo | Acciones |
|---|---|
| **30 días** | **A** y **D**: corregir el error 500, publicar el estado de la descarga con fechas, visibilizar licencia y política, un buzón de reporte de errores. Definir el responsable del portal de datos. |
| **90 días** | **B** y **E**: reabrir la descarga con registro mínimo; automatizar el repositorio geotécnico con alerta de obsolescencia; diccionario de variables y banderas publicado; CSV con encabezados, unidades e identificador. |
| **180 días** | **C** y **F**: API con documentación OpenAPI, catálogo de conjuntos (ISO 19115/WIGOS), versionado con identificador persistente y panel público de indicadores de calidad por estación. |

**Cómo medir el éxito:** disponibilidad de la descarga (%), antigüedad máxima de los archivos (horas), cantidad de conjuntos con metadatos completos y licencia, y tiempo de respuesta a solicitudes de datos.

## Reverificación del 17 de diciembre de 2026 (con capturas)

Se repitieron todas las comprobaciones con un navegador automatizado (Chromium/Playwright, sin sesión) y se guardaron capturas en [`evidencia_portal/`](evidencia_portal/). **Los hallazgos se mantienen.** Lo que **no se comprobó**: el comportamiento con una sesión iniciada. No se creó una cuenta (el registro pide datos personales, incluida la cédula), así que **no se sabe** si el aviso «deshabilitada» o los errores 404 y 500 aparecen también con sesión. Ver la última subsección.

| Comprobación | Resultado 17-dic-2026 | Evidencia |
|---|---|---|
| Geoportal `https://siata.gov.co/siata_nuevo/` | HTTP 200; carga con el mapa | [`01_geoportal.png`](evidencia_portal/01_geoportal.png) |
| Usuario → *Descargar información* (H1) | Modal «Página deshabilitada. Esta sección ha sido deshabilitada temporalmente.» (sin fecha ni alternativa). El aviso del radar aparece encima al cargar. | [`06_descargar_informacion_deshabilitada.png`](evidencia_portal/06_descargar_informacion_deshabilitada.png) |
| Ruta antigua `…/descarga_siata/index.php/index2/login/cerrar_sesion` (H1) | **HTTP 404** | [`03_ruta_antigua_descarga_404.png`](evidencia_portal/03_ruta_antigua_descarga_404.png) |
| `…/sitio_web/index.php/monitoreo` (H2) | **HTTP 500** | [`02_monitoreo_http500.png`](evidencia_portal/02_monitoreo_http500.png) |
| Guía de usuario `…/sitio_web/index.php/tutoriales` (H3) | HTTP 200 | [`05_tutoriales.png`](evidencia_portal/05_tutoriales.png) |
| `…/geotecnia/DAGRD/datos_sensores/LaPalma/LaPalma.csv` (H4) | HTTP 200, 8,1 MB, `Last-Modified: Thu, 10 Sep 2026 11:26:28 GMT` (06:26 hora de Colombia), **98 días** antes de la reverificación | [`04_repositorio_geotecnico_LaPalma.png`](evidencia_portal/04_repositorio_geotecnico_LaPalma.png) |
| Formulario *Registrarse* (H6) | Campos presentes: nombre, apellido, usuario, correo, contraseña (y confirmación), **cédula**, **ocupación**, país, departamento, ciudad. No se verificó cuáles son obligatorios. Sin enlace visible a licencia ni a política de tratamiento. | [`07_registro_campos.png`](evidencia_portal/07_registro_campos.png) |

Comandos para repetirlo: `curl -sI <URL>` (códigos y `Last-Modified`); las capturas se generaron con Playwright (`page.goto(url)` + `page.screenshot`).

### ¿El bloqueo se debe a no tener cuenta?

* **Qué se observó:** el portal sí ofrece **registro abierto** («Crea tu cuenta», con campos nombre, apellido, usuario, correo, contraseña, cédula, ocupación, país, departamento y ciudad; en el HTML ningún campo está marcado como obligatorio, pero no se probó el envío) y no se vio cobro ni condiciones de acceso. La guía de usuario dice que *Descargar información* es el «portal de descarga de los datos históricos» y que, para datos adicionales, se escriba a `solicitud.datos@siata.gov.co`.
* **Qué NO se comprobó:** el menú *Descargar información* muestra el modal «Página deshabilitada» **sin haber iniciado sesión**; no hay evidencia de que con sesión se comporte distinto, y el aviso («deshabilitada temporalmente») no menciona la autenticación. Es una **hipótesis, no un hallazgo**: la sección puede estar apagada para todos, o redirigir a otro sitio con sesión.
* **Los errores 404 y 500:** son respuestas del servidor a peticiones directas a una URL; un 404 de ruta inexistente y un 500 de error interno normalmente no dependen de la sesión, pero esto tampoco se verificó con una.
* **Qué haría falta:** registrar una cuenta propia con datos reales de la persona (nombre, correo, cédula, ocupación); lo debe hacer **la persona candidata**, no el asistente. Después: iniciar sesión, abrir *Descargar información*, anotar el resultado (captura y fecha) y repetir la visita a `monitoreo`. Si cambia algo, H1 pasa de «deshabilitada para todos» a «depende de la sesión» y debe reescribirse; si no cambia, la hipótesis queda descartada y H1 se refuerza. Por coherencia con H6, conviene dar solo los datos estrictamente necesarios y decirlo en el informe.
