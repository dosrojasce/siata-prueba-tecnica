# 6. Auditoría del repositorio y portal de datos de SIATA (Pregunta 1.9)

**Fechas:** 16 y 17 de diciembre de 2026. **Alcance:** sitio institucional (`siata.gov.co/sitio_web`), geoportal (`siata.gov.co/siata_nuevo`) y repositorio geotécnico DAGRD–SIATA (`siata.gov.co/geotecnia/DAGRD/datos_sensores/`), desde la perspectiva de ciudadano, investigador y desarrollador. Las comprobaciones se hicieron primero sin sesión y se repitieron con una cuenta propia (el 17-dic); el resultado fue el mismo. **Límite:** no se evaluó ningún otro módulo tras el inicio de sesión. Evidencia fechada en [`evidencia_portal/`](evidencia_portal/).

## Hallazgos con evidencia

| ID | Hallazgo | Cómo verificarlo | Principio |
|---|---|---|---|
| **H1** | **La descarga histórica está deshabilitada, también con sesión.** Usuario → *Descargar información* abre «Página deshabilitada… temporalmente», sin fecha ni alternativa; el enlace apunta al aviso (`#PaginaDeshabilitadaModal`), no depende de la sesión. La ruta antigua `/descarga_siata/…` da **404**. | Geoportal → usuario → *Descargar información*; `curl -sI https://siata.gov.co/descarga_siata/index.php/index2/login/cerrar_sesion` → 404. Capturas `06` y `08`. | FAIR A1; Ley 1712 de 2014; ISO/IEC 25012 *Accessibility*. |
| **H2** | **La página que describe cada red da HTTP 500** (`sitio_web/index.php/monitoreo`, destino de los ítems *Pluviómetros, Meteorológicas, Nivel, Piranómetros*). | `curl -sI https://siata.gov.co/sitio_web/index.php/monitoreo` → 500. Captura `02`. | FAIR F2/R1; ISO 19115. |
| **H3** | **Los datos adicionales se piden por correo** (`solicitud.datos@siata.gov.co`), según la guía de usuario; no hay catálogo, API documentada ni seguimiento de la solicitud. | `…/sitio_web/index.php/tutoriales`. Captura `05`. | FAIR F4/A1. |
| **H4** | **El repositorio geotécnico está desactualizado respecto a su documentación.** El instructivo promete actualización diaria a las 8:00; `LaPalma/LaPalma.csv` fue modificado el 2026-09-10 (06:26 hora de Colombia), **98 días** antes de la revisión. | Listado de `…/datos_sensores/LaPalma/` y última fila del CSV. Captura `04`. | ISO/IEC 25012 *Currentness*; DAMA *Timeliness*. |
| **H5** | **Los CSV geotécnicos son difíciles de interpretar y citar:** primera columna sin nombre, sin identificador de estación, unidades ni banderas; sin licencia; el archivo se sobrescribe (sin versiones). | Descargar `LaPalma.csv`; leer `Instructivo.pdf`. | FAIR I1/R1.2; ISO/IEC 25012 *Understandability*. |
| **H6** | **Sin licencia ni política de datos visibles, y el registro pide cédula y ocupación** (no se verificó cuáles son obligatorias). «Quiénes somos» dice «Última actualización: Junio 2019». | Geoportal → *Registrarse*; pie de página. Captura `07`. | FAIR R1.1; Ley 1581 de 2012 (minimización). |
| **H7** | **El estado del servicio no se comunica con fechas** (avisos del radar y de la descarga sin desde/hasta, sin página de estado). | Geoportal, panel de capas. | ISO/IEC 25012 *Credibility*. |
| **H8** | **Los archivos de la prueba no traen diccionario ni códigos de `calidad` documentados** (1, 2, 151, 1502, 2502; centinela −999). Evidencia **indirecta**: la prueba es una extracción, no el portal. | Perfil de los CSV de la Parte 2. | DAMA (metadatos). |

