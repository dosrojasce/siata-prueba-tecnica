"""B2: descomposicion STL, estacionariedad (ADF/KPSS) y autocorrelacion sobre series horarias."""
from __future__ import annotations
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import adfuller, kpss, acf, pacf
from statsmodels.stats.diagnostic import acorr_ljungbox

from .forecasting import fill_small_gaps


def prepare(y: pd.Series, max_gap: int = 6) -> pd.Series:
    """Interpola huecos horarios <= max_gap h y recorta extremos NaN (necesario para STL/ADF; las demas
    horas siguen siendo NaN y se descartan en el recorte). Documentado en B1."""
    z = fill_small_gaps(y, max_gap)
    return z.dropna()


def stl_decompose(y: pd.Series, period: int = 24, robust: bool = True) -> pd.DataFrame:
    z = y.interpolate(limit_direction="both")           # STL exige malla completa: solo para diagnostico, no para evaluar modelos
    r = STL(z, period=period, robust=robust).fit()
    out = pd.DataFrame({"y": z, "trend": r.trend, "seasonal": r.seasonal, "resid": r.resid})
    return out


def seasonal_strength(d: pd.DataFrame) -> dict:
    """Fuerza de tendencia y de estacionalidad (Hyndman): F = max(0, 1 - Var(R)/Var(R+componente))."""
    fs = max(0.0, 1 - d.resid.var() / (d.resid + d.seasonal).var())
    ft = max(0.0, 1 - d.resid.var() / (d.resid + d.trend).var())
    return {"fuerza_estacional": fs, "fuerza_tendencia": ft}


def stationarity(x: pd.Series) -> dict:
    x = x.dropna()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        adf = adfuller(x, autolag="AIC")
        kp = kpss(x, regression="c", nlags="auto")
    return {"adf_stat": adf[0], "adf_p": adf[1], "kpss_stat": kp[0], "kpss_p": kp[1],
            "conclusion": ("estacionaria" if adf[1] < 0.05 and kp[1] >= 0.05 else
                           "no estacionaria (raiz unitaria / tendencia)" if adf[1] >= 0.05 and kp[1] < 0.05 else
                           "ambigua (pruebas discrepan)")}


def diagnostics(y: pd.Series, name: str, period: int = 24) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    d = stl_decompose(y, period)
    rows = {"serie": name, "n_horas": int(y.notna().sum()), **seasonal_strength(d)}
    for tag, s in [("bruta", d.y), ("residuo_STL", d.resid), ("dif_24h", d.y.diff(period))]:
        st = stationarity(s)
        rows.update({f"{k}_{tag}": v for k, v in st.items()})
    lb = acorr_ljungbox(d.resid.dropna(), lags=[24], return_df=True)
    rows["ljungbox_p_residuo_lag24"] = float(lb.lb_pvalue.iloc[0])
    nl = 72
    ac = pd.DataFrame({"lag_h": np.arange(nl + 1),
                       "acf_bruta": acf(d.y, nlags=nl), "acf_residuo": acf(d.resid.dropna(), nlags=nl),
                       "pacf_residuo": pacf(d.resid.dropna(), nlags=nl)})
    ac["banda95"] = 1.96 / np.sqrt(len(d))
    ac.insert(0, "serie", name)
    return rows, ac, d
