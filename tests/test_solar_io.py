import numpy as np
import pandas as pd
from siata_dq import solar, io


def test_solar_elevation_noon_vs_night():
    idx = pd.DatetimeIndex(["2026-03-20 17:00", "2026-03-20 06:00"])   # UTC
    e, et = solar.solar_elevation_and_et(idx)
    assert e.iloc[0] > 70 and e.iloc[1] < -20
    assert et.iloc[0] > 1200 and et.iloc[1] == 0


def test_offset_estimation_recovers_known_shift():
    idx = pd.date_range("2026-01-01", periods=3 * 24 * 60, freq="min")
    e, et = solar.solar_elevation_and_et(idx)
    clear = pd.Series(0.7 * et.values, index=idx)
    assert solar.estimate_utc_offset(clear)["best_offset_h"] == 0
    shifted = clear.copy(); shifted.index = shifted.index - pd.Timedelta(hours=5)   # reloj local (UTC-5)
    assert solar.estimate_utc_offset(shifted)["best_offset_h"] == -5


def test_regularize_rounds_seconds_and_dedups_without_touching_input():
    raw = pd.DataFrame({"codigo": 6004, "fecha_hora": pd.to_datetime(["2025-12-01 00:00:00", "2025-12-01 00:00:20", "2025-12-01 00:02:00"]),
                        "radiacion": [1.0, 2.0, 3.0], "calidad": 1})
    before = raw.copy()
    reg = io.regularize(raw, "pir")
    pd.testing.assert_frame_equal(raw, before)                 # los datos de entrada no se modifican
    assert len(reg) == 217440 and reg.presente.sum() == 2      # 3 filas -> 2 minutos (duplicado por redondeo)
    assert reg.loc["2025-12-01 00:01"].presente == False
    assert reg.loc["2025-12-01 00:00", "radiacion"] == 1.0     # se conserva la primera
