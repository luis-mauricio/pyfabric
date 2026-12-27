import math

import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.backend_bases import FigureCanvasBase, KeyEvent, MouseEvent

from pyfabric import (
    FryDiagram,
    Line,
    Plane,
    Stereonet,
    angle_between,
    click_points,
    dip_isogons,
    ellipse_axes,
    fold_shape,
    line_angles,
    line_directions,
    picture_points,
    picture_stations,
    pictures,
    project,
    projection_strain,
    stereonet_points,
    unproject,
)

PROJECTIONS = ("equal_area", "equal_angle", "orthographic", "kavraiskii")


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


# Stereonets

def on_picture(line, west, east, projection="equal_area", hemisphere="lower"):
    """Pixels of lines on a stereonet with the given east-west diameter."""
    west, east = np.array(west, dtype=float), np.array(east, dtype=float)
    right = (east - west) / 2
    down = np.array([-right[1], right[0]])
    x, y = project(line, projection, hemisphere)
    return (west + east) / 2 + np.outer(x, right) - np.outer(y, down)


@pytest.mark.parametrize("hemisphere", ["lower", "upper"])
@pytest.mark.parametrize("projection", PROJECTIONS)
@pytest.mark.parametrize("east", [(700, 400), (650, 250), (100, 700), (-500, 400)])
def test_reconstruction(projection, hemisphere, east):
    lines = Line([10, 95, 200, 310], [5, 40, 60, 85])
    points = on_picture(lines, (100, 400), east, projection, hemisphere)
    found = stereonet_points(points, (100, 400), east, "lines", projection, hemisphere)
    assert np.all(angle_between(found, lines) < 1e-5)


def test_reconstruction_of_planes():
    planes = Plane([120, 300], [30, 75])
    points = on_picture(planes.pole, (0, 300), (600, 300))
    found = stereonet_points(points, (0, 300), (600, 300), data="poles")
    assert np.all(angle_between(found, planes) < 1e-5)


@pytest.mark.parametrize("projection", PROJECTIONS)
@pytest.mark.parametrize("planes", [False, True])
def test_reconstruction_as_in_fabric8(projection, planes):
    rng = np.random.default_rng(8)
    points = np.array([p for p in rng.integers(0, 661, (400, 2)) if math.dist(p, (330, 330)) < 325])
    data = "poles" if planes else "lines"
    found = stereonet_points(points, (0, 330), (660, 330), data, projection)
    angles = found._azimuth, found._inclination
    for (x, y), azimuth, inclination in zip(points, *angles):
        expected = fabric8.reconstruct(x, y, 660, projection, planes)
        # A click level with the centre is moved by one pixel in Fabric8.
        slack = math.degrees(1 / max(abs(x - 330), 1)) if y == 330 else 0
        difference = abs((azimuth - expected[0] + 180) % 360 - 180)
        assert difference <= 0.5 + slack + 1e-6
        assert abs(inclination - expected[1]) <= 0.5 + 1e-6


def test_points_near_the_edge():
    found = stereonet_points((100.8, 50), (0, 50), (100, 50))
    assert (found.trend, found.plunge) == (pytest.approx(90), pytest.approx(0, abs=1e-6))
    with pytest.raises(ValueError, match="point 2 is outside"):
        stereonet_points([(50, 50), (103, 50)], (0, 50), (100, 50))


@pytest.mark.parametrize("options, message", [
    ({"west": (5, 5)}, "same point"), ({"data": "planes"}, '"lines" or "poles"'),
    ({"projection": "schmidt"}, "projection must be"), ({"west": [(0, 5), (1, 5)]}, "one point"),
])
def test_wrong_stereonet(options, message):
    with pytest.raises(ValueError, match=message):
        stereonet_points((4, 5), **{"west": (0, 5), "east": (5, 5), **options})


@pytest.mark.parametrize("west, east", [((20, 60), (100, 60)), ((30, 30), (90, 90)), (None, None)])
def test_background_of_a_stereonet(west, east):
    net = Stereonet()
    limits = net.ax.get_xlim(), net.ax.get_ylim()
    net.background(np.ones((121, 121)), west, east)
    assert (net.ax.get_xlim(), net.ax.get_ylim()) == limits
    image = net.ax.images[0]
    place = image.get_transform() - net.ax.transData
    if west is None:  # the corners of the picture are those of the square
        assert place.transform((-0.5, -0.5)) == pytest.approx((-1, 1))
        assert place.transform((120.5, 120.5)) == pytest.approx((1, -1))
    else:
        assert place.transform(west) == pytest.approx((-1, 0))
        assert place.transform(east) == pytest.approx((1, 0))
        lines = Line([10, 200], [30, 60])
        assert np.allclose(place.transform(on_picture(lines, west, east)).T, project(lines))
    net.figure.canvas.draw()


