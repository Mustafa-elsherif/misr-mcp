"""Summarise the bundle into the figures the README, evaluation and page quote: docs/findings.json."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    b = json.loads((ROOT / "src/misr/data/solar.json").read_text())
    rows = b["governorates"]
    people = sum(r["population"] for r in rows)

    def share(test) -> float:
        return round(100 * sum(r["population"] for r in rows if test(r)) / people, 1)

    def loss(key: str) -> float:
        return round(100 * float(np.average([1 - r["settings"][key] / r["settings"][f"south {r['best_tilt']}"] for r in rows],
                                            weights=[r["population"] for r in rows])), 1)  # fmt: skip

    sunniest = max(rows, key=lambda r: r["ghi_kwh_m2"])
    best = max(rows, key=lambda r: r["kwh_per_kwp"])
    hottest = max(rows, key=lambda r: r["heat_loss"])
    spread = [
        100 * (r["kwh_per_kwp_range"][1] - r["kwh_per_kwp_range"][0]) / r["kwh_per_kwp"]
        for r in rows
    ]
    out = {
        "population": people,
        "kwh_per_kwp_population_weighted": b["kwh_per_kwp_population_weighted"],
        "kwh_per_kwp_lowest": min(r["kwh_per_kwp"] for r in rows),
        "kwh_per_kwp_highest": best["kwh_per_kwp"],
        "best": best["name"], "sunniest": sunniest["name"], "hottest": hottest["name"],
        "sunniest_rank_by_yield": 1 + sorted(rows, key=lambda r: -r["kwh_per_kwp"]).index(sunniest),
        "heat_loss_population_weighted": round(100 * float(np.average([r["heat_loss"] for r in rows], weights=[r["population"] for r in rows])), 1),
        "heat_loss_highest": round(100 * hottest["heat_loss"], 1),
        "heat_loss_july_highest": round(100 * max(r["monthly_heat_loss"][6] for r in rows), 1),
        "people_share_above_1800": share(lambda r: r["kwh_per_kwp"] >= 1800),
        "people_share_below_1650": share(lambda r: r["kwh_per_kwp"] < 1650),
        "loss_flat": loss("south 0"), "loss_east": loss("east 25"), "loss_west": loss("west 25"),
        "loss_south_east": loss("south-east 25"),
        "year_spread_median_percent": round(float(np.median(spread)), 1),
        "best_tilt_all": sorted({r["best_tilt"] for r in rows}),
    }  # fmt: skip
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/findings.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
