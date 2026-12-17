"""Tarea B: preprocesamiento horario, modelos comparables y validacion de origen movil sin fuga.

Diseno anti-fuga (ver tests/test_forecasting.py):
  * En cada origen i solo se usan observaciones con indice <= i para entrenar (los objetivos de entrenamiento
    cumplen j + h <= i) y las covariables de cada fila j solo dependen de y[<= j].
  * Los umbrales/escalas (MASE, climatologia, residuos para intervalos) se calculan SOLO con el tramo de entrenamiento.
  * La evaluacion se hace unicamente con valores posteriores al origen.
"""
from __future__ import annotations
import warnings
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, HistGradientBoostingClassifier

H = 24                 # horizonte de pronostico (horas)
QUANTILES = (0.1, 0.5, 0.9)


# ---------------------------------------------------------------- preprocesamiento
def to_hourly(x: pd.Series, how: str, min_valid: int = 45) -> pd.Series:
    """Agrega de 1 min a 1 h. `how`: 'mean' o 'sum'. Exige >= min_valid minutos validos por hora (si no, NaN).
    Para lluvia (sum) la hora con datos insuficientes queda NaN en lugar de 0 (no se inventa 'seco')."""
    g = x.resample("h")
    n = g.count()
    agg = g.sum(min_count=1) if how == "sum" else g.mean()
    # sum: se escala a 60 min solo si hay >= min_valid; no se extrapola, se descarta
    return agg.where(n >= min_valid)


def fill_small_gaps(y: pd.Series, max_gap: int = 3) -> pd.Series:
    """Interpolacion lineal de huecos <= max_gap horas (solo para modelos que no admiten NaN)."""
    return y.interpolate(limit=max_gap, limit_area="inside")


# ---------------------------------------------------------------- metricas
def mae(a, f): return float(np.nanmean(np.abs(np.asarray(a) - np.asarray(f))))
def rmse(a, f): return float(np.sqrt(np.nanmean((np.asarray(a) - np.asarray(f)) ** 2)))


def mase(actual, forecast, train: pd.Series, m: int = 24) -> float:
    """MASE (Hyndman & Koehler 2006): MAE / MAE in-sample del pronostico ingenuo estacional de periodo m,
    calculado SOLO con el entrenamiento."""
    tr = train.dropna()
    d = (train - train.shift(m)).abs().dropna()
    scale = d.mean() if len(d) else np.nan
    if not scale or scale != scale or scale < 1e-9:
        return float("nan")
    return mae(actual, forecast) / float(scale)


def pinball(y, q, tau):
    y, q = np.asarray(y, float), np.asarray(q, float)
    d = y - q
    return float(np.nanmean(np.maximum(tau * d, (tau - 1) * d)))


# ---------------------------------------------------------------- caracteristicas
def build_features(y: pd.Series) -> pd.DataFrame:
    """Covariables por tiempo base j: solo usan y[<= j]."""
    F = pd.DataFrame(index=y.index)
    for L in (0, 1, 2, 3, 6, 12, 23, 24, 47, 48):
        F[f"lag{L}"] = y.shift(L)
    F["rm6"] = y.rolling(6, min_periods=3).mean()
    F["rm24"] = y.rolling(24, min_periods=12).mean()
    F["rs24"] = y.rolling(24, min_periods=12).std()
    F["hour"] = y.index.hour
    return F


