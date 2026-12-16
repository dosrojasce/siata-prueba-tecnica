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
    present = pd.Series(True, index=idx); present.iloc[100:130] = False
    invalid = pd.Series(False, index=idx); invalid.iloc[500:520] = True
    t = ind.compute(present, invalid).iloc[-1]
    assert abs(t.completitud - 97.0) < 1e-9 and t.hueco_max_min == 30
    assert t.sem_continuidad == "amarillo" and t.sem_completitud == "amarillo"
    assert ind.traffic_light(98.5, "completitud") == "verde" and ind.traffic_light(5, "continuidad") == "verde"


def test_gaps_and_circular_mean():
    idx = pd.date_range("2026-01-01", periods=10, freq="min")
    present = pd.Series(True, index=idx); present.iloc[[2, 3, 7]] = False
    g = prof.gaps_table(present)
    assert g.minutos.tolist() == [2, 1]
    c = prof.circular_stats(pd.Series([350.0, 10.0]))
    assert abs(c["media_circular_deg"] % 360 - 0) < 1e-6 or abs(c["media_circular_deg"] - 360) < 1e-6
    assert c["media_aritmetica_deg"] == 180.0        # la media aritmetica seria incorrecta