def test_wrong_background():
    for ends in ({"west": (0, 0)}, {"west": (1, 1), "east": (1, 1)}):
        with pytest.raises(ValueError, match="west and east"):
            Stereonet().background(np.ones((5, 5)), **ends)


# Rose diagrams

def test_directions():
    lines = [[(0, 0), (0, 2)], [(0, 0), (3, 0)], [(1, 1), (0, 0)], [(5, 5), (4, 6)]]
    azimuths, lengths = line_directions(lines)
    assert azimuths == pytest.approx([0, 90, 225, 315])
    assert lengths == pytest.approx([2, 3, math.sqrt(2), math.sqrt(2)])


def test_directions_as_in_fabric8():
    rng = np.random.default_rng(3)
    lines = rng.integers(0, 500, (300, 2, 2))
    azimuths, lengths = line_directions(picture_points(lines))
    for (tail, tip), azimuth, length in zip(lines, azimuths, lengths):
        expected = fabric8.rose_click(tip, tail)
        assert abs((azimuth - expected[0] + 180) % 360 - 180) <= 0.5 + 1e-6
        assert abs(length - expected[1]) <= 0.5 + 1e-6


@pytest.mark.parametrize("north", range(0, 360, 15))
def test_north_in_any_direction(north):
    """Error 86: the picture was turned to the wrong side if its north pointed down."""
    a = math.radians(north)
    tip = 200 + 100 * math.sin(a), 200 - 100 * math.cos(a)
    b = math.radians(north + 70)
    line = [(200, 200), (200 + 50 * math.sin(b), 200 - 50 * math.cos(b))]
    azimuth, length = line_directions(picture_points([line], up=((200, 200), tip)))
    assert (azimuth[0], length[0]) == (pytest.approx(70), pytest.approx(50))
    turned = fabric8.rose_north((200, 200), tip)
    if north in (90, 270):
        assert turned is None
    else:
        assert (north + turned) % 360 == pytest.approx(180 if 90 < north < 270 else 0, abs=1e-9)


# Maps

MARGINS = ("43°10'W", "43°06'W", "22°58'S", "22°55'S")


def test_stations_from_a_map():
    planes = Plane([10, 20, 30], [40, 50, 60])
    points = [(100, 50), (500, 350), (300, 200)]
    stations = picture_stations(planes, points, (100, 50), (500, 350), MARGINS)
    assert stations.x * 60 == pytest.approx([-2590, -2586, -2588])
    assert stations.y * 60 == pytest.approx([-1375, -1378, -1376.5])
    assert stations.geographic and str(stations.data) == str(planes)


def test_back_side_of_a_map():
    """Error 83. On the mirrored picture, the northwest corner is on the right."""
    front = picture_stations(Line(1, 2), (130, 90), (100, 50), (500, 350), MARGINS)
    width = 600
    back = picture_stations(
        Line(1, 2), (width - 130, 90), (width - 100, 50), (width - 500, 350), MARGINS)
    assert (back.x, back.y) == (pytest.approx(front.x), pytest.approx(front.y))


def test_stations_in_metres():
    stations = picture_stations(
        Line(1, 2), (50, 25), (0, 0), (100, 100), (683000, 684000, 7461000, 7463000), "UTM 23K")
    assert (stations.x[0], stations.y[0], stations.system) == (683500, 7462500, "UTM 23K")


def test_click_on_a_map_in_fabric8():
    """Error 81: with a square picture, the distances are 20% too short."""
    margins = (-4 / 60, 0, 0, 4 / 60)
    corner = picture_stations(Line(1, 2), (900, 900), (0, 0), (900, 900), margins)
    assert (corner.x[0] * 60, corner.y[0] * 60) == (pytest.approx(0), pytest.approx(0))
    assert fabric8.map_click(1, 1, 4, 4, 900, 900) == (pytest.approx(3.19, abs=0.01),) * 2


@pytest.mark.parametrize("change, error, message", [
    ({"data": 5}, TypeError, "Plane or Line"),
    ({"points": [(1, 1), (2, 2)]}, ValueError, "1 measurements, 2"),
    ({"southeast": (0, 100)}, ValueError, "opposite corners"),
    ({"southeast": [(0, 100)]}, ValueError, "one point"),
    ({"margins": (5, 4, 0, 1)}, ValueError, "in the order"),
])
def test_wrong_map(change, error, message):
    options = {"data": Line(1, 2), "points": (1, 1), "northwest": (0, 0),
               "southeast": (100, 100), "margins": (0, 1, 0, 1), **change}
    with pytest.raises(error, match=message):
        picture_stations(**options)


