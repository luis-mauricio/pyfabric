import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import (
    Line,
    Plane,
    RoseDiagram,
    Stereonet,
    angle_between,
    circular_statistics,
    density,
    rose_sectors,
    unproject,
)
from pyfabric.density import cell_angle, contour_levels, count_maximum, density_grid


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


@pytest.fixture
def planes():
    rng = np.random.default_rng(1)
    poles = Line(300, 60).vector + rng.normal(0, 0.15, (50, 3))
    return Plane.from_vector(poles)


def test_cell():
    assert cell_angle(1) == pytest.approx(8.11, abs=0.01)
    assert cell_angle(100) == pytest.approx(90)


@pytest.mark.parametrize("options", [
    {"cell": 1}, {"cell": 5}, {}, {"method": "scalar_product"},
    {"method": "scalar_product", "smoothing": 9},
])
def test_mean_density_is_one(planes, options):
    """The equal-area grid covers the hemisphere evenly, so its mean must be 1."""
    along = np.linspace(-1, 1, 201)
    x, y = np.meshgrid(along, along)
    inside = x**2 + y**2 < 1
    values = density(planes, unproject(x[inside], y[inside]), **options)
    assert values.mean() == pytest.approx(1, abs=0.02)


def test_one_datum_per_cell_is_level_one():
    """With fewer than 100 data, one datum in the default cell is the density 1."""
    lines = Line([0, 90, 0], [0, 0, 90])
    np.testing.assert_allclose(density(lines, lines), 1)


def test_maximum(planes):
    _, _, maximum, position = density_grid(planes, "scalar_product")
    assert isinstance(position, Plane)
    assert angle_between(position, Plane(120, 30)) < 8
    assert density(planes, Line.from_vector(position.vector[None]), "scalar_product")[0] == (
        pytest.approx(maximum))


def test_levels():
    levels = contour_levels(20)
    assert levels[0] == 1 and levels[-1] == pytest.approx(16)
    np.testing.assert_allclose(levels[1:] / levels[:-1], 2)
    with pytest.raises(ValueError, match="too low"):
        contour_levels(1.2)


@pytest.mark.parametrize("style", ["lines", "steps", "floating"])
@pytest.mark.parametrize("method", ["count", "scalar_product"])
def test_contours(planes, style, method, tmp_path):
    net = Stereonet()
    result = net.contours(planes, method=method, style=style)
    assert len(result.levels) == 5 and "Maximum" in str(result)
    net.contours(planes, levels=[1.5, 4], style=style, cmap="Greys")
    net.poles(planes, label="Poles")
    net.legend()
    net.save(tmp_path / "contours.png", dpi=50)


def test_contour_errors(planes):
    for options in ({"projection": "equal_angle"}, {"hemisphere": "upper"}):
        with pytest.raises(ValueError, match="equal-area"):
            Stereonet(**options).contours(planes)
    net = Stereonet()
    for options in ({"levels": [3, 2]}, {"levels": [0, 1]}, {"style": "x"}, {"method": "x"},
                    {"cell": 0}, {"method": "scalar_product", "smoothing": 0},
                    {"method": "scalar_product", "cell": 1}):
        with pytest.raises(ValueError):
            net.contours(planes, **options)


@pytest.mark.parametrize("projection", ["equal_area", "equal_angle"])
@pytest.mark.parametrize("hemisphere", ["lower", "upper"])
def test_statistics_plot(planes, projection, hemisphere):
    net = Stereonet(projection=projection, hemisphere=hemisphere)
    mean, axes = net.statistics(planes)
    assert len(net.ax.get_legend_handles_labels()[1]) == 2  # cone and aperture
    girdle = Line(np.arange(0, 180, 12), np.zeros(15) + 3)
    net = Stereonet(projection=projection, hemisphere=hemisphere)
    assert net.statistics(girdle)[1].is_girdle
    assert net.ax.get_legend_handles_labels()[1] == ["Circular aperture"]


