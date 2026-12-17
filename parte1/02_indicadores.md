# 2. Indicadores de calidad (Preguntas 1.3 y 1.4)

## Pregunta 1.3. Tres indicadores no redundantes

### Criterio de selección

Se eligieron tres indicadores que miden **cosas distintas** y que apuntan a **acciones correctivas distintas**:

| # | Indicador | Dimensión (ISO/IEC 25012 / DAMA) | Pregunta clave | Acción típica si falla |
|---|---|---|---|---|
| **I1** | Completitud temporal efectiva | Completitud | ¿Tenemos el dato que deberíamos tener? | Revisar telemetría, energía y comunicaciones. |
| **I2** | Tasa de conformidad con las reglas de control | Validez / exactitud sintáctica | ¿Lo que llegó es físicamente admisible y se comporta como un sensor sano? | Mantenimiento correctivo del sensor o corrección de configuración. |
| **I3** | Índice de consistencia con una referencia independiente | Consistencia / credibilidad (exactitud semántica) | ¿Concuerda con otra fuente que no comparte su falla? | Verificación de calibración, de exposición o de la estación vecina. |

Son complementarios por construcción. I1 no mira el valor, solo su presencia. I2 evalúa cada valor presente contra reglas **de un solo sensor**. I3 sale del sensor y lo contrasta con algo independiente, lo único que detecta un dato plausible pero equivocado (ver 1.1c). Un hueco no penaliza I2 ni I3 (se evalúan solo sobre lo observado), de modo que **ningún dato defectuoso se cuenta dos veces**. La **oportunidad** (latencia) no se incluye aquí porque no se puede medir con los CSV entregados (no traen la hora de recepción); se desarrolla en la pregunta 1.10(d) como indicador de la cadena de alerta.

> Convención común. Una *casilla* es un intervalo nominal de la estación-variable (p. ej., 1 min). Una observación es *utilizable* si no es nula, no es un centinela documentado y su código de calidad está en la lista de códigos aceptables (`calidad_ok`) definida en el diccionario de banderas. Esa lista es un **supuesto parametrizable**: los códigos de la columna `calidad` de los archivos entregados no tienen diccionario público (ver Parte 2, Tarea C5).

---

### Ficha I1: Completitud temporal efectiva

| Campo | Descripción |
|---|---|
| **Nombre y dimensión** | Completitud temporal efectiva (ISO/IEC 25012 *Completeness*; DAMA *Completeness*). |
| **Objetivo y pregunta** | Cuantificar qué parte del tiempo observado tiene un dato utilizable. Responde: *¿en esta ventana, para esta estación y variable, podemos confiar en que no nos falta información?* |
| **Fórmula** | `I1 = N_util / N_esp`  donde `N_esp = ⌊(T_fin − T_ini) / Δt⌋` (casillas esperadas según el intervalo nominal Δt de la estación-variable) y `N_util` = número de casillas distintas con al menos una observación utilizable. **Guarda:** `H_max` = hueco consecutivo más largo (en minutos); evita que un 96 % repartido y un 96 % concentrado en un día de creciente se califiquen igual. |
| **Unidad y periodicidad** | Porcentaje (0-100 %). Cálculo móvil cada hora sobre las últimas 24 h (operación) y consolidado mensual (informe y publicación). |
| **Fuente y agregación** | Tabla de observaciones (`codigo`, `fecha_hora`, `valor`, `calidad`) más tabla de configuración (`intervalo_s` por estación-variable). Nivel: estación-variable; agregable a red por mediana y por percentil 10 (para ver las peores estaciones, no solo el promedio). |
| **Umbrales de semáforo** | **Aceptable:** I1 ≥ 95 % **y** H_max ≤ 30 min. **Alerta:** 85 % ≤ I1 < 95 % **o** 30 min < H_max ≤ 120 min. **Crítico:** I1 < 85 % **o** H_max > 120 min. *Justificación:* con muestreo por minuto, 95 % equivale a ~72 min perdidos al día; es el punto en que los acumulados de lluvia dejan de ser fiables. 120 min es un tiempo mayor que el tiempo de concentración típico de microcuencas urbanas de ladera, por lo que un hueco así puede ocultar un evento completo. Los umbrales son una **propuesta inicial** que debe calibrarse con la distribución histórica de la red (percentiles) y con el criterio de los hidrólogos. |
| **Responsable y acción correctiva** | Responsable: coordinación de telemetría y mantenimiento. Acción: ticket automático al superar el umbral crítico (revisar energía, enlace, datalogger); en alerta, revisión en la ronda semanal. Si el hueco es de la ingesta y no de la estación, se re-consulta el buffer local y se reprocesa (idempotente). |
| **Limitaciones y sesgos** | (i) Depende de que `intervalo_s` esté bien documentado: un Δt mal declarado infla o desinfla el indicador. (ii) Un dato nulo "legítimo" (p. ej., sensor apagado por mantenimiento programado) se cuenta como faltante a menos que exista un registro de mantenimiento. (iii) Mide presencia, no verdad: un sensor congelado tiene 100 % de completitud (por eso existen I2 e I3). (iv) La lista `calidad_ok` cambia el resultado: con los datos de la estación 35 la completitud pasa de 99,95 % a 98,60 % según se acepte o no el código 2 (ejemplo en 1.4). |

