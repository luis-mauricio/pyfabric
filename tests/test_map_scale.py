"""Scale bar and north arrow. PROJ calculates the same angle in another way."""

import matplotlib.pyplot as plt
import numpy as np
import pytest
from pyproj import Proj

from pyfabric import Plane, Stations, Stereonet, StructuralMap, coordinate_system
from pyfabric.map_scale import _places, ground_length, length_text, round_length, true_north


@pytest.fixture(autouse=True)
def close():
    yield
    plt.close("all")


def drawn(area):
    """Parts of the scale and north, as they were given to Matplotlib."""
    area.figure.canvas.draw()
    return area._scale


def utm(system="SIRGAS 2000 / UTM 23S", x=(683000, 687000), y=(7461000, 7464000)):
    return Stations(Plane([10, 20], [30, 40]), easting=x, northing=y, system=system)


@pytest.mark.parametrize("system, x, y, east", [
    ("SIRGAS 2000 / UTM 23S", 684000, 7462000, True),  # south, and east of the meridian
    ("SIRGAS 2000 / UTM 23S", 316000, 7462000, False),
    ("WGS 84 / UTM 32N", 700000, 5200000, False),
    ("WGS 84 / UTM 32N", 300000, 5200000, True),
    ("EPSG:2056", 2700000, 1200000, False),
])
def test_true_north(system, x, y, east):
    angle = true_north(system, x, y)
    longitude, latitude, _ = _places(system, [x], [y])
    crs = coordinate_system(system)
    factors = Proj(crs.crs).get_factors(longitude[0], latitude[0])
    # PROJ gives the angle of the grid north from the true north.
    assert angle == pytest.approx(-factors.meridian_convergence, abs=1e-3)
    assert (angle > 0) == east and abs(angle) > 0.5
    assert 1 / ground_length(system, x, y, 5000) == pytest.approx(factors.parallel_scale, abs=1e-6)
    if crs.zone is not None:  # the usual formula, on a sphere
        away = np.radians(longitude[0] - (6 * crs.zone - 183))
        assert angle == pytest.approx(-np.degrees(np.arctan(
            np.tan(away) * np.sin(np.radians(latitude[0])))), abs=0.01)


def test_systems_without_a_datum_or_not_known():
    assert true_north("UTM 23K", 684000, 7462000) == pytest.approx(
        true_north("SAD 69 / UTM 23S", 684000, 7462000), abs=0.01)
    assert true_north("UTM 23", 684000, 7462000) is None  # north or south?
    assert true_north("Local", 1, 2) is None and ground_length("Local", 1, 2, 3) == 1
    assert true_north("geographic", -43, -22) == 0
    assert true_north("UTM 23K", 1e12, 1e12) is None


def test_lengths_on_the_ground():
    # One degree of longitude at the equator and at 60° (WGS 84).
    assert ground_length("geographic", 0, 0, 1) == pytest.approx(111319.49, abs=1)
    assert ground_length("geographic", 0, 60, 1) == pytest.approx(55800, abs=1)
    assert ground_length("geographic", 0, 95, 1) is None
    # The metres of the web maps are not those of the ground.
    assert ground_length("EPSG:3857", 0, 8399737.9, 1000) == pytest.approx(0.5, abs=0.002)
    assert [round_length(v) for v in (0.7, 1, 1.9, 4999, 5000, 99999)] == [
        0.5, 1, 1, 2000, 5000, 50000]
    assert [length_text(v) for v in (0.5, 500, 1000, 2500, 2e6)] == [
        "0.5 m", "500 m", "1 km", "2.5 km", "2,000 km"]


def test_the_bar_follows_the_zoom():
    area = StructuralMap(margins=(680000, 690000, 7460000, 7466000), system="UTM 23K")
    area.planes(utm("UTM 23K"))
    area.scale_and_north()
    length, part = drawn(area).bar()
    assert length == 2000 and part == pytest.approx(0.2, abs=1e-3)
    area.ax.set_xlim(684000, 685000)
    assert drawn(area).bar()[0] == 200
    assert area.north_angle == pytest.approx(0.70, abs=0.02)
    area.scale_and_north(length=750)
    assert drawn(area).bar()[0] == 750
    with pytest.raises(ValueError, match="too long"):
        area.scale_and_north(length=5000)
    area.scale_and_north(False, False)
    assert area._scale is None