def stack_horizons(y: pd.Series, F: pd.DataFrame, H: int = H):
    """Matriz apilada (j, h): X = F_j + [h, hora objetivo, y[j+h-24], y[j+h-48], dow objetivo]; target = y[j+h]."""
    n = len(y)
    yv = y.values
    blocks, tgt, jj, hh = [], [], [], []
    base = F.values
    for h in range(1, H + 1):
        j = np.arange(0, n - h)
        last_day = np.full(len(j), np.nan); two_day = np.full(len(j), np.nan)
        k = j + h - 24; okk = k >= 0; last_day[okk] = yv[k[okk]]
        k = j + h - 48; okk = k >= 0; two_day[okk] = yv[k[okk]]
        tt = y.index[j + h]
        X = np.column_stack([base[j], np.full(len(j), h), tt.hour.values, tt.dayofweek.values, last_day, two_day])
        blocks.append(X); tgt.append(yv[j + h]); jj.append(j); hh.append(np.full(len(j), h))
    cols = list(F.columns) + ["h", "hora_obj", "dow_obj", "y_d1", "y_d2"]
    return np.vstack(blocks), np.concatenate(tgt), np.concatenate(jj), np.concatenate(hh), cols


# ---------------------------------------------------------------- modelos
def seasonal_naive(train: pd.Series, H: int = H, m: int = 24):
    """Pronostico: valor de hace m horas (ultimo ciclo observado). Intervalo: cuantiles empiricos de los errores
    in-sample del propio ingenuo, por hora del dia."""
    last = train.iloc[-m:].values
    point = np.array([last[(h - 1) % m] for h in range(1, H + 1)])
    err = (train - train.shift(m)).dropna()
    qs = {}
    for tau in QUANTILES:
        qs[tau] = point + float(np.quantile(err, tau))
    return point, qs


def persistence(train: pd.Series, H: int = H):
    return np.full(H, train.dropna().iloc[-1])


def ets_forecast(train: pd.Series, H: int = H, window_days: int = 45):
    """ETS aditivo con tendencia amortiguada y estacionalidad diaria (statsmodels ETSModel).
    Se ajusta a los ultimos `window_days` dias interpolando huecos cortos. Intervalo 80% del propio modelo."""
    from statsmodels.tsa.exponential_smoothing.ets import ETSModel
    y = fill_small_gaps(train.iloc[-window_days * 24:], 6).interpolate(limit_direction="both")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = ETSModel(y.asfreq('h'), error="add", trend="add", damped_trend=True, seasonal="add", seasonal_periods=24).fit(disp=False, maxiter=200)
        pr = m.get_prediction(start=len(y), end=len(y) + H - 1).summary_frame(alpha=0.2)
    point = pr["mean"].values
    return point, {0.1: pr["pi_lower"].values, 0.5: point, 0.9: pr["pi_upper"].values}


class StackedGBM:
    """GBM con rezagos y horizonte como covariable; un modelo por cuantil (perdida pinball) + puntual."""
    def __init__(self, seed: int = 0, lr: float = 0.08, iters: int = 120):
        self.kw = dict(learning_rate=lr, max_iter=iters, max_depth=5, min_samples_leaf=40, random_state=seed)

    def fit_predict(self, X, y, Xt, intermittent=False):
        ok = ~np.isnan(y)
        X, y = X[ok], y[ok]
        out = {}
        for tau in QUANTILES:
            m = HistGradientBoostingRegressor(loss="quantile", quantile=tau, **self.kw).fit(X, y)
            out[tau] = m.predict(Xt)
        if intermittent:
            # hurdle: P(llueve en la hora) * E[mm | llueve]
            clf = HistGradientBoostingClassifier(**self.kw).fit(X, (y > 0).astype(int))
            pr = clf.predict_proba(Xt)[:, 1]
            pos = y > 0
            reg = HistGradientBoostingRegressor(loss="squared_error", **self.kw).fit(X[pos], np.log1p(y[pos]))
            amt = np.expm1(reg.predict(Xt)).clip(min=0)
            out["p_rain"] = pr
            out["point"] = pr * amt
        else:
            out["point"] = HistGradientBoostingRegressor(loss="absolute_error", **self.kw).fit(X, y).predict(Xt)
        return out


