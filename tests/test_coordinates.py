"""Conversion of coordinates, against formulas and parameters from other sources."""

import numpy as np
import pytest

from pyfabric import (
    Line, Plane, Stations, StructuralMap, convert_coordinates, coordinate_system, read_stations,
)

GRS80, SAD69 = (6378137, 1 / 298.257222101), (6378160, 1 / 298.25)


def utm(latitude, longitude, zone, ellipsoid, south):
    """Transverse Mercator with the series of Kruger, to the third order."""
    a, f = ellipsoid
    n = f / (2 - f)
    radius = a / (1 + n) * (1 + n**2 / 4 + n**4 / 64)
    alpha = (n / 2 - 2 * n**2 / 3 + 5 * n**3 / 16, 13 * n**2 / 48 - 3 * n**3 / 5, 61 * n**3 / 240)
    phi, away = np.radians(latitude), np.radians(longitude - (6 * zone - 183))
    e = 2 * np.sqrt(n) / (1 + n)
    t = np.sinh(np.arctanh(np.sin(phi)) - e * np.arctanh(e * np.sin(phi)))
    xi, eta = np.arctan2(t, np.cos(away)), np.arctanh(np.sin(away) / np.hypot(1, t))
    east = eta + sum(c * np.cos(2 * j * xi) * np.sinh(2 * j * eta) for j, c in enumerate(alpha, 1))
    north = xi + sum(c * np.sin(2 * j * xi) * np.cosh(2 * j * eta) for j, c in enumerate(alpha, 1))
    return 500000 + 0.9996 * radius * east, 1e7 * south + 0.9996 * radius * north


def shifted(latitude, longitude, first, second, shift):
    """Another datum, by a translation of the centre of the ellipsoid."""
    (a, f), (phi, lam) = first, np.radians([latitude, longitude])
    square = f * (2 - f)
    normal = a / np.sqrt(1 - square * np.sin(phi)**2)
    x, y, z = np.array([normal * np.cos(phi) * np.cos(lam), normal * np.cos(phi) * np.sin(lam),
                        normal * (1 - square) * np.sin(phi)]) + np.reshape(shift, (3, 1))
    (a, f), distance = second, np.hypot(x, y)
    square, phi = f * (2 - f), np.arctan2(z, distance)
    for _ in range(10):
        normal = a / np.sqrt(1 - square * np.sin(phi)**2)
        phi = np.arctan2(z + square * normal * np.sin(phi), distance)
    return np.degrees(phi), np.degrees(np.arctan2(y, x))


LATITUDE, LONGITUDE = np.array([-22.95, -20.1, -3.2]), np.array([-43.2, -44.9, -42.3])


def places(latitude=LATITUDE, longitude=LONGITUDE):
    n = len(latitude)
    return Stations(Plane(np.arange(n) * 10, np.arange(n) * 5 + 10),
                    latitude=latitude, longitude=longitude)


def test_utm_against_the_formulas():
    done = convert_coordinates(places(), "SIRGAS 2000", "SIRGAS 2000 / UTM 23S")
    east, north = utm(LATITUDE, LONGITUDE, 23, GRS80, True)
    np.testing.assert_allclose(done.stations.x, east, atol=0.001)
    np.testing.assert_allclose(done.stations.y, north, atol=0.001)
    assert done.accuracy == 0 and "nothing is lost" in str(done)
    assert done.stations.system == "SIRGAS 2000 / UTM 23S"
    np.testing.assert_array_equal(done.stations.data.dip, [10, 15, 20])
    back = convert_coordinates(done.stations, done.stations.system, "SIRGAS 2000").stations
    np.testing.assert_allclose((back.y, back.x), (LATITUDE, LONGITUDE), atol=1e-9)


def test_sad69_against_the_parameters_of_ibge():
    """IBGE, R.PR 01/2005, quoted in its magazine Ponto de Referencia."""
    done = convert_coordinates(places(), "SAD 69", "SIRGAS 2000")
    latitude, longitude = shifted(LATITUDE, LONGITUDE, SAD69, GRS80, (-67.35, 3.88, -38.22))
    np.testing.assert_allclose(done.stations.y, latitude, atol=1e-8)  # 1 mm
    np.testing.assert_allclose(done.stations.x, longitude, atol=1e-8)
    assert 0 < done.accuracy <= 5
    # All at once, in metres. The points move more than 50 m.
    x, y = utm(LATITUDE, LONGITUDE, 23, SAD69, True)
    old = Stations(Line([1, 2, 3], [4, 5, 6]), easting=x, northing=y, system="UTM 23K")
    new = convert_coordinates(old, "SAD 69 / UTM 23K", "SIRGAS 2000 / UTM").stations
    np.testing.assert_allclose((new.x, new.y), utm(latitude, longitude, 23, GRS80, True),
                               atol=0.002)
    assert np.hypot(new.x - x, new.y - y).min() > 50


