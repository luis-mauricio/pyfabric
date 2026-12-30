import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from pyfabric import Line, Plane, Stations, Stereonet, StructuralMap, read_stations, write_data
from pyfabric.notation import format_coordinate, parse_coordinate, parse_metres


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


SOUTH = -(22 + 57.125 / 60)


@pytest.mark.parametrize("text", [
    "22°57.125'S", "S 22°57.125'", "22º57,125′ S", "22°57'07.5\"S", "S22° 57´ 7.5´´",
    "-22°57.125'", "-22.9520833333", "22,9520833333 s", SOUTH,
])
def test_latitude(text):
    assert parse_coordinate(text, "latitude") == pytest.approx(SOUTH, abs=1e-9)


def test_side_without_a_letter():
    assert parse_coordinate("22°30'", "latitude") == 22.5
    assert parse_coordinate("22°30'", "latitude", "SW") == -22.5
    assert parse_coordinate("43", "longitude", "SW") == -43
    assert parse_coordinate("43 E", "longitude", "SW") == 43


def test_coordinates_next_to_the_equator():
    assert parse_coordinate(0.000004, "latitude") == 0.000004  # str() gives 4e-06
    assert parse_coordinate("-4.5e-06", "longitude") == -0.0000045
    assert parse_coordinate(4e-6, "latitude", "SW") == -4e-6
    with pytest.raises(ValueError, match="at most 90"):
        parse_coordinate(1e20, "latitude")


@pytest.mark.parametrize("text, axis, message", [
    ("43°10'O", "longitude", "needs the letter E or W"),
    ("22°S", "longitude", "needs the letter"),
    ("-22°S", "latitude", "not both"),
    ("22°60'S", "latitude", "below 60"),
    ("22.5°30'S", "latitude", "only the last part"),
    ("91", "latitude", "at most 90"),
    ("181 W", "longitude", "at most 180"),
    ("north", "latitude", "not understood"),
])
def test_wrong_coordinates(text, axis, message):
    with pytest.raises(ValueError, match=message):
        parse_coordinate(text, axis)


@pytest.mark.parametrize("text, value", [
    ("7465200", 7465200), ("7465200.5", 7465200.5), ("7465200,5", 7465200.5),
    ("7.465.200,5", 7465200.5), ("7,465,200.5", 7465200.5), ("7.465.200", 7465200),
    ("7 465 200 m", 7465200), ("345120.125", 345120.125), ("345.12", 345.12), (345.12, 345.12),
])
def test_metres(text, value):
    assert parse_metres(text) == value


def test_metres_do_not_guess():
    with pytest.raises(ValueError, match="decimals or thousands"):
        parse_metres("345.120")
    assert parse_metres("345.120", ".") == 345.12
    assert parse_metres("345.120", ",") == 345120
    with pytest.raises(ValueError, match="not understood"):
        parse_metres("7.46.200,5")


def test_format_coordinate():
    assert format_coordinate(SOUTH, "latitude") == "22°57.125'S"
    assert format_coordinate(-42.99999999, "longitude") == "43°00.000'W"
    assert format_coordinate(7.5, "longitude", 0) == "07°30'E"


def test_read_both(tmp_path):
    planes, lines = read_stations("data/stations.csv", "both")
    assert (len(planes), len(lines)) == (24, 8)
    assert planes.geographic and isinstance(planes.data, Plane) and isinstance(lines.data, Line)
    assert str(planes).splitlines()[0] == "22°29.771'S  43°01.758'W  109/40"
    path = tmp_path / "a.csv"
    path.write_text("lat;long;tipo;atitude\n22,5;43,5;P;N30E/30SE\n22,6;43,6;L;210/25\n")
    planes, lines = read_stations(path, "both", sector="SW")
    assert str(planes.data[0]) == "120/30" and (lines.x[0], lines.y[0]) == (-43.6, -22.6)
    path.write_text("lat,lon,type,azimuth,dip\n1,2,P,120,30\n")
    assert read_stations(path, "both")[1] is None
    path.write_text("lat,lon,type,azimuth,dip\n1,2,Q,120,30\n")
    with pytest.raises(ValueError, match='"plane" or "line"'):
        read_stations(path, "both")


