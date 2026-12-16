"""Tarea C2 a C5: deteccion estadistica / ML, comparacion con reglas y con `calidad`, clasificacion de eventos."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from .datasets import DATASETS
from .qc import any_flag


def robust_z(x: pd.Series, window: int, min_periods: int | None = None, floor: float = 1e-6) -> pd.Series:
    """z robusto con mediana y MAD moviles (centrados). 1.4826 hace el MAD consistente con sigma normal."""
    med = x.rolling(window, center=True, min_periods=min_periods or window // 4).median()
    mad = (x - med).abs().rolling(window, center=True, min_periods=min_periods or window // 4).median()
    return (x - med) / (1.4826 * mad.clip(lower=floor))


def diurnal_residual(x: pd.Series, by_minutes: int = 10) -> pd.Series:
    """Residuo respecto a la mediana climatologica por hora del dia (+ minuto en bloques) estimada
    con todo el periodo. Es descomposicion robusta simple (sin dependencias del orden temporal)."""
    key = (x.index.hour * 60 + x.index.minute) // by_minutes
    clim = x.groupby(key).transform("median")
    return x - clim


def mad_residual_flags(x: pd.Series, thr: float = 8.0, window: int = 1441, local: int = 61, floor: float = 0.1) -> pd.Series:
    """Marca puntos cuyo residuo respecto a la mediana movil local (61 min) supera `thr` desviaciones robustas
    (MAD movil de 24 h del propio residuo). Detecta picos/saltos puntuales sin confundir el ciclo diurno ni el
    tiempo atmosferico lento con anomalias."""
    res = x - x.rolling(local, center=True, min_periods=local // 4).median()
    z = robust_z(res, window, min_periods=window // 4, floor=floor)   # floor: piso de escala (>= resolucion del sensor)
    return (z.abs() > thr).fillna(False)


def isolation_forest_flags(df: pd.DataFrame, cols: list[str], contamination: float = 0.005,
                           seed: int = 0) -> pd.Series:
    """Isolation Forest sobre valor, diferencia y desviacion local (rolling 15 min). Entrena con todo el
    periodo (deteccion retrospectiva; no es pronostico, no hay fuga que evitar)."""
    X = pd.DataFrame(index=df.index)
    for c in cols:
        s = df[c]
        X[c] = s
        X[c + "_d1"] = s.diff()
        X[c + "_sd15"] = s.rolling(15, min_periods=5).std()
        X[c + "_dev60"] = s - s.rolling(61, center=True, min_periods=20).median()
    ok = X.notna().all(axis=1)
    model = IsolationForest(n_estimators=150, contamination=contamination, random_state=seed, n_jobs=1)
    pred = pd.Series(False, index=df.index)
    pred.loc[ok] = model.fit_predict(X.loc[ok].values) == -1
    return pred


def level_regime_flags(x: pd.Series, window: int = 30, thr: float = 8.0) -> pd.Series:
    """Cambio de regimen: mediana movil (30 min) muy lejos de la mediana movil de +-6 h previa y posterior.
    Detecta mesetas sostenidas (sensor atascado/obstruido) que un detector puntual no ve."""
    short = x.rolling(window, center=True, min_periods=window // 2).median()
    base = x.rolling(721, center=True, min_periods=200).median()
    mad = (x - base).abs().rolling(1441, center=True, min_periods=300).median()
    z = (short - base) / (1.4826 * mad.clip(lower=0.2))
    return (z.abs() > thr).fillna(False)


def to_events(flag: pd.Series, max_gap: int = 5, min_len: int = 1) -> pd.DataFrame:
    """Agrupa minutos marcados en eventos (une los separados por <= max_gap minutos)."""
    idx = flag.index[flag.fillna(False).values]
    if len(idx) == 0:
        return pd.DataFrame(columns=["inicio", "fin", "minutos"])
    gap = pd.Series(idx).diff().dt.total_seconds().div(60).fillna(1e9)
    grp = (gap > max_gap + 1).cumsum()
    ev = pd.DataFrame({"t": idx, "g": grp.values}).groupby("g").agg(inicio=("t", "min"), fin=("t", "max"), n=("t", "size"))
    ev["minutos"] = ((ev.fin - ev.inicio).dt.total_seconds() / 60 + 1).astype(int)
    ev = ev.drop(columns="n")
    return ev[ev.minutos >= min_len].reset_index(drop=True)


def prf(pred: pd.Series, label: pd.Series) -> dict:
    """Precision, exhaustividad y F1 (por minuto) de `pred` contra `label` (etiqueta debil)."""
    pred, label = pred.fillna(False).astype(bool), label.fillna(False).astype(bool)
    tp = int((pred & label).sum()); fp = int((pred & ~label).sum()); fn = int((~pred & label).sum())
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f = 2 * p * r / (p + r) if p == p and r == r and p + r > 0 else float("nan")
    return {"tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r, "f1": f}


def event_prf(pred: pd.Series, label: pd.Series, tol_min: int = 5) -> dict:
    """Metrica por EVENTO: un evento etiquetado se 'detecta' si algun minuto marcado cae a <= tol_min de el;
    un evento predicho es 'correcto' si toca algun minuto etiquetado (con la misma tolerancia)."""
    ep, el = to_events(pred), to_events(label)
    def hit(a, b):
        if len(a) == 0:
            return 0
        n = 0
        for s, e in zip(a.inicio, a.fin):
            if ((b.fin >= s - pd.Timedelta(minutes=tol_min)) & (b.inicio <= e + pd.Timedelta(minutes=tol_min))).any():
                n += 1
        return n
    return {"eventos_pred": len(ep), "eventos_label": len(el),
            "precision_ev": hit(ep, el) / len(ep) if len(ep) else float("nan"),
            "recall_ev": hit(el, ep) / len(el) if len(el) else float("nan")}
