# 3. Normas, estándares y cadena de control de calidad (Preguntas 1.5 y 1.6)

## Pregunta 1.5. Práctica concreta por grupo de estándares

| Estándar | Tema | Aplicación en SIATA (una práctica concreta) |
|---|---|---|
| **DAMA-DMBOK 2** | Gobierno y dimensiones de calidad | Nombrar un **responsable (*data steward*) por red de sensores** y un comité trimestral de calidad que apruebe el catálogo de reglas y los umbrales; medir las seis dimensiones clásicas (completitud, unicidad, validez, exactitud, consistencia, oportunidad) con los indicadores de 1.3 y publicarlos. |
| **ISO 8000 e ISO/IEC 25012 y 25024** | Modelo y medición de calidad del dato | Adoptar las características de ISO/IEC 25012 como **vocabulario único** (completitud, exactitud, consistencia, credibilidad, actualidad, trazabilidad) y las medidas de ISO/IEC 25024 como plantilla de fórmulas; usar ISO 8000-61 para documentar el proceso de gestión de calidad y la distinción sintáctica/semántica/pragmática de ISO 8000-8 al clasificar las reglas. |
| **ISO 19115 y 19157** | Metadatos y calidad geoespacial | Describir cada conjunto y cada estación con un **perfil ISO 19115-1** (extensión espacial y temporal, linaje, restricciones de uso) y reportar la calidad con los elementos de ISO 19157-1 (completitud, consistencia lógica, exactitud posicional y temática, calidad temporal), p. ej., incluir la incertidumbre de la ubicación de la estación. |
| **OMM No. 8 y No. 100** | Calidad de instrumentos y de datos climatológicos | Calibrar y verificar los sensores con **intervalos y patrones trazables** según la Guía de Instrumentos y Métodos de Observación (OMM-No. 8), y aplicar los controles de calidad y la gestión de series de la Guía de Prácticas Climatológicas (OMM-No. 100), incluida la **homogeneización ante cambios de sensor o de sitio**. |
| **OMM No. 1131 y metadatos WIGOS** | Gestión de calidad y metadatos de estaciones | Alinear la gestión con el marco de gestión de calidad de la OMM e incorporar el **Estándar de Metadatos WIGOS** (identificador WSI, historial de la estación, instrumentos, exposición, calibración, frecuencia de observación) como esquema del catálogo de estaciones. *(Nota: el enunciado cita el documento OMM-No. 1131; no pude confirmar su título exacto con las fuentes consultadas, así que la práctica descrita se apoya en el estándar de metadatos WIGOS y en el marco de gestión de calidad de la OMM, a verificar con la fuente.)* |
| **Principios FAIR** | Acceso y reutilización de datos | Dar a cada conjunto un **identificador persistente y metadatos buscables** (Findable), acceso por **API y descarga abierta con protocolo estándar** (Accessible), **formatos abiertos y vocabularios controlados** como CF/ISO (Interoperable) y **licencia explícita con procedencia y versión** (Reusable). |

---

## Pregunta 1.6. Cadena de control de calidad de datos meteorológicos

### Principios de diseño

1. **Las pruebas marcan, no borran.** El dato crudo se conserva; cada prueba produce un bit en una máscara (`qc_flags`) y la bandera resumen la deriva de ellas.
2. **Se ordenan de lo barato a lo caro** y de lo local a lo espacial. Una falla temprana (formato) evita calcular pruebas costosas.
3. **Los umbrales son parámetros versionados** por variable, estación y, si aplica, estación del año y hora del día. Los valores siguientes son una **propuesta inicial** que debe calibrarse con la climatología local (p. ej., percentiles 0,1/99,9 históricos) y no reemplaza el criterio de los meteorólogos. La estructura sigue las prácticas de la Guía OMM-No. 100 y de sistemas operativos como NOAA MADIS (validez, consistencia interna, temporal y espacial).

### Esquema de banderas resumen

| Código | Bandera | Significado | ¿Se publica el valor? |
|---|---|---|---|
| 0 | **OK** | Pasó todas las pruebas aplicables. | Sí |
| 1 | **OK con advertencia** | Pasó las pruebas duras; falló una prueba "blanda" o una advertencia física (salto moderado, lluvia aislada, realce por nubes, un solo pluviómetro). Puede ser un evento real. | Sí, con marca visible |
| 2 | **Sospechoso** | Marcado por detección estadística o espacial sin violar una regla dura, o no pudo evaluarse una prueba clave. | Sí, con marca; se revisa, no se elimina |
| 3 | **Error** | Falló una prueba "dura" (formato, rango físico, persistencia excesiva, incoherencia interna). | No como dato válido; se conserva en crudo |
| 4 | **Faltante** | No hay registro o es un centinela. | Se publica el hueco |
| 5 | **Estimado** | Valor imputado o corregido (se documenta el método). | Sí, claramente marcado |
| 6 | **Validado manualmente** | Un analista confirmó o rechazó con evidencia (se registra quién y por qué). | Según decisión |

Este es **el mismo esquema que implementa la Parte 2** (`outputs/tables/diccionario_banderas_propuesto.csv`, `qc.assign_flag`); la única diferencia es que el código 6 no se implementa porque no hay analistas que validen.

### Cadena de cinco etapas

