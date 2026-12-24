"""The bundled simulation is complete and adds up."""

import json
from importlib import resources

import pytest

B = json.loads(resources.files("misr").joinpath("data/solar.json").read_text())
ROWS = B["governorates"]


def test_every_governorate_and_year_is_there_with_its_source():
    assert len(ROWS) == 27 and len({r["iso"] for r in ROWS}) == 27
    for r in ROWS:
        assert sorted(r["years"]) == [str(y) for y in B["years"]]
        assert all(len(y["source_sha256"]) == 64 for y in r["years"].values())


@pytest.mark.parametrize("r", ROWS, ids=[r["iso"] for r in ROWS])
def test_each_governorate_adds_up(r):
    assert 1300 < r["kwh_per_kwp"] < 2100  # Egypt's plausible range for a fixed rooftop system
    assert r["kwh_per_kwp_range"][0] <= r["kwh_per_kwp"] <= r["kwh_per_kwp_range"][1]
    assert abs(sum(r["monthly"]) - r["kwh_per_kwp"]) < 1.5
    assert 0 < r["heat_loss"] < 0.15
    assert r["settings"][f"south {r['best_tilt']}"] == max(
        v for k, v in r["settings"].items() if k.startswith("south")
    )
    assert len(r["settings"]) == 1 + 5 * 8  # flat, and five facings at eight tilts
    assert 21.9 < r["lat"] < 31.8 and 24.6 < r["lon"] < 37.0


def test_population_weighted_yield():
    people = sum(r["population"] for r in ROWS)
    assert people == B["population"]
    weighted = sum(r["kwh_per_kwp"] * r["population"] for r in ROWS) / people
    assert abs(weighted - B["kwh_per_kwp_population_weighted"]) < 0.1
