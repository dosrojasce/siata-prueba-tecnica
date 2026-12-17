"""Orquestacion reproducible: lee los CSV crudos (solo lectura) y escribe tablas, figuras y datos derivados en outputs/."""
from __future__ import annotations
import argparse, json, time
from pathlib import Path
import numpy as np
import pandas as pd

from . import timeseries as tsx
from . import profile as prof
from . import qc, anomalies as an, events as evt, forecasting as fc, relations as rel, indicators as ind
from .datasets import DATASETS, data_dir
from .io import load_raw, regularize, mask_sentinels
from . import dictionary as dic
from .solar import solar_elevation_and_et, estimate_utc_offset

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs"
KEYS = ["met", "niv", "pir", "pluv"]


def _w(df: pd.DataFrame, name: str, sub="tables", index=False):
    p = OUT / sub / name
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=index, float_format="%.5g")


def stage_profile(data):
    """Tarea A: perfilamiento, huecos, codigos de calidad, ciclos, tendencia."""
    idx_rows, var_tabs, gaps_all = [], [], []
    for k in KEYS:
        raw, reg = data[k]["raw"], data[k]["reg"]
        idx_rows.append({"dataset": k, "estacion": DATASETS[k].station, **prof.profile_index(raw)})
        v = prof.profile_variables(raw, k); v.insert(0, "dataset", k); var_tabs.append(v)
        g = prof.gaps_table(reg["presente"]); g.insert(0, "dataset", k); gaps_all.append(g)
        by = prof.gaps_by(reg["presente"])
        _w(by["hora"], f"huecos_por_hora_{k}.csv"); _w(by["mes"], f"huecos_por_mes_{k}.csv")
        _w(prof.quality_code_profile(reg, k), f"perfil_codigos_calidad_{k}.csv")
        _w(prof.diurnal_table(mask_sentinels(reg, k), k), f"ciclo_diurno_{k}.csv")
        _w(prof.weekly_table(mask_sentinels(reg, k), k), f"ciclo_semanal_{k}.csv")
        _w(prof.trend_table(mask_sentinels(reg, k), k), f"tendencia_{k}.csv")
    _w(dic.quality_code_dictionary(), "diccionario_codigos_calidad.csv"); _w(dic.variable_dictionary(), "diccionario_variables.csv")
    _w(pd.DataFrame(idx_rows), "perfil_indice.csv")
    _w(pd.concat(var_tabs), "perfil_variables.csv")
    _w(pd.concat(gaps_all), "huecos.csv")
    # direccion del viento (variable circular)
    m = mask_sentinels(data["met"]["reg"], "met")
    cs = pd.DataFrame([{"variable": c, **prof.circular_stats(m[c])} for c in ("dv", "dv_max")])
    _w(cs, "viento_estadistica_circular.csv")
    # offset horario del piranometro (geometria solar)
    off = estimate_utc_offset(data["pir"]["reg"].radiacion)
    sc = pd.DataFrame({"desfase_h": list(off["score"].keys()), "frac_radiacion_con_sol_bajo_horizonte": list(off["score"].values())})
    _w(sc, "desfase_piranometro.csv")
    return off


def _consistency_series(k, m) -> dict:
    """I3: concordancia horaria (1/0/NaN) con una referencia independiente, por variable. Solo p1<->p2 y radiacion<->modelo fisico."""
    if k == "pluv":
        h1, h2 = fc.to_hourly(m.p1, "sum", min_valid=30), fc.to_hourly(m.p2, "sum", min_valid=30)
        c = ind.concordance_pairs(h1, h2)
        return {"p1": c, "p2": c}
    if k == "pir":
        elev, et = solar_elevation_and_et(m.index)       # el piranometro viene en UTC: se evalua con su propio indice
        rad_h = fc.to_hourly(m.radiacion, "mean", min_valid=45)
        et_h = et.set_axis(m.index).resample("h").mean().reindex(rad_h.index)
        el_h = elev.set_axis(m.index).resample("h").mean().reindex(rad_h.index)
        return {"radiacion": ind.concordance_clear_sky(rad_h, et_h, el_h)}
    return {}


