"""What the tools answer, from the bundled simulation. No network, no files beyond the bundle."""

from __future__ import annotations

import json
import math
from functools import cache
from importlib import resources

from .names import find

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FACINGS = ("south", "south-east", "south-west", "east", "west")
SORTS = ("kwh_per_kwp", "heat_loss", "ghi_kwh_m2", "population")
SOURCE = ("NASA POWER hourly all-sky irradiance, 2 m air temperature and 10 m wind, 2020-2024; "
          "people from Meta and CIESIN's HRSL v1.5; boundaries from Natural Earth")  # fmt: skip
LIMITS = ("An estimate for a well-installed, unshaded system at the governorate's population-weighted "
          "centre, on POWER's half-degree grid, so neighbouring governorates can share a cell. Dust, "
          "shade and wiring faults are not modelled; real rooftops usually yield less. Not a quote.")  # fmt: skip


class ToolError(ValueError):
    """A problem with the arguments, reported to the agent as data."""


@cache
def bundle() -> dict:
    return json.loads(resources.files("misr").joinpath("data/solar.json").read_text())


def governorate(query) -> dict:
    if not isinstance(query, str) or not query.strip() or len(query) > 80:
        raise ToolError("governorate must be a name of up to 80 characters")
    row, suggestions = find(query, bundle()["governorates"])
    if row is None:
        hint = ", ".join(r["name"] for r in suggestions)
        raise ToolError(
            f"no governorate matches {query!r}" + (f"; did you mean {hint}?" if hint else "")
        )
    return row


def _brief(r: dict) -> dict:
    return {"name": r["name"], "name_ar": r["name_ar"], "iso": r["iso"], "population": r["population"],
            "kwh_per_kwp": r["kwh_per_kwp"], "heat_loss_percent": round(100 * r["heat_loss"], 1),
            "ghi_kwh_m2": r["ghi_kwh_m2"], "best_tilt": r["best_tilt"]}  # fmt: skip


def find_governorate(args: dict) -> dict:
    return _brief(governorate(args.get("query")))


def _number(args: dict, key: str, default: float, lo: float, hi: float) -> float:
    v = args.get(key, default)
    if (
        isinstance(v, bool)
        or not isinstance(v, int | float)
        or not math.isfinite(v)
        or not lo <= v <= hi
    ):
        raise ToolError(f"{key} must be a number from {lo:g} to {hi:g}")
    return float(v)


def rooftop_estimate(args: dict) -> dict:
    r = governorate(args.get("governorate"))
    kwp = _number(args, "kwp", 1.0, 0.1, 1000)
    tilt = _number(args, "tilt", r["best_tilt"], 0, 40)
    facing = args.get("facing", "south")
    if facing not in FACINGS:
        raise ToolError(f"facing must be one of {', '.join(FACINGS)}")
    step = int(5 * round(tilt / 5))
    key = "south 0" if step == 0 else f"{facing} {step}"
    per_kwp = r["settings"][key]
    scale = per_kwp / r["settings"][f"south {r['best_tilt']}"]
    return {
        "governorate": r["name"], "governorate_ar": r["name_ar"], "kwp": kwp, "tilt": step,
        "facing": "flat" if step == 0 else facing,
        "kwh_per_year": round(per_kwp * kwp),
        "kwh_per_year_range": [round(v * scale * kwp) for v in r["kwh_per_kwp_range"]],
        "kwh_by_month": dict(zip(MONTHS, (round(m * scale * kwp, 1) for m in r["monthly"]), strict=True)),
        "share_of_best_setting": round(scale, 3),
        "heat_loss_percent": round(100 * r["heat_loss"], 1),
        "note": f"Tilt rounded to {step} degrees. The range is the lowest and highest of 2020-2024."
        + ("" if scale == 1 else " Months follow the best setting's shape, scaled to this setting's year."),
        "source": SOURCE, "limits": LIMITS,
    }  # fmt: skip


def compare_governorates(args: dict) -> dict:
    names = args.get("governorates")
    sort_by = args.get("sort_by", "kwh_per_kwp")
    if sort_by not in SORTS:
        raise ToolError(f"sort_by must be one of {', '.join(SORTS)}")
    if names is None:
        rows = bundle()["governorates"]
    else:
        if not isinstance(names, list) or not 1 <= len(names) <= 27:
            raise ToolError("governorates must be a list of 1 to 27 names")
        rows = list({governorate(n)["iso"]: governorate(n) for n in names}.values())
    rows = sorted(rows, key=lambda r: -r[sort_by])
    return {"sorted_by": sort_by, "governorates": [_brief(r) for r in rows], "source": SOURCE}


def heat_by_month(args: dict) -> dict:
    r = governorate(args.get("governorate"))
    return {"governorate": r["name"], "cell_c_in_sun": r["cell_c_in_sun"], "air_c": r["air_c"],
            "heat_loss_percent_by_month": dict(zip(MONTHS, (round(100 * v, 1) for v in r["monthly_heat_loss"]), strict=True)),
            "meaning": "The share of output lost because cells run hotter than 25 C.", "source": SOURCE}  # fmt: skip


def about(_: dict) -> dict:
    b = bundle()
    return {"what": "Rooftop solar estimates for Egypt's 27 governorates, simulated hour by hour.",
            "years": b["years"], "system": b["system"], "population": b["population"],
            "kwh_per_kwp_population_weighted": b["kwh_per_kwp_population_weighted"],
            "model": ["NOAA solar position", "isotropic sky with ground reflection", "ASHRAE glass, b0 0.05",
                      "Faiman cell temperature", "PVWatts DC and inverter"],
            "source": SOURCE, "limits": LIMITS}  # fmt: skip


HANDLERS = {"find_governorate": find_governorate, "rooftop_estimate": rooftop_estimate,
            "compare_governorates": compare_governorates, "heat_by_month": heat_by_month, "about": about}  # fmt: skip