def rolling_origin(y: pd.Series, intermittent: bool = False, first_origin: str = "2026-03-01 00:00",
                   step_days: int = 3, last_origin: str | None = None, models=("snaive", "persist", "ets", "gbm"),
                   seed: int = 0, climatology: bool = True) -> pd.DataFrame:
    """Evalua en origenes expansivos. Devuelve DataFrame largo: origen, h, tiempo, y, modelo, punto, q10, q50, q90.
    El origen i es el ULTIMO instante observado disponible; se pronostican i+1..i+H."""
    F = build_features(y)
    X, T, J, Hh, cols = stack_horizons(y, F)
    idx = y.index
    origins = pd.date_range(first_origin, last_origin or idx[-1] - pd.Timedelta(hours=H), freq=f"{step_days}D") - pd.Timedelta(hours=1)
    rows = []
    for o in origins:
        i = idx.get_loc(o)
        train = y.iloc[: i + 1]
        mask_tr = (J + Hh) <= i                      # el objetivo debe estar dentro del entrenamiento
        mask_te = (J == i)
        assert (T[mask_tr].size == 0) or (J[mask_tr] + Hh[mask_tr]).max() <= i
        times = idx[i + 1: i + 1 + H]
        actual = y.iloc[i + 1: i + 1 + H].values
        preds = {}
        if "snaive" in models:
            p, q = seasonal_naive(train)
            preds["snaive"] = (p, q)
        if "persist" in models:
            p = persistence(train)
            preds["persist"] = (p, None, np.full(H, float(p[0] > 0)) if intermittent else None)
        if "ets" in models and not intermittent:
            try:
                preds["ets"] = ets_forecast(train)
            except Exception:
                pass
        if "gbm" in models:
            Xt = X[mask_te]
            hs = Hh[mask_te]
            o_ = np.argsort(hs); Xt = Xt[o_]
            out = StackedGBM(seed).fit_predict(X[mask_tr], T[mask_tr], Xt, intermittent)
            preds["gbm"] = (out["point"], {k: out[k] for k in QUANTILES}, out.get("p_rain"))
        if climatology and intermittent:
            clim = train.groupby(train.index.hour).mean()
            pwet = (train.dropna() > 0).groupby(train.dropna().index.hour).mean()
            preds["clim"] = (np.array([clim.get(t.hour, np.nan) for t in times]), None,
                             np.array([pwet.get(t.hour, np.nan) for t in times]))
        scale_ok = None
        for name, val in preds.items():
            point, qs = val[0], val[1]
            prain = val[2] if len(val) > 2 else None
            for k in range(min(H, len(actual))):
                rows.append({"origen": idx[i], "h": k + 1, "tiempo": times[k], "y": actual[k], "modelo": name,
                             "punto": point[k], "q10": qs[0.1][k] if qs else np.nan, "q50": qs[0.5][k] if qs else np.nan,
                             "q90": qs[0.9][k] if qs else np.nan, "p_lluvia": prain[k] if prain is not None else np.nan})
    return pd.DataFrame(rows)


def summarize(fc: pd.DataFrame, y: pd.Series, intermittent: bool = False) -> pd.DataFrame:
    """Metricas por modelo promediando origenes: MAE, RMSE, MASE (escala del entrenamiento de cada origen),
    pinball, cobertura nominal 80 % y ancho medio; para lluvia, Brier de P(lluvia>0)."""
    rows = []
    ok = fc.dropna(subset=["y"])
    for name, g in ok.groupby("modelo"):
        mases = []
        for o, go in g.groupby("origen"):
            tr = y.loc[:o]
            mases.append(mase(go.y, go.punto, tr))
        r = {"modelo": name, "n": len(g), "MAE": mae(g.y, g.punto), "RMSE": rmse(g.y, g.punto),
             "MASE": float(np.nanmean(mases))}
        if g.q10.notna().any():
            r["cobertura80"] = float(((g.y >= g.q10) & (g.y <= g.q90)).mean())
            r["ancho80"] = float((g.q90 - g.q10).mean())
            r["pinball_q50"] = pinball(g.y, g.q50, 0.5)
            r["pinball_q90"] = pinball(g.y, g.q90, 0.9)
            r["cobertura_sup90"] = float((g.y <= g.q90).mean())
        if intermittent and g.p_lluvia.notna().any():
            r["Brier_lluvia"] = float(np.mean((g.p_lluvia - (g.y > 0)) ** 2))
        rows.append(r)
    out = pd.DataFrame(rows)
    return out


