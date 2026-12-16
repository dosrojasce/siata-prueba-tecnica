"""Lectura de los CSV crudos (solo lectura: nunca se modifican) y regularizacion del indice."""
from __future__ import annotations
import pandas as pd
from .datasets import DATASETS, csv_path, START, END


def load_raw(key: str, base=None) -> pd.DataFrame:
    """Lee el CSV tal cual (indice = fecha_hora, sin reordenar ni rellenar)."""
    p = csv_path(key, base)
    if not p.exists():
        raise FileNotFoundError(f"No se encuentra {p}. Defina SIATA_DATA_DIR o copie los CSV en ./data (ver README).")
    df = pd.read_csv(p, parse_dates=["fecha_hora"])
    return df


def full_minute_index() -> pd.DatetimeIndex:
    return pd.date_range(START, END, freq="min")


def regularize(df: pd.DataFrame, key: str) -> pd.DataFrame:
    """Reindexa a malla de 1 min. Marcas de tiempo con segundos se redondean al minuto (documentado);
    si dos filas caen en el mismo minuto se conserva la primera. Los huecos quedan como NaN (no se imputan)."""
    d = df.copy()
    d["fecha_hora"] = d["fecha_hora"].dt.round("min")
    d = d.drop_duplicates("fecha_hora", keep="first").set_index("fecha_hora").sort_index()
    d = d.drop(columns=["codigo"], errors="ignore")
    out = d.reindex(full_minute_index())
    out["presente"] = out.index.isin(d.index)
    return out


def mask_sentinels(reg: pd.DataFrame, key: str) -> pd.DataFrame:
    """Reemplaza centinelas (-999) por NaN. Devuelve copia."""
    ds = DATASETS[key]
    out = reg.copy()
    for v in ds.varnames:
        out[v] = out[v].where(~out[v].isin(ds.sentinels))
    return out
