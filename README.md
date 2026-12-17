# Prueba técnica SIATA — Calidad de Datos (Partes 1 y 2)

Repositorio único con las dos partes de la evaluación:

| Parte | Contenido | Dónde |
|---|---|---|
| **1** (40 %) | Conceptual, estándares, nube, Git, auditoría del portal, alerta temprana (preguntas 1.1–1.12) | [`parte1/`](parte1/00_indice.md) — empiece por `parte1/00_indice.md` |
| **2** (60 %) | EDA, series de tiempo, anomalías, relaciones, reproducibilidad y dashboard (tareas A–F) | raíz del repo: `src/`, `tests/`, `dashboard/`, `scripts/`, `outputs/`, `docs/` |

Calidad de datos y series de tiempo hidrometeorológicas de 4 estaciones SIATA (1-dic-2025 a 30-abr-2026, 1 min). Paquete Python modular (`siata_dq`), pruebas automáticas, pipeline reproducible y dashboard (Streamlit).

**Hallazgos principales:** el piranómetro registra en UTC y el resto en hora local (corregirlo sube r radiación–temperatura de 0,49 a 0,71); el nivel 803 tiene mesetas imposibles; hay huecos largos (hasta ~29 h en el piranómetro); la lluvia no se pronostica con habilidad útil y se declara. Detalle en el [resumen ejecutivo](docs/RESUMEN_EJECUTIVO.md).

![Dashboard: salud de la red](docs/capturas/01_salud_red.png)

- **Resumen ejecutivo (≤ 2 páginas): [`docs/RESUMEN_EJECUTIVO.md`](docs/RESUMEN_EJECUTIVO.md)**
- **Manifiesto de uso de IA (ambas partes): [`MANIFIESTO_IA.md`](MANIFIESTO_IA.md)**
- Diccionario reconstruido y supuestos: [`docs/diccionario_y_supuestos.md`](docs/diccionario_y_supuestos.md)
- Propuesta de pipeline en la nube (media página): [`docs/pipeline_nube.md`](docs/pipeline_nube.md)
- Indicadores de calidad: ficha oficial en [`parte1/02_indicadores.md`](parte1/02_indicadores.md); implementación y diferencias en [`docs/indicadores.md`](docs/indicadores.md)
- Hallazgos de calibración y modelo recomendado (B6): [`docs/pronostico_B6.md`](docs/pronostico_B6.md)
- Boceto del dashboard: [`docs/wireframe_dashboard.png`](docs/wireframe_dashboard.png) · capturas en [`docs/capturas/`](docs/capturas/)
- Parte 1 (conceptual): [`parte1/`](parte1/00_indice.md). Las fichas de indicadores de la pregunta 1.3 están en [`parte1/02_indicadores.md`](parte1/02_indicadores.md); su relación con lo implementado en el dashboard, en [`docs/indicadores.md`](docs/indicadores.md).

## Datos crudos (no se publican)
Los CSV originales son de uso exclusivo de la evaluación y están en `.gitignore`. Para ejecutar, coloque los 4 archivos `Estacion_*_2025-12-01_2026-04-30.csv` en **`./data/`** o apunte a su carpeta con la variable de entorno `SIATA_DATA_DIR` (o `--data-dir`). El código solo los **lee**: toda transformación está en código y las salidas derivadas (tablas, agregados de 10 min, figuras) están en `outputs/`. Verifique la integridad con SHA-256 (primeros 12 caracteres: 367 `be842695ed19`, 803 `2599ff306a22`, 6004 `f5ca2bdc6485`, 35 `423eddaa1be6`).

## Ejecución
```bash
python -m venv .venv && source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export SIATA_DATA_DIR=/ruta/a/los/csv                      # Windows (PowerShell): $env:SIATA_DATA_DIR="C:\ruta"
python scripts/run_pipeline.py        # A, B, C, D: tablas y datos derivados en outputs/ (~10 min; el pronostico es lo mas lento)
python scripts/make_figures.py        # figuras del resumen ejecutivo (outputs/figures)
pytest                                # 25 pruebas (reglas de QC, geometria solar, anti-fuga del pronostico, indicadores I1–I3)
streamlit run dashboard/app.py        # dashboard (un solo comando; NO requiere los CSV crudos)
```
Las salidas derivadas ya están versionadas, de modo que el dashboard y las pruebas funcionan sin los CSV; el pipeline solo los necesita para regenerarlas. Python 3.10+ (probado con 3.13).