def by_horizon(fc: pd.DataFrame) -> pd.DataFrame:
    ok = fc.dropna(subset=["y"]).assign(err=lambda d: (d.y - d.punto).abs())
    t = ok.groupby(["modelo", "h"]).agg(MAE=("err", "mean")).reset_index()
    cov = ok.dropna(subset=["q10"]).assign(c=lambda d: (d.y >= d.q10) & (d.y <= d.q90)).groupby(["modelo", "h"]).c.mean().rename("cobertura80").reset_index()
    return t.merge(cov, how="left", on=["modelo", "h"])


# ---------------------------------------------------------------- calibracion conforme (B5)
def conformal_cqr(fc: pd.DataFrame, models=("gbm", "ets", "snaive"), min_cal_origins: int = 5,
                  level: float = 0.8, horizon: int = H) -> pd.DataFrame:
    """Calibracion conforme dividida y SECUENCIAL (CQR, Romano et al. 2019) del intervalo q10-q90.

    Para el origen o solo se usan como calibracion los origenes anteriores cuyo ultimo objetivo ya habia
    ocurrido en o (origen_cal + horizonte <= o): nunca se mira al futuro. Puntaje de cada par (origen, h):
    s = max(q10 - y, y - q90). Con n puntajes, Q es el cuantil de orden ceil((n+1)*level)/n; el intervalo
    calibrado es [q10 - Q, q90 + Q] (Q puede ser negativo: estrecha un intervalo demasiado ancho).
    Devuelve las filas evaluables (con al menos `min_cal_origins` origenes de calibracion) con columnas
    q10_cal y q90_cal. La garantia de cobertura supone intercambiabilidad: en series temporales es aproximada."""
    out = []
    ok = fc.dropna(subset=["y", "q10", "q90"])
    for name in models:
        g = ok[ok.modelo == name].copy()
        if g.empty:
            continue
        g["s"] = np.maximum(g.q10 - g.y, g.y - g.q90)
        origins = sorted(g.origen.unique())
        for o in origins:
            cal_o = [c for c in origins if c + pd.Timedelta(hours=horizon) <= o]
            if len(cal_o) < min_cal_origins:
                continue
            s = np.sort(g.loc[g.origen.isin(cal_o), "s"].values)
            n = len(s)
            k = min(int(np.ceil((n + 1) * level)), n)
            Q = s[k - 1]
            cur = g[g.origen == o].copy()
            cur["q10_cal"] = cur.q10 - Q
            cur["q90_cal"] = cur.q90 + Q
            cur["Q"] = Q
            out.append(cur)
    return pd.concat(out) if out else pd.DataFrame()


def coverage_report(cal: pd.DataFrame) -> pd.DataFrame:
    """Cobertura y ancho 80 % antes y despues de calibrar, sobre las MISMAS filas evaluables."""
    rows = []
    for name, g in cal.groupby("modelo"):
        rows.append({"modelo": name, "n": len(g), "origenes_evaluados": g.origen.nunique(),
                     "cobertura80_sin_calibrar": float(((g.y >= g.q10) & (g.y <= g.q90)).mean()),
                     "cobertura80_calibrada": float(((g.y >= g.q10_cal) & (g.y <= g.q90_cal)).mean()),
                     "ancho_sin_calibrar": float((g.q90 - g.q10).mean()),
                     "ancho_calibrado": float((g.q90_cal - g.q10_cal).mean())})
    return pd.DataFrame(rows)
