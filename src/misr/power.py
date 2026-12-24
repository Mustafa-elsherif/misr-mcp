"""NASA POWER's hourly weather for a point: fetch it, keep the raw answer, and read it back.

POWER (Prediction Of Worldwide Energy Resources, NASA Langley) gives hourly all-sky sunlight on a
horizontal surface, its direct and diffuse parts, air temperature at 2 m and wind at 10 m, from
the MERRA-2 reanalysis and CERES satellite data, on a half-degree grid.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

from .pv import Hours

API = "https://power.larc.nasa.gov/api/temporal/hourly/point"
PARAMETERS = ("ALLSKY_SFC_SW_DWN", "ALLSKY_SFC_SW_DNI", "ALLSKY_SFC_SW_DIFF", "T2M", "WS10M")
MISSING = -999.0
EGYPT = (21.9, 31.8, 24.6, 37.0)  # south, north, west, east


def url(lat: float, lon: float, year: int) -> str:
    q = {"parameters": ",".join(PARAMETERS), "community": "RE", "longitude": f"{lon}", "latitude": f"{lat}",
         "start": f"{year}0101", "end": f"{year}1231", "format": "JSON", "time-standard": "UTC"}  # fmt: skip
    return API + "?" + urllib.parse.urlencode(q, safe=",")


def check_point(lat: float, lon: float) -> None:
    s, n, w, e = EGYPT
    if not (s <= lat <= n and w <= lon <= e):
        raise ValueError(f"({lat}, {lon}) is outside Egypt's box {EGYPT}")


def fetch(lat: float, lon: float, year: int, out: Path, tries: int = 5) -> Path:
    """Save POWER's answer for one point and year; keep it if it is already there."""
    check_point(lat, lon)
    if out.exists():
        return out
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url(lat, lon, year), timeout=300) as r:  # noqa: S310 - fixed https API
                body = r.read(20 << 20)
            json.loads(body)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(body)
            return out
        except (OSError, ValueError):
            if attempt == tries - 1:
                raise
            time.sleep(10 * (attempt + 1))
    raise AssertionError("unreachable")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path) -> Hours:
    """Read a saved answer. Hours with a missing reading are dropped from every series."""
    doc = json.loads(path.read_text())
    p = doc["properties"]["parameter"]
    keys = sorted(p[PARAMETERS[0]])
    start = np.asarray(
        [calendar.timegm((int(k[:4]), int(k[4:6]), int(k[6:8]), int(k[8:10]), 0, 0)) for k in keys],
        dtype=np.float64,
    )
    cols = [np.asarray([p[name][k] for k in keys], dtype=np.float64) for name in PARAMETERS]
    ok = np.all([c != MISSING for c in cols], axis=0)
    ghi, dni, dhi, air, wind = (c[ok] for c in cols)
    return Hours(start=start[ok], ghi=ghi, dni=dni, dhi=dhi, air=air, wind=wind)
