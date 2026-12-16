"""Tarea D: correlaciones intra e inter conjuntos, desestacionalizacion, correlacion cruzada e hipotesis."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.feature_selection import mutual_info_regression

PIR_TO_LOCAL = pd.Timedelta(hours=-5)   # el piranometro esta en UTC; se lleva a hora local (UTC-5) solo en el analisis


def wind_components(vv: pd.Series, dv: pd.Series) -> pd.DataFrame:
    """Componentes (u: este, v: norte) a partir de velocidad y direccion meteorologica (de donde viene).
    La direccion es circular: no se promedia ni se correlaciona directamente en grados."""
    a = np.deg2rad(dv)
    return pd.DataFrame({"u": -vv * np.sin(a), "v": -vv * np.cos(a)}, index=vv.index)


def deseasonalize(x: pd.Series) -> pd.Series:
    """Resta la media por hora del dia (ciclo diurno compartido). Para series horarias."""
    return x - x.groupby(x.index.hour).transform("mean")


def difference(x: pd.Series) -> pd.Series:
    return x.diff()


def corr_matrix(df: pd.DataFrame, method: str = "pearson", min_periods: int = 100) -> pd.DataFrame:
    return df.corr(method=method, min_periods=min_periods)


def ccf(x: pd.Series, y: pd.Series, max_lag: int = 12, method: str = "pearson") -> pd.DataFrame:
    """corr(x_t, y_{t+k}) para k en [-max_lag, max_lag] (horas). k>0: y responde DESPUES que x."""
    rows = []
    for k in range(-max_lag, max_lag + 1):
        d = pd.concat([x, y.shift(-k)], axis=1).dropna()
        if len(d) < 50:
            rows.append((k, np.nan, len(d))); continue
        r = d.iloc[:, 0].corr(d.iloc[:, 1], method=method)
        rows.append((k, r, len(d)))
    return pd.DataFrame(rows, columns=["lag_h", "r", "n"])


def ccf_significance(n: int) -> float:
    """Banda aproximada 95 % bajo H0 de no correlacion (1.96/sqrt(n)); optimista con autocorrelacion."""
    return 1.96 / np.sqrt(max(n, 1))


def mi(a: pd.Series, b: pd.Series, seed: int = 0) -> float:
    d = pd.concat([a, b], axis=1).dropna()
    if len(d) < 100:
        return float("nan")
    return float(mutual_info_regression(d.iloc[:, [0]].values, d.iloc[:, 1].values, random_state=seed, n_neighbors=5)[0])


def pair_table(frame: pd.DataFrame, pairs, desea: bool = True) -> pd.DataFrame:
    """Para cada par: Pearson, Spearman, MI en bruto, desestacionalizado y diferenciado."""
    rows = []
    for a, b in pairs:
        raw = frame[[a, b]].dropna()
        ds = pd.concat([deseasonalize(frame[a]), deseasonalize(frame[b])], axis=1).dropna()
        df_ = pd.concat([difference(frame[a]), difference(frame[b])], axis=1).dropna()
        rows.append({
            "a": a, "b": b, "n": len(raw),
            "pearson_bruto": raw[a].corr(raw[b]), "spearman_bruto": raw[a].corr(raw[b], method="spearman"),
            "MI_bruto": mi(raw[a], raw[b]),
            "pearson_desest": ds.iloc[:, 0].corr(ds.iloc[:, 1]), "spearman_desest": ds.iloc[:, 0].corr(ds.iloc[:, 1], method="spearman"),
            "MI_desest": mi(ds.iloc[:, 0], ds.iloc[:, 1]),
            "pearson_dif": df_.iloc[:, 0].corr(df_.iloc[:, 1]), "spearman_dif": df_.iloc[:, 0].corr(df_.iloc[:, 1], method="spearman"),
        })
    return pd.DataFrame(rows)


def rain_onset_composite(rain_h: pd.Series, level_h: pd.Series, thr: float = 2.0, window: int = 6,
                         n_perm: int = 2000, seed: int = 0, min_sep: int = 6, two_sided: bool = False) -> dict:
    """D5. Hipotesis: un aguacero (lluvia horaria >= thr mm en la estacion 35) eleva el nivel en la estacion 803
    en las horas siguientes. Estadistico: cambio medio del nivel entre la hora del aguacero y +window horas.
    Referencia: mismas horas del dia elegidas al azar entre horas sin lluvia (permutacion que respeta el ciclo diurno)."""
    lv = level_h
    d = (lv.shift(-window) - lv)
    onset = rain_h[(rain_h >= thr)].index
    # evitar eventos solapados: separar >= min_sep horas
    ev, last = [], None
    for t in onset:
        if last is None or (t - last) >= pd.Timedelta(hours=min_sep):
            ev.append(t); last = t
    ev = pd.Index(ev)
    obs = d.reindex(ev).dropna()
    if len(obs) < 3:
        return {"n_eventos": len(obs)}
    dry = rain_h[(rain_h == 0)].index
    dry = dry[dry.isin(d.dropna().index)]
    hour_groups = {h: dry[dry.hour == h] for h in range(24)}
    rng = np.random.default_rng(seed)
    sims = np.empty(n_perm)
    for b in range(n_perm):
        pick = [rng.choice(hour_groups[t.hour].values) for t in obs.index]
        sims[b] = d.reindex(pd.DatetimeIndex(pick)).mean()
    obs_mean = float(obs.mean())
    if two_sided:
        p = float((np.sum(np.abs(sims - sims.mean()) >= abs(obs_mean - sims.mean())) + 1) / (n_perm + 1))
    else:
        p = float((np.sum(sims >= obs_mean) + 1) / (n_perm + 1))
    # perfil compuesto (anomalia de nivel respecto al instante del evento)
    prof = []
    for k in range(-3, window + 7):
        v = (lv.shift(-k).reindex(ev) - lv.reindex(ev)).dropna()
        prof.append((k, float(v.median()), float(v.quantile(.25)), float(v.quantile(.75)), len(v)))
    return {"n_eventos": len(obs), "cambio_medio_obs": obs_mean, "cambio_medio_ref": float(sims.mean()),
            "p_valor_perm": p, "perfil": pd.DataFrame(prof, columns=["lag_h", "mediana", "q25", "q75", "n"]),
            "eventos": ev}