def test_corner_with_fewer_stations(tmp_path):
    limits = (680000, 690000, 7460000, 7466000)
    area = StructuralMap(margins=limits, system="UTM 23K")
    area.planes(utm("UTM 23K", (689500, 680500), (7460500, 7460500)))  # both lower corners
    area.scale_and_north()
    block = drawn(area)
    x, y = block.corner(80, 50, 1)
    middle = area.ax.bbox.x0 + area.ax.bbox.width / 2, area.ax.bbox.y0 + area.ax.bbox.height / 2
    assert x > middle[0] and y > middle[1]
    Stereonet(ax=area.diagram(easting=689000, northing=7465500), caption=False)
    area.figure.canvas.draw()
    x, y = block.corner(80, 50, 1)
    assert x < middle[0] and y > middle[1]
    area.scale_and_north(place="lower left")
    x, y = drawn(area).corner(80, 50, 1)
    assert x < middle[0] and y < middle[1]
    for ending in ("png", "svg", "pdf"):
        area.save(tmp_path / f"a.{ending}", dpi=72)
    # The letters are drawings in the file, because of their white border.
    area.scale_and_north(False, False)
    area.save(tmp_path / "b.svg", dpi=72)
    paths = [(tmp_path / name).read_text("utf-8").count("<path") for name in ("a.svg", "b.svg")]
    assert paths[0] >= paths[1] + 4  # two halves of the bar, the arrow and the letters


def test_arrow_turns_to_the_true_north(monkeypatch):
    from pyfabric import map_scale
    shapes = []
    monkeypatch.setattr(map_scale, "Polygon", lambda xy, **o: (
        shapes.append(np.array(xy)), plt.Polygon(xy, **o))[1])
    monkeypatch.setattr(map_scale, "true_north", lambda *_: 90)
    area = StructuralMap()
    area.planes(utm())
    area.scale_and_north()
    drawn(area)
    tip, _, notch, _ = shapes[-1]
    assert tip[0] > notch[0] and tip[1] == pytest.approx(notch[1])  # to the right: clockwise


def test_wrong_options():
    area = StructuralMap()
    with pytest.raises(ValueError, match="draw the data first"):
        area.scale_and_north()
    area.planes(utm())
    with pytest.raises(ValueError, match="place must be"):
        area.scale_and_north(place="middle")
    with pytest.raises(ValueError, match="greater than 0"):
        area.scale_and_north(length=0)


def test_symbols_of_the_legend_are_beside_their_text():
    from pyfabric import Line
    area = StructuralMap()
    area.planes(utm(), "Bedding")
    for i, station in enumerate(("tail", "tip")):
        area.lines(Stations(Line([40, 40], [20, 25]), easting=[683000, 687000],
                            northing=[7461000, 7464000], system="SIRGAS 2000 / UTM 23S"),
                   f"Lines {i}", station=station)
    area.legend()
    area.figure.canvas.draw()
    legend = area.ax.get_legend()
    handles = getattr(legend, "legend_handles", None) or legend.legendHandles
    for line, text in zip(handles, legend.get_texts()):
        marker = line._marker
        shape = marker.get_path().transformed(marker.get_transform())
        low, high = shape.vertices.min(axis=0), shape.vertices.max(axis=0)
        assert (low + high)[1] == pytest.approx(0, abs=0.1)
        box, (_, y) = text.get_window_extent(), line.get_transform().transform(line.get_xydata()[0])
        assert box.y0 < y < box.y1
    # The arrow of the legend is as long as those of the map.
    drawn_line = next(one for one in area.ax.lines if one.get_label().startswith("Lines 0"))
    assert handles[1].get_markersize() == pytest.approx(drawn_line.get_markersize() / 2)
