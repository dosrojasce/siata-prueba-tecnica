# Tarea B6: modelo recomendado para operacion y supuestos bajo los que falla

Evidencia: `outputs/tables/pronostico_metricas.csv`, `pronostico_por_horizonte.csv` (20 origenes moviles, horizonte 24 h, ultimos ~60 dias). MASE < 1 = mejor que el pronostico ingenuo estacional.

## Recomendacion
| Variable | Recomendado | Por que | Lo que NO se puede afirmar |
|---|---|---|---|
| Temperatura (367) | **ETS o GBM, indistintos; usar ETS como base y GBM como comparacion** | MASE 0,85 (ETS) y 0,81 (GBM) frente a 0,94 del ingenuo: la ventaja de GBM es pequena y con solo 20 origenes **no es estadisticamente distinguible** de ETS | Que GBM «gane» con claridad |
| Nivel (803) | **GBM** con vigilancia | MASE 0,58 vs 0,65 (ingenuo) y 0,69 (ETS): ventaja mayor | Que sirva en crecientes: el periodo casi no tiene eventos de nivel alto reales y la serie tiene mesetas defectuosas |
| Radiacion (6004) | **Ingenuo estacional (mismo valor de ayer a la misma hora)** como operacion; GBM solo como apoyo | GBM 1,08 vs ingenuo 1,12: **empate tecnico**; ningun modelo mejora de forma util | Cualquier ganancia por ML |
| Lluvia (35) | **Ninguno para alertas** | Brier 0,0506 vs 0,0535 de la climatologia: mejora ~5 %; con 98,9 % de ceros el pronostico por hora no anticipa aguaceros | Que reemplace radar o nowcasting |

## Incertidumbre: lo que sirve y lo que no
- Los intervalos del 80 % **no estan calibrados**: GBM cubre 69 % (temperatura), 80 % (nivel), 81 % (radiacion); ETS cubre 95–98 % (demasiado anchos, poco informativos). El dashboard los rotula como «cuantiles 10–90 %» y muestra la cobertura real.
- No se recalibraron (p. ej. conformal) porque con 20 origenes no queda una particion limpia para calibrar y evaluar sin reutilizar los mismos datos; seria la primera mejora con mas tiempo.

## Supuestos bajo los que el modelo falla
1. **Regimen estable**: se entreno con ≈ 5 meses (dic–abr, sin un ciclo anual completo). En otra temporada (p. ej. lluvias de mayo/octubre) el ciclo diario y la relacion entre variables cambian: el error subiria sin aviso.
2. **Datos de entrada sanos**: GBM usa rezagos; un sensor congelado, una meseta o un hueco largo se propagan al pronostico. Debe correr **despues** del control de calidad y degradar a ingenuo si falta dato.
3. **Un solo horizonte probado a la vez (24 h) y una estacion por variable**: no se sabe si generaliza a otras estaciones.
4. **Eventos extremos**: los modelos de media/cuantil subestiman colas; no usar como unica fuente en alertas.
5. **Zona horaria**: el piranometro esta en UTC; si se normaliza mal, el ingenuo estacional se desfasa 5 h.
6. **Metricas ruidosas**: 20 origenes ≈ 480 horas por variable; las diferencias de ±0,03 MASE estan dentro del ruido (la regeneracion en otra plataforma ya las movio en la 3.ª decimal).
