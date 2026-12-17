# Diccionario de datos reconstruido y supuestos

Los datos llegaron sin diccionario. Lo siguiente se **infiere** de los valores (reproducible: `outputs/tables/perfil_*.csv`, `diccionario_variables.csv`, `diccionario_codigos_calidad.csv`). Nada de esto es oficial de SIATA.

## Variables
| Archivo | Columna | Significado (supuesto) | Unidad | Evidencia |
|---|---|---|---|---|
| meteorologica_367 | `h` | Humedad relativa | % | 36–100, ciclo inverso a la temperatura (r = −0.95) |
| | `t` | Temperatura del aire | °C | 13.5–28.6, minimo 06 h, maximo 13 h |
| | `pr` | Presion de estacion | hPa | ~816 hPa: altitud ≈ 1 500 m (Valle de Aburra) |
| | `vv`, `vv_max` | Viento medio del minuto y rafaga | m/s | vv_max ≥ vv siempre; resolucion 0.1 |
| | `dv`, `dv_max` | Direccion del viento y de la rafaga | ° (0–360, circular) | R de la media circular 0.09: viento muy variable/en calma; dv usa 0 y dv_max usa 360 para el norte |
| | `p` | Precipitacion del minuto | mm | resolucion 0.01; 95.6 % ceros |
| nivel_803 | `nivel` | Nivel de la corriente | cm (**supuesto**) | resolucion 0.1; mediana 2.7; artefactos float32 (p. ej. 5.9000244) |
| piranometro_6004 | `radiacion` | Irradiancia global horizontal | W/m² | 0–1 611; nula de noche |
| pluviometrica_35 | `p1`, `p2` | Precipitacion del minuto, dos pluviometros | mm | resolucion 0.254 mm = 0.01 pulgada (cubeta basculante) |
| todos | `calidad` | Codigo del proveedor; 1 = sin marca | — | ver `diccionario_codigos_calidad.csv` |

## Supuestos y decisiones
1. **Zona horaria:** piranometro en UTC; las otras tres en hora local (UTC−5). Evidencia: geometria solar (`solar.py`, `desfase_piranometro.csv`) y ciclos diurnos. Para el analisis entre estaciones se desplaza el piranometro −5 h *solo en memoria*.
2. **Coordenadas:** no entregadas; se usa 6.25° N, −75.57° O (Valle de Aburra) para la geometria solar. No se calcula distancia entre estaciones.
3. **Indice temporal:** marcas con segundos (15 en el piranometro) se redondean al minuto; el primer valor gana en duplicados; los huecos quedan como NaN (no se imputan en el analisis exploratorio ni en las metricas).
4. **Centinela:** −999 (solo en pluviometrica, 7 min) → NaN.
5. **Etiqueta `calidad`:** etiqueta debil, nunca verdad. Estructura inferida `<d><prueba>` con d ∈ {1,2}: hipotesis no verificable.
6. **Agregacion horaria (modelos):** media (temperatura, nivel, radiacion) o suma (lluvia) exigiendo ≥ 45 (o 30) minutos validos por hora; minutos con regla grave se excluyen, **los extremos reales no**.
7. **Umbrales de reglas/semaforo:** supuestos operativos (`datasets.py`, `indicators.py`); varios se ajustaron mirando la etiqueta debil, por lo que sus precision/exhaustividad son optimistas.
8. **Nivel en cm:** supuesto; un cambio de unidad no altera ninguna conclusion cualitativa.

## Correspondencia entre el esquema de banderas de la Parte 1 (1.6) y el de la Parte 2 (C5)
El diseno de la Parte 1 (`parte1/03_normas_y_control.md`) y el implementado (`outputs/tables/diccionario_banderas_propuesto.csv`, `qc.assign_flag`) usan **numeros distintos**; la tabla los relaciona. La implementacion agrega «OK con advertencia» porque los datos entregados traen eventos reales que no se deben tratar como error (realce por nubes, lluvia aislada).

| Concepto | Parte 1 (diseno) | Parte 2 (implementado) |
|---|---|---|
| Bueno | 0 | 0 (OK) |
| Bueno con advertencia | (no existe) | 1 |
| Sospechoso (blanda / estadistico) | 1 | 2 |
| Malo / error (regla dura) | 2 | 3 |
| Faltante | 3 | 4 |
| Estimado | 4 | 5 |
| Validado manualmente | 5 | (no implementado: no hay analistas) |

Pendiente (no hecho): unificar la numeracion en un solo esquema. Es una incoherencia menor documentada, no un error de calculo.