## Estructura
```
src/siata_dq/   datasets.py (metadatos, unidades, rangos)  io.py (lectura/regularizacion)  solar.py (geometria solar, desfase)
                profile.py (A)  timeseries.py + forecasting.py (B)  qc.py + anomalies.py + events.py + dictionary.py (C)
                relations.py (D)  indicators.py (I1–I3 de la ficha 1.3)  pipeline.py (orquestacion)  figures.py
parte1/         respuestas Markdown 1.1–1.12 (+ parte1/codigo/completitud.py para la pregunta 1.4)
tests/          pruebas automaticas      dashboard/app.py   prototipo F      scripts/   CLI
outputs/        tables/ (CSV), derived/ (Parquet agregados), figures/      docs/   documentos y capturas
```

## Dónde está cada tarea
| Tarea | Código | Resultados |
|---|---|---|
| A EDA (perfilamiento, huecos, códigos, ciclos, tendencia, consistencia, hallazgos) | `profile.py`, `qc.py` | `outputs/tables/perfil_*`, `huecos*`, `ciclo_*`, `tendencia_*`, `perfil_codigos_calidad_*`; hallazgos priorizados en `docs/RESUMEN_EJECUTIVO.md` |
| B Series de tiempo (variables: `t`, `nivel`, `radiacion`, `p1`) | `timeseries.py`, `forecasting.py` | `ts_diagnosticos.csv`, `acf_pacf.csv`, `pronostico_metricas.csv`, `pronostico_por_horizonte.csv`, `fig4`, `fig6` |
| C Anomalías (reglas, MAD, Isolation Forest, comparación con `calidad`, tipos, banderas) | `qc.py`, `anomalies.py`, `events.py`, `dictionary.py` | `comparacion_enfoques.csv`, `deteccion_por_codigo_calidad.csv`, `eventos_anomalos.csv`, `diccionario_*` |
| D Relaciones (Pearson/Spearman/MI, lags, desestacionalizada, hipótesis) | `relations.py` | `relaciones_*`, `ccf.csv`, `hipotesis_lluvia.json`, `matriz_*` |
| E Reproducibilidad | este repo, `tests/`, `requirements.txt` | `docs/pipeline_nube.md`, `docs/RESUMEN_EJECUTIVO.md`, `MANIFIESTO_IA.md` |
| F Dashboard | `dashboard/app.py` | `docs/wireframe_dashboard.png`, `docs/capturas/` |

## Decisiones metodológicas clave
- **Sin fuga de información:** el pronóstico usa origen móvil expansivo (20 orígenes, paso de 3 días, horizonte 24 h); en cada origen el entrenamiento solo contiene objetivos ≤ origen, las covariables solo miran al pasado y las escalas (MASE, climatología, residuos para intervalos) se calculan con el entrenamiento. `tests/test_forecasting.py` altera todo lo posterior al origen y comprueba que los pronósticos no cambian.
- **Modelos:** ingenuo estacional, persistencia, ETS (aditivo, tendencia amortiguada, periodo 24) y GBM apilado por horizonte con cuantiles 10/50/90 (HistGradientBoosting). Lluvia (intermitente): GBM tipo *hurdle* (probabilidad × cantidad) + cuantiles; se evalúa también con Brier frente a climatología.
- **Zona horaria:** el piranómetro está en UTC y el resto en hora local; se corrige solo en memoria para el análisis entre estaciones.
- **No se eliminan extremos reales:** las reglas marcan; solo violaciones físicas graves se excluyen de los agregados del modelado.
- **Etiqueta `calidad` = etiqueta débil.** Algunos umbrales se ajustaron viéndola; la precisión/exhaustividad reportada es por ello optimista (ver manifiesto).

## Limitaciones conocidas
Sin diccionario oficial (unidades y códigos inferidos con nivel de confianza), sin coordenadas de estaciones, 5 meses de datos (sin estacionalidad anual), una estación por tipo de sensor, validación de pronóstico solo sobre los 2 últimos meses (60 días). Los intervalos del 80 % se calibraron de forma conforme y secuencial (cobertura aproximada, ver `docs/pronostico_B6.md`). Con más tiempo: STL multi-estacional del pronóstico, mapa de la red y resolución de 1 min en el dashboard.

## Parte 1: reproducir el calculo de la pregunta 1.4
```bash
python parte1/codigo/completitud.py data/Estacion_pluviometrica_35_2025-12-01_2026-04-30.csv \
    --valor p1 --ini 2025-12-01 --fin 2026-05-01 --calidad-ok 1 2
```
(requiere `pandas`, ya incluido en `requirements.txt`; los CSV no se publican).
