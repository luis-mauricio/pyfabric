"""Wellman, Flinn and Hsü diagrams and shear box: known strains, and Fabric8."""

import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import (
    FlinnDiagram,
    HsuDiagram,
    WellmanDiagram,
    ellipsoid_shape,
    flatten,
    flatten_image,
    simple_shear,
    simple_shear_image,
)
from pyfabric.tables import DataError, read_ellipsoids, read_markers


def stretch(ratio, angle):
    a = np.radians(angle)
    axes = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return axes @ np.diag([ratio**0.5, ratio**-0.5]) @ axes.T


def markers(ratio, angle, turn):
    """Directions of two perpendicular lines after a strain."""
    lines = []
    for t in (np.radians(turn), np.radians(turn) + np.pi / 2):
        x, y = stretch(ratio, angle) @ np.array([np.cos(t), np.sin(t)])
        lines.append(np.degrees(np.arctan2(y, x)))
    return lines


@pytest.mark.parametrize(("ratio", "angle"), [(1, 0), (2, 30), (3, -70), (1.5, 90), (4, 0)])
def test_wellman_points_are_on_the_strain_ellipse(ratio, angle):
    diagram = WellmanDiagram(*markers(ratio, angle, np.arange(3, 180, 7)))
    inverse = np.linalg.inv(stretch(ratio, angle) @ stretch(ratio, angle).T)
    size = np.einsum("ij,jk,ik->i", diagram.points, inverse, diagram.points)
    assert size == pytest.approx(inverse[0, 0])  # the same as the point (1, 0)
    diagram.ellipse(ratio, angle)
    drawn = np.array(diagram.ax.lines[-1].get_data()).T
    assert np.einsum("ij,jk,ik->i", drawn, inverse, drawn) == pytest.approx(inverse[0, 0])
    plt.close("all")


def test_wellman_line_along_the_reference():
    assert WellmanDiagram([0], [60]).points == pytest.approx(np.array([[1, 0], [-1, 0]]))
    assert WellmanDiagram([45], [-45]).points[0] == pytest.approx([0, 1])
    plt.close("all")


def test_wellman_ellipse_size_and_errors():
    diagram = WellmanDiagram([45], [-45])
    diagram.ellipse(2, 0, long_axis=6)
    assert diagram.ax.lines[-1].get_xdata().max() == pytest.approx(3)
    with pytest.raises(ValueError, match="ratio must be at least 1"):
        diagram.ellipse(0.5, 0)
    with pytest.raises(ValueError, match="object 2 are parallel"):
        WellmanDiagram([10, 20], [100, 200])
    with pytest.raises(ValueError, match="2 first lines and 1 second"):
        WellmanDiagram([10, 20], [100])
    with pytest.raises(ValueError, match="missing"):
        WellmanDiagram([np.nan], [100])
    with pytest.raises(ValueError, match="no objects"):
        WellmanDiagram([], [])
    plt.close("all")


def test_wellman_centre_in_fabric8():  # error 64
    rng = np.random.default_rng(3)
    distances = {5: [], 10: []}
    for n, found in distances.items():
        for _ in range(200):
            points = WellmanDiagram(*markers(2, 30, rng.uniform(0, 180, n))).points[:n]
            plt.close("all")
            centre, _ = fabric8.wellman_ellipse([tuple(p) for p in points * 10000])
            found.append(np.hypot(*centre) / 10000)
    assert np.median(distances[5]) == pytest.approx(0.2, abs=0.06)
    assert np.median(distances[10]) == pytest.approx(0.06, abs=0.03)


def test_shape_of_known_ellipsoids():
    shape = ellipsoid_shape([(200, 100, 50), (400, 100, 100), (100, 100, 25), (7, 7, 7)])
    assert shape.lode[:3] == pytest.approx([0, -1, 1])
    assert np.isnan(shape.lode[3]) and np.isnan(shape.k[3])
    assert shape.k[:3].tolist() == [1, np.inf, 0]
    ln2 = np.log(2)  # by hand, from the natural strains
    assert shape.intensity == pytest.approx(
        [ln2 * 2**0.5, 2 * ln2 * (2 / 3) ** 0.5, 2 * ln2 * (2 / 3) ** 0.5, 0])
    assert (1 + shape.elongations).prod(axis=1) == pytest.approx(1)
    assert shape.elongations[0] == pytest.approx([1, 0, -0.5])
    assert "1.00" in str(shape)


