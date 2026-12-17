# Tarea B6: modelo recomendado para operación y supuestos bajo los que falla

Evidencia: `outputs/tables/pronostico_metricas.csv`, `pronostico_por_horizonte.csv` (20 orígenes móviles, horizonte 24 h, últimos ~60 días). MASE < 1 = mejor que el pronóstico ingenuo estacional.

## Recomendación
| Variable | Recomendado | Por que | Lo que NO se puede afirmar |
|---|---|---|---|
| Temperatura (367) | **ETS o GBM, indistintos; usar ETS como base y GBM como comparación** | MASE 0,85 (ETS) y 0,81 (GBM) frente a 0,94 del ingenuo: la ventaja de GBM es pequeña y con solo 20 orígenes **no es estadísticamente distinguible** de ETS | Que GBM «gane» con claridad |
| Nivel (803) | **GBM** con vigilancia | MASE 0,58 vs 0,65 (ingenuo) y 0,69 (ETS): ventaja mayor | Que sirva en crecientes: el periodo casi no tiene eventos de nivel alto reales y la serie tiene mesetas defectuosas |
| Radiación (6004) | **Ingenuo estacional (mismo valor de ayer a la misma hora)** como operación; GBM solo como apoyo | GBM 1,08 vs ingenuo 1,12: **empate técnico**; ningún modelo mejora de forma útil | Cualquier ganancia por ML |
| Lluvia (35) | **Ninguno para alertas** | Brier 0,0506 vs 0,0535 de la climatología: mejora ~5 %; con 98,9 % de ceros el pronóstico por hora no anticipa aguaceros | Que reemplace radar o nowcasting |

## Incertidumbre: lo que sirve y lo que no
- Los intervalos originales del 80 % **no estaban calibrados**: GBM cubre 69 % (temperatura), 80 % (nivel), 81 % (radiación); ETS cubre 95–98 % (demasiado anchos, poco informativos). El dashboard los rotula como «cuantiles 10–90 %» y muestra la cobertura real.
- **Calibración conforme secuencial (CQR)**, `pronostico_calibracion.csv`: para cada origen se calibra solo con orígenes ya terminados (nunca con el futuro) y se evalúa en los 15 orígenes posteriores. Cobertura sin calibrar → calibrada: GBM temperatura 71 → 87,5 %; GBM nivel 84 → 87,5 %; GBM radiación 80 → 82 %; ETS temperatura 98 → 86 %; ETS nivel 95 → 83 %; ETS radiación 97 → 89 %. **Mejora, pero no es exacta**: con solo 15 orígenes evaluables y errores autocorrelacionados la garantía teórica de cobertura es aproximada, y el GBM de temperatura queda algo ancho. No se aplicó al pronóstico de lluvia (98,9 % de ceros).

## Supuestos bajo los que el modelo falla
1. **Régimen estable**: se entreno con ≈ 5 meses (dic–abr, sin un ciclo anual completo). En otra temporada (p. ej. lluvias de mayo/octubre) el ciclo diario y la relación entre variables cambian: el error subiría sin aviso.
2. **Datos de entrada sanos**: GBM usa rezagos; un sensor congelado, una meseta o un hueco largo se propagan al pronóstico. Debe correr **después** del control de calidad y degradar a ingenuo si falta dato.
3. **Un solo horizonte probado a la vez (24 h) y una estación por variable**: no se sabe si generaliza a otras estaciones.
4. **Eventos extremos**: los modelos de media/cuantil subestiman colas; no usar como única fuente en alertas.
5. **Zona horaria**: el piranómetro está en UTC; si se normaliza mal, el ingenuo estacional se desfasa 5 h.
6. **Métricas ruidosas**: 20 orígenes ≈ 480 horas por variable; las diferencias de ±0,03 MASE están dentro del ruido (la regeneración en otra plataforma ya las movió en la 3.ª decimal).