| Etapa | Prueba concreta | Umbral (ejemplo) | Bandera que se asigna |
|---|---|---|---|
| **1. Formato y completitud** | (a) Esquema: columnas esperadas, tipos, sello de tiempo con formato ISO 8601 y zona horaria declarada. (b) Duplicados (`codigo`+`fecha_hora`) y orden cronológico. (c) Conversión de **centinelas** documentados (`-999` y similares) a nulo. (d) Casillas faltantes frente al intervalo nominal. | Fecha futura o anterior al inicio de la estación; tipo no numérico; valor = centinela; cualquier casilla ausente. | Centinela o casilla ausente → **4 Faltante**; fila no parseable → **3 Error**; duplicado exacto → se conserva uno y se registra. |
| **2. Rango físico y climatológico** | Rango *duro* (límite instrumental/físico) y rango *blando* (extremos climatológicos locales). | Ejemplos: HR ∈ [0, 100] %; dirección del viento ∈ [0, 360]°; velocidad del viento ∈ [0, 60] m/s; radiación solar > 0 de día y ≤ 1,2 × radiación de cielo despejado, con un tope duro cercano a 1 500 W/m² en superficie; temperatura del aire local ∈ [0, 40] °C (blando) y [-20, 60] °C (duro); lluvia por minuto ≥ 0 y ≤ 10 mm/min (blando). | Fuera del rango duro → **3 Error**; fuera del rango blando pero dentro del duro → **1 OK con advertencia** (no se elimina: puede ser un extremo real). |
| **3. Coherencia temporal y persistencia** | (a) **Salto máximo** entre observaciones consecutivas. (b) **Persistencia** (valor congelado): misma lectura repetida durante demasiado tiempo. (c) Para nivel de río, tasa de cambio física máxima. | Salto: temperatura > 5 °C por minuto o > 15 °C por hora; presión > 3 hPa por minuto; nivel con una variación mayor que la máxima creíble (criterio hidrológico, p. ej., > 50 cm por minuto sin lluvia asociada). Persistencia: temperatura y presión sin variación en 60 min; velocidad del viento exactamente igual > 3 h con valor distinto de 0; radiación diurna constante > 30 min. **Excepciones:** lluvia 0 y radiación nocturna 0 no cuentan como persistencia. | Salto → **1 OK con advertencia** (**3 Error** si además falla coherencia interna o espacial). Persistencia → **1 OK con advertencia**, y **3 Error** si dura más que el doble del umbral. |
| **4. Coherencia interna entre variables** | Relaciones físicas entre columnas del mismo registro. | `vv_max ≥ vv`; `dv_max` coherente con `vv_max`; `p1` y `p2` del mismo pluviómetro: |p1 − p2| ≤ max(1 pulsada, 10 % del acumulado horario); presión de estación dentro de ± 10 hPa de la que corresponde a la altitud de la estación; punto de rocío ≤ temperatura (HR ≤ 100 %). | Violación de relación lógica (`vv_max < vv`) → **3 Error** para ambas; discrepancia entre sensores redundantes → **1 OK con advertencia** en los dos y se señala cuál es el defectuoso con la tercera fuente (vecino/radar). |
| **5. Coherencia espacial** | Comparación con una estimación a partir de estaciones vecinas (interpolación óptima o regresión con altitud), incluyendo corrección por elevación. Para lluvia, comparar acumulados (15-60 min) con los pluviómetros más cercanos y con la imagen de radar. | Diferencia > 3 desviaciones robustas (MAD) del entorno para variables continuas (T, p, HR); para lluvia, discrepancia solo si hay ≥ 2 vecinos coherentes entre sí a < 5 km. Si no hay vecinos suficientes la prueba **no se aplica** y se registra. | **2 Sospechoso** si discrepa; no se marca como error por sí sola porque la variabilidad espacial real es alta (lluvia convectiva, inversiones térmicas). Prueba "no aplicable" → sin penalización, pero el bit queda sin evaluar. |

### Cómo se combinan los resultados

```
bandera_resumen =
    4 (Faltante)             si etapa 1 detectó centinela/hueco
    3 (Error)                si falló alguna prueba dura en etapas 2 o 4, o persistencia > 2 × umbral
    2 (Sospechoso)           si solo la detección estadística o espacial la marcó
    1 (OK con advertencia)   si falló alguna prueba blanda o advertencia física
    0 (OK)                   en otro caso
```

La revisión manual puede cambiar el resultado a **6**, con justificación y usuario registrados.

### Ejemplo con los datos entregados (Parte 2)

Estos ejemplos muestran por qué hace falta la cadena. Todos son consultas directas sobre los CSV; el análisis completo corresponde a la Parte 2.

* **Etapa 1:** el pluviómetro de la estación 35 tiene 7 registros con `-999` en `p1` y `p2` (todos con `calidad = 151`). Sin la conversión del centinela, una suma de lluvia daría 7 × (−999) mm de error.
* **Etapa 2:** el piranómetro 6004 registra un máximo de **1 611 W/m²**, valor que supera la constante solar en el tope de la atmósfera (≈ 1 361 W/m²). Solo el realce transitorio por bordes de nubes podría explicar excesos puntuales, así que merece al menos bandera **Sospechoso** (o **Error** si supera 1,2 veces la irradiancia extraterrestre) y comparación con un modelo de cielo despejado, no eliminación automática.
* **Etapa 4:** en la estación 35, 11 minutos presentan una diferencia entre `p1` y `p2` de más de una pulsada del balancín (0,254 mm); son candidatos a **OK con advertencia** (o **Sospechoso**, si la discrepancia persiste) y a revisión.
