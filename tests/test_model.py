"""Each step of the model against pvlib, the reference implementation."""

import numpy as np
import pytest

from misr import pv, sun

pd = pytest.importorskip("pandas")
pvlib = pytest.importorskip("pvlib")

RNG = np.random.default_rng(7)
N = 4000


@pytest.mark.parametrize(("lat", "lon"), [(24.51, 32.90), (31.18, 29.93), (30.06, 31.32)])
def test_sun_position_matches_nrel_spa(lat, lon):
    times = pd.date_range("2023-01-01", periods=24 * 365, freq="h", tz="UTC") + pd.Timedelta(
        minutes=30
    )
    seconds = (times - pd.Timestamp("1970-01-01", tz="UTC")).total_seconds().to_numpy()
    ref = pvlib.solarposition.get_solarposition(times, lat, lon, method="nrel_numpy")
    zen, az = sun.position(seconds, lat, lon)
    up = ref.apparent_zenith.to_numpy() < 90
    assert np.abs(zen - ref.apparent_zenith.to_numpy())[up].max() < 0.03
    assert np.abs((az - ref.azimuth.to_numpy() + 180) % 360 - 180)[up].max() < 0.06


def weather():
    zen, saz = RNG.uniform(0, 89, N), RNG.uniform(0, 360, N)
    ghi, dni, dhi = RNG.uniform(0, 1100, N), RNG.uniform(0, 1000, N), RNG.uniform(0, 400, N)
    return zen, saz, ghi, dni, dhi


@pytest.mark.parametrize(("tilt", "azimuth"), [(0, 180), (25, 180), (40, 135), (15, 270)])
def test_plane_of_array_is_the_isotropic_sky(tilt, azimuth):
    zen, saz, ghi, dni, dhi = weather()
    s = pv.System(tilt=tilt, azimuth=azimuth)
    beam, sky, ground, aoi = pv.plane_of_array(s, ghi, dni, dhi, zen, saz)
    ref = pvlib.irradiance.get_total_irradiance(
        tilt, azimuth, zen, saz, dni, ghi, dhi, albedo=s.albedo, model="isotropic"
    )
    assert np.allclose(beam + sky + ground, np.asarray(ref["poa_global"]), atol=1e-9)
    assert np.allclose(aoi, pvlib.irradiance.aoi(tilt, azimuth, zen, saz), atol=1e-9)


def test_glass_temperature_and_power_match_pvlib():
    zen, saz, ghi, dni, dhi = weather()
    s = pv.System()
    beam, sky, ground, aoi = pv.plane_of_array(s, ghi, dni, dhi, zen, saz)
    assert np.allclose(pv.iam(s, aoi), pvlib.iam.ashrae(aoi, b=0.05), atol=1e-12)
    poa, air, wind = beam + sky + ground, RNG.uniform(5, 45, N), RNG.uniform(0, 10, N)
    cell = pv.cell_temperature(s, poa, air, wind)
    assert np.allclose(cell, pvlib.temperature.faiman(poa, air, wind, 25, 6.84))
    dc = pvlib.pvsystem.pvwatts_dc(poa, cell, 1.0, -0.0037) * (1 - 0.14)
    ac = pvlib.inverter.pvwatts(dc, (1 / 1.2) / 0.96, eta_inv_nom=0.96)
    assert np.allclose(pv.ac_power(s, poa, cell), ac, atol=1e-12)


def test_no_sun_no_power_and_heat_costs_output():
    s = pv.System()
    assert pv.ac_power(s, np.zeros(3), np.full(3, 30.0)).sum() == 0
    hot = pv.ac_power(s, np.full(1, 800.0), np.full(1, 65.0))
    cool = pv.ac_power(s, np.full(1, 800.0), np.full(1, 25.0))
    assert hot[0] < cool[0] * 0.87