---

### Ficha I2: Tasa de conformidad con las reglas de control

| Campo | Descripción |
|---|---|
| **Nombre y dimensión** | Tasa de conformidad con las reglas de control (ISO/IEC 25012 *Accuracy* sintáctica, *Compliance*; DAMA *Validity*). |
| **Objetivo y pregunta** | Medir qué fracción de las observaciones presentes supera las pruebas automáticas de un solo sensor (rango físico, salto máximo, persistencia/valor congelado, coherencia interna). Responde: *¿el sensor se está comportando como un sensor sano?* |
| **Fórmula** | `I2 = 1 − N_fallo / N_prob` donde `N_prob` = observaciones presentes sometidas a al menos una prueba y `N_fallo` = las que fallan al menos una (se cuenta una vez por observación, aunque falle varias reglas). Cada regla se reporta además por separado (`I2_rango`, `I2_salto`, `I2_persist`), con el fin de saber **qué** falla. |
| **Unidad y periodicidad** | Porcentaje. Cálculo horario sobre 24 h y mensual. |
| **Fuente y agregación** | Observaciones con la columna `calidad` más el catálogo de reglas versionado (umbrales por variable y, si aplica, por estación). Nivel: estación-variable; red por mediana y percentil 10. Las reglas se aplican con **la versión indicada** (`version_reglas`) para que el indicador sea reproducible. |
| **Umbrales de semáforo** | **Aceptable:** I2 ≥ 99 %. **Alerta:** 95 % ≤ I2 < 99 %. **Crítico:** I2 < 95 % **o** cualquier regla de persistencia disparada de forma sostenida (> 60 min con el mismo valor en una variable que no debería ser constante). *Justificación:* un sensor sano produce fallas esporádicas (picos de ruido); si más de 1 de cada 20 lecturas viola alguna regla, la causa es sistemática (falla, mala configuración, mal contacto). |
| **Responsable y acción correctiva** | Responsable: equipo de calidad de datos, con mantenimiento de campo. Acción: orden de revisión del sensor; si hay deriva sostenida, cambio o recalibración y registro en los metadatos. Si el fallo es de configuración (unidad o factor de escala), se corrige en el catálogo de reglas, no en el dato crudo. |
| **Limitaciones y sesgos** | (i) **Las reglas pueden marcar eventos extremos reales** (lluvia torrencial supera el "salto máximo"); por eso la cuenta separa *fallo de regla* de *dato eliminado*: el extremo se marca, **no se borra**, y se revisa contra fuentes independientes. (ii) La persistencia no aplica igual a todas las variables (lluvia 0 durante días y radiación 0 de noche son normales); las reglas deben ser sensibles al contexto. (iii) Dos valores centinela distintos dentro del mismo archivo sesgan el denominador. (iv) Un sensor que falla "de forma plausible" pasa todas las reglas (se cubre con I3). |

---

### Ficha I3: Índice de consistencia con una referencia independiente

