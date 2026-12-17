"""Indicadores de calidad de la Pregunta 1.3 (fichas en parte1/02_indicadores.md), por estacion, variable y mes.

I1 Completitud temporal efectiva (dimension: completitud) = 100 * casillas utilizables / casillas esperadas,
   con guarda H_max (hueco consecutivo mas largo, min). "Utilizable" = hay dato, no es centinela y `calidad` in CALIDAD_OK.
I2 Conformidad con reglas de control (validez / exactitud sintactica) = 100 * (1 - observaciones presentes que violan
   una regla *grave* / observaciones presentes). Critico ademas si una regla de valor congelado dura > 60 min.
I3 Consistencia con referencia independiente (consistencia / credibilidad) = 100 * horas concordantes / horas comparables.
   Solo hay referencia para: p1 <-> p2 (pluviometros redundantes) y radiacion <-> modelo de cielo despejado/extraterrestre.
   Meteorologica y nivel NO tienen referencia independiente en los datos entregados: I3 = n/a (no se inventa).
"""
from __future__ import annotations
import numpy as np
import pandas as pd

CALIDAD_OK = (1,)   # supuesto parametrizable: calidad == 1 = "sin marca" (ver docs/diccionario_y_supuestos.md)

# Umbrales de la ficha 1.3 (verde = aceptable, amarillo = alerta, rojo = critico). Propuestas a calibrar.
THRESH = {
    "i1": {"verde": 95.0, "amarillo": 85.0, "hmax_verde": 30, "hmax_amarillo": 120},
    "i2": {"verde": 99.0, "amarillo": 95.0, "congelado_critico_min": 60},
    "i3": {"verde": 95.0, "amarillo": 85.0},
}


def sem_i1(comp: float, hmax: float) -> str:
    t = THRESH["i1"]
    if comp < t["amarillo"] or hmax > t["hmax_amarillo"]:
        return "rojo"
    return "verde" if (comp >= t["verde"] and hmax <= t["hmax_verde"]) else "amarillo"


def sem_i2(val: float, frozen_run: int = 0) -> str:
    t = THRESH["i2"]
    if val != val or val < t["amarillo"] or frozen_run > t["congelado_critico_min"]:
        return "rojo"
    return "verde" if val >= t["verde"] else "amarillo"


def sem_i3(val: float) -> str:
    if val != val:
        return "n/a"
    t = THRESH["i3"]
    return "verde" if val >= t["verde"] else ("amarillo" if val >= t["amarillo"] else "rojo")


def longest_run(flag: pd.Series) -> int:
    """Racha mas larga de True consecutivos."""
    f = flag.astype(bool)
    if not f.any():
        return 0
    grp = (f != f.shift()).cumsum()
    return int(f.groupby(grp).sum().max())


def longest_gap(present: pd.Series) -> int:
    return longest_run(~present)


# ---------------------------------------------------------------- I3: concordancia horaria con una referencia
def concordance_pairs(a: pd.Series, b: pd.Series, pulse: float = 0.254, rel: float = 0.10) -> pd.Series:
    """Horas concordantes (True/False) entre dos acumulados horarios redundantes; NaN si alguno falta.
    Tolerancia de la ficha: |a-b| <= max(1 pulsada, 10 % del acumulado)."""
    ok = a.notna() & b.notna()
    tol = np.maximum(pulse, rel * (a + b) / 2)
    c = ((a - b).abs() <= tol).astype(float)
    return c.where(ok)


def concordance_clear_sky(rad_h: pd.Series, et_h: pd.Series, elev_h: pd.Series) -> pd.Series:
    """Horas concordantes entre radiacion horaria observada y el modelo fisico: <= 1.2*ET + 5 y no ~0 con el sol alto."""
    ok = rad_h.notna()
    bad = (rad_h > 1.2 * et_h + 5.0) | ((rad_h <= 5.0) & (elev_h > 25))
    return (~bad).astype(float).where(ok)


def compute(has: pd.Series, usable: pd.Series, invalid: pd.Series, frozen: pd.Series | None = None,
            consistent_h: pd.Series | None = None) -> pd.DataFrame:
    """has: bool por minuto con dato; usable: has & calidad_ok; invalid: viola regla grave; frozen: regla de congelado;
    consistent_h: serie horaria 1.0/0.0/NaN de concordancia (None = sin referencia). Una fila por mes + 'total'."""
    frozen = frozen if frozen is not None else pd.Series(False, index=has.index)
    rows = []
    groups = [(str(k), idx) for k, idx in has.groupby(has.index.to_period("M")).groups.items()]
    groups.append(("total", has.index))
    for name, idx in groups:
        h, u = has.loc[idx], usable.loc[idx]
        comp = 100 * u.mean()
        gap = longest_gap(u)
        n = int(h.sum())
        val = 100 * (1 - (invalid.loc[idx] & h).sum() / n) if n else np.nan
        fr = longest_run(frozen.loc[idx] & h)
        if consistent_h is None:
            cons, ncomp = np.nan, 0
        else:
            c = consistent_h if name == "total" else consistent_h[consistent_h.index.to_period("M").astype(str) == name]
            c = c.dropna()
            cons, ncomp = (100 * c.mean() if len(c) else np.nan), len(c)
        rows.append({"periodo": name, "completitud": comp, "hueco_max_min": gap, "validez": val, "congelado_max_min": fr,
                     "consistencia": cons, "horas_comparables": ncomp,
                     "sem_completitud": sem_i1(comp, gap), "sem_validez": sem_i2(val, fr), "sem_consistencia": sem_i3(cons)})
    return pd.DataFrame(rows)
