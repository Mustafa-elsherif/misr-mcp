"""Rebuild src/misr/data/governorates.json: Egypt's 27 governorates, their people and where they live.

Boundaries: Natural Earth 1:10m admin-1, commit ca96624 (public domain).
People: Meta and CIESIN's High Resolution Settlement Layer v1.5 (CC BY 4.0), summed to 30
arc-seconds. Each governorate's point is its population-weighted centre, where the solar
estimate is made, so it falls where people live rather than in the empty desert.

    python scripts/governorates.py NATURAL_EARTH_REPO
Needs rasterio, shapely and network access to dataforgood-fb-data.s3.amazonaws.com.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio import features
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT

NE_COMMIT = "ca96624a56bd078437bca8184e78163e5039ad19"
HRSL = "https://dataforgood-fb-data.s3.amazonaws.com/hrsl-cogs/hrsl_general/v1.5/cog_globallat_{}_lon_{}_general-v1.5.{}.tif"
TILES = [(20, 20, 4), (20, 30, 5), (30, 20, 2), (30, 30, 3)]  # the latest version of each tile
W, S, E, N, RES = 24.6, 21.9, 37.0, 31.8, 1 / 120


def population() -> np.ndarray:
    cols, rows = round((E - W) / RES), round((N - S) / RES)
    grid = np.zeros((rows, cols))
    ca = (
        {"GDAL_CURL_CA_BUNDLE": os.environ["CURL_CA_BUNDLE"]}
        if os.environ.get("CURL_CA_BUNDLE")
        else {}
    )
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", **ca):
        for la, lo, v in TILES:
            with rasterio.open(HRSL.format(la, lo, v)) as r:
                b = r.bounds
                w0, s0, e0, n0 = max(W, b.left), max(S, b.bottom), min(E, b.right), min(N, b.top)
                c0, c1 = round((w0 - W) / RES), round((e0 - W) / RES)
                r0, r1 = round((N - n0) / RES), round((N - s0) / RES)
                sub = Affine(RES, 0, W + c0 * RES, 0, -RES, N - r0 * RES)
                with WarpedVRT(r, crs=r.crs, transform=sub, width=c1 - c0, height=r1 - r0,
                               resampling=Resampling.sum, src_nodata=r.nodata, nodata=0) as vrt:  # fmt: skip
                    grid[r0:r1, c0:c1] += np.clip(np.nan_to_num(vrt.read(1).astype(float)), 0, None)
    return grid


def main(ne_repo: Path) -> None:
    doc = json.loads((ne_repo / "geojson/ne_10m_admin_1_states_provinces.geojson").read_text())
    egypt = sorted((f for f in doc["features"] if f["properties"].get("adm0_a3") == "EGY"),
                   key=lambda f: f["properties"]["name"])  # fmt: skip
    grid = population()
    t = Affine(RES, 0, W, 0, -RES, N)
    label = features.rasterize([(f["geometry"], i + 1) for i, f in enumerate(egypt)], out_shape=grid.shape,
                               transform=t, fill=0, dtype="int16")  # fmt: skip
    rows, cols = np.indices(grid.shape)
    lon, lat = W + (cols + 0.5) * RES, N - (rows + 0.5) * RES
    out = []
    for i, f in enumerate(egypt):
        m = label == i + 1
        p = grid[m]
        out.append({"name": f["properties"]["name"], "name_ar": f["properties"]["name_ar"].replace("محافظة ", ""),
                    "iso": f["properties"]["iso_3166_2"], "population": round(float(p.sum())),
                    "lat": round(float((lat[m] * p).sum() / p.sum()), 4),
                    "lon": round(float((lon[m] * p).sum() / p.sum()), 4)})  # fmt: skip
    target = Path(__file__).resolve().parents[1] / "src/misr/data/governorates.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(out)} governorates, {sum(o['population'] for o in out):,} people")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