# Photos

def test_points_of_a_photo():
    assert picture_points((3, 4)) == pytest.approx([3, -4])
    assert picture_points([(3, 4), (1, 0)], scale=0.5) == pytest.approx(
        np.array([[1.5, -2], [0.5, 0]]))
    outlines = picture_points([[(0, 0), (1, 0), (1, 1)], [(0, 0), (2, 0), (2, 2), (0, 2)]])
    assert [len(outline) for outline in outlines] == [3, 4]
    assert outlines[0][2] == pytest.approx([1, -1])


@pytest.mark.parametrize("angle", range(0, 360, 15))
def test_photo_turned(angle):
    """Error 87: vertical and horizontal lines were divisions by zero."""
    a = math.radians(angle)
    end = 10 * math.cos(a), -10 * math.sin(a)
    assert picture_points(end, right=((0, 0), end)) == pytest.approx([10, 0], abs=1e-9)
    assert picture_points(end, up=((0, 0), end)) == pytest.approx([0, 10], abs=1e-9)


def test_wrong_photo():
    with pytest.raises(ValueError, match="not both"):
        picture_points((1, 1), right=((0, 0), (1, 1)), up=((0, 0), (1, 1)))
    with pytest.raises(ValueError, match="same point"):
        picture_points((1, 1), right=((2, 2), (2, 2)))
    with pytest.raises(ValueError, match="scale"):
        picture_points((1, 1), scale=0)
    with pytest.raises(ValueError, match="must have x and y"):
        picture_points([1, 2, 3])
    with pytest.raises(ValueError, match="line 2 are the same"):
        line_angles([[(0, 0), (1, 1)], [(2, 2), (2, 2)]])
    with pytest.raises(ValueError, match="two ends"):
        line_directions([(1, 1), (2, 2), (3, 3)])


def test_ellipses():
    long = [[(0, 0), (4, 4)], [(0, 0), (0, 6)], [(1, 0), (0, 0)]]
    short = [[(0, 1), (1, 0)], [(0, 0), (3, 0)], [(0, 0), (0, 5)]]
    ratios, angles, lengths = ellipse_axes(long, short)
    assert ratios == pytest.approx([4, 2, 5])
    assert np.abs(angles) == pytest.approx([45, 90, 90])  # the last one was exchanged
    assert lengths == pytest.approx([math.hypot(4, 4), 6, 5])
    with pytest.raises(ValueError, match="3 first and 1 second"):
        ellipse_axes(long, short[:1])


def test_ellipses_as_in_fabric8():
    """Same shape. The angle has the opposite sign in Fabric8 (error 57)."""
    rng = np.random.default_rng(5)
    for _ in range(200):
        angle, long = rng.uniform(0, math.pi), rng.uniform(60, 200)
        short = long / rng.uniform(1.2, 4)
        x, y = math.cos(angle), math.sin(angle)
        clicks = np.rint([[(-x, -y), (x, y)], [(-y, x), (y, -x)]]
                         * np.array([long, short])[:, None, None]).astype(int) + 300
        if clicks[0, 0, 0] == clicks[0, 1, 0] or clicks[1, 0, 1] == clicks[1, 1, 1]:
            continue  # moved by one pixel in Fabric8
        ratio, phi = fabric8.ellipse_clicks(*clicks.reshape(4, 2).tolist())
        ratios, angles, _ = ellipse_axes(*picture_points(clicks))
        assert ratios[0] == pytest.approx(ratio)
        assert abs((angles[0] + phi + 90) % 180 - 90) <= 0.5 + 1e-6


def test_fold_from_a_photo():
    """The photo is turned by 25 degrees, and the fold shape is the same."""
    points = np.array([[0, 0], [30, 45], [60, 80], [90, 95], [180, 0]], dtype=float)
    a = math.radians(25)
    turn = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    photo = points * [1, -1] @ turn + 200
    fold = picture_points(photo, right=(photo[0], photo[4]))
    expected = fold_shape(points[1:4])
    found = fold_shape(fold[1:4], inflection=fold[0])
    assert (found.b1, found.b3) == (pytest.approx(expected.b1), pytest.approx(expected.b3))


def test_layer_from_a_photo():
    x = np.linspace(-1, 1, 41) * 100
    lower = np.column_stack([x, 60 * np.cos(x * np.pi / 200)])
    upper = lower + [0, 30]
    expected = dip_isogons(upper, lower)
    photo = [layer * [1, -1] + [150, 200] for layer in (upper, lower)]
    found = dip_isogons(*picture_points(photo))
    assert np.allclose(found.ratios, expected.ratios)


