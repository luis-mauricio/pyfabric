"""Compare pyfabric with the original Fabric8 algorithms on random data.

Fabric8 rounds azimuth and inclination to whole degrees, so directions may
differ by up to 0.71 degrees and angles by up to 1 degree.
"""

import fabric8_reference as fabric8
import numpy as np
import pytest

from pyfabric import (
    Line,
    Plane,
    angle_between,
    intersection,
    line_from_pitch,
    pitch,
    plane_from_lines,
    rotate,
    symmetry_plane,
)

DIRECTION, ANGLE = 0.72, 1.01


def pairs(seed, n=500):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        yield [int(x) for x in (rng.integers(0, 360), rng.integers(1, 90),
                                rng.integers(0, 360), rng.integers(1, 90),
                                rng.integers(1, 180))]


def direction_limit(line):
    """Fabric8 treats lines steeper than about 87.4 degrees as vertical."""
    return 2.6 if line.plunge > 87 else DIRECTION


def test_angles():
    for a, b, c, d, _ in pairs(1):
        assert abs(fabric8.rechnen_angle(2, a, b, c, d)
                   - angle_between(Plane(a, b), Plane(c, d))) < ANGLE
        assert abs(fabric8.rechnen_angle(3, a, b, c, d)
                   - angle_between(Line(a, b), Line(c, d))) < ANGLE


def test_intersection_and_plane_from_lines():
    for a, b, c, d, _ in pairs(2):
        if angle_between(Plane(a, b), Plane(c, d)) > 1:
            original = Line(*fabric8.rechnen_element(1, a, b, c, d))
            assert angle_between(original, intersection(Plane(a, b), Plane(c, d))) < DIRECTION
        if angle_between(Line(a, b), Line(c, d)) > 1:
            plane = plane_from_lines(Line(a, b), Line(c, d))
            original = Plane(*fabric8.rechnen_element(4, a, b, c, d))
            assert angle_between(original, plane) < DIRECTION
            normal = Line(*fabric8.rechnen_element(5, a, b, c, d))
            assert angle_between(normal, plane.pole) < DIRECTION


def test_rotation():
    for a, b, c, d, angle in pairs(3):
        turned = rotate(Line(a, b), Line(c, d), angle)
        original = Line(*fabric8.rotation(a, b, c, d, angle))
        assert angle_between(original, turned) < direction_limit(turned)


@pytest.mark.parametrize("clockwise", [True, False])
def test_pitch(clockwise):
    for a, b, _, _, angle in pairs(4):
        line = line_from_pitch(Plane(a, b), angle, clockwise)
        original = Line(*fabric8.line_from_pitch(a, b, angle, clockwise))
        assert angle_between(original, line) < direction_limit(line)
        measured = pitch(Plane(a, b), line, clockwise)
        assert abs(fabric8.pitch(a, float(line.trend), float(line.plunge), clockwise)
                   - measured) < ANGLE


def mean_plane(planes, limit):
    north, east, up = np.array(fabric8.mean_plane(planes, limit))[[1, 0, 2]]
    return Plane.from_vector([north, east, -up])


def test_symmetry_plane_with_corrected_constant():
    for a, b, c, d, _ in pairs(5):
        if abs(angle_between(Plane(a, b), Plane(c, d)) - 90) > 0.5:
            original = mean_plane([(a, b), (c, d)], np.sqrt(2))
            assert angle_between(original, symmetry_plane(Plane(a, b), Plane(c, d))) < 1e-6


def test_symmetry_plane_differs_on_purpose():
    """With 1.14148 instead of the square root of 2, Fabric8 bisects the obtuse angle."""
    planes = [(90, 50), (270, 50)]
    assert mean_plane(planes, 1.14148).dip == pytest.approx(0, abs=1e-6)
    assert symmetry_plane(Plane(*planes[0]), Plane(*planes[1])).dip == pytest.approx(90)