def test_ellipsoids_against_the_manual_of_fabric8():
    """Elongations in Fig. 6 of Flinn-Hsu-E.doc, from the original program."""
    figure = {(120, 120, 60): (0.26, 0.26, -0.37), (120, 100, 100): (0.13, -0.06, -0.06),
              (120, 60, 20): (1.29, 0.14, -0.62), (1200, 900, 300): (0.75, 0.31, -0.56),
              (200, 20, 10): (4.85, -0.42, -0.71), (20, 10, 1): (2.42, 0.71, -0.83),
              (100, 20, 4): (4.00, 0.00, -0.80)}
    shape = ellipsoid_shape(list(figure))
    assert shape.elongations.round(2) == pytest.approx(np.array(list(figure.values())))


def test_hsu_in_fabric8():  # errors 59 and 61
    weak, strong = (120, 100, 100), (200, 20, 10)
    assert fabric8.hsu_point(*weak)[0] == pytest.approx(1.32, abs=0.005)  # as in the manual
    assert fabric8.hsu_point(*weak)[0] > fabric8.hsu_point(*strong)[0]
    ours = ellipsoid_shape([weak, strong]).intensity
    assert ours == pytest.approx([0.15, 2.22], abs=0.005)
    lode = np.linspace(-1, 1, 201)
    difference = np.degrees(2 * np.arctan(lode) / 3) - 30 * lode
    assert np.abs(difference).max() == pytest.approx(2.7, abs=0.05)


def test_flinn_diagram():
    diagram = FlinnDiagram()
    diagram.add([(4, 2, 1), (3, 1, 1)], label="A")
    x, y = diagram.ax.lines[-1].get_data()
    if len(x) == 2 and x[0] == 1:  # the line k = 1 is drawn again after the data
        x, y = diagram.ax.lines[0].get_data()
    assert (x.tolist(), y.tolist()) == ([2, 1], [2, 3])
    assert diagram.ax.get_xlim() == (1, pytest.approx(3.16))
    logs = FlinnDiagram(logarithmic=True, limit=2)
    logs.add((4, 2, 1))
    assert logs.ax.get_xlim() == (0, 2)
    assert np.log(2) in [line.get_xdata()[0] for line in logs.ax.lines]
    with pytest.raises(ValueError, match="limit"):
        FlinnDiagram(limit=1)
    FlinnDiagram().add((5, 5, 5))
    plt.close("all")


def test_hsu_diagram(tmp_path):
    diagram = HsuDiagram()
    for axes in [(400, 100, 100), (100, 100, 25), (200, 100, 50), (1, 1, 1)]:
        diagram.add(axes, label=str(axes))
    points = [line.get_xydata()[0] for line in diagram.ax.lines if line.get_marker() != "None"]
    angles = [np.degrees(np.arctan2(x, y)) for x, y in points]
    assert angles[:3] == pytest.approx([-30, 30, 0])
    assert points[3] == pytest.approx([0, 0])
    assert np.hypot(*points[2]) == pytest.approx(np.log(2) * 2**0.5)
    diagram.save(tmp_path / "hsu.png")
    assert (tmp_path / "hsu.png").exists()
    plt.close("all")


@pytest.mark.parametrize("axes", [(1, 2, 3), (3, 2, 0), (3, np.nan, 1), (3, 2), []])
def test_wrong_axes(axes):
    with pytest.raises(ValueError, match="axes"):
        ellipsoid_shape(axes)


