import numpy as np
import pytest

from pyfabric import Line, Plane, angle_between, intersection, plane_from_lines, rotate


def random(kind, seed, n=300):
    rng = np.random.default_rng(seed)
    return kind(rng.uniform(0, 360, n), rng.uniform(1, 89, n))


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (Plane(120, 30), Plane(120, 75), 45),
        (Plane(90, 45), Plane(270, 45), 90),
        (Plane(90, 45), Plane(180, 45), 60),  # cos = cos45 * cos45
        (Plane(90, 80), Plane(270, 80), 20),
        (Line(0, 0), Line(90, 0), 90),
        (Line(10, 0), Line(200, 0), 10),
        (Line(0, 60), Line(180, 60), 60),
        (Plane(0, 0), Line(123, 35), 35),
        (Line(120, 30), Plane(120, 30), 0),
        (Plane(120, 30), Plane(120, 30).pole, 90),
    ],
)
def test_angle(a, b, expected):
    assert angle_between(a, b) == pytest.approx(expected, abs=1e-6)


def test_very_small_angle():
    assert angle_between(Line(0, 0), Line(1e-7, 0)) == pytest.approx(1e-7, rel=1e-6)


def test_intersection_known():
    line = intersection(Plane(90, 45), Plane(180, 45))
    assert line.trend == pytest.approx(135)
    assert line.plunge == pytest.approx(np.degrees(np.arctan(1 / np.sqrt(2))))


def test_apparent_dip():
    """tan(apparent dip) = tan(true dip) * cos(angle from dip direction)."""
    for beta in range(0, 90, 10):
        section = Plane((120 + beta + 90) % 360, 90)
        line = intersection(Plane(120, 35), section)
        expected = np.degrees(np.arctan(np.tan(np.radians(35)) * np.cos(np.radians(beta))))
        assert line.plunge == pytest.approx(expected)
        assert line.trend == pytest.approx(120 + beta)


def test_intersection_lies_on_both_planes():
    p, q = random(Plane, 1), random(Plane, 2)
    line = intersection(p, q)
    np.testing.assert_allclose(angle_between(line, p), 0, atol=1e-6)
    np.testing.assert_allclose(angle_between(line, q), 0, atol=1e-6)


def test_plane_from_lines():
    assert str(plane_from_lines(Line(30, 0), Line(120, 30))) == "120/30"
    a, b = random(Line, 3), random(Line, 4)
    plane = plane_from_lines(a, b)
    np.testing.assert_allclose(angle_between(plane, a), 0, atol=1e-6)
    np.testing.assert_allclose(angle_between(plane, b), 0, atol=1e-6)


def test_parallel():
    with pytest.raises(ValueError):
        intersection(Plane(120, 30), Plane(120, 30))
    with pytest.raises(ValueError):
        plane_from_lines(Line(10, 0), Line(190, 0))


@pytest.mark.parametrize(
    "data, axis, angle, expected",
    [
        (Line(0, 0), Line(0, 90), 90, "090/00"),  # clockwise in map view
        (Plane(120, 30), Line(0, 90), 50, "170/30"),
        (Plane(120, 30), Line(30, 0), -30, "horizontal"),  # remove the tilt
        (Plane(120, 30), Line(30, 0), 20, "120/50"),  # clockwise looking to 030
        (Line(90, 0), Line(0, 0), 40, "090/40"),
        (Line(210, 25), Line(210, 25), 77, "210/25"),
    ],
)
def test_rotation(data, axis, angle, expected):
    result = rotate(data, axis, angle)
    if expected == "horizontal":
        assert result.dip == pytest.approx(0, abs=1e-6)
    else:
        assert str(result) == expected


@pytest.mark.parametrize("kind", [Plane, Line])
def test_rotation_properties(kind):
    data, axis = random(kind, 5), Line(47, 33)
    turned = rotate(data, axis, 71)
    np.testing.assert_allclose(angle_between(rotate(turned, axis, -71), data), 0, atol=1e-6)
    np.testing.assert_allclose(
        angle_between(turned, turned[0]), angle_between(data, data[0]), atol=1e-6
    )
    np.testing.assert_allclose(angle_between(turned, axis), angle_between(data, axis), atol=1e-6)


def test_wrong_types():
    with pytest.raises(TypeError):
        intersection(Line(1, 2), Plane(1, 2))
    with pytest.raises(TypeError):
        angle_between(Plane(1, 2), (3, 4))
    with pytest.raises(ValueError):
        rotate(Plane(1, 2), Line([1, 2], [3, 4]), 10)
