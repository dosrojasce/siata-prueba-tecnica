# 1. Marco conceptual de la calidad del dato (Preguntas 1.1 y 1.2)

## Pregunta 1.1. ¿Qué significa que un dato hidrometeorológico tenga calidad?

### (a) Calidad como aptitud para el uso y sus dimensiones

Un dato hidrometeorológico tiene calidad cuando **es apto para la decisión que se va a tomar con él**, no cuando es "bonito" o "completo" en abstracto. Es la definición de *fitness for use* que comparten DAMA-DMBOK y la familia ISO 8000 / ISO/IEC 25012. El mismo registro de lluvia puede ser suficiente para un mapa de acumulados semanales y completamente inútil para decidir si se activa una alarma comunitaria en una quebrada con tiempo de respuesta de 20 minutos. Por eso la calidad siempre se declara **frente a un uso** (alerta operativa, climatología, investigación, ciudadano) y no como una propiedad absoluta del dato.

Tres dimensiones (de un marco formal) y lo que significan para SIATA:

| Dimensión | Marco | Qué exige en un dato de SIATA | Ejemplo de falla |
|---|---|---|---|
| **Completitud** | DAMA-DMBOK; ISO/IEC 25012 *Completeness* | Están todas las observaciones esperadas según el intervalo nominal de la estación. | Huecos de comunicación en un nivel de río durante una creciente. |
| **Validez** | DAMA-DMBOK; ISO/IEC 25012 *Accuracy* (exactitud sintáctica) y *Compliance* | El valor respeta formato, unidades, dominio y rango físico. | Un valor centinela `-999` interpretado como lluvia negativa. |
| **Exactitud / credibilidad** | ISO/IEC 25012 *Accuracy* (semántica) y *Credibility* | El valor representa lo que realmente ocurrió, dentro de una incertidumbre conocida. | Piranómetro descalibrado o con sombra que "mide" menos radiación que la real. |
| **Oportunidad** | DAMA-DMBOK *Timeliness*; ISO/IEC 25012 *Currentness* | El dato llega y se publica a tiempo para el uso. | Dato válido pero con 40 min de retraso, inservible para una alerta. |
| **Consistencia** | DAMA-DMBOK; ISO/IEC 25012 *Consistency* | Los datos no se contradicen entre columnas, sensores o estaciones vecinas. | Humedad relativa > 100 %, o `p1` y `p2` del mismo pluviómetro que difieren por orden de magnitud. |
| **Trazabilidad** | ISO/IEC 25012 *Traceability* | Se sabe qué instrumento, versión de regla y transformación produjo cada valor. | Un valor "corregido" sin registro de quién ni por qué. |

Seis son más de las tres exigidas; en la sección 1.3 se priorizan tres para medición.

### (b) Calidad del dato, del instrumento y del proceso

Son tres capas distintas que se confunden con frecuencia:

| Capa | Pregunta que responde | Se evalúa con | Quién la controla |
|---|---|---|---|
| **Calidad del instrumento** | ¿El sensor mide bien? | Exactitud, resolución, deriva, calibración, **trazabilidad metrológica** a un patrón (cadena de calibración), condiciones de exposición (Guía OMM No. 8). | Metrología / mantenimiento de campo. |
| **Calidad del proceso** | ¿La cadena que transmite, valida y publica el dato es confiable y repetible? | Disponibilidad de la telemetría, latencia, versionado de reglas, idempotencia, documentación (ISO 8000-61 sobre gestión de procesos de calidad; gestión de calidad de OMM). | Ingeniería de datos / operaciones. |
| **Calidad del dato** | ¿El registro que recibe el usuario es apto para su uso? | Dimensiones de la tabla anterior, medidas sobre el dato ya producido (ISO/IEC 25024). | Equipo de calidad de datos. |

Las capas **no son sustituibles**: un instrumento excelente puede entregar mal dato si el proceso de transmisión duplica o desordena registros; un proceso impecable propaga fielmente el error de un sensor descalibrado. Por eso la calidad del dato es un **indicador**, mientras que las causas viven en el instrumento o el proceso, y la acción correctiva debe dirigirse a la capa correcta (esto se retoma en las fichas de la sección 1.3).

### (c) Por qué un dato físicamente plausible no es necesariamente correcto

*Plausible* significa "pasa pruebas de rango": está dentro de lo que la física permite. *Correcto* significa "representa el fenómeno medido". Lo primero se verifica con reglas; lo segundo requiere contexto, redundancia y trazabilidad. Ejemplos:

1. **Valor congelado:** un anemómetro atascado reporta 2,3 m/s durante horas. 2,3 m/s es perfectamente plausible; la ausencia de variación no lo es.
2. **Deriva lenta:** un sensor de temperatura que se desvía 1,5 °C en meses nunca viola el rango [-10, 45] °C.
3. **Sensor desplazado en tiempo:** series con sello de tiempo corrido (zona horaria, reloj del datalogger) mantienen magnitudes realistas pero ponen el pico de lluvia en la hora equivocada, lo que daña cualquier correlación o pronóstico.
4. **Valor plausible en el contexto equivocado:** radiación de 0 W/m² a las 12:00 es físicamente posible (eclipse o tormenta extrema) pero casi seguro es falla; la misma cifra a las 02:00 es correcta.
5. **Cero que no es cero:** en un pluviómetro de balancín (resolución típica 0,254 mm), un `0` puede ser "no llovió" o "el sensor está obstruido". Solo la comparación con un sensor redundante (`p1` vs `p2`), con el radar o con estaciones vecinas distingue ambos casos.

La consecuencia de diseño es que la validación debe ser **multicapa** (rango, temporal, interna, espacial; ver 1.6) y que **los valores extremos plausibles no se eliminan automáticamente**: se marcan y se revisan, porque en un sistema de alerta temprana el evento extremo real es justamente el que más importa.

---

## Pregunta 1.2. Niveles de procesamiento del dato

| Aspecto | **Dato crudo** | **Dato validado con metadatos** | **Dato para consumo del usuario** |
|---|---|---|---|
| **Definición** | Lectura tal como llega del datalogger/telemetría, sin interpretación. Inmutable. | Dato crudo sometido a la cadena de control de calidad (1.6), con banderas y vinculado a los metadatos de estación e instrumento. | Producto derivado y empaquetado para un uso concreto (API, datos abiertos, gráfico, alerta), con documentación y política de uso. |
| **Unidades y resolución** | Unidades y resolución del sensor o del formato de transmisión (cuentas, mV, `-999`). Frecuencia nominal con jitter. | Unidades SI normalizadas, intervalo regularizado a la malla nominal, resolución instrumental documentada. | Unidades y agregaciones elegidas para el usuario (mm/h, mm/día, °C), con nota de resolución y tipo de agregación (suma, media, máximo). |
| **Banderas de calidad** | Ninguna o solo las del hardware. | Bandera por observación y por prueba (bitmask) más bandera resumen (p. ej., bueno / dudoso / malo / faltante / imputado). | Bandera resumen simplificada y legible; indicadores de calidad del periodo (completitud, validez). |
| **Metadatos mínimos** | Código de estación, sello de tiempo con zona horaria, identificador del sensor. | Los anteriores más: coordenadas y altitud, sensor/modelo, fecha de calibración, versión de las reglas, historial de cambios de estación (OMM WIGOS). | Diccionario de variables y banderas, licencia, fecha de actualización, limitaciones conocidas, contacto, cita sugerida (FAIR, ISO 19115). |
| **Tratamiento de faltantes** | Se deja el hueco o aparece el centinela tal como llega. **No se imputa.** | Los faltantes se **declaran** (valor nulo + bandera "faltante"); los centinelas se convierten a nulo; los huecos se cuantifican. | Imputación solo si es útil para el uso y siempre marcada (bandera "imputado" y método); para alertas, preferir no imputar. |
| **Usuario típico** | Equipo técnico de red, mantenimiento, ingeniería de datos. | Analista de calidad, hidrólogo/meteorólogo, modelador. | Ciudadano, gestor del riesgo, investigador externo, desarrollador de aplicaciones. |
| **Riesgo de mal uso** | Alto: usar `-999` como lluvia, incluir fallas de sensor en estadísticas. | Medio: confiar en la bandera como verdad absoluta o ignorar la incertidumbre del sensor. | Medio-alto si falta contexto: sobreinterpretar un dato interpolado, comparar estaciones con resoluciones distintas, tomar decisiones sin ver la bandera. |

### Justificación de las diferencias entre niveles

**De crudo a validado** cambia la *confianza que se puede depositar en cada observación*. El registro original no se altera (se conserva para auditoría y reprocesamiento), pero se le anexan tres cosas: (i) la conversión de formatos y unidades a una representación única, (ii) el resultado de las pruebas de calidad como banderas, y (iii) los metadatos que permiten interpretarlo (qué sensor, dónde, con qué calibración). Cambia además la reproducibilidad: el paso es determinista y versionado, así que una nueva versión de las reglas puede reprocesar el mismo crudo.

**De validado a consumo** cambia la *adecuación al lector*. El dato validado sigue siendo un artefacto técnico; para un ciudadano o un gestor se resume (banderas simples, agregaciones), se documenta (diccionario, licencia, limitaciones) y se entrega por canales estables (API, descargas con versión). Lo que se pierde en el camino —detalle de las pruebas internas— debe seguir siendo recuperable a través del linaje. Lo que no debe cambiar es el principio de **no esconder la incertidumbre**: el nivel de usuario puede simplificar, nunca ocultar que un dato es dudoso o estimado.

En síntesis: crudo = *fidelidad*; validado = *confianza medible*; consumo = *utilidad comunicada*. Cada paso añade información (banderas, metadatos, documentación) pero **nunca borra el nivel anterior**.
