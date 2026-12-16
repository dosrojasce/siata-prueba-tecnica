"""Geometria solar simple (NOAA) para cielo despejado y estimacion del desfase horario."""
from __future__ import annotations
import numpy as np
import pandas as pd
from .datasets import LAT, LON

S0 = 1361.0


def solar_elevation_and_et(index_utc: pd.DatetimeIndex, lat=LAT, lon=LON):
    """Elevacion solar (grados) e irradiancia extraterrestre horizontal (W/m2) para marcas en UTC."""
    doy = index_utc.dayofyear.values
    hr = index_utc.hour.values + index_utc.minute.values / 60
    g = 2 * np.pi / 365 * (doy - 1 + (hr - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868*np.cos(g) - 0.032077*np.sin(g) - 0.014615*np.cos(2*g) - 0.040849*np.sin(2*g))
    decl = (0.006918 - 0.399912*np.cos(g) + 0.070257*np.sin(g) - 0.006758*np.cos(2*g)
            + 0.000907*np.sin(2*g) - 0.002697*np.cos(3*g) + 0.00148*np.sin(3*g))
    tst = hr*60 + eqt + 4*lon           # minutos, hora solar verdadera
    ha = np.deg2rad(tst/4 - 180)
    la = np.deg2rad(lat)
    cosz = np.sin(la)*np.sin(decl) + np.cos(la)*np.cos(decl)*np.cos(ha)
    elev = 90 - np.rad2deg(np.arccos(np.clip(cosz, -1, 1)))
    e0 = 1 + 0.033*np.cos(2*np.pi*doy/365)
    et = np.where(cosz > 0, S0*e0*cosz, 0.0)
    return pd.Series(elev, index=index_utc), pd.Series(et, index=index_utc)


def estimate_utc_offset(rad: pd.Series, candidates=range(-12, 13), thresh=20.0) -> dict:
    """Desfase h tal que (marca - h) es UTC y la radiacion medida es coherente con el sol sobre el horizonte.
    Metrica: fraccion de minutos con rad>thresh mientras el sol esta bajo el horizonte (menor = mejor)."""
    r = rad.dropna()
    r = r.iloc[::5]            # submuestreo para rapidez
    res = {}
    for h in candidates:
        idx = r.index - pd.Timedelta(hours=h)
        elev, _ = solar_elevation_and_et(idx)
        bright = r.values > thresh
        res[h] = float(((elev.values < -2) & bright).sum() / max(bright.sum(), 1))
    best = min(res, key=res.get)
    return {"best_offset_h": best, "score": res}
