# Indicadores de calidad: relacion entre la Pregunta 1.3 y el dashboard (F2)

Las fichas tecnicas **oficiales** de los tres indicadores estan en [`parte1/02_indicadores.md`](../parte1/02_indicadores.md) (Pregunta 1.3). Este documento dice, sin adornos, **que parte de esas fichas esta implementada** en `src/siata_dq/indicators.py` (resultados: `outputs/tables/indicadores_calidad.csv`, vista "Salud de la red" del dashboard) y donde la implementacion se aparta de la ficha.

## Correspondencia

| Ficha 1.3 | Dimension | Implementado en el codigo | Estado |
|---|---|---|---|
| **I1** Completitud temporal efectiva (`N_util/N_esp` + guarda `H_max`) | Completitud | `completitud` (% de minutos con registro) y `hueco_max_min` (hueco consecutivo mas largo) | **Parcial.** La ficha guarda `H_max` dentro de I1; el codigo lo muestra como tercer semaforo ("continuidad"). Ademas el codigo cuenta *presencia* de registro, no "utilizable segun `calidad_ok`". |
| **I2** Tasa de conformidad con las reglas de control (`1 − N_fallo/N_prob`) | Validez / exactitud sintactica | `validez` = 100·(1 − minutos con dato que violan una regla *grave* / minutos con dato) | **Implementado**, con otros umbrales (ver abajo). Las reglas graves: centinela, rango fisico, salto maximo, valor congelado, coherencia interna (rafaga < viento medio; radiacion sobre 120 % de la extraterrestre o con el sol bajo el horizonte; radiacion 0 con el sol alto). |
| **I3** Consistencia con una referencia independiente (`N_conc/N_comp`) | Consistencia / credibilidad | **No implementado como indicador.** Solo existen comprobaciones sueltas dentro de reglas de I2 (radiacion vs. cielo despejado, rafaga vs. viento medio) y la comparacion `p1` vs `p2` como advertencia. No hay catalogo de pares estacion-referencia (no hay coordenadas) ni vecinas. | **Brecha.** |

**Consecuencia para F2:** el enunciado pide mostrar "los tres indicadores de la Pregunta 1.3". El dashboard muestra *completitud, validez y continuidad*; la ficha propone *completitud(+hueco maximo), conformidad y consistencia*. Dos de tres coinciden en espiritu; el tercero (consistencia con referencia independiente) no esta calculado. Este desfase esta senalado tambien en `AUDITORIA_EVALUADOR.md`.

## Umbrales: ficha vs. codigo (no coinciden)

| Indicador | Ficha 1.3 (verde / amarillo / rojo) | Codigo y dashboard (`indicators.py`) |
|---|---|---|
| Completitud | ≥ 95 % **y** H_max ≤ 30 min / 85–95 % o H_max 30–120 min / < 85 % o H_max > 120 min | ≥ 98 % / ≥ 90 % / < 90 % |
| Hueco maximo (continuidad) | (guarda dentro de I1: 30 / 120 min) | ≤ 15 min / ≤ 60 min / > 60 min |
| Validez / conformidad | ≥ 99 % / 95–99 % / < 95 % (o persistencia sostenida > 60 min) | ≥ 98 % / ≥ 90 % / < 90 % |

Los valores del codigo son **mas exigentes en completitud y menos en validez** que los de la ficha. No hay una justificacion empirica que prefiera unos sobre otros: ambos conjuntos son **propuestas a calibrar** con la distribucion historica de la red y los responsables operativos. Antes de publicar conviene elegir un solo conjunto y cambiar `THRESH` en `indicators.py` (o la ficha) para que ambos documentos digan lo mismo.

Justificaciones de cada conjunto: las de la ficha estan en `parte1/02_indicadores.md`. Para los del codigo: 98 % / 90 % como exigencia operativa propuesta y referencia climatologica (la OMM sugiere ≥ 90 % para estadisticas climatologicas; **verificar la cita antes de usarla en la entrevista**); 15 min = tres veces la latencia tipica de una racha corta observada (4 min en la meteorologica); 60 min = tiempo en que un aguacero convectivo puede evolucionar sin observacion.

## Por que completitud y hueco maximo no son redundantes
Una estacion con 99 % de completitud puede tener un hueco de 29 h (piranometro 6004, 8-9 abril): completitud la ve verde y el hueco maximo la ve roja. Una alerta operativa depende de la continuidad mas que del promedio. (La ficha lo resuelve incorporando `H_max` como condicion de I1.)

## Limitaciones
- I2/validez depende de las reglas escritas: no detecta errores plausibles (un sensor desviado), que es justamente lo que cubriria I3.
- Los umbrales de reglas se ajustaron mirando la etiqueta `calidad` (ver `MANIFIESTO_IA.md`), de modo que la validez es algo optimista.
- Umbrales no calibrados por variable.
- Con los CSV entregados no se puede medir oportunidad (latencia): no traen hora de recepcion; se discute en `parte1/07_early_warnings.md`.
