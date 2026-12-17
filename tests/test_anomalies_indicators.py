import numpy as np
import pandas as pd
from siata_dq import anomalies as an, indicators as ind, profile as prof


def test_to_events_merges_close_minutes():
    idx = pd.date_range("2026-01-01", periods=30, freq="min")
    f = pd.Series(False, index=idx); f.iloc[[2, 3, 5, 20]] = True
    ev = an.to_events(f, max_gap=2)
    assert len(ev) == 2 and ev.minutos.tolist() == [4, 1]


def test_prf_values():
    idx = pd.date_range("2026-01-01", periods=6, freq="min")
    pred = pd.Series([1, 1, 0, 0, 1, 0], index=idx).astype(bool); lab = pd.Series([1, 0, 0, 1, 1, 0], index=idx).astype(bool)
    r = an.prf(pred, lab)
    assert (r["tp"], r["fp"], r["fn"]) == (2, 1, 1) and abs(r["precision"] - 2 / 3) < 1e-9


def test_mad_flags_detect_spike_not_smooth_trend():
    idx = pd.date_range("2026-01-01", periods=3000, freq="min")
    rng = np.random.default_rng(0)
    x = pd.Series(np.linspace(0, 5, 3000) + rng.normal(0, 0.05, 3000), index=idx)
    x.iloc[1500] += 3.0
    f = an.mad_residual_flags(x, thr=8, floor=0.02)
    assert f.iloc[1500] and f.sum() <= 5


def test_indicators_and_traffic_light():
    idx = pd.date_range("2026-01-01", periods=1000, freq="min")
    has = pd.Series(True, index=idx); has.iloc[100:130] = False          # hueco de 30 min
    invalid = pd.Series(False, index=idx); invalid.iloc[500:520] = True   # 20 min con regla grave
    t = ind.compute(has, has, invalid).iloc[-1]
    assert abs(t.completitud - 97.0) < 1e-9 and t.hueco_max_min == 30
    assert t.sem_completitud == "verde"            # 97 % >= 95 % y hueco 30 <= 30 min (ficha 1.3)
    assert abs(t.validez - 100 * (1 - 20 / 970)) < 1e-9 and t.sem_validez == "amarillo"   # 97.9 % entre 95 y 99
    assert t.sem_consistencia == "n/a"             # sin referencia independiente no se inventa un valor
    assert ind.sem_i1(99.0, 31) == "amarillo" and ind.sem_i1(99.0, 121) == "rojo" and ind.sem_i1(84.9, 0) == "rojo"
    assert ind.sem_i2(99.5) == "verde" and ind.sem_i2(99.5, frozen_run=61) == "rojo" and ind.sem_i2(94.0) == "rojo"
    assert ind.sem_i3(95.0) == "verde" and ind.sem_i3(90.0) == "amarillo" and ind.sem_i3(float("nan")) == "n/a"


def test_usable_excludes_provider_flags_and_consistency_i3():
    idx = pd.date_range("2026-01-01", periods=600, freq="min")
    has = pd.Series(True, index=idx)
    usable = has.copy(); usable.iloc[:60] = False                      # calidad != 1 durante 1 h
    h = pd.date_range("2026-01-01", periods=10, freq="h")
    a = pd.Series([1.0, 0.0, 5.0, 2.0, 1.0, 1.0, 0.0, 3.0, np.nan, 2.0], index=h)
    b = pd.Series([1.1, 0.0, 9.0, 2.2, 1.0, 1.0, 0.254, 3.0, 4.0, 2.0], index=h)
    c = ind.concordance_pairs(a, b)
    assert c.iloc[2] == 0.0 and c.iloc[0] == 1.0 and np.isnan(c.iloc[8]) and abs(c.dropna().mean() - 8 / 9) < 1e-12
    t = ind.compute(has, usable, pd.Series(False, index=idx), None, c).iloc[-1]
    assert abs(t.completitud - 90.0) < 1e-9 and t.hueco_max_min == 60 and abs(t.consistencia - 100 * 8 / 9) < 1e-9
    assert t.sem_consistencia == "amarillo"


def test_clear_sky_concordance_flags_impossible_hours():
    h = pd.date_range("2026-01-01", periods=3, freq="h")
    rad, et, el = pd.Series([800.0, 1300.0, 0.0], index=h), pd.Series([900.0, 900.0, 900.0], index=h), pd.Series([60.0, 60.0, 60.0], index=h)
    assert ind.concordance_clear_sky(rad, et, el).tolist() == [1.0, 0.0, 0.0]   # >120 % ET y 0 con sol alto


def test_gaps_and_circular_mean():
    idx = pd.date_range("2026-01-01", periods=10, freq="min")
    present = pd.Series(True, index=idx); present.iloc[[2, 3, 7]] = False
    g = prof.gaps_table(present)
    assert g.minutos.tolist() == [2, 1]
    c = prof.circular_stats(pd.Series([350.0, 10.0]))
    assert abs(c["media_circular_deg"] % 360 - 0) < 1e-6 or abs(c["media_circular_deg"] - 360) < 1e-6
    assert c["media_aritmetica_deg"] == 180.0        # la media aritmetica seria incorrecta
