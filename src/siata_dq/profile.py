"""Tarea A: perfilamiento, completitud, calidad, ciclos y tendencia."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats
from .datasets import DATASETS
from .io import full_minute_index


def profile_index(raw: pd.DataFrame) -> dict:
    """A1: regularidad del indice temporal del CSV tal como se entrego."""
    ts = raw["fecha_hora"]
    exp = len(full_minute_index())
    d = ts.diff().dropna().dt.total_seconds() / 60
    return {
        "filas": len(raw), "filas_esperadas_1min": exp, "faltantes_min": exp - ts.dt.round("min").nunique(),
        "pct_completitud": 100 * ts.dt.round("min").nunique() / exp,
        "duplicados_timestamp": int(ts.duplicated().sum()), "filas_duplicadas_exactas": int(raw.duplicated().sum()),
        "orden_creciente": bool(ts.is_monotonic_increasing),
        "marcas_con_segundos": int((ts.dt.second != 0).sum()),
        "paso_modal_min": float(d.mode().iloc[0]), "paso_max_min": float(d.max()),
        "primer_dato": str(ts.min()), "ultimo_dato": str(ts.max()),
    }


def profile_variables(raw: pd.DataFrame, key: str) -> pd.DataFrame:
    """A1/A3: tipos, rangos, nulos, centinelas, resolucion efectiva por variable."""
    ds = DATASETS[key]
    rows = []
    for v in ds.variables:
        s = raw[v.name]
        clean = s[~s.isin(ds.sentinels)]
        u = np.sort(clean.round(6).unique())
        step = np.diff(u)
        rows.append({
            "variable": v.name, "unidad": v.unit, "dtype": str(s.dtype), "n": len(s), "nulos": int(s.isna().sum()),
            "centinelas": int(s.isin(ds.sentinels).sum()), "min": clean.min(), "p01": clean.quantile(.01),
            "mediana": clean.median(), "p99": clean.quantile(.99), "max": clean.max(),
            "media": clean.mean(), "std": clean.std(), "pct_ceros": 100 * (clean == 0).mean(),
            "valores_distintos": len(u), "resolucion_efectiva": float(np.round(step.min(), 4)) if len(step) else np.nan,
            "asimetria": float(stats.skew(clean.dropna())),
        })
    return pd.DataFrame(rows)


def gaps_table(present: pd.Series, min_len: int = 1) -> pd.DataFrame:
    """A2: huecos (minutos consecutivos sin registro) con inicio, fin y duracion."""
    miss = ~present
    grp = (miss != miss.shift()).cumsum()
    g = miss.groupby(grp)
    out = pd.DataFrame({"inicio": present.index.to_series().groupby(grp).first(),
                        "fin": present.index.to_series().groupby(grp).last(),
                        "minutos": g.size(), "es_hueco": g.first()})
    out = out[out.es_hueco & (out.minutos >= min_len)].drop(columns="es_hueco").reset_index(drop=True)
    return out


def gaps_by(present: pd.Series) -> dict[str, pd.DataFrame]:
    miss = (~present).astype(int)
    return {
        "hora": miss.groupby(present.index.hour).agg(faltantes="sum", pct=lambda x: 100 * x.mean()).reset_index(names="hora"),
        "mes": miss.groupby(present.index.to_period("M").astype(str)).agg(faltantes="sum", pct=lambda x: 100 * x.mean()).reset_index(names="mes"),
    }


def quality_code_profile(reg: pd.DataFrame, key: str) -> pd.DataFrame:
    """A3: para cada codigo de `calidad`: frecuencia, estadisticos de cada variable, duracion mediana de racha,
    horas del dia mas frecuentes. Base para inferir el significado de los codigos."""
    ds = DATASETS[key]
    r = reg[reg.presente].copy()
    r["calidad"] = r.calidad.astype(int)
    blk = (r.calidad != r.calidad.shift()).cumsum()
    runs = r.groupby(blk).agg(calidad=("calidad", "first"), n=("calidad", "size"))
    out = []
    for c, g in r.groupby("calidad"):
        row = {"calidad": c, "n": len(g), "pct": 100 * len(g) / len(r), "rachas": int((runs.calidad == c).sum()),
               "racha_mediana_min": float(runs[runs.calidad == c].n.median()),
               "racha_max_min": int(runs[runs.calidad == c].n.max()),
               "horas_top": ",".join(map(str, g.index.hour.value_counts().head(3).index.tolist()))}
        for v in ds.varnames:
            x = g[v][~g[v].isin(ds.sentinels)]
            row[f"{v}_mediana"] = x.median()
            row[f"{v}_min"] = x.min()
            row[f"{v}_max"] = x.max()
        out.append(row)
    return pd.DataFrame(out)


def diurnal_table(reg: pd.DataFrame, key: str) -> pd.DataFrame:
    """A4: mediana, p10 y p90 por hora del dia (hora tal como viene en el archivo)."""
    ds = DATASETS[key]
    rows = []
    for v in ds.varnames:
        x = reg[v].where(~reg[v].isin(ds.sentinels))
        g = x.groupby(x.index.hour)
        t = pd.DataFrame({"mediana": g.median(), "p10": g.quantile(.1), "p90": g.quantile(.9), "media": g.mean()})
        t["variable"] = v
        rows.append(t.reset_index(names="hora"))
    return pd.concat(rows)


def weekly_table(reg: pd.DataFrame, key: str) -> pd.DataFrame:
    ds = DATASETS[key]
    rows = []
    for v in ds.varnames:
        x = reg[v].where(~reg[v].isin(ds.sentinels))
        d = x.resample("D").agg("mean" if DATASETS[key].var(v).kind != "intermitente" else "sum")
        t = d.groupby(d.index.dayofweek).agg(["mean", "std", "count"]).reset_index(names="dia_semana")
        t["variable"] = v
        rows.append(t)
    return pd.concat(rows)


def trend_table(reg: pd.DataFrame, key: str) -> pd.DataFrame:
    """A4: tendencia lineal sobre medias diarias (Theil-Sen) y prueba de Mann-Kendall (via Kendall tau)."""
    rows = []
    for v in DATASETS[key].varnames:
        x = reg[v].where(~reg[v].isin(DATASETS[key].sentinels))
        d = x.resample("D").agg("mean" if DATASETS[key].var(v).kind != "intermitente" else "sum").dropna()
        t = np.arange(len(d))
        if len(d) < 10:
            continue
        sl, ic, lo, hi = stats.theilslopes(d.values, t)
        tau, p = stats.kendalltau(t, d.values)
        rows.append({"variable": v, "pendiente_por_dia": sl, "pendiente_ic95_lo": lo, "pendiente_ic95_hi": hi,
                     "cambio_total_periodo": sl * (len(d) - 1), "tau_kendall": tau, "p_valor": p, "dias": len(d)})
    return pd.DataFrame(rows)


def circular_stats(dv: pd.Series) -> dict:
    """Direccion del viento: media circular y longitud resultante (concentracion). No usar media aritmetica."""
    a = np.deg2rad(dv.dropna())
    C, S = np.cos(a).mean(), np.sin(a).mean()
    return {"media_circular_deg": float(np.rad2deg(np.arctan2(S, C)) % 360), "R": float(np.hypot(C, S)),
            "media_aritmetica_deg": float(dv.mean())}
