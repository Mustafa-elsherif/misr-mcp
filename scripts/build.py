"""Fetch any missing POWER answers and rebuild src/misr/data/solar.json.

python scripts/build.py [--data data/power]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from misr import build, power  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data/power")
    args = ap.parse_args()
    govs_path = ROOT / "src/misr/data/governorates.json"
    for g in json.loads(govs_path.read_text()):
        for year in build.YEARS:
            out = args.data / f"{g['iso']}_{year}.json"
            if not out.exists():
                power.fetch(g["lat"], g["lon"], year, out)
                time.sleep(1)
    t0 = time.time()
    bundle = build.build(govs_path, args.data)
    (ROOT / "src/misr/data/solar.json").write_text(
        json.dumps(bundle, ensure_ascii=False, indent=1) + "\n"
    )
    rows = sorted(bundle["governorates"], key=lambda r: -r["kwh_per_kwp"])
    for r in rows[:3] + rows[-3:]:
        print(
            f"{r['name']:<18} {r['kwh_per_kwp']:>7.1f} kWh/kWp  heat {100 * r['heat_loss']:.1f}%  tilt {r['best_tilt']}"
        )
    print(
        f"population-weighted {bundle['kwh_per_kwp_population_weighted']} kWh/kWp, {time.time() - t0:.0f} s"
    )


if __name__ == "__main__":
    main()