def test_read_metres(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("E;N;dip_direction;dip\n683.000,5;7.461.000;120;30,5\n")
    stations = read_stations(path, "planes", system="UTM 23K")
    assert (stations.x[0], stations.y[0]) == (683000.5, 7461000)
    assert stations.data.dip[0] == 30.5 and stations.system == "UTM 23K"
    path.write_text("E,N,dip_direction,dip\n683.120,7461000,120,30\n")
    with pytest.raises(ValueError, match="decimals or thousands"):
        read_stations(path, "planes", system="UTM 23K")
    assert read_stations(path, "planes", system="UTM 23K", decimal=",").x[0] == 683120
    with pytest.raises(ValueError, match="latitude"):
        read_stations(path, "planes")


def test_excel_and_saving(tmp_path):
    path = tmp_path / "a.xlsx"
    pd.DataFrame({"Latitude": ["22°57'7.5\"S", "22°57'12.5\"S"], "Longitude": [-43.1, -43.2],
                  "Trend": [210, 30], "Plunge": [25, 10]}).to_excel(path, index=False)
    stations = read_stations(path, "lines")
    assert stations.y == pytest.approx([SOUTH, -(22 + 57 / 60 + 12.5 / 3600)])
    write_data(tmp_path / "b.csv", stations.data, latitude=stations.y, longitude=stations.x)
    again = read_stations(tmp_path / "b.csv", "lines")
    assert again.y == pytest.approx(stations.y, abs=1e-6)


def test_stations_need_one_system():
    with pytest.raises(TypeError, match="latitude and longitude, or"):
        Stations(Line(1, 2), latitude=1, easting=2)
    with pytest.raises(ValueError, match="need a system"):
        Stations(Line(1, 2), easting=1, northing=2)
    with pytest.raises(ValueError, match="1 measurements, 2"):
        Stations(Line(1, 2), latitude=[1, 2], longitude=[1, 2])
    chart = StructuralMap()
    chart.lines(Stations(Line(1, 2), easting=1, northing=2, system="UTM 23K"))
    with pytest.raises(ValueError, match="this map uses 'UTM 23K'"):
        chart.lines(Stations(Line(1, 2), easting=1, northing=2, system="UTM 24K"))


def symbol(artist):
    """Points of the symbol of one station, relative to it, x to the east and y to the north."""
    marker = artist._marker  # get_marker gives the shape without its rotation
    return marker.get_transform().transform(marker.get_path().vertices) * artist.get_markersize()


@pytest.mark.parametrize("azimuth", [0, 37, 90, 135, 200, 270, 359])
def test_symbols_against_fabric8(azimuth):
    chart = StructuralMap()
    chart.planes(Stations(Plane(azimuth, 30), latitude=50, longitude=7), size=100)
    ends = symbol(chart.ax.lines[0])
    theirs = np.array(fabric8.strike_symbol(azimuth, 100))
    assert ends == pytest.approx(theirs, abs=0.01)
    chart.lines(Stations(Line(azimuth, 30), latitude=50, longitude=7), size=100, station="tip")
    arrow = symbol(chart.ax.lines[1])
    tail, tip, _, left, right, _ = arrow
    theirs = np.array(fabric8.arrow_symbol(azimuth, 100))
    # The base of the head: 15 degrees on each side, at 1/5 of the length.
    ours = sorted(map(tuple, (left, right)))
    assert (tail, tip) == (pytest.approx(theirs[0], abs=0.01), pytest.approx((0, 0)))
    assert np.array(ours) == pytest.approx(np.array(sorted(map(tuple, theirs[1:]))), abs=0.01)


def test_arrow_starts_at_the_station():
    chart = StructuralMap()
    chart.lines(Stations(Line(90, 30), latitude=50, longitude=7), size=20)
    tail, tip, *_ = symbol(chart.ax.lines[0])
    assert tail == pytest.approx((0, 0)) and tip == pytest.approx((20, 0))


def test_directions_on_the_map_are_those_on_the_ground():
    """A station to the north-east on the ground is at 45 degrees on the map. Error 76."""
    latitude, step = 47, 0.02
    east = step / np.cos(np.radians(latitude))
    chart = StructuralMap()
    chart.planes(Stations(
        Plane([10, 20], [30, 30]), latitude=[latitude - step / 2, latitude + step / 2],
        longitude=[7, 7 + east],
    ))
    chart.figure.canvas.draw()
    (x1, y1), (x2, y2) = (
        chart.ax.transData.transform((line.get_xdata()[0], line.get_ydata()[0]))
        for line in chart.ax.lines
    )
    assert (x2 - x1) / (y2 - y1) == pytest.approx(1, abs=0.001)
    assert fabric8.map_direction(latitude, 45) == pytest.approx(55.7, abs=0.05)


@pytest.mark.parametrize("latitude, longitude", [
    ([50.587], [7.676]), ([50.585, 50.590], [7.668, 7.673]), ([50.0, 50.0], [7, 8]),
])
def test_every_station_is_inside_the_map(latitude, longitude):
    """Also a single station and areas smaller than 1 minute. Error 77."""
    n = len(latitude)
    chart = StructuralMap()
    chart.numbers(Stations(Plane([1] * n, [2] * n), latitude=latitude, longitude=longitude))
    west, east = chart.ax.get_xlim()
    south, north = chart.ax.get_ylim()
    assert all(west < x < east for x in longitude) and all(south < y < north for y in latitude)


def test_fabric8_leaves_stations_outside():
    """Error 77. Coordinates in minutes, north and east."""
    size, points = fabric8.map_positions([3035.234], [460.534])
    assert not all(0 <= x <= size[0] and 0 <= y <= size[1] for x, y in points)
    size, points = fabric8.map_positions([3035.1, 3035.4], [460.1, 460.4])
    assert not any(0 <= x <= size[0] and 0 <= y <= size[1] for x, y in points)
    size, points = fabric8.map_positions([3000.2, 3060.4], [420.1, 480.4])
    assert all(0 <= x <= size[0] and 0 <= y <= size[1] for x, y in points)


def test_margins_background_and_diagram(tmp_path):
    margins = ("43°02'W", "42°58'W", "22°32'S", "22°28'S")
    chart = StructuralMap(margins)
    pixels = np.random.default_rng(1).uniform(size=(20, 30, 3))
    plt.imsave(tmp_path / "area.png", pixels)
    chart.background(tmp_path / "area.png")
    planes, lines = read_stations("data/stations.csv", "both")
    chart.planes(planes, label="Foliation")
    chart.lines(lines, numbers=False)
    chart.numbers(lines)
    net = Stereonet(ax=chart.diagram(latitude="22°31'S", longitude="42°59'W"), caption=False)
    net.poles(planes.data)
    chart.legend()
    chart.save(tmp_path / "map.png")
    limits = [*chart.ax.get_xlim(), *chart.ax.get_ylim()]
    assert limits == pytest.approx([-(43 + 2 / 60), -(42 + 58 / 60), -(22 + 32 / 60),
                                    -(22 + 28 / 60)])
    assert chart.ax.images[0].get_extent() == pytest.approx(limits)
    box = net.ax.get_window_extent()  # 25 mm, centred at the place
    assert box.width / chart.figure.dpi * 25.4 == pytest.approx(25, abs=0.5)
    centre = chart.ax.transData.transform((-(42 + 59 / 60), -(22 + 31 / 60)))
    assert (box.x0 + box.width / 2, box.y0 + box.height / 2) == pytest.approx(centre, abs=1)


def test_wrong_options():
    with pytest.raises(ValueError, match="order west, east"):
        StructuralMap((2, 1, 3, 4)).background(np.zeros((2, 2)))
    with pytest.raises(ValueError, match="margins of the image"):
        StructuralMap().background(np.zeros((2, 2)))
    chart = StructuralMap(system="UTM 23K")
    chart.background(np.zeros((2, 2)), margins=(683000, 684000, 7461000, 7462000))
    with pytest.raises(ValueError, match="diameter"):
        chart.diagram(easting=683500, northing=7461500, diameter=0)
    with pytest.raises(ValueError, match='"tail" or "tip"'):
        chart.lines(Stations(Line(1, 2), easting=683500, northing=7461500, system="UTM 23K"),
                    station="middle")


def turned(data, row=0, **options):
    """Vertices of a symbol, in points from the station."""
    n = len(np.atleast_1d(data._azimuth))
    chart = StructuralMap()
    draw = chart.planes if isinstance(data, Plane) else chart.lines
    draw(Stations(data, latitude=[50] * n, longitude=[7] * n), size=20, **options)
    return symbol(chart.ax.lines[row]), [text.get_text() for text in chart.ax.texts]


def test_standard_symbols_of_planes():
    """FGDC-STD-013-2006, 6.1 to 6.4. The strike line has 5 mm, and here 20 points."""
    mm = 20 / 5
    flat, texts = turned(Plane([70], [0.4]))
    assert np.abs(flat).max() == pytest.approx(1.25 * mm, abs=0.02) and texts == []
    np.testing.assert_allclose(flat[-4:], [(-5, 0), (5, 0), (0, -5), (0, 5)], atol=0.01)
    # Vertical, with a strike to the north: 1 mm on each side.
    upright, texts = turned(Plane([90], [89.6]))
    np.testing.assert_allclose(
        upright, [(0, 10), (0, -10), (-mm, 0), (mm, 0)], atol=0.01)
    assert texts == []
    # Overturned, dipping to the east: the half circle is on the west.
    overturned, texts = turned(Plane([90], [65]), overturned=[True])
    np.testing.assert_allclose(overturned[:4], [(0, 10), (0, -10), (0, 0), (mm, 0)], atol=0.01)
    circle = np.array(overturned[4:])
    assert circle[:, 0].min() == pytest.approx(-0.625 * mm, abs=0.02)
    assert circle[:, 0].max() == pytest.approx(0, abs=0.01) and texts == ["65"]


def test_standard_symbols_of_lines():
    """FGDC-STD-013-2006, 9.5 and 9.7. The arrow has 6 mm, and here 20 points."""
    flat, texts = turned(Line([90], [0]))
    x = np.array(flat)[:, 0]
    assert (x.min(), x.max()) == pytest.approx((-10, 10), abs=0.01) and texts == []
    upright, texts = turned(Line([30], [90]))
    assert np.abs(upright).max() == pytest.approx(4.5 / 2 * 20 / 6, abs=0.02) and texts == []


def test_one_symbol_as_in_fabric8():
    for data in (Plane([30, 30, 30], [0, 40, 90]), Line([30, 30, 30], [0, 40, 90])):
        drawn = [turned(data, row, symbols="fabric8") for row in range(3)]
        np.testing.assert_allclose(drawn[0][0], drawn[1][0])
        np.testing.assert_allclose(drawn[2][0], drawn[1][0])
        assert drawn[0][1] == ["0", "40", "90"]


def test_legend_has_the_usual_symbol():
    chart = StructuralMap()
    chart.planes(Stations(Plane([30, 30], [0, 40]), latitude=[1, 1], longitude=[1, 2]), "Beds")
    labels = [line.get_label() for line in chart.ax.lines]
    assert labels[1] == "Beds (n = 2)" and labels[0].startswith("_")


def test_wrong_symbols():
    stations = Stations(Plane([30, 30], [20, 40]), latitude=[1, 1], longitude=[1, 2])
    for options, message in (
        ({"overturned": [True]}, "2 values"), ({"overturned": ["yes", "no"]}, "True or False"),
        ({"symbols": "x"}, "symbols must be"),
        ({"symbols": "fabric8", "overturned": [True, False]}, "no symbol"),
    ):
        with pytest.raises(ValueError, match=message):
            StructuralMap().planes(stations, **options)


def test_standard_symbols_of_the_foliation():
    """FGDC-STD-013-2006, 8.1.1 to 8.1.3. The strike line has 5 mm, and here 20 points."""
    mm = 20 / 5
    inclined, texts = turned(Plane([90], [55]), kind="foliation")
    np.testing.assert_allclose(
        inclined, [(0, 10), (0, -10), (0, 0), (mm, 0), (0, mm), (mm, 0), (0, -mm)], atol=0.01)
    assert texts == ["55"]
    upright, texts = turned(Plane([90], [90]), kind="foliation")
    diamond = np.array(upright[4:])
    assert np.hypot(*diamond.T).max() == pytest.approx(mm, abs=0.01) and texts == []
    flat, texts = turned(Plane([70], [0]), kind="foliation")
    flat = np.array(flat)
    assert np.abs(flat).max() == pytest.approx(1.25 * mm, abs=0.02) and texts == []
    side = np.hypot(*(flat[-9] - flat[-8]))
    assert side == pytest.approx(1.5 * mm, abs=0.02)
    stations = Stations(Plane([30], [20]), latitude=[1], longitude=[1])
    for options, message in (({"kind": "x"}, "kind must be"), ({"symbols": "fabric8"}, "no symbol"),
                             ({"overturned": [True]}, "only the bedding")):
        with pytest.raises(ValueError, match=message):
            StructuralMap().planes(stations, **{"kind": "foliation", **options})


@pytest.mark.parametrize("width, height", [(0.2, 0.05), (0.05, 0.2), (0.01, 0.01), (0.3, 0.01)])
@pytest.mark.parametrize("metres", [False, True])
def test_coordinates_do_not_overlap(width, height, metres):
    scale = 111000 if metres else 1
    x, y = [7.4 * scale, (7.4 + width) * scale], [47.2 * scale, (47.2 + height) * scale]
    places = {"easting": x, "northing": y, "system": "UTM 32N"} if metres else {
        "longitude": x, "latitude": y}
    chart = StructuralMap()
    chart.planes(Stations(Plane([10, 20], [30, 30]), **places))
    chart.figure.canvas.draw()
    for axis, side in ((chart.ax.xaxis, "x"), (chart.ax.yaxis, "y")):
        low, high = axis.get_view_interval()
        boxes = [getattr(label.get_window_extent(), f"interval{side}")
                 for tick, label in zip(axis.get_ticklocs(), axis.get_ticklabels())
                 if low <= tick <= high]
        assert len(boxes) >= 1
        assert all(b[0] > a[1] for a, b in zip(boxes, boxes[1:]))
