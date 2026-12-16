# Resumen ejecutivo — Parte 2 (calidad y series hidrometeorologicas)

**Para:** jefatura de area (no especialista en estadistica). **Datos:** 4 estaciones SIATA (367 meteorologica, 803 nivel, 6004 piranometro, 35 pluviometrica), 1-dic-2025 a 30-abr-2026, 1 min. Todas las cifras salen de `python scripts/run_pipeline.py` (tablas en `outputs/tables/`).

## Que encontramos (priorizado)
| # | Hallazgo | Evidencia | Impacto | Recomendacion |
|---|---|---|---|---|
| 1 | **El piranometro esta en UTC; las otras estaciones, en hora local (UTC−5).** | Con el sol como referencia, 0 % de la radiacion ocurre "de noche" solo con desfase 0; la temperatura de 367 pica a las 13 h y la radiacion a las 17 h. | Correlacion radiacion–temperatura 0.49 sin corregir vs **0.71** corregida: se subestima la relacion y se falsean rezagos. | Declarar zona horaria en los metadatos y normalizar a UTC en la ingesta. |
| 2 | **Nivel 803: mesetas imposibles y valores negativos.** | 8 349 min (3.8 %) en mesetas de 165–255 cm (normal ≈ 2.6 cm; saltos de 2→165 en 1 min, hasta 22 h seguidas); 2 987 min < 0 (cod. 1504). Validez 97.7 %. | Una alerta por nivel alimentada con estos datos daria falsas alarmas. | Excluir de productos las mesetas marcadas, revisar el sensor/obstruccion y el cero de referencia. |
| 3 | **Piranometro: hueco de 29 h** (8–9 abr) y 2 617 min sin dato (1.2 %). | `huecos.csv`; I3 en rojo aunque la completitud es 98.8 %. | Los promedios diarios de esos dias no son comparables. | Alerta de continuidad por estacion (I3), no solo de completitud. |
| 4 | **Radiacion sobre la extraterrestre (cod. 1583, 754 min).** | Parte son picos de 105–120 % de la extraterrestre (realce por bordes de nube, reales) y solo 1.9 % de esos minutos supera 120 % (imposible). | Borrar todo sesgaria los extremos. | Marcar, no eliminar; solo >120 % se excluye. |
| 5 | **Pluviometrica 35: 49 h de ceros no verificables** (14–16 dic, cod. 2) y 97 min con un solo pluviometro activo (cod. 1511/1512). | p1 y p2 suman 848 y 858 mm (concuerdan); 7 min de centinela −999. | Posible subregistro de lluvia en esas 49 h. | Tratar como "sin verificar", no como "seco". |
| 6 | **Meteorologica 367 es la mas limpia** (completitud 99.98 %, 0 violaciones graves). | `indicadores_calidad.csv` | — | Usarla como referencia de comparacion. |

![Defectos con evidencia](../outputs/figures/fig2_defectos_ejemplo.png)
![Desfase horario](../outputs/figures/fig3_desfase_horario.png)

## Que tan bien se puede pronosticar (24 h, validacion de origen movil sin fuga)
Se compararon ingenuo, persistencia, ETS y un modelo de aprendizaje automatico con rezagos (GBM) en 20 origenes. Un MASE < 1 supera al ingenuo estacional. **GBM es el mejor para temperatura (MASE 0.81), nivel (0.58) y radiacion (1.08, empate con el ingenuo)**. Sus intervalos del 80 % cubren menos de lo anunciado (0.69 en temperatura; el de ETS, 0.98, es demasiado ancho): **no deben mostrarse como "80 %" sin recalibrar**. Para lluvia (98.9 % de ceros) el pronostico por hora **casi no mejora a la climatologia** (Brier 0.051 vs 0.054): no sirve para alertas de lluvia; para eso hace falta radar o nowcasting.

![Pronostico](../outputs/figures/fig4_pronostico.png)

## Anomalias y relaciones
- **Reglas fisicas y modelos estadisticos se complementan, ninguno basta**: en el nivel las reglas graves tienen 99.9 % de precision frente a la marca del proveedor pero 19 % de exhaustividad; marcas como 1502 (ruido) o 154 (humedad = 100 %) son *plausibles* y solo las ve quien conoce el instrumento. Un dato fisicamente plausible no es necesariamente correcto.
- Tras quitar el ciclo diurno, la relacion radiacion→temperatura sigue (r = 0.44, hasta 0.50 con 1 h de rezago); la correlacion bruta de 0.71 incluia mucho ciclo compartido. La lluvia de 35 y la de 367 son casi identicas (r = 0.99, razon de acumulados 3.2).
- Hipotesis **no sustentada**: que un aguacero en 35 eleve el nivel de 803 (el nivel baja, resultado sensible a la limpieza); 35 y 803 podrian no compartir cuenca.

![Panel de salud de la red](capturas/01_salud_red.png)

## Que haria en produccion
Normalizar a UTC; validar en streaming con reglas y en batch con ML; publicar banderas e indicadores I1–I3 con semaforo (ver `docs/pipeline_nube.md`). **Limites:** sin diccionario oficial (unidades y codigos inferidos), sin coordenadas, 5 meses de datos. Dashboard: `streamlit run dashboard/app.py` (capturas en `docs/capturas/`).