def stage_quality(data):
    """Tarea C: reglas, metodos estadisticos, comparacion con `calidad`, eventos, banderas e indicadores."""
    comp_rows, code_rows, ev_all, ind_all = [], [], [], []
    rain_ctx = None
    pl = mask_sentinels(data["pluv"]["reg"], "pluv")
    hr = fc.to_hourly(pl.p1, "sum", min_valid=30)
    rain_ctx = (hr.rolling(4, center=True, min_periods=1).max() >= 2.0).reindex(pl.index, method="ffill").fillna(False)
    for k in KEYS:
        reg = data[k]["reg"]
        m = mask_sentinels(reg, k)
        flags = qc.run_rules(reg, k)
        hard = qc.hard_flags(flags).any(axis=1)
        stat = {}
        if k == "met":
            stat["MAD_t"] = an.mad_residual_flags(m.t, 8.0, floor=0.1)
            stat["MAD_h"] = an.mad_residual_flags(m.h, 8.0, floor=0.7)
            stat["MAD_pr"] = an.mad_residual_flags(m.pr, 8.0, floor=0.1)
            stat["MAD_vv"] = an.mad_residual_flags(m.vv, 10.0, floor=0.15)
            stat["IsolationForest"] = an.isolation_forest_flags(m, ["t", "h", "pr", "vv"], 0.002)
        elif k == "niv":
            stat["regimen_nivel"] = an.level_regime_flags(m.nivel)
            stat["MAD_nivel"] = an.robust_z(m.nivel, 61, floor=0.2).abs().gt(10).fillna(False)
            stat["IsolationForest"] = an.isolation_forest_flags(m, ["nivel"], 0.01)
        elif k == "pir":
            elev, et = solar_elevation_and_et(m.index)
            kt = (m.radiacion / et.set_axis(m.index).where(et.set_axis(m.index) > 50)).clip(upper=2)
            kt_day = kt.where(elev.set_axis(m.index) > 10)
            stat["MAD_kt"] = (an.robust_z(kt_day, 61, floor=0.03).abs() > 12).fillna(False)
            X = pd.DataFrame({"radiacion": m.radiacion, "kt": kt.fillna(0)})
            stat["IsolationForest"] = an.isolation_forest_flags(X, ["radiacion", "kt"], 0.003)
        elif k == "pluv":
            p1, p2 = m.p1, m.p2
            s1, s2 = p1.rolling(60, min_periods=30).sum(), p2.rolling(60, min_periods=30).sum()
            d = (s1 - s2)
            stat["dif_acumulado_60min"] = (d.abs() > 3 * 0.254 + 0.15 * (s1 + s2) / 2).fillna(False)
            X = pd.DataFrame({"p1": p1, "p2": p2, "s1": s1, "s2": s2}).fillna(0)
            stat["IsolationForest"] = an.isolation_forest_flags(X, ["p1", "p2"], 0.001)
        stat_any = pd.concat(stat.values(), axis=1).any(axis=1)
        pres = reg["presente"]
        label = (reg["calidad"].fillna(1).astype(int) != 1) & pres        # etiqueta debil: calidad != 1
        for nm, pred in [("reglas_graves", hard & pres), ("reglas_todas(+advertencias)", flags.drop(columns="*:faltante").any(axis=1) & pres),
                         ("estadistico/ML", stat_any & pres), ("reglas_graves_o_estadistico", (hard | stat_any) & pres)]:
            r = an.prf(pred, label); r.update(an.event_prf(pred, label)); r.update({"dataset": k, "metodo": nm,
                       "minutos_marcados": int(pred.sum()), "minutos_etiqueta_debil": int(label.sum())})
            comp_rows.append(r)
        for nm, s in stat.items():
            r = an.prf(s & pres, label); r.update({"dataset": k, "metodo": nm, "minutos_marcados": int((s & pres).sum()), "minutos_etiqueta_debil": int(label.sum())})
            comp_rows.append(r)
        # acuerdo entre enfoques
        both = int((hard & stat_any & pres).sum()); only_r = int((hard & ~stat_any & pres).sum()); only_s = int((~hard & stat_any & pres).sum())
        comp_rows.append({"dataset": k, "metodo": "acuerdo reglas graves vs estadistico", "tp": both, "fp": only_s, "fn": only_r})
        # recall por codigo de calidad
        cal = reg["calidad"]
        for c in sorted(cal.dropna().unique()):
            sel = (cal == c) & pres
            code_rows.append({"dataset": k, "calidad": int(c), "n": int(sel.sum()),
                              "%marcado_reglas_graves": 100 * hard[sel].mean(), "%marcado_todas_reglas": 100 * flags.drop(columns="*:faltante").any(axis=1)[sel].mean(),
                              "%marcado_estadistico": 100 * stat_any[sel].mean(),
                              "%marcado_cualquiera": 100 * (flags.drop(columns="*:faltante").any(axis=1) | stat_any)[sel].mean()})
        # eventos
        flags_ev = flags.copy()
        ev = evt.build_events(k, flags_ev, stat, rain_ctx=rain_ctx, label_code=cal.where(pres))
        ev.insert(0, "estacion", DATASETS[k].station)
        ev_all.append(ev)
        # indicadores por variable (fichas de la Pregunta 1.3)
        cons_h = _consistency_series(k, m)
        for v in DATASETS[k].varnames:
            has = pres & m[v].notna()
            usable = has & reg["calidad"].isin(ind.CALIDAD_OK)
            inv_cols = [c for c in qc.hard_flags(flags).columns if c.startswith(v + ":") or c.startswith("*:")]
            inv = flags[inv_cols].any(axis=1) if inv_cols else pd.Series(False, index=reg.index)
            fz = flags[f"{v}:congelado"] if f"{v}:congelado" in flags.columns else None
            t = ind.compute(has, usable, inv, fz, cons_h.get(v)); t.insert(0, "variable", v); t.insert(0, "estacion", DATASETS[k].station); t.insert(0, "dataset", k)
            ind_all.append(t)
        # bandera propuesta por minuto (para el dashboard) y serie derivada de 10 min
        flag = qc.assign_flag(flags, stat_any)
        data[k]["flags"], data[k]["stat"], data[k]["flag"], data[k]["events"] = flags, stat, flag, ev
        _derived_series(k, reg, m, flags, hard, stat_any, flag)
    _w(pd.DataFrame(comp_rows), "comparacion_enfoques.csv")
    _w(pd.DataFrame(code_rows), "deteccion_por_codigo_calidad.csv")
    ev_df = pd.concat(ev_all, ignore_index=True)
    _w(ev_df, "eventos_anomalos.csv")
    _w(pd.concat(ind_all), "indicadores_calidad.csv")
    _w(qc.flag_dictionary(), "diccionario_banderas_propuesto.csv")


