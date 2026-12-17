"""Prototipo de dashboard (Tarea F). Lanzar con:  streamlit run dashboard/app.py

Solo lee salidas derivadas (outputs/derived, outputs/tables): NO necesita ni publica los CSV originales.
Regenerarlas:  python scripts/run_pipeline.py
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from siata_dq.datasets import DATASETS  # noqa: E402

T, D = ROOT / "outputs" / "tables", ROOT / "outputs" / "derived"
# Paleta apta para daltonismo (Okabe-Ito) + simbolos/texto: el semaforo no depende solo del rojo/verde
SEM = {"verde": ("#0072B2", "● Aceptable"), "amarillo": ("#E69F00", "▲ Alerta"), "rojo": ("#D55E00", "✖ Critico"), "n/a": ("#767676", "– n/a")}
NAMES = {"met": "367 · Meteorologica", "niv": "803 · Nivel", "pir": "6004 · Piranometro", "pluv": "35 · Pluviometrica"}
KEYS = list(NAMES)
C_LINE, C_ERR, C_STAT, C_GAP = "#0072B2", "#D55E00", "#CC79A7", "#999999"

st.set_page_config(page_title="Calidad de datos SIATA (prototipo)", layout="wide")


@st.cache_data
def csv(name):
    return pd.read_csv(T / name)


@st.cache_data
def serie(k):
    return pd.read_parquet(D / f"serie_10min_{k}.parquet")


@st.cache_data
def pron(k):
    return pd.read_parquet(D / f"pronostico_{k}.parquet") if (D / f"pronostico_{k}.parquet").exists() else None


@st.cache_data
def horaria(k):
    p = D / f"serie_horaria_{k}.parquet"
    return pd.read_parquet(p) if p.exists() else None


@st.cache_data
def malla():
    return pd.read_parquet(D / "malla_horaria_local.parquet")


st.title("Calidad de datos hidrometeorologicos · prototipo")
st.caption("Audiencia: jefe de area / operador de red (no especialista en estadistica). "
           "Preguntas: ¿cuales estaciones estan sanas? ¿que paso en una fecha? ¿que anomalias requieren accion? ¿que variables estan relacionadas?")
tabs = st.tabs(["1 · Salud de la red", "2 · Series y pronostico", "3 · Anomalias", "4 · Relaciones", "5 · Ayuda y transparencia"])

# ------------------------------------------------------------------ F2 salud de la red
with tabs[0]:
    ind = csv("indicadores_calidad.csv")
    periodos = list(ind.periodo.unique())
    per = st.selectbox("Periodo", periodos, index=periodos.index("total"))
    t = ind[ind.periodo == per].copy()
    st.markdown("**Semaforo** (verde = ● aceptable, amarillo = ▲ alerta, rojo = ✖ critico; ademas del color se muestra el simbolo)")
    c1, c2, c3 = st.columns(3)
    c1.info("**I1 Completitud efectiva** (%) = minutos con dato utilizable (calidad = 1, sin centinela) / esperados, y hueco mas largo.  "
            "● ≥95 % y hueco ≤30 min · ▲ 85–95 % o hueco 30–120 min · ✖ <85 % o hueco >120 min")
    c2.info("**I2 Conformidad con reglas** (%) = datos presentes que pasan las reglas graves.  "
            "● ≥99 · ▲ 95–99 · ✖ <95 o valor congelado >60 min")
    c3.info("**I3 Consistencia con referencia independiente** (%) = horas concordantes. Referencias: pluviometro p1↔p2 y radiacion↔modelo solar. "
            "● ≥95 · ▲ 85–95 · ✖ <85 · «n/a» = sin referencia en los datos")
    for col, nm in [("sem_completitud", "I1"), ("sem_validez", "I2"), ("sem_consistencia", "I3")]:
        t[nm] = t[col].fillna("n/a").map(lambda s: SEM[s][1])
    show = t[["estacion", "variable", "completitud", "hueco_max_min", "I1", "validez", "I2", "consistencia", "I3"]].rename(
        columns={"completitud": "Completitud %", "validez": "Conformidad %", "hueco_max_min": "Hueco max (min)", "consistencia": "Consistencia %"})

    show["Consistencia %"] = show["Consistencia %"].map(lambda v: "n/a" if v != v else f"{v:.2f}")

    def color(v):
        for s, (c, lab) in SEM.items():
            if v == lab:
                return f"background-color:{c};color:white;font-weight:600"
        return ""
    st.dataframe(show.style.map(color, subset=["I1", "I2", "I3"]).format({"Completitud %": "{:.2f}", "Conformidad %": "{:.2f}"}, na_rep="n/a"),
                 width="stretch", hide_index=True)
    st.caption("Los indicadores son por variable y los umbrales son los de la ficha de la Pregunta 1.3 (propuestas a calibrar). El hueco de la radiacion (29 h el 8-9 abr) hace critica su completitud aunque el porcentaje sea alto. I3 solo existe donde hay una referencia independiente (pluviometro redundante y modelo solar); en la meteorologica y el nivel no se calcula.")
    mensual = ind[(ind.periodo != "total")]
    sel = st.selectbox("Evolucion mensual de", ["completitud", "validez", "consistencia"], key="evo")
    fig = go.Figure()
    for (e, v), g in mensual.groupby(["estacion", "variable"]):
        if v in ("dv_max", "vv_max", "p2", "pr"):
            continue
        fig.add_trace(go.Scatter(x=g.periodo, y=g[sel], mode="lines+markers", name=f"{e}-{v}"))
    fig.update_layout(yaxis_title=f"{sel} (%)", height=330, margin=dict(t=20), yaxis_range=[min(85, mensual[sel].min() - 1), 100.5])
    st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ F3 series
with tabs[1]:
    c = st.columns([2, 2, 3])
    k = c[0].selectbox("Estacion", KEYS, format_func=NAMES.get)
    ds = DATASETS[k]
    var = c[1].selectbox("Variable", ds.varnames, index=ds.varnames.index(ds.primary),
                         format_func=lambda v: f"{v} · {ds.var(v).desc} [{ds.var(v).unit}]")
    s = serie(k)
    rng = c[2].date_input("Rango de fechas", (s.index.min().date(), (s.index.min() + pd.Timedelta(days=14)).date()),
                          min_value=s.index.min().date(), max_value=s.index.max().date())
    if len(rng) == 2:
        w = s.loc[str(rng[0]): str(rng[1]) + " 23:59"]
    else:
        w = s.iloc[:2000]
    v = ds.var(var)
    if len(w) > 6000:       # carga rapida: se remuestrea si el rango es largo
        step = "1h" if len(w) < 20000 else "3h"
        agg = {c_: ("sum" if v.kind == "intermitente" else "mean") for c_ in [var]}
        w = w.resample(step).agg({**{c_: "mean" for c_ in w.columns}, **agg})
        st.caption(f"Rango largo: se muestra a resolucion {step} (flags y huecos se promedian).")
    opts = st.columns(4)
    show_gaps = opts[0].checkbox("Marcar huecos", True)
    show_anom = opts[1].checkbox("Marcar anomalias", True)
    show_prov = opts[2].checkbox("Codigo de calidad del proveedor ≠ 1", False)
    show_fc = opts[3].checkbox("Pronostico 24 h", False)
    fig = go.Figure()
    y = w[var]
    if v.kind == "intermitente":
        fig.add_bar(x=w.index, y=y, name="lluvia (mm/10 min)", marker_color=C_LINE)
        fig.update_yaxes(rangemode="tozero")
    elif v.kind == "circular":
        fig.add_scatter(x=w.index, y=y, mode="markers", marker=dict(size=3, color=C_LINE), name=f"{var} (media circular)")
        fig.update_yaxes(range=[0, 360], tickvals=[0, 90, 180, 270, 360], ticktext=["N 0°", "E 90°", "S 180°", "O 270°", "N 360°"])
        st.caption("Direccion = variable circular: puntos sin unir (evita saltos falsos 359°→1°) y media circular por intervalo.")
    else:
        if f"{var}_min" in w.columns:
            fig.add_scatter(x=w.index, y=w[f"{var}_max"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip")
            fig.add_scatter(x=w.index, y=w[f"{var}_min"], mode="lines", line=dict(width=0), fill="tonexty",
                            fillcolor="rgba(0,114,178,0.18)", name="min–max del intervalo")
        fig.add_scatter(x=w.index, y=y, mode="lines", line=dict(color=C_LINE, width=1.4), name=f"{var} (media)")
    if show_gaps:
        g = w[w.pct_faltante > 50]
        if len(g):
            fig.add_scatter(x=g.index, y=[np.nanmin(y.values) if y.notna().any() else 0] * len(g), mode="markers",
                            marker=dict(symbol="line-ns", size=10, color=C_GAP), name="hueco (>50 % del intervalo sin dato)")
    if show_anom:
        a = w[(w.pct_regla_grave > 0) & y.notna()]
        b = w[(w.pct_estadistico > 0) & (w.pct_regla_grave == 0) & y.notna()]
        if len(a):
            fig.add_scatter(x=a.index, y=a[var], mode="markers", marker=dict(symbol="x", size=8, color=C_ERR), name="regla grave (error)")
        if len(b):
            fig.add_scatter(x=b.index, y=b[var], mode="markers", marker=dict(symbol="diamond-open", size=8, color=C_STAT), name="estadistico/ML (sospechoso)")
    if show_prov:
        p_ = w[(w.calidad_prov_max > 1) & y.notna()]
        if len(p_):
            fig.add_scatter(x=p_.index, y=p_[var], mode="markers", marker=dict(symbol="triangle-up-open", size=7, color="#009E73"), name="calidad proveedor ≠ 1")
    if show_fc and var == ds.primary:
        f = pron(k)
        if f is not None:
            mods = sorted(f.modelo.unique())
            mod = st.selectbox("Modelo de pronostico", mods, index=mods.index("gbm") if "gbm" in mods else 0)
            orgs = sorted(f.origen.unique())
            org = st.select_slider("Origen del pronostico (ultimo dato disponible)", orgs, value=orgs[len(orgs) // 2])
            fo = f[(f.origen == org) & (f.modelo == mod)]
            hh = horaria(k)
            if hh is not None:
                ctx = hh.loc[pd.Timestamp(org) - pd.Timedelta(hours=48): pd.Timestamp(org) + pd.Timedelta(hours=24), var]
                fig.add_scatter(x=ctx.index, y=ctx.values, mode="lines", line=dict(color="black", width=1), name="observado (horario)")
            if fo.q10.notna().any():
                fig.add_scatter(x=fo.tiempo, y=fo.q90, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip")
                fig.add_scatter(x=fo.tiempo, y=fo.q10, mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(230,159,0,0.25)", name="intervalo 80 %")
            fig.add_scatter(x=fo.tiempo, y=fo.punto, mode="lines+markers", line=dict(color="#E69F00", dash="dash"), name=f"pronostico ({mod})")
            fig.add_vline(x=pd.Timestamp(org), line_dash="dot")
            fig.update_xaxes(range=[pd.Timestamp(org) - pd.Timedelta(hours=48), pd.Timestamp(org) + pd.Timedelta(hours=24)])
            st.caption("El intervalo es de cuantiles 10–90 %: se espera que contenga ~80 % de las observaciones; su calibracion real esta en la tabla inferior.")
    fig.update_layout(height=470, margin=dict(t=20), yaxis_title=f"{var} [{v.unit}]", legend=dict(orientation="h", y=-0.2),
                      hovermode="x unified")
    st.plotly_chart(fig, width="stretch")
    if show_fc:
        m = csv("pronostico_metricas.csv")
        st.markdown("**Evaluacion con origen movil (sin fuga)** — menor es mejor; cobertura80 ideal = 0.80")
        st.dataframe(m[m.dataset == k].round(3), hide_index=True, width="stretch")
        cc = csv("pronostico_calibracion.csv")
        cc = cc[cc.dataset == k] if len(cc) else cc
        if len(cc):
            st.markdown("**Calibracion conforme del intervalo 80 %** (secuencial, solo con origenes ya terminados; sobre los mismos origenes evaluables)")
            st.dataframe(cc.round(3), hide_index=True, width="stretch")
            st.caption("Los intervalos mostrados arriba son los originales (sin calibrar); la tabla indica cuanto mejoraria la cobertura al calibrarlos. Con ~15 origenes autocorrelacionados la cobertura es aproximada.")

# ------------------------------------------------------------------ F4 anomalias
with tabs[2]:
    ev = csv("eventos_anomalos.csv")
    ev["inicio"] = pd.to_datetime(ev.inicio); ev["fin"] = pd.to_datetime(ev.fin)
    c = st.columns(4)
    est = c[0].multiselect("Estacion", sorted(ev.estacion.unique()), default=sorted(ev.estacion.unique()))
    tipo = c[1].multiselect("Tipo", sorted(ev.tipo.unique()), default=sorted(ev.tipo.unique()))
    sev = c[2].multiselect("Severidad", ["alta", "media", "baja"], default=["alta", "media"])
    minm = c[3].number_input("Duracion minima (min)", 1, 5000, 1)
    f = ev[ev.estacion.isin(est) & ev.tipo.isin(tipo) & ev.severidad.isin(sev) & (ev.minutos >= minm)]
    st.write(f"{len(f)} eventos de {len(ev)}")
    cnt = f.groupby(["estacion", "tipo"]).size().reset_index(name="eventos")
    cnt["estacion"] = cnt.estacion.astype(str)
    fig = go.Figure()
    TIPO_COL = {"falla de sensor": "#D55E00", "falla de comunicacion": "#999999", "problema de configuracion": "#E69F00",
                "evento fisico real (probable)": "#0072B2", "indeterminado": "#CC79A7"}
    for tp, g in cnt.groupby("tipo"):
        fig.add_bar(x=g.estacion, y=g.eventos, name=tp, marker_color=TIPO_COL.get(tp))
    fig.update_layout(barmode="stack", height=260, margin=dict(t=10), xaxis_title="Estacion", yaxis_title="eventos", xaxis_type="category")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(f.sort_values(["severidad", "minutos"], ascending=[True, False])[
        ["estacion", "inicio", "fin", "minutos", "variables", "tipo", "severidad", "reglas", "modelos", "calidad_entregada", "justificacion"]],
        width="stretch", hide_index=True)
    st.download_button("Descargar eventos filtrados (CSV)", f.to_csv(index=False).encode(), "eventos_filtrados.csv")
    st.caption("Importante: los 'eventos fisicos reales (probables)' se conservan: eliminarlos sesgaria las estadisticas de extremos y las alertas.")

# ------------------------------------------------------------------ F5 relaciones
with tabs[3]:
    M = malla()
    st.caption("Malla horaria en hora local (UTC-5). El piranometro viene en UTC y se desplazo −5 h SOLO para este analisis (ver Ayuda).")
    c = st.columns(3)
    ser = c[0].radio("Serie", ["bruta", "desestacionalizada (resta del ciclo diurno)", "primera diferencia"], horizontal=False)
    meth = c[1].radio("Coeficiente", ["pearson", "spearman"])
    if ser.startswith("bruta"):
        X = M
    elif ser.startswith("desest"):
        X = M.apply(lambda s: s - s.groupby(s.index.hour).transform("mean"))
    else:
        X = M.diff()
    cm = X.corr(method=meth)
    fig = go.Figure(go.Heatmap(z=cm.values, x=cm.columns, y=cm.index, zmin=-1, zmax=1, colorscale="RdBu_r",
                               text=np.round(cm.values, 2), texttemplate="%{text}"))
    fig.update_layout(height=430, margin=dict(t=30), title=f"Correlacion {meth} · serie {ser.split(' ')[0]} · desestacionalizada: {'SI' if not ser.startswith('bruta') and ser.startswith('desest') else ('diferenciada' if ser.startswith('primera') else 'NO')}")
    st.plotly_chart(fig, width="stretch")
    cc = csv("ccf.csv")
    pairs = cc[["a", "b"]].drop_duplicates().apply(lambda r: f"{r.a} → {r.b}", axis=1).tolist()
    pr = st.selectbox("Correlacion cruzada con rezagos (horas; lag>0: la 2ª serie responde despues)", pairs)
    a_, b_ = pr.split(" → ")
    fig = go.Figure()
    for kind, col in [("bruto", "#999999"), ("desestacionalizado", "#0072B2"), ("diferenciado", "#D55E00")]:
        g = cc[(cc.a == a_) & (cc.b == b_) & (cc.serie == kind) & (cc.metodo == meth)]
        fig.add_scatter(x=g.lag_h, y=g.r, mode="lines+markers", name=kind, line=dict(color=col))
    band = cc[(cc.a == a_) & (cc.b == b_)].banda95.iloc[0]
    fig.add_hrect(y0=-band, y1=band, fillcolor="rgba(0,0,0,0.08)", line_width=0)
    fig.update_layout(height=340, xaxis_title="rezago (h)", yaxis_title="r", margin=dict(t=10), yaxis_range=[-1, 1])
    st.plotly_chart(fig, width="stretch")
    st.caption("Banda gris: ±1.96/√n (optimista por la autocorrelacion). Si la correlacion 'bruta' cae mucho al desestacionalizar, "
               "era en buena parte un ciclo diurno compartido (correlacion espuria).")
    h = json.load(open(T / "hipotesis_lluvia.json"))
    st.markdown("**Hipotesis contrastada** — ¿un aguacero (≥2 mm/h) en la estacion 35 cambia la radiacion, temperatura o nivel de las estaciones 6004/367/803 en las horas siguientes? (permutacion con horas secas del mismo momento del dia)")
    st.dataframe(pd.DataFrame(h).T.drop(columns=[c for c in ["perfil"] if c in pd.DataFrame(h).T.columns]).round(3), width="stretch")

# ------------------------------------------------------------------ F6 ayuda
with tabs[4]:
    info = {}
    if (ROOT / "outputs" / "run_info.json").exists():
        info = json.load(open(ROOT / "outputs" / "run_info.json"))
    st.markdown(f"**Fuente**: extracciones reales de la red SIATA (4 estaciones, 1-dic-2025 a 30-abr-2026, frecuencia nominal 1 min), "
                f"entregadas para la evaluacion. **Actualizacion de este tablero**: {info.get('generado', 'desconocida')}.")
    st.warning("Limitaciones: (1) no hay diccionario oficial: unidades, codigos de calidad y zonas horarias son INFERIDOS; "
               "(2) el piranometro esta en UTC y las demas estaciones en hora local; (3) las coordenadas de las estaciones no se entregaron: "
               "no se calcula distancia entre ellas; (4) el periodo es de 5 meses: no permite estacionalidad anual; "
               "(5) la etiqueta `calidad` es una etiqueta debil; (6) el nivel se asume en cm.")
    st.subheader("Diccionario de variables")
    st.dataframe(csv("diccionario_variables.csv"), width="stretch", hide_index=True)
    st.subheader("Codigos de calidad inferidos")
    st.dataframe(csv("diccionario_codigos_calidad.csv"), width="stretch", hide_index=True)
    st.subheader("Esquema de banderas propuesto")
    st.dataframe(csv("diccionario_banderas_propuesto.csv"), width="stretch", hide_index=True)
    st.subheader("Que se construiria con mas tiempo")
    st.markdown("- Resolucion de 1 min bajo demanda (consultas a Parquet particionado) y mapa de la red con coordenadas.\n"
                "- Rosa de los vientos y curvas de persistencia de lluvia.\n- Mensajes de incertidumbre dentro de alertas.\n"
                "- Bandera por usuario (retroalimentacion) y autenticacion por rol.")
