"""Write the page's data: docs/site/data.json (the bundle without per-year detail) and map.json.

python scripts/site_data.py NATURAL_EARTH_REPO
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parents[1]
KEEP = ("name", "name_ar", "iso", "population", "lat", "lon", "kwh_per_kwp", "kwh_per_kwp_range", "best_tilt",
        "heat_loss", "ghi_kwh_m2", "air_c", "cell_c_in_sun", "monthly", "monthly_heat_loss", "settings")  # fmt: skip
W, N, SCALE = 24.6, 31.8, 48.0  # pixels per degree of latitude
KX = math.cos(math.radians(27))


def project(lon: float, lat: float) -> tuple[float, float]:
    return round((lon - W) * SCALE * KX, 1), round((N - lat) * SCALE, 1)


def path(geom) -> str:
    parts = []
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        for ring in poly[:1]:  # outer rings only
            pts = [project(x, y) for x, y in ring]
            parts.append("M" + " L".join(f"{x} {y}" for x, y in pts) + "Z")
    return "".join(parts)


def main(ne_repo: Path) -> None:
    b = json.loads((ROOT / "src/misr/data/solar.json").read_text())
    rows = [{k: r[k] for k in KEEP} for r in b["governorates"]]
    data = {
        k: b[k] for k in ("years", "system", "population", "kwh_per_kwp_population_weighted")
    } | {"governorates": rows}
    site = ROOT / "docs/site"
    (site / "data.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    doc = json.loads((ne_repo / "geojson/ne_10m_admin_1_states_provinces.geojson").read_text())
    shapes = {}
    for f in doc["features"]:
        if f["properties"].get("adm0_a3") != "EGY":
            continue
        g = shape(f["geometry"]).simplify(0.03, preserve_topology=True)
        shapes[f["properties"]["iso_3166_2"]] = path(mapping(g))
    w, h = project(37.0, 21.9)
    points = {r["iso"]: project(r["lon"], r["lat"]) for r in rows}
    (site / "map.json").write_text(
        json.dumps({"width": w, "height": h, "shapes": shapes, "points": points}) + "\n"
    )
    print(
        f"data.json {len(rows)} governorates; map.json {sum(map(len, shapes.values())):,} characters of paths"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
