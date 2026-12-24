import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import Line, Plane, Stereonet, angle_between, project, unproject
from pyfabric.projection import PROJECTIONS, great_circle, project_vectors, small_circle

both = pytest.mark.parametrize("projection", PROJECTIONS)


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


@both
def test_known_positions(projection):
    np.testing.assert_allclose(project(Line(77, 90), projection), (0, 0), atol=1e-12)
    np.testing.assert_allclose(project(Line(0, 0), projection), (0, 1), atol=1e-12)
    np.testing.assert_allclose(project(Line(90, 0), projection), (1, 0), atol=1e-12)
    np.testing.assert_allclose(project(Line(225, 0), projection), [-np.sqrt(0.5)] * 2, atol=1e-12)


@pytest.mark.parametrize("plunge", [0, 10, 45, 80])
def test_radius_formulas(plunge):
    half = np.radians(90 - plunge) / 2
    assert np.hypot(*project(Line(33, plunge))) == pytest.approx(np.sqrt(2) * np.sin(half))
    assert np.hypot(*project(Line(33, plunge), "equal_angle")) == pytest.approx(np.tan(half))


@both
def test_round_trip(projection):
    rng = np.random.default_rng(1)
    lines = Line(rng.uniform(0, 360, 300), rng.uniform(0, 90, 300))
    back = unproject(*project(lines, projection), projection)
    np.testing.assert_allclose(angle_between(back, lines), 0, atol=1e-6)


@pytest.mark.parametrize("plane", [(120, 30), (0, 90), (45, 0), (300, 89)])
def test_great_circle_lies_on_plane(plane):
    curve = great_circle(Plane(*plane))
    assert curve[:, 2].min() > -1e-12
    np.testing.assert_allclose(angle_between(Line.from_vector(curve), Plane(*plane)), 0, atol=1e-6)


@pytest.mark.parametrize("axis", [(0, 0), (40, 20), (210, 60), (0, 90), (130, 30)])
@pytest.mark.parametrize("angle", [5, 30, 60, 90])
def test_small_circle_keeps_angle_to_axis(axis, angle):
    curves = small_circle(Line(*axis), angle)
    for curve in curves:
        assert curve[:, 2].min() > -1e-9
        np.testing.assert_allclose(
            angle_between(Line.from_vector(curve), Line(*axis)), angle, atol=1e-6
        )
    if len(curves) == 2:  # open curves end at the edge
        for curve in curves:
            np.testing.assert_allclose(curve[[0, -1], 2], 0, atol=1e-9)
    assert len(curves) == (1 if axis[1] >= angle else 2)


@pytest.mark.parametrize("axis", [(0, 90), (40, 50), (200, 35)])
def test_equal_area_preserves_area(axis):
    """A cone covers the fraction 1 - cos(angle) of the hemisphere, wherever it is."""
    x, y = project_vectors(small_circle(Line(*axis), 30, points=5001)[0])
    area = abs(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])) / 2
    assert area == pytest.approx(np.pi * (1 - np.cos(np.radians(30))), rel=1e-5)


def test_equal_angle_preserves_circles():
    x, y = project_vectors(small_circle(Line(40, 50), 30)[0], "equal_angle")
    system = np.column_stack([x, y, np.ones_like(x)])
    residual = system @ np.linalg.lstsq(system, x**2 + y**2)[0] - (x**2 + y**2)
    assert np.abs(residual).max() < 1e-12


@both
def test_points_are_drawn_in_the_right_place(projection):
    net = Stereonet(projection, grid=None)
    net.poles(Plane([120, 90], [30, 45]), label="S0")
    points = net.ax.lines[-1]
    expected = project(Line([300, 270], [60, 45]), projection)
    np.testing.assert_allclose(points.get_data(), expected)
    assert points.get_label() == "S0 (n = 2)"
    net.poles(Plane(120, 30), label="Mean")
    assert net.ax.lines[-1].get_label() == "Mean"


def test_save_formats(tmp_path):
    net = Stereonet()
    net.planes(Plane([120, 90], [30, 45]), label="Planes")
    net.lines(Line(210, 25), label="Line", color="red", marker="s")
    net.small_circle(Line(40, 20), 30, label="Cone")
    net.legend()
    assert len(net.ax.get_legend().get_texts()) == 3
    for extension, start in (("png", b"\x89PNG"), ("svg", b"<?xml"), ("pdf", b"%PDF")):
        path = tmp_path / f"net.{extension}"
        net.save(path)
        assert path.read_bytes().startswith(start)


def test_existing_axes():
    figure, axes = plt.subplots(1, 2)
    assert Stereonet(ax=axes[1]).figure is figure


def test_invalid():
    with pytest.raises(ValueError):
        Stereonet("mercator")
    with pytest.raises(ValueError):
        Stereonet(grid=0)
    with pytest.raises(ValueError):
        unproject(1, 1)
    with pytest.raises(ValueError):
        small_circle(Line(0, 0), 0)
    with pytest.raises(TypeError):
        project(Plane(120, 30))
    net = Stereonet()
    with pytest.raises(TypeError):
        net.poles(Line(1, 2))
    with pytest.raises(TypeError):
        net.lines(Plane(1, 2))


@pytest.mark.parametrize("plunge", [0, 30, 60, 90])
def test_other_projections(plunge):
    """Radii from the procedure Koordinaten of Fabric8 (Plotten.pas)."""
    assert np.hypot(*project(Line(33, plunge), "orthographic")) == pytest.approx(
        np.cos(np.radians(plunge)), abs=1e-12
    )
    assert np.hypot(*project(Line(33, plunge), "kavraiskii")) == pytest.approx(1 - plunge / 90)


@both
def test_upper_hemisphere(projection):
    line = Line(70, 35)
    lower, upper = project(line, projection), project(line, projection, "upper")
    np.testing.assert_allclose(upper, [-lower[0], -lower[1]])
    assert angle_between(unproject(*upper, projection, "upper"), line) < 1e-6


@pytest.mark.parametrize("tilt", [-90, -40, 0, 25, 90])
@both
def test_grid(projection, tilt):
    net = Stereonet(projection, grid=30, grid_tilt=tilt)
    for line in net.ax.lines:
        x, y = np.asarray(line.get_xdata()), np.asarray(line.get_ydata())
        if len(x) > 2:
            assert np.hypot(x, y).max() < 1 + 1e-9


def test_no_grid_by_default():
    assert len(Stereonet().ax.lines) == 4  # only the marks at N, E, S and W
    with pytest.raises(ValueError):
        Stereonet(grid=10, grid_tilt=100)
    with pytest.raises(ValueError):
        Stereonet(hemisphere="left")
