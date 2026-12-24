"""Where the sun is: NOAA's solar position equations, vectorised.

Accurate to about 0.02 degrees between 1950 and 2050, checked against NREL's SPA in the tests.
"""

from __future__ import annotations

import numpy as np


def position(unix_seconds: np.ndarray, lat: float, lon: float) -> tuple[np.ndarray, np.ndarray]:
    """Apparent zenith and azimuth (degrees, azimuth clockwise from north) at UTC instants."""
    jd = np.asarray(unix_seconds, dtype=np.float64) / 86400.0 + 2440587.5
    t = (jd - 2451545.0) / 36525.0  # Julian centuries since J2000
    l0 = np.mod(280.46646 + t * (36000.76983 + 0.0003032 * t), 360.0)  # mean longitude
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)  # mean anomaly
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)  # orbit eccentricity
    mr = np.radians(m)
    c = (np.sin(mr) * (1.914602 - t * (0.004817 + 0.000014 * t)) + np.sin(2 * mr) * (0.019993 - 0.000101 * t)
         + np.sin(3 * mr) * 0.000289)  # fmt: skip
    true_long = l0 + c
    omega = 125.04 - 1934.136 * t
    app_long = true_long - 0.00569 - 0.00478 * np.sin(np.radians(omega))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * np.cos(np.radians(omega))
    decl = np.arcsin(np.sin(np.radians(eps)) * np.sin(np.radians(app_long)))
    y = np.tan(np.radians(eps) / 2) ** 2
    l0r = np.radians(l0)
    eq_time = 4 * np.degrees(
        y * np.sin(2 * l0r) - 2 * e * np.sin(mr) + 4 * e * y * np.sin(mr) * np.cos(2 * l0r)
        - 0.5 * y * y * np.sin(4 * l0r) - 1.25 * e * e * np.sin(2 * mr)
    )  # minutes  # fmt: skip
    minutes_utc = np.mod(np.asarray(unix_seconds, dtype=np.float64), 86400.0) / 60.0
    true_solar = np.mod(minutes_utc + eq_time + 4 * lon, 1440.0)
    hour_angle = np.radians(true_solar / 4 - 180)
    latr = np.radians(lat)
    cos_z = np.sin(latr) * np.sin(decl) + np.cos(latr) * np.cos(decl) * np.cos(hour_angle)
    zen = np.degrees(np.arccos(np.clip(cos_z, -1, 1)))
    # Atmospheric refraction (NOAA's approximation), so the zenith is the apparent one.
    elev = 90 - zen
    te = np.tan(np.radians(np.clip(elev, -0.575, 89.9)))
    refr = np.where(
        elev > 85, 0.0,
        np.where(elev > 5, 58.1 / te - 0.07 / te**3 + 0.000086 / te**5,
                 np.where(elev > -0.575, 1735 + elev * (-518.2 + elev * (103.4 + elev * (-12.79 + elev * 0.711))),
                          -20.772 / te)),
    ) / 3600  # fmt: skip
    zen_app = zen - refr
    az = np.degrees(
        np.arctan2(
            np.sin(hour_angle), np.cos(hour_angle) * np.sin(latr) - np.tan(decl) * np.cos(latr)
        )
    )
    return zen_app, np.mod(az + 180, 360)