def _derived_series(k, reg, m, flags, hard, stat_any, flag):
    """Serie de 10 min para el dashboard (agregados; NO son los CSV originales)."""
    ds = DATASETS[k]
    g = lambda s: s.resample("10min")
    cols = {}
    for v in ds.variables:
        x = m[v.name]
        if v.kind == "intermitente":
            cols[v.name] = g(x).sum(min_count=1)
        elif v.kind == "circular":
            a = np.deg2rad(x)
            sn, cs = g(np.sin(a)).mean(), g(np.cos(a)).mean()
            cols[v.name] = np.rad2deg(np.arctan2(sn, cs)) % 360     # media circular, no aritmetica
        else:
            cols[v.name] = g(x).mean(); cols[v.name + "_min"] = g(x).min(); cols[v.name + "_max"] = g(x).max()
    out = pd.DataFrame(cols)
    out["pct_faltante"] = 100 * g(~reg["presente"]).mean()
    out["flag_max"] = g(flag).max()
    out["pct_regla_grave"] = 100 * g(hard).mean()
    out["pct_estadistico"] = 100 * g(stat_any).mean()
    out["calidad_prov_max"] = g(reg["calidad"]).max()
    p = OUT / "derived" / f"serie_10min_{k}.parquet"
    p.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(p)


def hourly_target(data, k):
    ds = DATASETS[k]
    m = mask_sentinels(data[k]["reg"], k)
    hard = qc.hard_flags(data[k]["flags"]).any(axis=1)
    x = m[ds.primary].where(~hard)          # se excluyen minutos con error grave; los extremos reales NO se eliminan
    how = "sum" if ds.var(ds.primary).kind == "intermitente" else "mean"
    return fc.to_hourly(x, how, min_valid=45 if how == "mean" else 30), how


