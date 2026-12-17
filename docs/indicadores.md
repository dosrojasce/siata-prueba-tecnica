# Indicadores de calidad del dashboard (F2) y su relacion con la Pregunta 1.3

Las fichas tecnicas completas estan en [`parte1/02_indicadores.md`](../parte1/02_indicadores.md). El codigo (`src/siata_dq/indicators.py`, resultados en `outputs/tables/indicadores_calidad.csv`, vista "Salud de la red") implementa **los mismos tres indicadores con los mismos umbrales**.

| Ficha 1.3 | Dimension | Implementacion | Umbral (verde / amarillo / rojo) |
|---|---|---|---|
| **I1** Completitud temporal efectiva | Completitud | `100 · minutos utilizables / minutos esperados`; utilizable = hay dato, no es centinela y `calidad = 1` (`CALIDAD_OK`). Guarda: hueco consecutivo mas largo `H_max` (min) | ≥ 95 % **y** H_max ≤ 30 min / 85–95 % o H_max 30–120 min / < 85 % o H_max > 120 min |
| **I2** Conformidad con reglas de control | Validez / exactitud sintactica | `100 · (1 − datos presentes que violan una regla grave / datos presentes)`; reglas graves: centinela, rango fisico, salto maximo, valor congelado, coherencia interna y solar | ≥ 99 % / 95–99 % / < 95 % **o** valor congelado > 60 min |
| **I3** Consistencia con referencia independiente | Consistencia / credibilidad | `100 · horas concordantes / horas comparables`. Referencias disponibles: **p1 ↔ p2** (pluviometros redundantes; tolerancia max(1 pulsada = 0,254 mm, 10 %)) y **radiacion ↔ modelo solar** (concordante si ≤ 1,2·ET + 5 W/m² y no ≈ 0 con el sol a más de 25°) | ≥ 95 % / 85–95 % / < 85 % |

## Alcance real de I3 (franqueza)
- Solo se calcula en **pluviometrica 35 (p1, p2)** y **piranometro 6004**. En la **meteorologica 367** y el **nivel 803** aparece como **n/a**: los datos entregados no traen una referencia independiente (no hay estaciones vecinas ni coordenadas); inventar una seria peor que decir que no se puede.
- Resultado: p1/p2 99,56 % de 3 624 horas comparables (verde); radiacion 100 % de 3 578 horas (verde). La radiacion sale perfecta en parte porque la regla solar tambien es una regla grave de I2 (**no son totalmente independientes**); y la lluvia de p1 y p2 es la misma señal medida dos veces en el mismo sitio: detecta fallas de un solo pluviometro, no errores compartidos (un mal sitio, obstruccion comun).
- No implementado de la ficha: la condicion "caida de mas de 10 puntos respecto de la mediana movil de 30 dias" (solo hay 5 meses y un mes por periodo).

## Decisiones que mueven los resultados
- `CALIDAD_OK = (1,)`: con el codigo 2 aceptado, la completitud de la estacion 35 pasa de 98,60 % a 99,95 %. Es un supuesto parametrizable, no un hecho (no hay diccionario oficial).
- Un minuto con `calidad ≠ 1` cuenta como no utilizable en I1 y, si ademas viola una regla propia, tambien resta en I2. La ficha dice que no se cuenta dos veces; en la practica puede ocurrir cuando la etiqueta del proveedor y nuestras reglas coinciden (p. ej. las mesetas del nivel).
- Los umbrales son **propuestas a calibrar** con la distribucion historica de la red y los responsables; justificaciones en la ficha. Se eligieron de forma que **el semaforo no dependa solo del promedio** (la guarda H_max).

## Resultado actual (total del periodo)
| Estacion | I1 completitud / H_max | I2 conformidad | I3 consistencia |
|---|---|---|---|
| 367 meteorologica (8 variables) | 99,66 % / 57 min → amarillo | 100 % verde | n/a |
| 803 nivel | 87,86 % / 1 437 min → rojo | 97,67 % amarillo | n/a |
| 6004 radiacion | 98,00 % / 1 752 min (29 h) → rojo | 99,97 % verde | 100 % verde |
| 35 pluviometrica (p1, p2) | 98,60 % / 2 944 min → rojo | 100 % verde | 99,56 % verde |

(El hueco de 2 944 min de la 35 y de 1 437 min del nivel incluyen minutos con `calidad ≠ 1`, p. ej. las 49 h de ceros no verificables del codigo 2.)

## Limitaciones
- I2 depende de las reglas escritas y varias se ajustaron mirando la etiqueta `calidad` (ver `MANIFIESTO_IA.md`): la conformidad es algo optimista.
- Oportunidad (latencia) no se mide: los CSV no traen hora de recepcion (`parte1/07_early_warnings.md`).
- Umbrales no calibrados por variable.
