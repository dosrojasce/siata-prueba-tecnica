"""Indicadores de calidad (Pregunta 1.3) calculados por estacion, variable y mes, con semaforo.

I1 Completitud (dimension: completitud)      = 100 * minutos con dato / minutos esperados.
I2 Validez   (dimension: validez/exactitud)   = 100 * minutos con dato que NO violan reglas deterministas graves.
I3 Continuidad (dimension: oportunidad/disponibilidad) = hueco consecutivo mas largo (min) y su semaforo.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

# Umbrales (semaforo): verde = aceptable, amarillo = alerta, rojo = critico. Justificacion en docs/indicadores.md
THRESH = {
    "completitud": {"verde": 98.0, "amarillo": 90.0},   # >= verde; >= amarillo; si no rojo
    "validez": {"verde": 98.0, "amarillo": 90.0},
    "continuidad": {"verde": 15, "amarillo": 60},        # hueco max (min): <= verde; <= amarillo; si no rojo (menor es mejor)
}


def traffic_light(value: float, name: str) -> str:
    t = THRESH[name]
    if name == "continuidad":
        return "verde" if value <= t["verde"] else ("amarillo" if value <= t["amarillo"] else "rojo")
    return "verde" if value >= t["verde"] else ("amarillo" if value >= t["amarillo"] else "rojo")


def longest_gap(present: pd.Series) -> int:
    miss = ~present
    if not miss.any():
        return 0
    grp = (miss != miss.shift()).cumsum()
    return int(miss.groupby(grp).sum().max())


def compute(present: pd.Series, invalid: pd.Series, freq: str = "ME") -> pd.DataFrame:
    """present: bool por minuto (hay registro); invalid: bool por minuto (viola reglas graves).
    Devuelve una fila por periodo (mes) + fila 'total'."""
    rows = []
    groups = list(present.groupby(present.index.to_period("M")))
    groups.append(("total", present))
    for name, p in groups:
        inv = invalid.loc[p.index]
        comp = 100 * p.mean()
        n_present = int(p.sum())
        val = 100 * (1 - (inv & p).sum() / n_present) if n_present else np.nan
        gap = longest_gap(p)
        rows.append({"periodo": str(name), "completitud": comp, "validez": val, "hueco_max_min": gap,
                     "sem_completitud": traffic_light(comp, "completitud"),
                     "sem_validez": traffic_light(val, "validez") if val == val else "rojo",
                     "sem_continuidad": traffic_light(gap, "continuidad")})
    return pd.DataFrame(rows)
