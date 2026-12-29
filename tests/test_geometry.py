import numpy as np
import pytest

from pyfabric import (
    Fault,
    Line,
    Plane,
    angle_between,
    correct_declination,
    intersection,
    line_from_pitch,
    pitch,
    plane_from_lines,
    rotate,
    symmetry_plane,
)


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


@pytest.mark.parametrize(
    "plane, line, expected",
    [
        (Plane(120, 30), Line(30, 0), 0),
        (Plane(120, 30), Line(120, 30), 90),
        (Plane(90, 90), Line(0, 40), 40),
        (Plane(90, 90), Line(180, 40), 140),
    ],
)
def test_pitch(plane, line, expected):
    assert pitch(plane, line) == pytest.approx(expected, abs=1e-6)
    assert pitch(plane, line, clockwise=False) == pytest.approx(180 - expected, abs=1e-6)


@pytest.mark.parametrize("clockwise", [True, False])
def test_line_from_pitch(clockwise):
    planes, angles = random(Plane, 8), np.random.default_rng(9).uniform(1, 179, 300)
    line = line_from_pitch(planes, angles, clockwise)
    np.testing.assert_allclose(angle_between(planes, line), 0, atol=1e-6)
    np.testing.assert_allclose(pitch(planes, line, clockwise), angles, atol=1e-6)
    # sin(plunge) = sin(dip) * sin(pitch)
    np.testing.assert_allclose(
        np.sin(np.radians(line.plunge)),
        np.sin(np.radians(planes.dip)) * np.sin(np.radians(angles)),
        atol=1e-9,
    )


def test_symmetry_plane():
    assert str(symmetry_plane(Plane(120, 10), Plane(120, 50))) == "120/30"
    assert symmetry_plane(Plane(90, 30), Plane(270, 30)).dip == pytest.approx(0, abs=1e-6)
    assert symmetry_plane(Plane(90, 80), Plane(270, 80)).dip == pytest.approx(90)
    p, q = random(Plane, 10), random(Plane, 11)
    middle = symmetry_plane(p, q)
    np.testing.assert_allclose(angle_between(middle, p), angle_between(p, q) / 2, atol=1e-6)
    np.testing.assert_allclose(angle_between(middle, q), angle_between(p, q) / 2, atol=1e-6)
    with pytest.raises(ValueError):
        symmetry_plane(Plane(90, 45), Plane(270, 45))


def test_declination():
    """True azimuth = magnetic azimuth + declination, positive to the east."""
    west = correct_declination(Plane(120, 30), -21.5)
    assert (west.dip_direction, west.dip) == (98.5, 30)
    assert correct_declination(Line(10, 25), -21.5).trend == 348.5
    assert correct_declination([0, 350, 90], 14).tolist() == [14, 4, 104]
    assert correct_declination(Plane(120.3, 30), -21.5).dip_direction == 98.8


@pytest.mark.parametrize("kind", [Plane, Line])
def test_declination_is_a_rotation_around_the_vertical(kind):
    data = random(kind, 5)
    expected = rotate(data, Line(0, 90), -21.5)
    np.testing.assert_allclose(
        angle_between(correct_declination(data, -21.5), expected), 0, atol=1e-6)


def test_declination_of_faults():
    faults = Fault(Plane([120, 5], [60, 40]), Line([110, 350], [59.6, 38.99]), ["normal", "reverse"])
    turned = correct_declination(faults, -21.5)
    np.testing.assert_allclose(turned.plane.dip_direction, [98.5, 343.5])
    np.testing.assert_allclose(turned.correction, faults.correction, atol=1e-6)
    np.testing.assert_allclose(
        angle_between(turned.striation, rotate(faults.striation, Line(0, 90), -21.5)), 0, atol=1e-6)
    assert turned.sense.tolist() == faults.sense.tolist() == [-1, 1]


@pytest.mark.parametrize("value", [181, np.nan, [1, 2]])
def test_declination_that_is_not_possible(value):
    with pytest.raises(ValueError, match="declination"):
        correct_declination(Plane(120, 30), value)