def test_counting_net():
    Stereonet().counting_net()
    Stereonet("equal_angle").counting_net(20, 2)
    with pytest.raises(ValueError, match="divisions"):
        Stereonet().counting_net(1)


def test_sectors():
    centres, values = rose_sectors([0, 19.9, 20, 180, 199], interval=20)
    assert list(centres[:2]) == [10, 30] and list(values[:2]) == [4, 1]
    assert rose_sectors([10, 100], lengths=[5, 2.5])[1].sum() == 7.5
    centres, values = rose_sectors([0, 350], polar=True, interval=90)
    assert list(values) == [1, 0, 0, 1]


@pytest.mark.parametrize("options", [{"interval": 25}, {"interval": 180}, {"interval": 0},
                                     {"interval": 20, "increment": 3}])
def test_sector_errors(options):
    with pytest.raises(ValueError):
        rose_sectors([10], **options)


@pytest.mark.parametrize("style", ["block", "star", "floating"])
@pytest.mark.parametrize("polar", [False, True])
def test_rose(style, polar, tmp_path):
    rose = RoseDiagram([10, 12, 100], polar=polar, style=style, fill=True, degrees=True)
    assert rose.maximum == pytest.approx(200 / 3)
    x, y = rose.ax.lines[-1].get_data()
    assert np.hypot(x, y).max() == pytest.approx(1)
    if not polar:  # the same on both sides
        points = set(zip(np.round(x, 6) + 0.0, np.round(y, 6) + 0.0))
        assert points == {(-a + 0.0, -b + 0.0) for a, b in points}
    rose.save(tmp_path / "rose.svg")
    with pytest.raises(ValueError, match="style"):
        RoseDiagram([10], style="pie")


def test_chosen_levels_are_percentages(planes):
    """As in Fabric8: percentage of the data inside the cell, of 1% by default."""
    default = Stereonet().contours(planes)
    assert default.unit == "×"
    for cell in (None, 1, 4):
        net = Stereonet()
        result = net.contours(planes, levels=[2, 10], cell=cell)
        top = Line.from_vector(result.position.vector[None])
        assert result.unit == "%" and "10.0 %" in net.ax.get_legend_handles_labels()[1]
        angles = angle_between(Line.from_vector(planes.vector), top)
        inside = np.count_nonzero(angles < cell_angle(cell or 1))
        assert result.maximum == pytest.approx(100 * inside / len(planes))
    scalar = Stereonet().contours(planes, method="scalar_product", levels=[2, 10])
    assert scalar.unit == "sum"


@pytest.mark.parametrize("n", [5, 20, 100])
def test_maximum_of_equal_data_is_at_the_data(n):
    value, position = count_maximum(Plane([10] * n, [20] * n))
    assert value == pytest.approx(n)
    assert angle_between(position, Plane(10, 20)) < 1.5


def test_maximum_shared_by_several_points():
    # Across the edge of the net: the two sides are one area.
    _, position = count_maximum(Line([90, 270] * 5, [1, 1] * 5))
    assert angle_between(position, Line(90, 0)) < 1.5
    # Two equal clusters far apart: one of them, and not a point between them.
    data = Line([0] * 5 + [90] * 5, [45] * 10)
    _, position = count_maximum(data, cell=1)
    assert min(angle_between(position, Line(a, 45)) for a in (0, 90)) < 1.5
    # A ring: its centre has no data, so the answer is a point of the ring.
    ring = Line(range(0, 360, 4), [50] * 90)
    value, position = count_maximum(ring, cell=1)
    assert density(ring, position, cell=1) == pytest.approx(value)


def test_no_directions():
    with pytest.raises(ValueError, match="there are no azimuths"):
        RoseDiagram([])
    with pytest.raises(ValueError, match="list of numbers"):
        circular_statistics([[10, 20], [30, 40]])