| Campo | Descripción |
|---|---|
| **Nombre y dimensión** | Índice de consistencia con referencia independiente (ISO/IEC 25012 *Consistency*, *Credibility*; ISO 19157 *Logical consistency* y *Thematic accuracy* como análogo). |
| **Objetivo y pregunta** | Detectar errores plausibles contrastando cada observación con una fuente que **no comparte el modo de falla** del sensor. Responde: *¿el valor concuerda con lo que dicen otros sensores o con lo que permite la física?* |
| **Fórmula** | `I3 = N_conc / N_comp`, donde `N_comp` es el número de ventanas de comparación (p. ej., 1 h) con dato utilizable en ambos lados y `N_conc` las que concuerdan dentro de una tolerancia `τ_v`. **Referencia (`ref`) según la variable:** (a) sensor redundante en el mismo punto (`p1` frente a `p2`; tolerancia: diferencia ≤ máx(1 pulsada, 10 % del acumulado)); (b) modelo físico (radiación observada ≤ radiación de cielo despejado × 1,2 y > 0 durante el día); (c) estaciones vecinas por interpolación (temperatura, presión reducida, nivel aguas arriba/abajo, lluvia de pluviómetros próximos con la tolerancia que depende de la distancia). |
| **Unidad y periodicidad** | Porcentaje. Cálculo diario (necesita una ventana de comparación suficiente) y mensual. |
| **Fuente y agregación** | Observaciones de la estación y de su referencia, más el catálogo de pares estación-referencia (distancia, tipo de referencia, tolerancia). Nivel: estación-variable-tipo de referencia. |
| **Umbrales de semáforo** | **Aceptable:** I3 ≥ 95 %. **Alerta:** 85 % ≤ I3 < 95 %. **Crítico:** I3 < 85 %, o caída de más de 10 puntos respecto a la mediana móvil de 30 días (señal de deriva). *Justificación:* la tolerancia por construcción deja pasar el ruido normal; una caída sostenida indica que el sensor (o su referencia) cambió de comportamiento. Los umbrales se calibran por tipo de referencia, porque la concordancia entre dos pluviómetros vecinos es naturalmente menor que entre dos sensores del mismo punto. |
| **Responsable y acción correctiva** | Responsable: calidad de datos junto con metrología. Acción: verificar calibración en campo (limpieza del piranómetro, nivelación del pluviómetro, referencia de cero del sensor de nivel) y comprobar que la referencia no sea la defectuosa. |
| **Limitaciones y sesgos** | (i) **La referencia puede estar equivocada**; por eso se exige que sea independiente y se vigila su propio I1/I2. (ii) La lluvia convectiva es muy variable en el espacio: una discrepancia con el vecino a 5 km puede ser real; se usa referencia vecina solo con acumulados de ventana larga o con pares muy próximos. (iii) Requiere un catálogo de pares que hay que mantener. (iv) Un gradiente real (inversión térmica en el valle) puede aparecer como inconsistencia con la estación vecina de otra altitud, así que la comparación debe corregir por altitud. |

---

### Comparabilidad entre variables y estaciones

Los tres indicadores devuelven un porcentaje 0-100 % con los **mismos colores de semáforo** y se calculan con la misma tabla de entrada, lo que permite compararlos entre variables y estaciones (requisito del enunciado). Para la vista de salud de la red (Tarea F2 de la Parte 2) se propone mostrar los tres como una celda por estación-variable con **semáforo + etiqueta textual + valor numérico**, para que el color no sea la única señal (accesibilidad para daltonismo).

---

## Pregunta 1.4. Cálculo del indicador I1 (completitud)

Se implementó y se probó el indicador I1 sobre las tablas con las columnas `codigo, fecha_hora, valor, calidad`. Dos versiones equivalentes: SQL y Python. El código reproducible está en [`codigo/completitud.py`](codigo/completitud.py).

### Tratamiento de estaciones con intervalos de muestreo distintos

1. **El intervalo se declara, no se infiere por fila:** una tabla de configuración `cfg(codigo, intervalo_s)` por estación-variable (p. ej., 60 s en la red principal, 300 s en el repositorio geotécnico, 600 s en estaciones de baja frecuencia). Se valida contra la mediana observada de las diferencias de tiempo, y si difiere se genera una alerta de metadatos (no se corrige a escondidas).
2. **El denominador es por estación:** `N_esp = (T_fin − T_ini) / intervalo_s`. Así 1 hora completa vale 100 % tanto para 60 observaciones como para 12.
3. **El numerador cuenta casillas, no filas:** cada observación se asigna a la casilla `⌊(t − T_ini)/Δt⌋` y se cuentan casillas **distintas**. Esto evita (a) superar el 100 % si hay muestreo más fino que el nominal y (b) premiar los duplicados.
4. **Los cambios de configuración en el tiempo** (una estación pasa de 5 a 1 min) se modelan con `cfg` con vigencia (`desde`, `hasta`), de modo que cada ventana usa el intervalo vigente en ese tiempo.
5. **Para comparar estaciones** se compara el porcentaje (adimensional), nunca el conteo de filas.