def stage_timeseries(data):
    """B2: STL, estacionariedad y autocorrelacion de la serie horaria elegida por estacion."""
    rows, acs = [], []
    for k in KEYS:
        y, how = hourly_target(data, k)
        r, ac, d = tsx.diagnostics(y, f"{k}:{DATASETS[k].primary}")
        rows.append(r); acs.append(ac)
        d.to_parquet(OUT / "derived" / f"stl_{k}.parquet")
    _w(pd.DataFrame(rows), "ts_diagnosticos.csv"); _w(pd.concat(acs), "acf_pacf.csv")


def stage_forecast(data, step_days=3, models_fast=False):
    """Tarea B: pronostico horario a 24 h con validacion de origen movil."""
    summ, byh = [], []
    for k in KEYS:
        y, how = hourly_target(data, k)
        inter = DATASETS[k].var(DATASETS[k].primary).kind == "intermitente"
        t0 = time.time()
        f = fc.rolling_origin(y, intermittent=inter, step_days=step_days)
        f.to_parquet(OUT / "derived" / f"pronostico_{k}.parquet")
        s = fc.summarize(f, y, inter); s.insert(0, "variable", DATASETS[k].primary); s.insert(0, "dataset", k)
        summ.append(s)
        b = fc.by_horizon(f); b.insert(0, "dataset", k); byh.append(b)
        # serie horaria usada
        y.rename(DATASETS[k].primary).to_frame().to_parquet(OUT / "derived" / f"serie_horaria_{k}.parquet")
        print(f"[forecast] {k}: {f.origen.nunique()} origenes, {time.time()-t0:.0f}s", flush=True)
    _w(pd.concat(summ), "pronostico_metricas.csv")
    _w(pd.concat(byh), "pronostico_por_horizonte.csv")


def stage_calibration():
    """B5: calibracion conforme secuencial de los intervalos 80 % (lee los pronosticos ya generados)."""
    rows = []
    for k in KEYS:
        if DATASETS[k].var(DATASETS[k].primary).kind == "intermitente":
            continue   # lluvia: la distribucion tiene masa en 0; los cuantiles q10-q90 no son un intervalo util
        f = pd.read_parquet(OUT / "derived" / f"pronostico_{k}.parquet")
        r = fc.coverage_report(fc.conformal_cqr(f))
        if len(r):
            r.insert(0, "variable", DATASETS[k].primary); r.insert(0, "dataset", k); rows.append(r)
    if rows:
        _w(pd.concat(rows), "pronostico_calibracion.csv")


