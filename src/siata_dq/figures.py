"""Figuras para el resumen ejecutivo (matplotlib, paleta Okabe-Ito apta para daltonismo)."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .datasets import DATASETS
from .io import mask_sentinels
from .solar import solar_elevation_and_et
from .pipeline import OUT

BLUE, ORANGE, VERM, GREEN, PINK, GREY, SKY = "#0072B2", "#E69F00", "#D55E00", "#009E73", "#CC79A7", "#7f7f7f", "#56B4E9"
NAMES = {"met": "367 meteorologica", "niv": "803 nivel", "pir": "6004 piranometro", "pluv": "35 pluviometrica"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})
FIG = OUT / "figures"


def _save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def fig_completitud():
    rows = {}
    for k in NAMES:
        s = pd.read_parquet(OUT / "derived" / f"serie_10min_{k}.parquet")
        rows[NAMES[k]] = (100 - s.pct_faltante).resample("D").mean()
    M = pd.DataFrame(rows).T
    fig, ax = plt.subplots(figsize=(8, 2.1))
    im = ax.imshow(M.values, aspect="auto", cmap="Blues", vmin=60, vmax=100)
    ax.set_yticks(range(len(M))); ax.set_yticklabels(M.index)
    ticks = [i for i, d in enumerate(M.columns) if d.day == 1]
    ax.set_xticks(ticks); ax.set_xticklabels([M.columns[i].strftime("%b %Y") for i in ticks])
    cb = fig.colorbar(im, ax=ax, pad=0.01); cb.set_label("% minutos con dato por dia")
    ax.set_title("Completitud diaria: el piranometro tiene un hueco de 29 h (9-10 abr) y huecos cortos recurrentes")
    _save(fig, "fig1_completitud_diaria.png")


def fig_ejemplos(data):
    """Tres defectos con evidencia: meseta en nivel (cod. 151), radiacion sobre la extraterrestre (cod. 1583), pluviometros discordantes (1511)."""
    fig, ax = plt.subplots(1, 3, figsize=(11, 2.9))
    r = data["niv"]["reg"]; seg = r.loc["2025-12-07 12:00":"2025-12-08 22:00"]
    a = ax[0]; a.plot(seg.index, seg.nivel, color=GREY, lw=0.6)
    for c, col in [(151, VERM), (1504, ORANGE)]:
        m = seg[seg.calidad == c]; a.scatter(m.index, m.nivel, s=2, color=col, label=f"calidad {c}")
    a.set_title("Nivel 803: meseta ~165 (1350 min)\nmarcada 151; valores negativos 1504", fontsize=9); a.set_ylabel("nivel (cm, supuesto)"); a.legend(markerscale=4, frameon=False)
    a.tick_params(axis="x", rotation=30)
    p = data["pir"]["reg"]
    e_all, et_all = solar_elevation_and_et(p.index)
    ratio = (p.radiacion / et_all.set_axis(p.index).where(et_all.set_axis(p.index) > 300)).where(p.calidad == 1583)
    day = ratio.idxmax().normalize()               # dia con el peor caso (radiacion / extraterrestre maxima)
    seg = p.loc[day + pd.Timedelta(hours=11): day + pd.Timedelta(hours=22)]
    e, et = solar_elevation_and_et(seg.index)
    a = ax[1]; a.plot(seg.index, seg.radiacion, color=BLUE, lw=0.7, label="medida"); a.plot(seg.index, et.values * 1.2, color=GREY, ls="--", label="1.2 x extraterrestre (techo)"); a.plot(seg.index, et.values, color=GREY, ls=":", label="extraterrestre")
    m = seg[seg.calidad == 1583]; a.scatter(m.index, m.radiacion, s=6, color=VERM, label="calidad 1583", zorder=3)
    a.set_title("Piranometro 6004: picos > extraterrestre\n(cod. 1583): realce por nubes o error", fontsize=9); a.set_ylabel("W/m²"); a.legend(frameon=False, fontsize=7)
    a.tick_params(axis="x", rotation=30)
    q = data["pluv"]["reg"]; seg = q.loc["2025-12-01 22:40":"2025-12-01 23:20"]
    a = ax[2]; a.vlines(seg.index, 0, seg.p1.clip(lower=0), color=BLUE, lw=3, label="p1"); a.vlines(seg.index + pd.Timedelta(seconds=15), 0, seg.p2.clip(lower=0), color=ORANGE, lw=3, label="p2")
    a.set_ylim(0, 0.4)
    m = seg[seg.calidad == 1511]; a.scatter(m.index, [0.33] * len(m), marker="v", color=VERM, label="calidad 1511")
    a.set_title("Pluviometrica 35: p1 registra 0.254 mm,\np2 no (marca 1511)", fontsize=9); a.set_ylabel("mm/min"); a.legend(frameon=False, fontsize=7)
    a.tick_params(axis="x", rotation=30)
    _save(fig, "fig2_defectos_ejemplo.png")


def fig_desfase(data):
    fig, ax = plt.subplots(1, 2, figsize=(9, 2.8))
    a = ax[0]
    for k, col, lab in [("pir", ORANGE, "radiacion (6004)"), ("met", BLUE, "temperatura (367)")]:
        v = "radiacion" if k == "pir" else "t"
        x = mask_sentinels(data[k]["reg"], k)[v]; h = x.groupby(x.index.hour).mean()
        a.plot(h.index, (h - h.min()) / (h.max() - h.min()), color=col, lw=2, label=lab)
    a.set_xlabel("hora tal como viene en el archivo"); a.set_ylabel("ciclo diurno normalizado"); a.legend(frameon=False)
    a.set_title("Los relojes no coinciden: radiacion pico a las 17,\ntemperatura pico a las 13", fontsize=9)
    sc = pd.read_csv(OUT / "tables" / "desfase_piranometro.csv"); a = ax[1]
    a.bar(sc.desfase_h, 100 * sc.frac_radiacion_con_sol_bajo_horizonte, color=[VERM if v != 0 else BLUE for v in sc.desfase_h])
    a.set_xlabel("desfase supuesto (h) respecto a UTC"); a.set_ylabel("% radiacion con sol bajo el horizonte")
    a.set_title("El piranometro esta en UTC (desfase 0: 0 %)", fontsize=9)
    _save(fig, "fig3_desfase_horario.png")


def fig_pronostico():
    m = pd.read_csv(OUT / "tables" / "pronostico_metricas.csv")
    fig, ax = plt.subplots(1, 3, figsize=(11, 2.9))
    cols = {"snaive": GREY, "persist": SKY, "ets": ORANGE, "gbm": BLUE, "clim": PINK}
    a = ax[0]; ds = ["met", "niv", "pir"]
    w = 0.2
    for i, mod in enumerate(["persist", "snaive", "ets", "gbm"]):
        v = [m[(m.dataset == d) & (m.modelo == mod)].MASE.values[0] for d in ds]
        a.bar(np.arange(3) + i * w, v, w, color=cols[mod], label=mod)
    a.axhline(1, color="k", lw=0.6, ls=":"); a.set_xticks(np.arange(3) + 1.5 * w); a.set_xticklabels(["temperatura", "nivel", "radiacion"])
    a.set_ylabel("MASE (menor = mejor)"); a.legend(frameon=False, fontsize=7); a.set_title("Error escalado, origen movil (20 origenes)", fontsize=9)
    a = ax[1]
    for i, mod in enumerate(["snaive", "ets", "gbm"]):
        v = [(lambda q: q.cobertura80.values[0] if len(q) else np.nan)(m[(m.dataset == d) & (m.modelo == mod)]) for d in ds + ["pluv"]]
        a.bar(np.arange(4) + i * 0.27, v, 0.27, color=cols[mod], label=mod)
    a.axhline(0.8, color="k", lw=0.8, ls="--"); a.set_xticks(np.arange(4) + 0.27); a.set_xticklabels(["temp.", "nivel", "rad.", "lluvia"])
    a.set_ylabel("cobertura observada del intervalo 80 %"); a.set_ylim(0, 1.05); a.set_title("Calibracion: ideal = 0.80 (linea)", fontsize=9)
    a = ax[2]
    f = pd.read_parquet(OUT / "derived" / "pronostico_met.parquet"); h = pd.read_parquet(OUT / "derived" / "serie_horaria_met.parquet")
    org = sorted(f.origen.unique())[10]
    g = f[(f.origen == org) & (f.modelo == "gbm")]
    ctx = h.loc[org - pd.Timedelta(hours=48): org + pd.Timedelta(hours=24), "t"]
    a.plot(ctx.index, ctx.values, color="k", lw=1, label="observado"); a.fill_between(g.tiempo, g.q10, g.q90, color=ORANGE, alpha=0.3, label="intervalo 80 %")
    a.plot(g.tiempo, g.punto, color=ORANGE, ls="--", label="GBM"); a.axvline(org, color=GREY, ls=":")
    a.set_ylabel("°C"); a.legend(frameon=False, fontsize=7); a.tick_params(axis="x", rotation=30); a.set_title("Temperatura 367: un origen de ejemplo", fontsize=9)
    _save(fig, "fig4_pronostico.png")


def fig_relaciones():
    t = pd.read_csv(OUT / "tables" / "relaciones_entre_estaciones.csv")
    t["par"] = t.a + " – " + t.b
    fig, ax = plt.subplots(1, 2, figsize=(10, 3))
    a = ax[0]; x = np.arange(len(t)); w = 0.27
    a.bar(x - w, t.pearson_bruto, w, color=GREY, label="bruta"); a.bar(x, t.pearson_desest, w, color=BLUE, label="desestacionalizada"); a.bar(x + w, t.pearson_dif, w, color=VERM, label="diferenciada")
    a.set_xticks(x); a.set_xticklabels(t.par, rotation=35, ha="right"); a.axhline(0, color="k", lw=0.5); a.set_ylabel("Pearson"); a.legend(frameon=False, fontsize=7)
    a.set_title("Parte de la correlacion es ciclo diurno compartido", fontsize=9)
    c = pd.read_csv(OUT / "tables" / "ccf.csv"); a = ax[1]
    for kind, col in [("bruto", GREY), ("desestacionalizado", BLUE), ("diferenciado", VERM)]:
        g = c[(c.a == "radiacion") & (c.b == "t") & (c.serie == kind) & (c.metodo == "pearson")]
        a.plot(g.lag_h, g.r, color=col, marker="o", ms=3, label=kind)
    a.set_xlabel("rezago (h): + = temperatura responde despues de la radiacion"); a.set_ylabel("r"); a.legend(frameon=False, fontsize=7)
    a.set_title("Radiacion → temperatura (hora local alineada)", fontsize=9)
    _save(fig, "fig5_relaciones.png")


def fig_stl():
    fig, ax = plt.subplots(2, 4, figsize=(12, 4.2))
    names = {"met": "temperatura 367", "niv": "nivel 803", "pir": "radiacion 6004", "pluv": "lluvia 35 (intermitente)"}
    for j, k in enumerate(names):
        d = pd.read_parquet(OUT / "derived" / f"stl_{k}.parquet")
        a = ax[0, j]; a.plot(d.index, d.y, color=GREY, lw=0.4, label="serie"); a.plot(d.index, d.trend, color=VERM, lw=1.2, label="tendencia")
        a.set_title(names[k], fontsize=9); a.tick_params(axis="x", labelsize=7)
        if j == 0: a.legend(frameon=False, fontsize=7)
        ac = pd.read_csv(OUT / "tables" / "acf_pacf.csv"); ac = ac[ac.serie.str.startswith(k + ":")]
        b = ax[1, j]; b.bar(ac.lag_h, ac.acf_bruta, color=GREY, width=0.8, label="ACF serie"); b.plot(ac.lag_h, ac.acf_residuo, color=BLUE, lw=1.2, label="ACF residuo STL")
        b.axhline(ac.banda95.iloc[0], color="k", ls=":", lw=0.6); b.axhline(-ac.banda95.iloc[0], color="k", ls=":", lw=0.6)
        b.set_xlabel("rezago (h)"); b.set_xticks([0, 24, 48, 72])
        if j == 0: b.legend(frameon=False, fontsize=7)
    _save(fig, "fig6_stl_acf.png")


def make_all(data):
    fig_stl()
    fig_completitud(); fig_ejemplos(data); fig_desfase(data); fig_pronostico(); fig_relaciones()
