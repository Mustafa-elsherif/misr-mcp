"""misr serve | estimate | compare

misr serve                              # the MCP server on stdin and stdout
misr estimate Aswan --kwp 3             # one rooftop, in English or Arabic
misr estimate الإسكندرية --facing west --tilt 10
misr compare --sort heat_loss
"""

from __future__ import annotations

import argparse
import json
import sys

from . import mcp
from .tools import FACINGS, SORTS, ToolError, compare_governorates, rooftop_estimate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="misr", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("serve", help="run the MCP server over stdio")
    e = sub.add_parser("estimate", help="one rooftop system")
    e.add_argument("governorate")
    e.add_argument("--kwp", type=float, default=1.0)
    e.add_argument("--tilt", type=float)
    e.add_argument("--facing", choices=FACINGS, default="south")
    e.add_argument("--json", action="store_true")
    c = sub.add_parser("compare", help="rank the governorates")
    c.add_argument("--sort", choices=SORTS, default="kwh_per_kwp")
    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            mcp.serve(sys.stdin, sys.stdout)
        elif args.command == "estimate":
            q = {"governorate": args.governorate, "kwp": args.kwp, "facing": args.facing}
            if args.tilt is not None:
                q["tilt"] = args.tilt
            r = rooftop_estimate(q)
            if args.json:
                print(json.dumps(r, ensure_ascii=False, indent=1))
                return 0
            print(
                f"{r['governorate']} ({r['governorate_ar']}): {r['kwp']:g} kWp facing {r['facing']} at {r['tilt']} degrees"
            )
            print(
                f"  {r['kwh_per_year']:,} kWh a year, {r['kwh_per_year_range'][0]:,} to {r['kwh_per_year_range'][1]:,} over 2020-2024"
            )
            print("  " + "  ".join(f"{m} {v:.0f}" for m, v in r["kwh_by_month"].items()))
            print(f"  heat costs {r['heat_loss_percent']}% of output. {r['limits']}")
        else:
            rows = compare_governorates({"sort_by": args.sort})["governorates"]
            print(f"{'governorate':<18}{'kWh/kWp':>9}{'heat':>7}{'sun kWh/m2':>12}{'people':>13}")
            for r in rows:
                print(
                    f"{r['name']:<18}{r['kwh_per_kwp']:>9.0f}{r['heat_loss_percent']:>6.1f}%{r['ghi_kwh_m2']:>12.0f}{r['population']:>13,}"
                )
    except ToolError as exc:
        print(f"misr: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