### SQL (DuckDB/PostgreSQL; en PostgreSQL se usa `extract(epoch from …)`)

```sql
-- Entradas: obs(codigo, fecha_hora, valor, calidad)   cfg(codigo, intervalo_s)
-- Parámetros: ventana [ini, fin), centinela -999, códigos de calidad aceptables (1, 2)
WITH params AS (
  SELECT TIMESTAMP '2025-12-01' AS ini, TIMESTAMP '2026-05-01' AS fin
),
esperado AS (
  SELECT c.codigo, c.intervalo_s,
         CAST(epoch(p.fin) - epoch(p.ini) AS BIGINT) / c.intervalo_s AS n_esp
  FROM cfg c CROSS JOIN params p
),
validos AS (
  SELECT o.codigo,
         COUNT(DISTINCT CAST(FLOOR((epoch(o.fecha_hora) - epoch(p.ini)) / c.intervalo_s) AS BIGINT)) AS n_val
  FROM obs o
  JOIN cfg c USING (codigo)
  CROSS JOIN params p
  WHERE o.fecha_hora >= p.ini AND o.fecha_hora < p.fin
    AND o.valor IS NOT NULL
    AND o.valor <> -999                 -- centinela documentado
    AND o.calidad IN (1, 2)             -- supuesto: lista parametrizable
  GROUP BY o.codigo
)
SELECT e.codigo, COALESCE(v.n_val, 0) AS n_util, e.n_esp,
       ROUND(100.0 * COALESCE(v.n_val, 0) / e.n_esp, 3) AS completitud_pct
FROM esperado e LEFT JOIN validos v USING (codigo);
```

### Python

```python
def completitud(df, valor, intervalo_s, ini, fin, centinelas=(-999,), calidad_ok=(1,)):
    d = df[["fecha_hora", valor, "calidad"]]
    d = d[(d.fecha_hora >= ini) & (d.fecha_hora < fin)]
    ok = d[valor].notna() & ~d[valor].isin(centinelas) & d["calidad"].isin(calidad_ok)
    casillas = ((d.loc[ok, "fecha_hora"] - ini).dt.total_seconds() // intervalo_s).nunique()
    esperado = int((fin - ini).total_seconds() // intervalo_s)
    return casillas / esperado, casillas, esperado
```

### Verificación ejecutada

Se ejecutó sobre los CSV entregados para la Parte 2 (1 dic 2025 a 30 abr 2026, Δt nominal = 60 s, 217 440 casillas esperadas):

| Estación / variable | `calidad_ok` | Casillas útiles | Completitud |
|---|---|---|---|
| Pluviométrica 35, `p1` | {1, 2} | 217 332 | **99,950 %** |
| Pluviométrica 35, `p1` | {1} | 214 388 | **98,596 %** |
| Piranómetro 6004, `radiacion` | {1} | 213 093 | **98,001 %** |
| Nivel 803, `nivel` | {1} | 191 042 | **87,860 %** |

La versión SQL (DuckDB) y la de Python coinciden (99,95 % para la estación 35 con `calidad_ok = {1,2}`). **Coherencia con la Parte 2:** el tablero (`src/siata_dq/indicators.py`) implementa I1 con `calidad_ok = {1}` y los mismos umbrales de la ficha; por eso su completitud coincide con las filas de `{1}` de esta tabla (nivel 87,86 %, radiación 98,00 %, estación 35 98,60 %). **Advertencia:** esta tabla solo ilustra el cálculo; qué códigos de `calidad` son "aceptables" es un supuesto que la Parte 2 debe justificar con los datos. La diferencia entre 99,95 % y 98,60 % en una misma serie muestra que ese supuesto **mueve el indicador más de un punto**, y por eso es parte del diccionario versionado y no un valor escondido en el código.