def test_swiss_coordinates():
    """The beds of the Weissenstein came from LV95, by the approximate formulas."""
    beds = read_stations("data/real/weissenstein_beds.csv", "planes")
    done = convert_coordinates(beds, "WGS 84", "EPSG:2056")
    y, x = (beds.x * 3600 - 26782.5) / 1e4, (beds.y * 3600 - 169028.66) / 1e4
    east = 2600072.37 + 211455.93 * y - 10938.51 * y * x - 0.36 * y * x**2 - 44.54 * y**3
    north = (1200147.07 + 308807.95 * x + 3745.25 * y**2 + 76.63 * x**2
             - 194.56 * y**2 * x + 119.79 * x**3)
    assert np.hypot(done.stations.x - east, done.stations.y - north).max() < 1.5


@pytest.mark.parametrize("text, name", [
    ("sirgas2000", "SIRGAS 2000"), ("SAD69 UTM zone 23k", "SAD 69 / UTM 23S"),
    ("WGS 84 / UTM 32T", "WGS 84 / UTM 32N"), ("WGS84, UTM 23 S", "WGS 84 / UTM 23S"),
    ("Córrego Alegre 1970-72/UTM 22J", "Corrego Alegre 1970-72 / UTM 22S"),
    ("4674", "SIRGAS 2000"), ("epsg:31983", "SIRGAS 2000 / UTM 23S"), ("EPSG:2056", "EPSG:2056"),
])
def test_names(text, name):
    system = coordinate_system(text)
    assert str(system) == name and coordinate_system(name).crs == system.crs


def test_codes_and_names_are_the_same():
    for code, name in ((31983, "SIRGAS 2000 / UTM 23S"), (32632, "WGS 84 / UTM 32N"),
                       (29193, "SAD 69 / UTM 23S"), (22523, "Corrego Alegre 1970-72 / UTM 23S")):
        latitude, longitude = (47.2, 7.5) if code == 32632 else (-22.95, -43.2)
        source = "WGS 84" if code == 32632 else "SIRGAS 2000"
        one, two = (convert_coordinates(places([latitude], [longitude]), source, target)
                    for target in (f"EPSG:{code}", name))
        np.testing.assert_allclose(one.stations.x, two.stations.x, atol=1e-6)
        np.testing.assert_allclose(one.stations.y, two.stations.y, atol=1e-6)
        assert one.source.datum == two.source.datum and one.target.datum == two.target.datum


@pytest.mark.parametrize("text, message", [
    ("UTM 23K", "also the datum"), ("SAD 69 / UTM", "zone and N or S"),
    ("SAD 69 / UTM 23", "zone and N or S"), ("SAD 69 / UTM 61S", "from 1 to 60"),
    ("WGS 84 / UTM 23I", "no UTM zone"), ("Corrego Alegre", "1970-72"), ("x", "not known"),
    ("EPSG:99999", "no coordinate system"), ("EPSG:4807", "cannot be used"),
    ("EPSG:2263", "cannot be used"),  # in feet
])
def test_wrong_systems(text, message):
    with pytest.raises(ValueError, match=message):
        coordinate_system(text)


def test_no_guess():
    """Without a known method, or if the place is not where the datum is used."""
    for source, latitude, longitude in (("EPSG:5524", -22.9, -43.2), ("SAD 69", 47.2, 7.5)):
        with pytest.raises(ValueError, match="no reliable conversion"):
            convert_coordinates(places([latitude], [longitude]), source, "WGS 84")
    metres = Stations(Plane([10], [20]), easting=[683000], northing=[7461000], system="a")
    with pytest.raises(ValueError, match="no reliable conversion"):
        convert_coordinates(metres, "SAD 69 / UTM 23N", "WGS 84")
    with pytest.raises(ValueError, match="in metres"):
        convert_coordinates(metres, "WGS 84", "SAD 69")
    with pytest.raises(ValueError, match="latitudes and longitudes"):
        convert_coordinates(places(), "WGS 84 / UTM 23S", "SAD 69")


def test_zone_of_the_data():
    done = convert_coordinates(places([-20, -20], [-47.9, -44]), "WGS 84", "WGS 84 / UTM")
    assert done.target.name == "WGS 84 / UTM 23S" and done.outside == 0
    done = convert_coordinates(places([-20, -20], [-48.5, -44]), "WGS 84", "WGS 84 / UTM 23S")
    assert done.outside == 1 and "1 stations are outside zone 23" in str(done)
    chart = StructuralMap()
    chart.planes(done.stations)
    assert "WGS 84 / UTM 23S" in chart.ax.get_xlabel()
