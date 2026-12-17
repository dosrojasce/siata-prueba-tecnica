import numpy as np
import pandas as pd
from siata_dq import forecasting as fc


def synth(n_days=60, seed=0):
    idx = pd.date_range("2026-01-01", periods=n_days * 24, freq="h")
    rng = np.random.default_rng(seed)
    return pd.Series(20 + 4 * np.sin(2 * np.pi * (idx.hour - 8) / 24) + rng.normal(0, 0.3, len(idx)), index=idx)


def test_to_hourly_requires_enough_valid_minutes():
    idx = pd.date_range("2026-01-01", periods=120, freq="min")
    x = pd.Series(1.0, index=idx); x.iloc[:30] = np.nan
    h = fc.to_hourly(x, "mean", min_valid=45)
    assert np.isnan(h.iloc[0]) and h.iloc[1] == 1.0
    r = fc.to_hourly(pd.Series(0.254, index=idx), "sum", min_valid=45)
    assert abs(r.iloc[0] - 60 * 0.254) < 1e-9


def test_no_leakage_future_values_do_not_change_forecasts():
    """Prueba central anti-fuga: alterar TODO lo posterior al origen no cambia los pronosticos de ese origen."""
    y = synth()
    kw = dict(first_origin="2026-02-10 00:00", step_days=200, models=("snaive", "persist", "ets", "gbm"))
    a = fc.rolling_origin(y, **kw)
    y2 = y.copy()
    origin = a.origen.iloc[0]
    y2.loc[y2.index > origin] += np.random.default_rng(1).normal(50, 20, (y2.index > origin).sum())
    b = fc.rolling_origin(y2, **kw)
    cols = ["origen", "h", "modelo", "punto", "q10", "q50", "q90"]
    pd.testing.assert_frame_equal(a[cols].reset_index(drop=True), b[cols].reset_index(drop=True))
    assert not np.allclose(a.y.values, b.y.values)       # solo cambian los valores observados a evaluar


def test_training_targets_never_after_origin():
    y = synth(30)
    F = fc.build_features(y)
    X, T, J, H, cols = fc.stack_horizons(y, F)
    i = 400
    m = (J + H) <= i
    assert (J[m] + H[m]).max() <= i
    # el objetivo corresponde a y[j+h]
    k = np.where(m)[0][123]
    assert T[k] == y.iloc[J[k] + H[k]]


def test_features_use_only_past():
    y = synth(10)
    F1 = fc.build_features(y)
    y2 = y.copy(); y2.iloc[150:] = 999
    F2 = fc.build_features(y2)
    pd.testing.assert_frame_equal(F1.iloc[:150], F2.iloc[:150])


def test_mase_scale_uses_training_only_and_naive_equals_one_in_sample_like():
    y = synth(20)
    train = y.iloc[:240]
    act = y.iloc[240:264].values
    f_naive = train.iloc[-24:].values
    m = fc.mase(act, f_naive, train)
    assert 0.3 < m < 3
    assert np.isnan(fc.mase([1, 2], [1, 2], pd.Series(5.0, index=pd.date_range("2026-01-01", periods=100, freq="h"))))


def test_gbm_beats_or_matches_snaive_on_seasonal_signal_and_intervals_ordered():
    y = synth(70)
    f = fc.rolling_origin(y, first_origin="2026-02-20 00:00", step_days=200, models=("snaive", "gbm"))
    s = fc.summarize(f, y).set_index("modelo")
    assert s.loc["gbm", "MAE"] < 1.5 * s.loc["snaive", "MAE"]
    g = f[f.modelo == "gbm"]
    assert (g.q10 <= g.q90 + 1e-9).mean() > 0.95


def test_conformal_uses_only_finished_origins_and_widens_narrow_intervals():
    import numpy as np, pandas as pd
    from siata_dq.forecasting import conformal_cqr, coverage_report
    rng = np.random.default_rng(0)
    rows = []
    for i, o in enumerate(pd.date_range("2026-03-01", periods=12, freq="D")):
        for h in range(1, 25):
            y = rng.normal(0, 1)
            rows.append({"origen": o, "h": h, "tiempo": o + pd.Timedelta(hours=h), "y": y, "modelo": "gbm",
                         "punto": 0.0, "q10": -0.3, "q50": 0.0, "q90": 0.3})   # intervalo demasiado estrecho
    fc = pd.DataFrame(rows)
    cal = conformal_cqr(fc, models=("gbm",), min_cal_origins=5)
    # el primer origen evaluable tiene >=5 origenes de calibracion terminados (origen+24h <= origen actual)
    assert cal.origen.min() >= pd.Timestamp("2026-03-01") + pd.Timedelta(days=5)
    rep = coverage_report(cal).iloc[0]
    assert rep.cobertura80_calibrada > rep.cobertura80_sin_calibrar + 0.2
    assert rep.ancho_calibrado > rep.ancho_sin_calibrar
    # perturbar el futuro de un origen no cambia la calibracion de origenes anteriores
    fc2 = fc.copy(); fc2.loc[fc2.origen == fc2.origen.max(), "y"] += 100
    a = conformal_cqr(fc, models=("gbm",), min_cal_origins=5)
    b = conformal_cqr(fc2, models=("gbm",), min_cal_origins=5)
    last = fc.origen.max()
    assert np.allclose(a[a.origen < last].q90_cal.values, b[b.origen < last].q90_cal.values)
