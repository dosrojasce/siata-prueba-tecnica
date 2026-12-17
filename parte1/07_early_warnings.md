# 7. Early Warnings for All (Pregunta 1.10)

## (a) Objetivo y cuatro pilares

**Objetivo.** *Early Warnings for All* (EW4All) es una iniciativa de las Naciones Unidas, anunciada por el Secretario General en marzo de 2022 y liderada por la OMM y la UNDRR junto con la UIT y la Federación Internacional de la Cruz Roja y la Media Luna Roja (IFRC), para que **todas las personas estén protegidas por sistemas de alerta temprana multi-amenaza antes de fines de 2027** ([OMM](https://wmo.int/site/wmo-and-early-warnings-all-initiative); [UNDRR](https://undrr.org/early-warnings-for-all)). Parte de que un sistema de alerta solo salva vidas si funciona **de extremo a extremo y centrado en las personas**.

**Los cuatro pilares** (nombres tal como los presenta la OMM; el organismo líder de cada uno es conocimiento general complementario, a confirmar en la fuente):

| # | Pilar | Entidad que lo lidera |
|---|---|---|
| 1 | **Conocimiento del riesgo de desastres** | UNDRR |
| 2 | **Detección, observación, monitoreo, análisis y pronóstico** | OMM (con apoyo de PNUD, UNESCO y PNUMA, según la OMM) |
| 3 | **Difusión y comunicación de las alertas** | UIT |
| 4 | **Capacidades de preparación y respuesta** | IFRC |

## (b) Pilares en que incide directamente la calidad de los datos de SIATA

| Pilar | Incidencia | Por qué |
|---|---|---|
| **2. Detección, observación, monitoreo y pronóstico** | **Directa y principal** | Las redes de SIATA (pluviómetros, nivel, meteorológicas, radar) *son* el pilar 2. Si el dato es erróneo, ausente o tardío, la detección y los pronósticos que lo usan fallan desde el origen; ningún pilar posterior lo corrige. |
| **1. Conocimiento del riesgo** | **Directa** | Las series históricas validadas calibran umbrales, mapas de amenaza y curvas de intensidad-duración. Un historial con sentinelas o derivas sin documentar contamina los umbrales de alerta durante años. |
| **3. Difusión y comunicación** | **Parcial (a través de la calidad)** | El contenido de la alerta (qué valor, con qué confianza, cuánto tiempo hace) depende del dato; si el mensaje no transmite la incertidumbre o la antigüedad del dato, se erosiona la confianza de quien lo recibe. |
| **4. Preparación y respuesta** | **Indirecta** | La respuesta de comunidades y organismos depende de la confianza acumulada en las alertas pasadas: si las falsas alarmas se repiten por mal dato, la gente deja de reaccionar. |

## (c) Qué pasa en la cadena de alerta cuando el dato crítico falla

| Falla del dato | Efecto en la cadena | Riesgo | Consecuencia sobre la confianza |
|---|---|---|---|
| **Erróneo (sobrestima)** | Se supera un umbral sin que el fenómeno ocurra. | **Falsa alarma**: evacuaciones innecesarias, costo económico, fatiga. | Se desconfía de la siguiente alerta ("el que gritó lobo"). |
| **Erróneo (subestima)** o **centinela mal tratado** | No se supera un umbral que sí se debía superar. | **Alerta omitida**: el peor caso, pues la gente no se prepara. | Pérdida grave de confianza tras el evento, además del daño. |
| **Ausente** (hueco de comunicación, sensor caído) | El motor de alertas no ve el fenómeno o lo interpola sin saberlo. | Alerta omitida o tardía; o decisión basada en un valor imputado sin advertir. | El usuario no sabe si "no hay alerta" significa "no hay peligro" o "no hay dato". |
| **Tardío** | La alerta sale después de la ventana útil. | **Alerta ineficaz**: tiempo de respuesta ya consumido. | Se percibe al sistema como lento y poco útil. |

### Ejemplo con la estación pluviométrica 35 (Parte 2)

Los números salen de consultas directas sobre `Estacion_pluviometrica_35` (1 dic 2025 a 30 abr 2026, resolución del balancín 0,254 mm).

* **Dato erróneo / centinela:** la serie contiene **7 registros con `p1 = p2 = -999`** (todos con `calidad = 151`), el 8 de enero de 2026 y el 25 de marzo de 2026. Una regla de alerta ingenua que **sume la lluvia de la última hora** sin tratar el centinela obtiene acumulados de **−999 a −2 997 mm** en esas horas. Un umbral del tipo "≥ 30 mm/h" **nunca** se activaría en una hora con centinela, aun con un aguacero real. En este conjunto, esas horas estaban secas (acumulado limpio 0 mm), así que **no se omitió ninguna alerta real**; el riesgo es latente, no ocurrido.
* **Evento real que no debe borrarse:** el 3 de abril de 2026, a las 16:00, el pluviómetro acumuló **43,18 mm en una hora** (máxima de la serie; el siguiente valor más alto es 29,7 mm). `p1` y `p2` coinciden (43,18 y 43,18 mm), con 60 de 60 minutos presentes y `calidad = 1`. Un filtro que eliminara "valores atípicos" lo borraría; la **redundancia entre sensores** es lo que lo confirma como evento físico y no como falla.
* **Dato ausente o tardío (ilustración hipotética, no observada en los datos):** una caída de comunicación de 20 minutos durante ese aguacero haría que el acumulado de la hora se subestimara en alrededor de un tercio, **si la lluvia hubiera sido uniforme en la hora** (supuesto ilustrativo; la lluvia real es intermitente, de modo que el error podría ser mayor o menor). La alerta salió **sin el dato crítico** y, peor, sin que el usuario lo supiera.

Las conclusiones de ese ejemplo son de este conjunto de datos y de la ventana indicada; no se generalizan a toda la red.

## (d) Dos indicadores de confiabilidad y oportunidad de las alertas, y cómo comunicar la incertidumbre

| | **Indicador A: Latencia de punta a punta del dato en la alerta (oportunidad)** | **Indicador B: Confiabilidad de la alerta (precisión y exhaustividad)** |
|---|---|---|
| **Qué mide** | Tiempo entre el instante de la observación y el momento en que la alerta que la usó llega al destinatario. | De las alertas emitidas, qué fracción fue necesaria (precisión), y de los eventos reales, qué fracción fue alertada (exhaustividad). |
| **Fórmula** | `L_p95 = percentil 95 de (t_alerta_publicada − t_observación)`; además `% alertas con L ≤ L_obj`. | `Precisión = VP / (VP + FP)`; `Exhaustividad = VP / (VP + FN)`; (VP verdaderos positivos, FP falsas alarmas, FN alertas omitidas), con una regla de verificación (p. ej., nivel o daños observados). |
| **Fuente** | Marca de tiempo del dato (estación), de recepción (ingesta), de decisión (motor) y de publicación. | Registro de alertas y de eventos verificados (reportes de campo, nivel, radar, reportes comunitarios). |
| **Semáforo (propuesta)** | **Aceptable:** P95 ≤ 5 min. **Alerta:** 5-10 min. **Crítico:** > 10 min. (Calibrar con el tiempo de concentración de cada cuenca.) | **Aceptable:** exhaustividad ≥ 90 % **y** precisión ≥ 70 %. **Crítico:** exhaustividad < 80 % (no se tolera omitir). El balance depende del costo de cada error y se decide con las autoridades de gestión del riesgo. |
| **Acción** | Revisar la cola de ingesta, el enlace y el motor; optimizar la ruta crítica. | Recalibrar umbrales; revisar si los FP y FN se deben a **calidad del dato** (centinelas, huecos, derivas) o a la regla. |
| **Limitaciones** | Mide la rapidez, no la corrección; requiere los cuatro sellos de tiempo, no disponibles en los CSV entregados. | Los eventos "omitidos" son difíciles de detectar sin verificación en campo; la muestra de eventos extremos es pequeña, por lo que el indicador es muy ruidoso. |

### Cómo comunicar la calidad o incertidumbre de un dato dentro de una alerta

1. **Decir de dónde viene el dato y qué tan reciente es:** "Lluvia acumulada: 43 mm en la última hora, estación 35, actualizado hace 2 min". La edad del dato es parte del mensaje.
2. **Usar un nivel de confianza sencillo y consistente:** *alta* (sensores redundantes concuerdan, sin huecos), *media* (un sensor, sin redundancia) o *baja* (dato incompleto o estimado). Se acompaña de texto y de un icono, no solo de color (accesibilidad).
3. **Mostrar un rango cuando el dato es estimado:** "entre 30 y 45 mm" en lugar de una cifra falsamente exacta, y marcar claramente lo imputado o interpolado.
4. **Decir "sin dato" cuando no hay dato:** nunca mostrar cero por ausencia. "Sin dato en las últimas 2 h" es información crítica para el gestor del riesgo.
5. **Separar lo que se observa de lo que se pronostica**, con probabilidad o cuantiles del pronóstico y su calibración histórica.
6. **Dos niveles de mensaje:** uno corto para la comunidad (acción recomendada, confianza, hora) y uno técnico para los organismos (valores, banderas, versión de las reglas), conforme a los lineamientos de comunicación de riesgos del pilar 3.
7. **Retroalimentación:** registrar cuándo la alerta fue falsa o fue omitida y publicar periódicamente cómo se desempeña el sistema; la transparencia sostiene la confianza.
