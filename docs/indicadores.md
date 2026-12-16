# Indicadores de calidad usados en el dashboard (F2)

Tres indicadores de **dimensiones distintas**, medibles por minuto, automatizables y comparables entre estaciones y variables. Implementados en `src/siata_dq/indicators.py`; resultados en `outputs/tables/indicadores_calidad.csv`.

> Nota: la Parte 1 (Pregunta 1.3) pide fichas tecnicas completas de tres indicadores. Estos son los implementados aqui; si la ficha de la Parte 1 usa otros, hay que alinear ambos documentos (ver README).

| # | Indicador | Dimension | Formula | Semaforo (verde / amarillo / rojo) |
|---|-----------|-----------|---------|-----------------------------------|
| I1 | Completitud | Completitud | 100 · (minutos con dato) / (minutos esperados a 1 min) | ≥ 98 % / ≥ 90 % / < 90 % |
| I2 | Validez | Validez / exactitud | 100 · (1 − minutos con dato que violan una regla *grave* / minutos con dato) | ≥ 98 % / ≥ 90 % / < 90 % |
| I3 | Continuidad | Disponibilidad / oportunidad | hueco consecutivo mas largo (min) | ≤ 15 min / ≤ 60 min / > 60 min |

**Reglas graves** (cuentan en I2): centinela, rango fisico, salto maximo, valor congelado, coherencia fisica interna (rafaga < viento medio, radiacion sobre 120 % de la extraterrestre o con el sol bajo el horizonte, radiacion 0 con el sol alto). Las *advertencias* (lluvia aislada, un pluviometro sin el otro, nivel bajo cero, direccion con viento nulo, realce por nubes) no restan validez pero se listan como anomalias.

**Por que I1 e I3 no son redundantes:** una estacion con 99 % de completitud puede tener un hueco de 29 h (piranometro 6004, 9-10 abril): I1 lo ve verde y I3 lo ve rojo. Una alerta operativa depende de la continuidad mas que del promedio.

**Justificacion de umbrales:** 98 % / 90 % siguen la practica habitual de redes meteorologicas (la OMM sugiere completitud ≥ 90 % para estadisticas climatologicas; 98 % es la exigencia operativa propuesta aqui); 15 min = tres veces la latencia tipica de una racha corta observada (4 min en la meteorologica); 60 min = tiempo en que un aguacero convectivo puede evolucionar sin observacion. Son **supuestos a validar con los responsables de la red**.

**Limitaciones:** I2 depende de las reglas escritas (no detecta errores plausibles, p. ej. un sensor desviado); la completitud no distingue minutos faltantes dispersos de un solo bloque (de ahi I3); umbrales no calibrados por variable.
