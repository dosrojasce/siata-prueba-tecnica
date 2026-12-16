"""Tarea C1: reglas deterministas de control de calidad.

Cada regla devuelve una Serie booleana (True = el minuto viola la regla). Las reglas no eliminan datos:
solo marcan. Los parametros estan en el codigo para poder auditarlos y probarlos.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from .datasets import DATASETS
from .solar import solar_elevation_and_et


def rule_missing(present: pd.Series) -> pd.Series:
    return ~present


def rule_sentinel(s: pd.Series, sentinels=(-999.0,)) -> pd.Series:
    return s.isin(sentinels)


def rule_range(s: pd.Series, lo: float, hi: float) -> pd.Series:
    """Rango fisico. NaN no viola (lo cubre el faltante)."""
    return (s < lo) | (s > hi)


def rule_step(s: pd.Series, max_step: float, circular: bool = False) -> pd.Series:
    """Salto maximo entre minutos consecutivos presentes (solo si ambos estan a 1 minuto de distancia)."""
    d = s.diff().abs()
    if circular:
        d = np.minimum(d, 360 - d)
    adjacent = s.notna() & s.shift().notna()
    return (d > max_step) & adjacent


def rule_persistence(s: pd.Series, min_run: int, ignore_values=(), tol: float = 0.0) -> pd.Series:
    """Valor congelado: >= min_run minutos consecutivos con variacion <= tol. Marca TODA la racha.
    ignore_values: valores donde la constancia es normal (p.ej. 0 en lluvia, 0 de noche)."""
    x = s.copy()
    for v in ignore_values:
        x = x.mask(x == v)
    change = (x.diff().abs() > tol) | x.isna() | x.shift().isna()
    run_id = change.cumsum()
    size = x.groupby(run_id).transform("size")
    return (size >= min_run) & x.notna()


def rule_internal_coherence(df: pd.DataFrame, key: str) -> dict[str, pd.Series]:
    """Coherencia entre columnas de un mismo archivo."""
    out: dict[str, pd.Series] = {}
    if key == "met":
        out["vv_max<vv"] = df.vv_max < df.vv - 1e-9                        # la rafaga no puede ser menor que el promedio
        out["dv_con_calma"] = (df.vv == 0) & (df.dv != 0)                   # direccion informada con viento nulo
        out["h_t_saturada"] = (df.h >= 100) & (df.t < 0)
        out["lluvia_aislada"] = (df.p > 0) & (df.p.rolling(21, center=True, min_periods=1).sum() <= df.p + 1e-9)
    if key == "pluv":
        p1, p2 = df.p1.where(df.p1 >= 0), df.p2.where(df.p2 >= 0)
        # un pluviometro registra y el otro no en +-2 min (basculamiento aislado de un solo equipo)
        s1, s2 = p1.rolling(5, center=True, min_periods=1).sum(), p2.rolling(5, center=True, min_periods=1).sum()
        out["p1_solo"] = (p1 > 0) & (s2 == 0)
        out["p2_solo"] = (p2 > 0) & (s1 == 0)
    return out


def rule_solar_coherence(rad: pd.Series, index_utc: pd.DatetimeIndex) -> dict[str, pd.Series]:
    """Radiacion contra la geometria solar (timestamps del piranometro en UTC)."""
    elev, et = solar_elevation_and_et(index_utc)
    elev, et = elev.set_axis(rad.index), et.set_axis(rad.index)
    return {
        "rad_noche": (rad > 5) & (elev < -3),               # radiacion con el sol bajo el horizonte
        "rad_sobre_ET": rad > et * 1.05 + 5.0,               # supera la irradiancia extraterrestre (+5 %): fisicamente imposible
        "rad_cero_dia": (rad <= 0) & (elev > 25),           # 0 con el sol alto (sensor tapado/desconectado)
    }


def run_rules(df: pd.DataFrame, key: str) -> pd.DataFrame:
    """Aplica todas las reglas del dataset sobre el DataFrame regularizado (con columna `presente`).
    Devuelve DataFrame booleano con una columna por regla `variable:regla`."""
    ds = DATASETS[key]
    res: dict[str, pd.Series] = {"*:faltante": rule_missing(df["presente"])}
    for v in ds.variables:
        s = df[v.name]
        res[f"{v.name}:centinela"] = rule_sentinel(s, ds.sentinels)
        clean = s.where(~s.isin(ds.sentinels))
        res[f"{v.name}:rango"] = rule_range(clean, v.lo, v.hi)
        if v.max_step is not None:
            res[f"{v.name}:salto"] = rule_step(clean, v.max_step, v.kind == "circular")
        if v.kind in ("intermitente",):
            pass  # la lluvia constante en 0 es normal; la persistencia de lluvia >0 se revisa abajo
        elif v.kind == "circular":
            res[f"{v.name}:congelado"] = rule_persistence(clean, 30)
        else:
            minrun = {"h": 120, "t": 60, "pr": 60, "vv": 30, "vv_max": 30, "nivel": 60, "radiacion": 30}[v.name]
            ign = (0.0,) if v.name in ("radiacion", "vv", "vv_max") else ()
            res[f"{v.name}:congelado"] = rule_persistence(clean, minrun, ignore_values=ign)
    if key == "met":
        res["p:congelado"] = rule_persistence(df.p, 30, ignore_values=(0.0,))  # lluvia >0 identica por 30 min
    if key == "niv":
        res["nivel:bajo_cero"] = (df.nivel < 0).fillna(False)  # bajo la referencia: configuracion/cero del sensor
    for name, ser in rule_internal_coherence(df, key).items():
        res[f"*:{name}"] = ser.fillna(False)
    if key == "pir":
        for name, ser in rule_solar_coherence(df["radiacion"], df.index).items():
            res[f"radiacion:{name}"] = ser.fillna(False)
    return pd.DataFrame(res, index=df.index).fillna(False).astype(bool)


def any_flag(flags: pd.DataFrame, exclude=("*:faltante",)) -> pd.Series:
    cols = [c for c in flags.columns if c not in exclude]
    return flags[cols].any(axis=1)
