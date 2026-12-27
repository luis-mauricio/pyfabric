"""Talbot method (stretched and shortened veins) and Mohr diagram for strain."""

import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import (
    FlinnDiagram,
    Line,
    Stereonet,
    StrainMohrDiagram,
    angle_between,
    read_veins,
    strain_along_line,
    talbot,
    vein_axes,
)

CASES = [(2, 1.2), (3, 1.5), (5, 2), (8, 2), (4, 3), (1.2, 2), (1.5, 3), (2, 5), (1.1, 4), (3, 4)]


def lengths(xy, yz):
    middle = (yz / xy) ** (1 / 3)
    return np.array([xy * middle, middle, middle / yz])


def cone(xy, yz):
    """Group inside the cone, and its angles towards Y and towards the third axis."""
    r = 1 / lengths(xy, yz) ** 2
    inside, centre, third = ("extension", 0, 2) if r[1] > 1 else ("shortening", 2, 0)
    # A line keeps its length if the sum of (component / axis)² is 1.
    return inside, *(np.degrees(np.arctan(np.sqrt((1 - r[centre]) / (r[i] - 1))))
                     for i in (1, third))


def sample(xy, yz, n=20000, seed=1):
    """Veins in every direction, with X, Y and Z along north, east and down."""
    v = np.random.default_rng(seed).normal(size=(n, 3))
    v /= np.linalg.norm(v, axis=1)[:, None]
    return Line.from_vector(v), ((v / lengths(xy, yz)) ** 2).sum(axis=1) < 1


@pytest.mark.parametrize("xy, yz", CASES)
def test_known_strain(xy, yz):
    inside, long, short = cone(xy, yz)
    veins, extended = sample(xy, yz)
    result = talbot(veins, extended, inside, long, short)
    assert (result.xy, result.yz) == pytest.approx((xy, yz))
    assert np.prod(result.lengths) == pytest.approx(1)
    assert len(result.misplaced) < 0.03 * result.n
    third = 2 if inside == "extension" else 0
    axis = 0 if inside == "extension" else 2
    assert angle_between(result.axes[axis], Line(0, 90 if axis == 2 else 0)) < 2
    if long - short > 3:  # in a cone that is almost round, the other two axes are not defined
        assert angle_between(result.axes[1], Line(90, 0)) < 25
        assert angle_between(result.axes[third], Line(0, 90 if third == 2 else 0)) < 25
    # The lines of the cone kept their length.
    lines = result.cone / np.linalg.norm(result.cone, axis=1)[:, None]
    sizes = ((lines @ result.axes.vector.T / result.lengths) ** 2).sum(axis=1)
    assert sizes == pytest.approx(1)


@pytest.mark.parametrize("a, b", CASES)
def test_formulas_of_talbot(a, b):
    # Talbot (1970, p. 60): from Z or Y to the poles, the same as from X or Y to the lines.
    r = a ** (-2 / 3) * b ** (2 / 3)
    pairs = {"extension": ((r - 1) / (a**-2 - 1), (r - b**2) / (a**-2 - b**2)),
             "shortening": ((r - b**2) / (1 - b**2), (r - b**2) / (a**-2 - b**2))}
    inside = "extension" if 0 < pairs["extension"][0] < 1 else "shortening"
    ends = [np.degrees(np.arccos(np.sqrt(c))) for c in pairs[inside]]
    if inside == "shortening":  # from Z to the lines
        ends = [90 - end for end in ends]
    veins = Line([0, 90, 0, 45], [0, 0, 90, 45])
    result = talbot(veins, [inside == "extension"] * 4, inside, *ends)
    assert (result.xy, result.yz) == pytest.approx((a, b))


def test_ends_as_lines():
    veins, extended = sample(3, 1.5, 3000)
    _, long, short = cone(3, 1.5)
    axes = vein_axes(veins, extended, "extension")
    x, y, z = axes.vector

    def towards(axis, angle):
        a = np.radians(angle)
        return Line.from_vector(np.cos(a) * x + np.sin(a) * axis)

    result = talbot(veins, extended, "extension", towards(y, long), towards(z, short))
    assert (result.xy, result.yz) == pytest.approx((3, 1.5))
    # The long end is towards Y, even if the eigenvalues say something else.
    other = talbot(veins, extended, "extension", towards(z, long), towards(y, short))
    assert (other.xy, other.yz) == pytest.approx((3, 1.5))
    assert angle_between(other.axes[1], axes[2]) < 1e-4
    assert len(other.misplaced) > len(result.misplaced)
    veins, extended = sample(1.5, 3, 3000)
    axes = vein_axes(veins, extended, "shortening")
    x, y, z = axes.vector
    end = Line.from_vector(np.cos(1.29) * z + np.sin(1.29) * x)
    other = talbot(veins, extended, "shortening", end, 68)
    assert angle_between(other.axes[1], axes[0]) < 1e-4
    assert angle_between(other.axes[2], axes[2]) < 1e-4


def test_wrong_values():
    veins, extended = sample(3, 1.5, 50)
    with pytest.raises(ValueError, match="too wide for extension"):
        talbot(veins, extended, "extension", 70, 65)
    with pytest.raises(ValueError, match="too narrow for shortening"):
        talbot(veins, extended, "shortening", 50, 30)
    with pytest.raises(ValueError, match="farther"):
        talbot(veins, extended, "extension", 30, 50)
    with pytest.raises(ValueError, match="between 0° and 90°"):
        talbot(veins, extended, "extension", 90, 50)
    with pytest.raises(ValueError, match="one line"):
        talbot(veins, extended, "extension", veins, 50)
    with pytest.raises(ValueError, match="inside must be"):
        vein_axes(veins, extended, "X")
    with pytest.raises(ValueError, match="for each vein"):
        vein_axes(veins, extended[:-1], "extension")
    with pytest.raises(ValueError, match="at least 3"):
        vein_axes(veins, np.zeros(50), "extension")
    with pytest.raises(TypeError):
        vein_axes([1, 2, 3], [1, 1, 1], "extension")


