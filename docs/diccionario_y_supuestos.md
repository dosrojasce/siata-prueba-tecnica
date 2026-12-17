# Diccionario de datos reconstruido y supuestos

Los datos llegaron sin diccionario. Lo siguiente se **infiere** de los valores (reproducible: `outputs/tables/perfil_*.csv`, `diccionario_variables.csv`, `diccionario_codigos_calidad.csv`). Nada de esto es oficial de SIATA.

## Variables
| Archivo | Columna | Significado (supuesto) | Unidad | Evidencia |
|---|---|---|---|---|
| meteorologica_367 | `h` | Humedad relativa | % | 36–100, ciclo inverso a la temperatura (r = −0.95) |
| | `t` | Temperatura del aire | °C | 13.5–28.6, mínimo 06 h, máximo 13 h |
| | `pr` | Presión de estación | hPa | ~816 hPa: altitud ≈ 1 500 m (Valle de Aburrá) |
| | `vv`, `vv_max` | Viento medio del minuto y ráfaga | m/s | vv_max ≥ vv siempre; resolución 0.1 |
| | `dv`, `dv_max` | Dirección del viento y de la ráfaga | ° (0–360, circular) | R de la media circular 0.09: viento muy variable/en calma; dv usa 0 y dv_max usa 360 para el norte |
| | `p` | Precipitación del minuto | mm | resolución 0.01; 95.6 % ceros |
| nivel_803 | `nivel` | Nivel de la corriente | cm (**supuesto**) | resolución 0.1; mediana 2.7; artefactos float32 (p. ej. 5.9000244) |
| piranometro_6004 | `radiacion` | Irradiancia global horizontal | W/m² | 0–1 611; nula de noche |
| pluviometrica_35 | `p1`, `p2` | Precipitación del minuto, dos pluviómetros | mm | resolución 0.254 mm = 0.01 pulgada (cubeta basculante) |
| todos | `calidad` | Código del proveedor; 1 = sin marca | — | ver `diccionario_codigos_calidad.csv` |

## Supuestos y decisiones
1. **Zona horaria:** piranómetro en UTC; las otras tres en hora local (UTC−5). Evidencia: geometría solar (`solar.py`, `desfase_piranometro.csv`) y ciclos diurnos. Para el análisis entre estaciones se desplaza el piranómetro −5 h *solo en memoria*.
2. **Coordenadas:** no entregadas; se usa 6.25° N, −75.57° O (Valle de Aburrá) para la geometría solar. No se calcula distancia entre estaciones.
3. **Índice temporal:** marcas con segundos (15 en el piranómetro) se redondean al minuto; el primer valor gana en duplicados; los huecos quedan como NaN (no se imputan en el análisis exploratorio ni en las métricas).
4. **Centinela:** −999 (solo en pluviométrica, 7 min) → NaN.
5. **Etiqueta `calidad`:** etiqueta débil, nunca verdad. Estructura inferida `<d><prueba>` con d ∈ {1,2}: hipótesis no verificable.
6. **Agregación horaria (modelos):** media (temperatura, nivel, radiación) o suma (lluvia) exigiendo ≥ 45 (o 30) minutos validos por hora; minutos con regla grave se excluyen, **los extremos reales no**.
7. **Umbrales de reglas/semaforo:** supuestos operativos (`datasets.py`, `indicators.py`); varios se ajustaron mirando la etiqueta débil, por lo que sus precisión/exhaustividad son optimistas.
8. **Nivel en cm:** supuesto; un cambio de unidad no altera ninguna conclusión cualitativa.

## Esquema de banderas (unificado con la Parte 1)
Las Partes 1 (1.6, `parte1/03_normas_y_control.md`) y 2 (`outputs/tables/diccionario_banderas_propuesto.csv`, `qc.assign_flag`) usan **el mismo esquema**: 0 OK, 1 OK con advertencia, 2 Sospechoso, 3 Error, 4 Faltante, 5 Estimado. La Parte 1 añade 6 (Validado manualmente), que no se implementa porque no hay analistas que validen. «OK con advertencia» existe porque los datos traen eventos reales que no deben tratarse como error (realce por nubes, lluvia aislada).