def test_simple_shear_of_a_circle():
    t = np.linspace(0, 2 * np.pi, 2000)
    circle = np.column_stack([np.cos(t), np.sin(t)])
    after = simple_shear(circle, 45, base=0)
    r = np.hypot(*after.T)
    g = 1  # shear strain: R = (g² + 2 + g √(g² + 4)) / 2
    assert r.max() / r.min() == pytest.approx((g**2 + 2 + g * (g**2 + 4) ** 0.5) / 2, rel=1e-4)
    assert simple_shear([(0, 0), (0, 2)], -45).tolist()[1] == pytest.approx([-2, 2])


def test_shear_against_fabric8():
    pixels = np.arange(10, 403)
    points = np.column_stack([np.zeros(393), 403 - pixels])
    for angle, factor in [(30, 1), (30, 20), (10, 50)]:
        ours = simple_shear(points, angle, factor, base=0, height=393)[:, 0]
        theirs = [fabric8.shear_shift(y, angle, factor) for y in pixels]
        assert ours == pytest.approx(np.array(theirs), rel=0.01)


def test_flattening():
    after = flatten([(1, 1), (3, 1), (3, 5), (1, 5)], 50)
    assert after.tolist() == [[1, 1], [5, 1], [5, 3], [1, 3]]
    assert flatten([(2, 2)], 50, origin=(0, 0)).tolist() == [[4, 1]]


def test_flattening_in_fabric8():  # error 60
    # Fig. 7 of Shear_box.doc: 190 pixels at 70% became 85 pixels high and 273 wide.
    width, height = fabric8.flattened(190, 190, 70)
    assert height == pytest.approx(85, abs=1) and width == pytest.approx(273, abs=2)
    assert flatten_image(np.zeros((190, 190)), 70).shape == (133, 271)
    assert fabric8.flattened(560, 560, 40)[1] < 0  # upside down


def test_pictures():
    image = np.zeros((11, 4, 3), dtype=np.uint8)
    after = simple_shear_image(image, 45)
    assert after.shape == (11, 14, 3)
    assert (after[0, 10:] == 0).all() and (after[0, :10] == 255).all()
    assert (after[-1, :4] == 0).all() and (after[-1, 4:] == 255).all()
    left = simple_shear_image(image, -45)
    assert (left[0, :4] == 0).all() and (left[-1, 10:] == 0).all()
    assert simple_shear_image(np.zeros((5, 5)), 45).max() == 1
    assert flatten_image(image, 100).shape == image.shape


@pytest.mark.parametrize(("call", "message"), [
    (lambda: simple_shear([(0, 1)], 90), "angle"),
    (lambda: simple_shear([(0, 1)], 30, factor=0), "factor"),
    (lambda: simple_shear([1, 2, 3], 30), "points"),
    (lambda: simple_shear([(0, np.nan)], 30), "missing"),
    (lambda: flatten([(0, 1)], 0), "percent"),
    (lambda: flatten([(0, 1)], 120), "percent"),
    (lambda: flatten_image([1, 2], 50), "image"),
])
def test_shear_errors(call, message):
    with pytest.raises(ValueError, match=message):
        call()


def test_tables(tmp_path):
    path = tmp_path / "t.csv"
    path.write_text("e1;e2;e3\n40;20;-20\n12,5;0;-10\n", encoding="utf-8")
    assert read_ellipsoids(path).tolist() == [[140, 120, 80], [112.5, 100, 90]]
    path.write_text("x,y,z\n3,2,1\n", encoding="utf-8")
    assert read_ellipsoids(path).tolist() == [[3, 2, 1]]
    path.write_text("long,middle,short\n3,2,1\n1,2,3\n", encoding="utf-8")
    with pytest.raises(DataError, match="row 3: the axes must be in order"):
        read_ellipsoids(path)
    path.write_text("a,b\n3,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="e1, e2 and e3"):
        read_ellipsoids(path)
    path.write_text("ângulo 1,ângulo 2\n30,-50\n", encoding="utf-8")
    first, second = read_markers(path)
    assert (first.tolist(), second.tolist()) == ([30], [-50])