def test_fabric8_shape():  # errors 67 and 68
    for xy, yz in CASES:
        inside, long, short = cone(xy, yz)
        theirs = fabric8.talbot(long, short, inside)
        assert theirs != pytest.approx((xy, yz), rel=0.05)
        if inside == "extension":
            assert fabric8.talbot(long, short, inside, True) == pytest.approx((xy, yz))
    inside, long, short = cone(1.5, 3)
    assert fabric8.talbot(long, short, inside) == pytest.approx((1.22, 1.65), abs=0.01)


def test_fabric8_axes():  # errors 69 and 70
    veins, extended = sample(1.5, 3, 60 * 300)
    angles = []
    for i in range(300):
        v, e = veins.vector[60 * i : 60 * i + 60], extended[60 * i : 60 * i + 60]
        theirs = Line.from_vector(np.array(fabric8.talbot_selection(v, e)))
        z = vein_axes(theirs, np.zeros(len(theirs)), "shortening")[2]
        angles.append(angle_between(z, vein_axes(Line.from_vector(v), e, "shortening")[2]))
    assert np.median(angles) > 30
    for (xy, yz), inside in (((3, 1.5), "extension"), ((1.5, 3), "shortening")):
        veins, extended = sample(xy, yz, 60000)
        v = veins.vector[extended if inside == "extension" else ~extended]
        size = np.diag(v.T @ v)  # along X, Y and Z
        right = "".join("XYZ"[i] for i in np.argsort(size))
        assert right == ("ZYX" if inside == "extension" else "XYZ")
        assert fabric8.talbot_names(inside) != right


def test_plots(tmp_path):
    veins, extended = sample(3, 1.5, 100)
    net = Stereonet()
    assert net.veins(veins, extended) is None
    axes = net.veins(veins, extended, inside="extension")
    result = talbot(veins, extended, "extension", 50, 30)
    assert axes.vector == pytest.approx(result.axes.vector)
    net.strain_cone(result, color="red")
    net.legend()
    net.save(tmp_path / "veins.png")
    diagram = FlinnDiagram()
    diagram.add(result.lengths)
    text = str(result)
    assert "X/Y = 2.92, Y/Z = 1.48" in text and "Cone around X: 50° and 30°" in text
    assert "Cone around Z" in str(talbot(veins, extended, "shortening", 74, 68))
    plt.close("all")


def test_read_veins(tmp_path):
    path = tmp_path / "veins.csv"
    path.write_text("trend,plunge,strain\n10,20,Extension\n30,40,shortening\n50,60,1\n70,80,0.0\n")
    veins, extended = read_veins(path)
    assert veins.trend.tolist() == [10, 30, 50, 70]
    assert extended.tolist() == [True, False, True, False]
    path.write_text("sentido de caimento;caimento;deformação\n0;0;estiramento\n9;8,5;Encurtamento\n",
                    encoding="utf-8")
    veins, extended = read_veins(path)
    assert extended.tolist() == [True, False] and veins.plunge[1] == 8.5
    path.write_text("trend,plunge,strain\n10,20,maybe\n")
    with pytest.raises(ValueError, match='"extension" or "shortening"'):
        read_veins(path)


@pytest.mark.parametrize("angle", [-80, -23, 0, 10, 45, 90])
def test_strain_along_line(angle):
    """Compared with a square strained with a matrix."""
    e1, e2 = 0.2, -0.3
    result = strain_along_line(e1, e2, angle)
    strain = np.diag([1 + e1, 1 + e2])
    after = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
    before = np.linalg.solve(strain, after)
    before /= np.linalg.norm(before)
    assert result.elongation == pytest.approx(np.linalg.norm(strain @ before) - 1)
    a, b = strain @ before, strain @ [-before[1], before[0]]
    # Shear strain: change of the right angle between the line and its perpendicular.
    right = np.degrees(np.arccos(a @ b / np.linalg.norm(a) / np.linalg.norm(b))) - 90
    assert result.shear_angle == pytest.approx(right)
    assert result.shear_strain == pytest.approx(np.tan(np.radians(right)))


def test_strain_mohr_diagram(tmp_path):
    diagram = StrainMohrDiagram.from_axes(12, 3)
    assert diagram.elongations == pytest.approx((1, -0.5))
    result = diagram.angle(30)
    assert result == strain_along_line(*diagram.elongations, 30)
    x, y = (values[0] for values in diagram.ax.lines[-1].get_data())
    circle = diagram.ax.lines[0].get_data()
    centre, radius = np.mean([min(circle[0]), max(circle[0])]), max(circle[1])
    assert np.hypot(x - centre, y) == pytest.approx(radius)
    diagram.save(tmp_path / "mohr.png")
    for e1, e2 in ((-0.3, 0.2), (0.2, -1), (np.nan, 0), (0.1, 0.1)):
        with pytest.raises(ValueError):
            StrainMohrDiagram(e1, e2)
    with pytest.raises(ValueError, match="long >= short"):
        StrainMohrDiagram.from_axes(3, 12)
    plt.close("all")