def test_outlines_from_a_photo():
    square = np.array([(0, 0), (40, 0), (40, 10), (0, 10)], dtype=float)
    result = projection_strain(picture_points([square, square + 100]))
    assert abs(result.angle) == pytest.approx(projection_strain([square]).angle, abs=30)


# Window

class Window:
    """Send clicks and keys to click_points, as a person would do."""

    def __init__(self, monkeypatch, *actions):
        def play(canvas, timeout=0):
            self.figure = canvas.figure
            ax = canvas.figure.axes[0]
            canvas.draw()
            for action in actions:
                if self.stopped:
                    self.unused += 1
                elif isinstance(action, str):
                    canvas.callbacks.process(
                        "key_press_event", KeyEvent("key_press_event", canvas, action))
                else:
                    x, y, button = (*action, 1)[:3]
                    place = ax.transData.transform((x, y))
                    canvas.callbacks.process(
                        "button_press_event",
                        MouseEvent("button_press_event", canvas, *place, button))
            assert self.stopped

        self.stopped, self.unused = False, 0
        monkeypatch.setattr(plt, "show", lambda **options: None)
        monkeypatch.setattr(pictures, "_has_window", lambda canvas: True)
        monkeypatch.setattr(FigureCanvasBase, "start_event_loop", play)
        monkeypatch.setattr(
            FigureCanvasBase, "stop_event_loop", lambda canvas: setattr(self, "stopped", True))


PHOTO = np.zeros((100, 200))


def test_click_on_points(monkeypatch):
    window = Window(monkeypatch, (10, 20), (30, 40), (0, 0, 3), (50, 60), "enter")
    points = click_points(PHOTO, title="Click")
    assert points == pytest.approx(np.array([[10, 20], [50, 60]]))
    assert not plt.fignum_exists(window.figure.number)


def test_count_closes_the_window(monkeypatch):
    window = Window(monkeypatch, (10, 20), (30, 40), (50, 60))
    assert len(click_points(PHOTO, count=2)) == 2
    assert window.unused == 1


def test_click_on_lines(monkeypatch):
    Window(monkeypatch, (0, 0), (1, 1), (0, 0, 3), (5, 5), (7, 7), (9, 9), (3, 3), "enter")
    with pytest.warns(UserWarning, match="last of the lines was not finished"):
        lines = click_points(PHOTO, "lines")
    assert lines == pytest.approx(np.array([[[0, 0], [5, 5]], [[7, 7], [9, 9]]]))


def test_click_on_outlines(monkeypatch):
    Window(monkeypatch, (0, 0), (9, 0), " ", (9, 9), " ",
           (20, 0), (30, 0), (30, 9), (20, 9), "enter")
    assert [len(o) for o in click_points(PHOTO, "outlines")] == [3, 4]


def test_nothing_clicked(monkeypatch):
    for kind, shape in (("points", (0, 2)), ("lines", (0, 2, 2))):
        Window(monkeypatch, "enter")
        assert click_points(PHOTO, kind).shape == shape


def test_click_on_a_diagram(monkeypatch):
    """The long axis can be vertical (error 87)."""
    fry = FryDiagram(np.random.default_rng(1).uniform(0, 10, (30, 2)))
    before = len(fry.ax.lines), len(fry.ax.texts), fry.ax.get_xlim(), fry.ax.get_title()
    Window(monkeypatch, (0, -1), (0, 1), (-0.5, 0), (0.5, 0))
    ratios, angles, lengths = ellipse_axes(*click_points(fry.ax, "lines", 2))
    assert (ratios[0], abs(angles[0]), lengths[0]) == pytest.approx((2, 90, 2))
    fry.ellipse(ratios[0], angles[0], lengths[0])
    assert (len(fry.ax.lines) - 1, len(fry.ax.texts), fry.ax.get_xlim(),
            fry.ax.get_title()) == before
    assert plt.fignum_exists(fry.figure.number)


def test_no_window():
    with pytest.raises(RuntimeError, match="needs a window"):
        click_points(PHOTO)
    assert not plt.get_fignums()
    with pytest.raises(ValueError, match="kind must be"):
        click_points(PHOTO, "ellipses")
    with pytest.raises(ValueError, match="count"):
        click_points(PHOTO, count=0)


def test_click_on_a_stereonet(monkeypatch):
    net = Stereonet("equal_angle")
    lines = Line([30, 200], [10, 70])
    Window(monkeypatch, *zip(*project(lines, "equal_angle")))
    x, y = click_points(net.ax, count=2).T
    assert np.all(angle_between(unproject(x, y, "equal_angle"), lines) < 1e-5)