def stage_relations(data):
    """Tarea D."""
    # --- D1 intra-dataset
    m = mask_sentinels(data["met"]["reg"], "met")
    hard = qc.hard_flags(data["met"]["flags"]).any(axis=1)
    m = m.where(~hard)
    w = rel.wind_components(m.vv, m.dv)
    met_h = pd.concat([m[["h", "t", "pr", "vv", "vv_max"]].resample("h").mean(), m.p.resample("h").sum(min_count=30), w.resample("h").mean()], axis=1)
    pairs = [("t", "h"), ("t", "pr"), ("vv", "vv_max"), ("t", "vv"), ("h", "vv"), ("pr", "t"), ("p", "h"), ("u", "v")]
    _w(rel.pair_table(met_h, pairs), "relaciones_met.csv")
    _w(met_h.corr().reset_index(names="var"), "matriz_pearson_met_horaria.csv")
    _w(met_h.corr(method="spearman").reset_index(names="var"), "matriz_spearman_met_horaria.csv")
    ds_met = met_h.apply(rel.deseasonalize)
    _w(ds_met.corr().reset_index(names="var"), "matriz_pearson_met_desest.csv")
    pl = mask_sentinels(data["pluv"]["reg"], "pluv")
    plh = pd.concat([pl.p1.resample("h").sum(min_count=30), pl.p2.resample("h").sum(min_count=30)], axis=1)
    _w(rel.pair_table(plh.rename(columns={"p1": "p1", "p2": "p2"}), [("p1", "p2")]), "relaciones_pluv.csv")
    # --- D2 inter-dataset, malla horaria local (UTC-5). El piranometro viene en UTC => se desplaza -5 h
    pir = mask_sentinels(data["pir"]["reg"], "pir")
    pirh = pir.radiacion.where(~qc.hard_flags(data["pir"]["flags"]).any(axis=1)).resample("h").mean()
    pirh_local = pirh.copy(); pirh_local.index = pirh_local.index + rel.PIR_TO_LOCAL
    niv = mask_sentinels(data["niv"]["reg"], "niv")
    nivh = niv.nivel.where(~qc.hard_flags(data["niv"]["flags"]).any(axis=1)).resample("h").mean()
    frame_local = pd.concat({"radiacion": pirh_local, "t": met_h.t, "h": met_h.h, "vv": met_h.vv, "p_met": met_h.p,
                             "p_pluv": plh.p1, "nivel": nivh}, axis=1)
    frame_naive = frame_local.copy(); frame_naive["radiacion"] = pirh          # SIN corregir el desfase (error tipico)
    pairs2 = [("radiacion", "t"), ("radiacion", "h"), ("t", "h"), ("p_met", "p_pluv"), ("p_pluv", "nivel"), ("radiacion", "nivel"), ("vv", "t")]
    _w(rel.pair_table(frame_local, pairs2), "relaciones_entre_estaciones.csv")
    _w(rel.pair_table(frame_naive, [("radiacion", "t"), ("radiacion", "h")]), "relaciones_radiacion_sin_corregir_desfase.csv")
    # CCF
    rows = []
    for a, b in [("radiacion", "t"), ("p_pluv", "nivel"), ("p_pluv", "p_met"), ("radiacion", "h")]:
        for kind, fa, fb in [("bruto", frame_local[a], frame_local[b]),
                             ("desestacionalizado", rel.deseasonalize(frame_local[a]), rel.deseasonalize(frame_local[b])),
                             ("diferenciado", frame_local[a].diff(), frame_local[b].diff())]:
            for meth in ("pearson", "spearman"):
                c = rel.ccf(fa, fb, 12, meth); c["a"], c["b"], c["serie"], c["metodo"] = a, b, kind, meth
                c["banda95"] = rel.ccf_significance(int(c.n.max())); rows.append(c)
    _w(pd.concat(rows), "ccf.csv")
    # D5: hipotesis (a) aguaceros -> menor temperatura y radiacion (balance de energia); (b) aguaceros -> alza del nivel
    summ, profs = {}, []
    for nm, ser, w in [("radiacion", frame_local["radiacion"], 1), ("temperatura", frame_local["t"], 2), ("nivel", frame_local["nivel"], 3)]:
        r = rel.rain_onset_composite(plh.p1, rel.deseasonalize(ser), thr=2.0, window=w, two_sided=True)
        summ[nm] = {k: v for k, v in r.items() if k not in ("perfil", "eventos")}
        if "perfil" in r:
            pf = r["perfil"].copy(); pf["variable"] = nm; profs.append(pf)
    json.dump(summ, open(OUT / "tables" / "hipotesis_lluvia.json", "w"), indent=2)
    if profs:
        _w(pd.concat(profs), "hipotesis_lluvia_perfil.csv")
    frame_local.to_parquet(OUT / "derived" / "malla_horaria_local.parquet")
    return summ


def load_all(base=None):
    data = {}
    for k in KEYS:
        raw = load_raw(k, base)
        data[k] = {"raw": raw, "reg": regularize(raw, k)}
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description="Ejecuta el analisis completo de la Parte 2")
    ap.add_argument("--data-dir", default=None, help="carpeta con los CSV crudos (por defecto SIATA_DATA_DIR o ./data)")
    ap.add_argument("--stages", default="profile,quality,relations,timeseries,forecast")
    ap.add_argument("--step-days", type=int, default=3)
    a = ap.parse_args(argv)
    base = Path(a.data_dir) if a.data_dir else data_dir()
    stages = a.stages.split(",")
    t0 = time.time()
    data = load_all(base)
    print(f"[load] {time.time()-t0:.0f}s", flush=True)
    if "profile" in stages: stage_profile(data); print("[profile] ok", flush=True)
    if any(s in stages for s in ("quality", "relations", "forecast", "timeseries")): stage_quality(data); print("[quality] ok", flush=True)
    if "relations" in stages: print("[relations]", stage_relations(data), flush=True)
    if "timeseries" in stages: stage_timeseries(data); print("[timeseries] ok", flush=True)
    if "forecast" in stages: stage_forecast(data, a.step_days)
    if "calibration" in stages or "forecast" in stages: stage_calibration()
    meta = {"generado": pd.Timestamp.now(tz="UTC").isoformat(), "stages": stages}
    (OUT / "run_info.json").write_text(json.dumps(meta, indent=2))
    print(f"[done] {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
