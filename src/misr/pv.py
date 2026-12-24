"""From sunlight and air temperature to a rooftop system's output, PVWatts-style.

Each step is a published model, written out here and checked against pvlib in the tests:

1. sunlight on the tilted panel: the isotropic sky (Liu and Jordan, 1963) with ground reflection;
2. the panel's glass reflects more at low sun: the ASHRAE incidence-angle modifier, b0 = 0.05;
3. cell temperature: Faiman (2008), U0 = 25 and U1 = 6.84 W/m2K;
4. DC power: PVWatts v5, a temperature coefficient of -0.37% per degree above 25 C;
5. losses before the inverter, 14% (PVWatts' default), and the PVWatts inverter, 96% nominal.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import sun


@dataclass(frozen=True)
class System:
    tilt: float = 25.0  # degrees from horizontal
    azimuth: float = 180.0  # degrees clockwise from north; 180 faces south
    albedo: float = 0.25
    gamma: float = -0.0037  # per degree C
    losses: float = 0.14
    inverter: float = 0.96
    dc_ac: float = 1.2  # DC rating over the inverter's AC rating
    u0: float = 25.0
    u1: float = 6.84
    b0: float = 0.05


def angle_of_incidence(
    tilt: float, azimuth: float, zenith: np.ndarray, sun_az: np.ndarray
) -> np.ndarray:
    t, a = np.radians(tilt), np.radians(azimuth)
    z, s = np.radians(zenith), np.radians(sun_az)
    cos = np.cos(z) * np.cos(t) + np.sin(z) * np.sin(t) * np.cos(s - a)
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def plane_of_array(sys: System, ghi, dni, dhi, zenith, sun_az):
    """Beam, sky and ground light on the panel, W/m2."""
    aoi = angle_of_incidence(sys.tilt, sys.azimuth, zenith, sun_az)
    beam = np.where(aoi < 90, dni * np.cos(np.radians(aoi)), 0.0)
    beam = np.where(zenith < 90, beam, 0.0)
    sky = dhi * (1 + np.cos(np.radians(sys.tilt))) / 2
    ground = ghi * sys.albedo * (1 - np.cos(np.radians(sys.tilt))) / 2
    return np.maximum(beam, 0), np.maximum(sky, 0), np.maximum(ground, 0), aoi


def iam(sys: System, aoi):
    """ASHRAE incidence-angle modifier: the share of beam light the glass lets through."""
    with np.errstate(divide="ignore", invalid="ignore"):
        m = 1 - sys.b0 * (1 / np.cos(np.radians(aoi)) - 1)
    return np.where((aoi < 90) & (m > 0), np.minimum(m, 1), 0.0)


def cell_temperature(sys: System, poa, air, wind):
    return air + poa / (sys.u0 + sys.u1 * wind)


def ac_power(sys: System, poa_eff, cell, kwp: float = 1.0):
    """AC output in kW of a system with kwp of panels."""
    pdc0 = kwp
    dc = pdc0 * poa_eff / 1000 * (1 + sys.gamma * (cell - 25))
    dc = np.maximum(dc, 0) * (1 - sys.losses)
    # PVWatts v5 inverter
    pac0 = pdc0 / sys.dc_ac
    pdc0_inv = pac0 / sys.inverter
    zeta = np.where(dc > 0, dc / pdc0_inv, 0.0)
    eta = np.where(
        zeta > 0,
        sys.inverter / 0.9637 * (-0.0162 * zeta - 0.0059 / np.where(zeta > 0, zeta, 1) + 0.9858),
        0.0,
    )
    ac = np.minimum(eta * dc, pac0)
    return np.maximum(ac, 0)


@dataclass
class Hours:
    """One location's hourly weather: UTC seconds at the start of each hour and the readings."""

    start: np.ndarray
    ghi: np.ndarray
    dni: np.ndarray
    dhi: np.ndarray
    air: np.ndarray
    wind: np.ndarray


def simulate(
    hours: Hours, lat: float, lon: float, sys: System = System(), kwp: float = 1.0
) -> dict:
    """Hourly AC energy (kWh) for the location, and the same with the cells held at 25 C."""
    zen, az = sun.position(hours.start + 1800, lat, lon)  # the middle of each hour
    beam, sky, ground, aoi = plane_of_array(sys, hours.ghi, hours.dni, hours.dhi, zen, az)
    poa = beam + sky + ground
    eff = beam * iam(sys, aoi) + sky + ground
    cell = cell_temperature(sys, poa, hours.air, hours.wind)
    return {
        "poa": poa,
        "cell": cell,
        "ac": ac_power(sys, eff, cell, kwp),
        "ac_cool": ac_power(sys, eff, np.full_like(cell, 25.0), kwp),
    }