**¿El bloqueo se debe a no tener cuenta?** No. Con sesión iniciada (el menú pasó de «Iniciar Sesión» a «Cerrar Sesión») el modal, el 500 y los 404 son idénticos ([`08`](evidencia_portal/08_con_sesion_descargar_deshabilitada.jpg), [`09`](evidencia_portal/09_con_sesion_resultados.txt)). Registrarse es gratuito pero no desbloquea ninguna descarga: el servicio está fuera de servicio para todos. Esto refuerza H1 y H6 (se pide cédula para un registro que hoy no da acceso a datos). Las peticiones HTTP se hicieron desde la página del geoportal con las credenciales del navegador.

## Qué cambiaría, qué falta y qué sobra

* **Cambiaría:** rehabilitar o reemplazar la descarga (H1); corregir el 500 (H2); automatizar el repositorio geotécnico y publicar un estado del servicio (H4, H7); nombrar columnas y añadir identificador y unidades (H5); pedir solo los datos personales estrictamente necesarios (H6).
* **Falta:** catálogo de conjuntos con responsable; diccionario de variables y banderas; licencia (p. ej., CC BY 4.0) y cita sugerida; API documentada (OpenAPI) y versionado; metadatos de estación (coordenadas, altitud, sensor); indicadores de calidad publicados; vía para reportar errores en un dato.
* **Sobra o confunde:** varios puntos de entrada no conectados (sitio, geoportal, ruta antigua, listado Apache geotécnico); «Quiénes somos» duplicado y de 2019; enlaces `http://` mezclados con `https://`; cédula para un servicio de datos abiertos.
* **Conservar:** el `Instructivo.pdf` (frecuencia, variables con unidades, advertencia de uso); extenderlo a todas las redes.

## Plan priorizado (impacto frente a esfuerzo) y horizonte

| Plazo | Acciones | Impacto / esfuerzo |
|---|---|---|
| **30 días** | Corregir el 500 (H2); aviso de la descarga con fecha, motivo y alternativa (H1, H7); solicitud por formulario con número de seguimiento (H3); licencia y política de datos visibles (H6); responsable del portal de datos y buzón de reporte de errores. | Alto / bajo |
| **90 días** | Reabrir la descarga con datos de registro mínimos (H1, H6); automatizar el repositorio geotécnico con alerta si el archivo tiene más de 24 h (H4); diccionario de variables y banderas; CSV con encabezados, unidades e identificador (H5, H8). | Alto–medio / medio |
| **180 días** | API con documentación OpenAPI y catálogo (ISO 19115/WIGOS); versionado con identificador persistente (DOI/Zenodo); panel público de indicadores de calidad por estación. | Alto–medio / alto |

**Cómo medir el éxito:** disponibilidad de la descarga (%), antigüedad máxima de los archivos (horas), conjuntos con metadatos completos y licencia, y tiempo de respuesta a solicitudes de datos.

## Evidencia fechada (17-dic-2026, Chromium/Playwright)

| Comprobación | Resultado | Captura |
|---|---|---|
| Geoportal `https://siata.gov.co/siata_nuevo/` | HTTP 200, carga con el mapa | [`01`](evidencia_portal/01_geoportal.png) |
| *Descargar información* (sin sesión) | Modal «Página deshabilitada» | [`06`](evidencia_portal/06_descargar_informacion_deshabilitada.png) |
| Ruta antigua `descarga_siata` | HTTP 404 | [`03`](evidencia_portal/03_ruta_antigua_descarga_404.png) |
| `…/monitoreo` | HTTP 500 | [`02`](evidencia_portal/02_monitoreo_http500.png) |
| `…/tutoriales` | HTTP 200 | [`05`](evidencia_portal/05_tutoriales.png) |
| `LaPalma.csv` | HTTP 200, 8,1 MB, `Last-Modified: Thu, 10 Sep 2026 11:26:28 GMT` | [`04`](evidencia_portal/04_repositorio_geotecnico_LaPalma.png) |
| Formulario *Registrarse* | Campos: nombre, apellido, usuario, correo, contraseña, cédula, ocupación, país, departamento, ciudad | [`07`](evidencia_portal/07_registro_campos.png) |

Para repetirlo: `curl -sI <URL>` (códigos y `Last-Modified`); las capturas se generaron con `page.goto(url)` y `page.screenshot` de Playwright.
