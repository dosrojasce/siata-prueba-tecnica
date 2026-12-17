# Notas de uso de IA, Parte 1 (insumo del `MANIFIESTO_IA.md`)

> Borrador de trabajo escrito durante la elaboración. El manifiesto final lo redacta la persona candidata con sus propias palabras; aquí solo se deja el registro de qué hizo el asistente y qué se comprobó.

## Herramienta y rol

* **Asistente:** Claude (Claude Code, modelo Sonnet 5.5) en una sesión de proyecto, con acceso a búsqueda web, un navegador integrado y un entorno con Python.
* **Qué hizo:** leyó el enunciado (PDF), investigó fuentes, inspeccionó el portal de SIATA, ejecutó consultas sobre los CSV de la Parte 2 y **redactó** todos los archivos de `parte1/`. La persona candidata dio el encargo, y debe revisar, corregir y apropiarse del contenido antes de entregar.

## Qué se apoyó en la IA

| Sección | Apoyo de la IA | Qué debe revisar la persona candidata |
|---|---|---|
| 1.1, 1.2 | Redacción y estructura. Contenido conceptual (dimensiones de ISO/IEC 25012 y DAMA) de conocimiento del modelo, no citado desde la norma. | Contrastar los nombres de las características con la norma; reescribir con sus palabras. |
| 1.3, 1.4 | Diseño de los tres indicadores, fórmulas y umbrales; código SQL y Python. | Los **umbrales son propuestas** razonadas, no estándares; defender su justificación. |
| 1.5, 1.6 | Redacción; umbrales de la cadena de control como ejemplos iniciales. | Calibrar contra climatología local; verificar el título del documento OMM-No. 1131 (ver abajo). |
| 1.7, 1.8 | Diseño de la arquitectura y del flujo de Git, decisiones de costo, RPO/RTO. | Son propuestas de diseño; revisar si la elección de nube (AWS) y las metas son defendibles en entrevista. |
| 1.9 | Búsqueda y análisis del portal con navegador y peticiones HTTP; redacción. | **Repetir las comprobaciones** (comandos incluidos en el informe) antes de entregar, porque el estado del portal puede cambiar. |
| 1.10 | Redacción; cuantificación con los CSV. | Verificar el ejemplo (cifras de la estación 35) con su propio código en la Parte 2. |
| 1.11 | Búsqueda y lectura de documentos del IDEAM y de NOAA MADIS; tabla comparativa. | Revisar las fuentes citadas; ampliar si es posible con una prueba de uso del portal DHIME. |
| 1.12 | Identificación y priorización de vacíos. | Es un juicio; ajustar con la experiencia propia. |

## Qué se verificó (con evidencia)

* **Código de 1.4:** se ejecutaron las versiones de Python y de SQL (DuckDB) sobre `Estacion_pluviometrica_35`; ambas dan 99,950 % con `calidad_ok = {1, 2}`. También se ejecutó `completitud.py` sobre los otros tres archivos (piranómetro 98,001 %, nivel 87,860 %, con `calidad_ok = {1}`).
* **Cifras de los CSV citadas:** 7 registros con `-999` en `p1`/`p2` (código 151); máximo horario de 43,18 mm el 2026-04-03 16:00 (con `p1` y `p2` iguales); 11 minutos con diferencia entre `p1` y `p2` mayor que una pulsada (0,254 mm); máximo de radiación 1 611 W/m².
* **Hallazgos del portal (1.9):** comprobados con el navegador integrado el 16-12-2026: aviso "Página deshabilitada" en *Descargar información*; ruta antigua `descarga_siata` con 404; `sitio_web/index.php/monitoreo` con HTTP 500; `LaPalma.csv` con fecha de modificación 2026-09-10 06:26 (cabecera y última fila revisadas); campos del formulario de registro; texto de la guía de usuario del sitio.
* **Fuentes web leídas:** guía de datos abiertos del IDEAM (GTI-G008), ficha de variables meteorológicas del IDEAM, registro WIS2 del IDEAM, registro de AWS Open Data de radares del IDEAM, páginas de control de calidad y restricciones de NOAA MADIS, página de la OMM sobre Early Warnings for All, instructivo DAGRD–SIATA.

## Qué NO se verificó o requiere cuidado

* **Título exacto de OMM-No. 1131:** no pude confirmarlo; la sección 1.5 lo declara y lo trata con cautela. Verificar antes de entregar.
* **Organismos líderes de los pilares 1, 3 y 4 de EW4All:** la página de la OMM consultada confirma los nombres de los pilares y a los cuatro organismos co-líderes, pero no asigna cada pilar; la asignación (UNDRR, UIT, IFRC) es conocimiento general del modelo y está marcada así.
* **Normas colombianas** (Ley 1581 de 2012, Decreto 1377 de 2013 compilado en el Decreto 1074 de 2015, Ley 1712 de 2014, Ley 1523 de 2012): se confirmó la existencia de las dos primeras en fuentes oficiales por búsqueda; el resto y la compilación se citan de memoria. No es asesoría jurídica.
* **Estándares ISO** (partes de ISO 8000, ISO/IEC 25012/25024, ISO 19115-1, ISO 19157-1): descritos de conocimiento general, no leídos (normas de pago).
* **Portal DHIME del IDEAM:** no se probó su descarga; la comparación de 1.11 se basa en documentos oficiales.
* **Registro y descarga en SIATA:** la cuenta la registró e inició la persona candidata (la IA no ingresó credenciales ni datos personales); con esa sesión la IA repitió las comprobaciones el 17-dic-2026 y el resultado fue el mismo que sin sesión (ver 1.9).
* **Significado de los códigos de `calidad`:** inferido como supuesto (1 = dato aceptable); no hay diccionario.
* **Umbrales, semáforos, RPO/RTO, costos relativos:** son propuestas de criterio; no se calibraron con datos de operación de SIATA.

## Qué decidió no delegarse (por hacer)

* La lectura crítica final, la reescritura con las propias palabras y la decisión de qué se defiende en la entrevista.
* La coherencia entre esta Parte 1 y el código de la Parte 2 (los tres indicadores de 1.3 se espera que se implementen en el tablero F2).
