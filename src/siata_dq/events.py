"""C4: construccion y clasificacion heuristica de eventos anomalos."""
from __future__ import annotations
import numpy as np
import pandas as pd
from .anomalies import to_events

SENSOR = ("rango", "salto", "congelado", "rad_sobre_ET", "rad_cero_dia", "vv_max<vv", "h_t_saturada", "regimen", "rad_noche", "p1_solo", "p2_solo", "lluvia_aislada")
CONFIG = ("bajo_cero", "dv_con_calma")
PHYS = ("rad_realce_nubes",)


def _tipo(rules: list[str], stat_only: bool, ctx_rain: bool, miss_frac: float = 0.0) -> tuple[str, str]:
    """Devuelve (tipo, justificacion). Heuristica transparente y ordenada por prioridad."""
    comm = [r for r in rules if r.endswith(":centinela") or r == "*:faltante"]
    others = [r for r in rules if r not in comm]
    # comunicacion si el evento es sobre todo ausencia de registro; si un hueco corto cae dentro de una meseta/otra falla, manda la otra
    if comm and (not others or miss_frac >= 0.5):
        return "falla de comunicacion", "hueco de registro o centinela de ausencia (-999)"
    rules = others
    if rules and all(r.split(":")[-1] in PHYS for r in rules):
        return "evento fisico real (probable)", "radiacion 105-120 % de la extraterrestre: realce por nubes (documentado en la literatura); se conserva"
    if any(r.split(":")[-1] in CONFIG for r in rules) and not any(r.split(":")[-1] in SENSOR for r in rules):
        return "problema de configuracion", "valor sistematicamente fuera de la referencia (cero/offset) o direccion sin viento"
    if any(r.split(":")[-1] in SENSOR for r in rules):
        return "falla de sensor", "viola una regla fisica/estructural (rango, salto, congelado, coherencia)"
    if stat_only and ctx_rain:
        return "evento fisico real (probable)", "extremo estadistico sin violar reglas fisicas y con lluvia concurrente en la estacion pluviometrica"
    if stat_only:
        return "evento fisico real (probable)", "extremo estadistico que cumple todas las reglas fisicas; se conserva (revisar)"
    return "indeterminado", "advertencia sin evidencia suficiente"


def build_events(key: str, flags: pd.DataFrame, stat: dict[str, pd.Series], rain_ctx: pd.Series | None = None,
                 label_code: pd.Series | None = None, max_gap: int = 10) -> pd.DataFrame:
    """Une todas las marcas (reglas graves/advertencias + metodos estadisticos) y las agrupa en eventos.
    rain_ctx: serie booleana por minuto 'llueve (>=2 mm/h) en +-1.5 h en la pluviometrica' para contextualizar."""
    cols = list(flags.columns)
    union = flags.any(axis=1)
    for s in stat.values():
        union = union | s.fillna(False)
    ev = to_events(union, max_gap=max_gap)
    rows = []
    for _, e in ev.iterrows():
        seg = slice(e.inicio, e.fin)
        fseg = flags.loc[seg]
        fired = [c for c in cols if fseg[c].any()]
        stat_fired = [n for n, s in stat.items() if s.loc[seg].any()]
        stat_only = len(fired) == 0
        ctx = bool(rain_ctx.loc[seg].any()) if rain_ctx is not None else False
        miss = float(fseg["*:faltante"].mean()) if "*:faltante" in fseg else 0.0
        tipo, why = _tipo(fired, stat_only, ctx, miss)
        code = None
        if label_code is not None:
            vc = label_code.loc[seg].dropna()
            code = int(vc.mode().iloc[0]) if len(vc) else None
        variables = sorted({c.split(":")[0] for c in fired if not c.startswith("*")})
        rows.append({"estacion_clave": key, "inicio": e.inicio, "fin": e.fin, "minutos": e.minutos,
                     "variables": ",".join(variables) if variables else "-",
                     "reglas": ";".join(fired) if fired else "-", "modelos": ";".join(stat_fired) if stat_fired else "-",
                     "tipo": tipo, "justificacion": why, "calidad_entregada": code})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["severidad"] = np.select(
        [(out.minutos >= 60) | out.reglas.str.contains("rango|rad_sobre_ET|salto") & (out.minutos >= 5), out.minutos >= 10],
        ["alta", "media"], default="baja")
    return out
