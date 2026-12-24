"""Turn the saved POWER answers into the bundle the MCP server answers from.

For every governorate, year, tilt and facing, a 1 kWp system is simulated hour by hour.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import power
from .pv import System, simulate

YEARS = tuple(range(2020, 2025))
TILTS = tuple(range(0, 45, 5))
FACINGS = {"east": 90, "south-east": 135, "south": 180, "south-west": 225, "west": 270}


def month_of(start: np.ndarray) -> np.ndarray:
    return (start.astype("datetime64[s]").astype("datetime64[M]").astype(int) % 12) + 1


def governorate(g: dict, folder: Path) -> dict:
    by_setting: dict[str, list[float]] = {}
    years = {}
    for year in YEARS:
        path = folder / f"{g['iso']}_{year}.json"
        h = power.read(path)
        months = month_of(h.start)
        best = None
        for face, az in FACINGS.items():
            for tilt in TILTS:
                if tilt == 0 and face != "south":
                    continue  # a flat panel faces nowhere
                r = simulate(h, g["lat"], g["lon"], System(tilt=tilt, azimuth=az))
                kwh = float(r["ac"].sum())
                by_setting.setdefault(f"{face} {tilt}", []).append(kwh)
                if face == "south" and (best is None or kwh > best[0]):
                    best = (kwh, tilt, r)
        kwh, tilt, r = best
        sunny = r["poa"] > 200
        years[year] = {
            "kwh_per_kwp": round(kwh, 1),
            "best_tilt": tilt,
            "heat_loss": round(1 - kwh / float(r["ac_cool"].sum()), 4),
            "ghi_kwh_m2": round(float(h.ghi.sum()) / 1000, 1),
            "air_c": round(float(h.air.mean()), 2),
            "cell_c_in_sun": round(float(r["cell"][sunny].mean()), 2),
            "monthly": [round(float(r["ac"][months == m].sum()), 1) for m in range(1, 13)],
            "monthly_heat_loss": [
                round(
                    1
                    - float(r["ac"][months == m].sum())
                    / max(float(r["ac_cool"][months == m].sum()), 1e-9),
                    4,
                )
                for m in range(1, 13)
            ],
            "source_sha256": power.digest(path),
        }
    mean = lambda k: float(np.mean([y[k] for y in years.values()]))  # noqa: E731
    best_tilt = round(float(np.median([y["best_tilt"] for y in years.values()])))
    return {
        **{k: g[k] for k in ("name", "name_ar", "iso", "population", "lat", "lon")},
        "kwh_per_kwp": round(mean("kwh_per_kwp"), 1),
        "kwh_per_kwp_range": [
            min(y["kwh_per_kwp"] for y in years.values()),
            max(y["kwh_per_kwp"] for y in years.values()),
        ],
        "best_tilt": best_tilt,
        "heat_loss": round(mean("heat_loss"), 4),
        "ghi_kwh_m2": round(mean("ghi_kwh_m2"), 1),
        "air_c": round(mean("air_c"), 2),
        "cell_c_in_sun": round(mean("cell_c_in_sun"), 2),
        "monthly": [
            round(float(np.mean([y["monthly"][m] for y in years.values()])), 1) for m in range(12)
        ],
        "monthly_heat_loss": [
            round(float(np.mean([y["monthly_heat_loss"][m] for y in years.values()])), 4)
            for m in range(12)
        ],
        "settings": {k: round(float(np.mean(v)), 1) for k, v in by_setting.items()},
        "years": years,
    }


def build(governorates: Path, folder: Path) -> dict:
    govs = json.loads(governorates.read_text())
    rows = [governorate(g, folder) for g in govs]
    people = sum(r["population"] for r in rows)
    national = sum(r["kwh_per_kwp"] * r["population"] for r in rows) / people
    return {
        "years": list(YEARS),
        "system": {k: v for k, v in System().__dict__.items() if k not in ("tilt", "azimuth")},
        "population": people,
        "kwh_per_kwp_population_weighted": round(national, 1),
        "governorates": sorted(rows, key=lambda r: r["name"]),
    }
