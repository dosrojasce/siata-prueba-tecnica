# Prueba tecnica SIATA — Parte 2: programacion y analisis de datos

Calidad de datos y series de tiempo hidrometeorologicas de 4 estaciones SIATA (1-dic-2025 a 30-abr-2026, 1 min). Paquete Python modular (`siata_dq`), pruebas automaticas, pipeline reproducible y dashboard (Streamlit).

- **Resumen ejecutivo (≤ 2 paginas): [`docs/RESUMEN_EJECUTIVO.md`](docs/RESUMEN_EJECUTIVO.md)**
- Manifiesto de uso de IA: [`MANIFIESTO_IA.md`](MANIFIESTO_IA.md)
- Diccionario reconstruido y supuestos: [`docs/diccionario_y_supuestos.md`](docs/diccionario_y_supuestos.md)
- Propuesta de pipeline en la nube (media pagina): [`docs/pipeline_nube.md`](docs/pipeline_nube.md)
- Indicadores de calidad y umbrales: [`docs/indicadores.md`](docs/indicadores.md)
- Boceto del dashboard: [`docs/wireframe_dashboard.png`](docs/wireframe_dashboard.png) · capturas en [`docs/capturas/`](docs/capturas/)
- Parte 1 (conceptual): carpeta `parte1/` (la elabora otra sesion; se integra al publicar).

## Datos crudos (NO se publican)
Los CSV originales son de uso exclusivo de la evaluacion y estan en `.gitignore`. Para ejecutar, coloque los 4 archivos `Estacion_*_2025-12-01_2026-04-30.csv` en **`./data/`** o apunte a su carpeta con la variable de entorno `SIATA_DATA_DIR` (o `--data-dir`). El codigo solo los **lee**: toda transformacion esta en codigo y las salidas derivadas (tablas, agregados de 10 min, figuras) estan en `outputs/`. Verifique la integridad con SHA-256 (primeros 12 caracteres: 367 `be842695ed19`, 803 `2599ff306a22`, 6004 `f5ca2bdc6485`, 35 `423eddaa1be6`).

## Ejecucion
```bash
python -m venv .venv && source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export SIATA_DATA_DIR=/ruta/a/los/csv                      # Windows (PowerShell): $env:SIATA_DATA_DIR="C:\ruta"
python scripts/run_pipeline.py        # A, B, C, D: tablas y datos derivados en outputs/ (~5 min; el pronostico es lo mas lento)
python scripts/make_figures.py        # figuras del resumen ejecutivo (outputs/figures)
pytest                                # 22 pruebas (reglas de QC, geometria solar, anti-fuga del pronostico, indicadores)
streamlit run dashboard/app.py        # dashboard (un solo comando; NO requiere los CSV crudos)
```
Las salidas derivadas ya estan versionadas, de modo que el dashboard y las pruebas funcionan sin los CSV; el pipeline solo los necesita para regenerarlas. Python 3.10+ (probado con 3.13).

## Estructura
```
src/siata_dq/   datasets.py (metadatos, unidades, rangos)  io.py (lectura/regularizacion)  solar.py (geometria solar, desfase)
                profile.py (A)  timeseries.py + forecasting.py (B)  qc.py + anomalies.py + events.py + dictionary.py (C)
                relations.py (D)  indicators.py (I1–I3)  pipeline.py (orquestacion)  figures.py
tests/          pruebas automaticas      dashboard/app.py   prototipo F      scripts/   CLI
outputs/        tables/ (CSV), derived/ (Parquet agregados), figures/      docs/   documentos y capturas
```

## Donde esta cada tarea
| Tarea | Codigo | Resultados |
|---|---|---|
| A EDA (perfilamiento, huecos, codigos, ciclos, tendencia, consistencia, hallazgos) | `profile.py`, `qc.py` | `outputs/tables/perfil_*`, `huecos*`, `ciclo_*`, `tendencia_*`, `perfil_codigos_calidad_*`; hallazgos priorizados en `docs/RESUMEN_EJECUTIVO.md` |
| B Series de tiempo (variables: `t`, `nivel`, `radiacion`, `p1`) | `timeseries.py`, `forecasting.py` | `ts_diagnosticos.csv`, `acf_pacf.csv`, `pronostico_metricas.csv`, `pronostico_por_horizonte.csv`, `fig4`, `fig6` |
| C Anomalias (reglas, MAD, Isolation Forest, comparacion con `calidad`, tipos, banderas) | `qc.py`, `anomalies.py`, `events.py`, `dictionary.py` | `comparacion_enfoques.csv`, `deteccion_por_codigo_calidad.csv`, `eventos_anomalos.csv`, `diccionario_*` |
| D Relaciones (Pearson/Spearman/MI, lags, desestacionalizada, hipotesis) | `relations.py` | `relaciones_*`, `ccf.csv`, `hipotesis_lluvia.json`, `matriz_*` |
| E Reproducibilidad | este repo, `tests/`, `requirements.txt` | `docs/pipeline_nube.md`, `docs/RESUMEN_EJECUTIVO.md`, `MANIFIESTO_IA.md` |
| F Dashboard | `dashboard/app.py` | `docs/wireframe_dashboard.png`, `docs/capturas/` |

## Decisiones metodologicas clave
- **Sin fuga de informacion:** el pronostico usa origen movil expansivo (20 origenes, paso de 3 dias, horizonte 24 h); en cada origen el entrenamiento solo contiene objetivos ≤ origen, las covariables solo miran al pasado y las escalas (MASE, climatologia, residuos para intervalos) se calculan con el entrenamiento. `tests/test_forecasting.py` altera todo lo posterior al origen y comprueba que los pronosticos no cambian.
- **Modelos:** ingenuo estacional, persistencia, ETS (aditivo, tendencia amortiguada, periodo 24) y GBM apilado por horizonte con cuantiles 10/50/90 (HistGradientBoosting). Lluvia (intermitente): GBM tipo *hurdle* (probabilidad × cantidad) + cuantiles; se evalua tambien con Brier frente a climatologia.
- **Zona horaria:** el piranometro esta en UTC y el resto en hora local; se corrige solo en memoria para el analisis entre estaciones.
- **No se eliminan extremos reales:** las reglas marcan; solo violaciones fisicas graves se excluyen de los agregados del modelado.
- **Etiqueta `calidad` = etiqueta debil.** Algunos umbrales se ajustaron viendola; la precision/exhaustividad reportada es por ello optimista (ver manifiesto).

## Limitaciones conocidas
Sin diccionario oficial (unidades y codigos inferidos con nivel de confianza), sin coordenadas de estaciones, 5 meses de datos (sin estacionalidad anual), una estacion por tipo de sensor, validacion de pronostico solo sobre los 2 ultimos meses (60 dias). Con mas tiempo: calibrar intervalos (conformal), STL multi-estacional del pronostico, mapa de la red y resolucion de 1 min en el dashboard.

## Publicacion
Plazo: sabado 19-dic-2026, 11:00 a. m. (hora de Colombia); repositorio **publico** de GitHub; enviar el enlace a jipadillab@eafit.edu.co con el nombre completo en el asunto. Solo cuentan los commits anteriores al plazo.
