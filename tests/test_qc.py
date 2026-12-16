import numpy as np
import pandas as pd
from siata_dq import qc, solar


def mk(vals, start="2026-01-01 00:00"):
    return pd.Series(vals, index=pd.date_range(start, periods=len(vals), freq="min"), dtype=float)


def test_range_flags_only_outside_limits_and_ignores_nan():
    s = mk([1, 5, 101, -1, np.nan, 100])
    assert qc.rule_range(s, 0, 100).tolist() == [False, False, True, True, False, False]


def test_sentinel():
    assert qc.rule_sentinel(mk([0, -999, 3])).tolist() == [False, True, False]


def test_step_requires_adjacent_samples_and_supports_circular():
    s = mk([10, 10, 80, 80])
    assert qc.rule_step(s, 25).tolist() == [False, False, True, False]
    # una brecha (NaN) no genera un salto falso al reaparecer el dato
    g = mk([10, np.nan, 80])
    assert not qc.rule_step(g, 25).any()
    # direccion circular: 359 -> 1 son 2 grados, no 358
    d = mk([359, 1, 3])
    assert not qc.rule_step(d, 30, circular=True).any()
    assert qc.rule_step(d, 30, circular=False).iloc[1]


def test_persistence_marks_whole_run_and_respects_ignored_values():
    s = mk([1, 2, 5, 5, 5, 5, 5, 3, 4])
    f = qc.rule_persistence(s, 5)
    assert f.tolist() == [False, False, True, True, True, True, True, False, False]
    z = mk([0] * 10)
    assert not qc.rule_persistence(z, 5, ignore_values=(0.0,)).any()   # ceros en lluvia son normales
    short = mk([5, 5, 5, 1, 2])
    assert not qc.rule_persistence(short, 5).any()


def test_internal_coherence_gust_below_mean():
    df = pd.DataFrame({"vv": [1.0, 2.0], "vv_max": [2.0, 1.0], "dv": [10.0, 10.0], "h": [50.0, 50.0], "t": [10.0, 10.0],
                       "p": [0.0, 0.0]}, index=pd.date_range("2026-01-01", periods=2, freq="min"))
    out = qc.rule_internal_coherence(df, "met")
    assert out["vv_max<vv"].tolist() == [False, True]


def test_pluv_one_gauge_only():
    idx = pd.date_range("2026-01-01", periods=30, freq="min")
    p1 = pd.Series(0.0, index=idx); p2 = pd.Series(0.0, index=idx)
    p1.iloc[10] = 0.254                       # solo el pluviometro 1 registra
    p1.iloc[20] = 0.254; p2.iloc[20] = 0.254  # ambos
    out = qc.rule_internal_coherence(pd.DataFrame({"p1": p1, "p2": p2}), "pluv")
    assert out["p1_solo"].iloc[10] and not out["p1_solo"].iloc[20]


def test_solar_rules_flag_radiation_above_extraterrestrial_and_at_night():
    idx = pd.date_range("2026-03-20 17:00", periods=2, freq="min")      # ~mediodia solar local, UTC
    night = pd.date_range("2026-03-20 06:00", periods=1, freq="min")     # 01:00 local
    rad = pd.Series([800.0, 2000.0], index=idx)
    f = qc.rule_solar_coherence(rad, idx)
    assert f["rad_sobre_ET"].tolist() == [False, True]
    mid = pd.Series([1.1 * float(solar.solar_elevation_and_et(idx[:1])[1].iloc[0])], index=idx[:1])   # 110 % de ET: realce por nubes
    g = qc.rule_solar_coherence(mid, idx[:1])
    assert g["rad_realce_nubes"].iloc[0] and not g["rad_sobre_ET"].iloc[0]
    rn = pd.Series([300.0], index=night)
    assert qc.rule_solar_coherence(rn, night)["rad_noche"].iloc[0]


def test_hard_vs_advisory_and_flag_scheme():
    idx = pd.date_range("2026-01-01", periods=4, freq="min")
    flags = pd.DataFrame({"*:faltante": [False, False, False, True], "x:rango": [False, True, False, False],
                          "nivel:bajo_cero": [False, False, True, False]}, index=idx)
    assert "nivel:bajo_cero" not in qc.hard_flags(flags).columns
    assert qc.assign_flag(flags).tolist() == [0, 3, 1, 4]
    stat = pd.Series([True, False, False, False], index=idx)
    assert qc.assign_flag(flags, stat).tolist() == [2, 3, 1, 4]
