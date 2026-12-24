import json

import numpy as np
import pytest

from misr import power


def answer(tmp_path, values):
    hours = [f"2024010{1 + h // 24}{h % 24:02d}" for h in range(len(values))]
    doc = {"type": "Feature", "properties": {"parameter": {
        name: dict(zip(hours, values, strict=True)) for name in power.PARAMETERS}}}  # fmt: skip
    p = tmp_path / "a.json"
    p.write_text(json.dumps(doc))
    return p


def test_hours_are_read_in_order_as_utc_starts(tmp_path):
    h = power.read(answer(tmp_path, [0.0, 10.0, 20.0, 30.0]))
    assert list(h.ghi) == [0, 10, 20, 30]
    assert h.start[0] == 1704067200 and np.all(np.diff(h.start) == 3600)  # 2024-01-01 00:00 UTC


def test_missing_readings_drop_the_whole_hour(tmp_path):
    h = power.read(answer(tmp_path, [1.0, power.MISSING, 3.0]))
    assert list(h.ghi) == [1, 3] and len(h.air) == 2


def test_the_url_asks_for_one_point_year_and_the_five_readings():
    u = power.url(24.5, 32.9, 2023)
    assert u.startswith(power.API + "?") and "start=20230101" in u and "end=20231231" in u
    assert "ALLSKY_SFC_SW_DNI" in u and "time-standard=UTC" in u


@pytest.mark.parametrize(("lat", "lon"), [(40.0, 31.0), (25.0, 10.0), (-25.0, 32.0)])
def test_fetch_refuses_points_outside_egypt(tmp_path, lat, lon):
    with pytest.raises(ValueError, match="outside Egypt"):
        power.fetch(lat, lon, 2024, tmp_path / "x.json")


def test_fetch_keeps_an_answer_already_saved(tmp_path):
    p = answer(tmp_path, [1.0])
    assert power.fetch(25.0, 32.0, 2024, p) == p
