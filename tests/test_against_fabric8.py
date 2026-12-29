"""Compare PyFabric with the original Fabric8 algorithms on random data.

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
    parse_line,
    parse_plane,
    pitch,
    plane_from_lines,
    to_compass,
    rotate,
    symmetry_plane,
)
from pyfabric.projection import PROJECTIONS, great_circle, project, project_vectors, small_circle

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


def original_line(point):
    azimuth, inclination = np.degrees(point)
    return Line(azimuth % 360, min(inclination, 90))


@pytest.mark.parametrize("projection", PROJECTIONS)
@pytest.mark.parametrize("hemisphere", ["lower", "upper"])
def test_projections(projection, hemisphere):
    for trend in range(0, 360, 15):
        for plunge in range(0, 91, 5):
            original = fabric8.koordinaten(
                np.radians(trend), np.radians(plunge), projection, hemisphere
            )
            assert project(Line(trend, plunge), projection, hemisphere) == pytest.approx(
                original, abs=1e-12
            )


def test_great_circles():
    for a, b, *_ in pairs(8, n=50):
        curve = np.column_stack(project_vectors(great_circle(Plane(a, b), 37)))
        original = [fabric8.koordinaten(*p) for p in fabric8.grosskreis(a, b)]
        # The ends of the trace are opposite points of the same horizontal line.
        for x, y in original[1:-1]:
            assert np.min(np.hypot(curve[:, 0] - x, curve[:, 1] - y)) < 1e-9


def test_small_circles():
    for trend, plunge, _, angle, _ in pairs(9, n=50):
        axis = Line(trend, plunge)
        curve = np.vstack([np.column_stack(project_vectors(c))
                           for c in small_circle(axis, angle, 721)])
        for point in fabric8.kleinkreis(trend, plunge, angle):
            assert angle_between(original_line(point), axis) == pytest.approx(angle, abs=1e-6)
            if point[1] > 1e-6:  # a horizontal line can appear at either end
                x, y = fabric8.koordinaten(*point)
                assert np.min(np.hypot(curve[:, 0] - x, curve[:, 1] - y)) < 0.01


@pytest.mark.parametrize("hemisphere, side", [("lower", 1), ("upper", -1)])
def test_tilted_net(hemisphere, side):
    """The axis of the net plunges north by the tilt angle, as in Stereonet."""
    for tilt in (0, 10, 35, 60, 90):
        for rp in range(10, 180, 10):
            for rd in range(0, 181, 10):
                right, up, down = fabric8.net_point(rp, rd, tilt, hemisphere)
                if down > 1e-9:
                    line = Line.from_vector([side * up, side * right, down])
                    expected = min(rp, 180 - rp)
                    assert angle_between(line, Line(0, tilt)) == pytest.approx(expected, abs=1e-6)


def test_strike_and_side():
    for strike in range(1, 360):
        if strike == 180:  # neither side of this plane is N or S
            continue
        for side in "NS":
            if strike not in (90, 270):  # neither end of this line is N or S
                trend = parse_line(f"{strike}/30{side}").trend
                assert trend == fabric8.line_from_strike(strike, side)
            direction = parse_plane(f"{strike}/30{side}").dip_direction
            assert direction == fabric8.plane_from_strike(strike, side) % 360
            assert direction == fabric8.plane_from_strike_excel(strike, side) % 360
            # Converting a file, Fabric8 is wrong for strikes above 180.
            wrong = (fabric8.plane_from_strike_file(strike, side) - direction) % 360
            assert wrong == (180 if strike > 180 else 0)


def test_strike_round_trip():
    """Fabric8 loses the side of a plane that dips due east; PyFabric keeps it."""
    wrong = []
    for direction in range(360):
        assert parse_plane(to_compass(Plane(direction, 30))).dip_direction == direction
        strike, side = fabric8.strike_from_plane_file(direction)
        if fabric8.plane_from_strike_file(strike, side) % 360 != direction:
            wrong.append(direction)
    assert wrong == [90]


def test_gon():
    for azimuth in range(401):
        for inclination in range(0, 101, 5):
            line = Line.from_gon(azimuth, inclination)
            a, i = fabric8.neugrad(azimuth, inclination)
            assert abs((line.trend - a + 180) % 360 - 180) < 0.501
            assert abs(line.plunge - i) < 0.501


@pytest.mark.parametrize("kind", ["axis", "pole"])
@pytest.mark.parametrize("stage", ["Leitz", "Zeiss"])
def test_universal_stage(kind, stage):
    for azimuth in range(0, 361, 5):
        for tilt in range(-90, 91, 5):
            line = Line.from_universal_stage(azimuth, tilt, kind, stage)
            expected = fabric8.utisch(azimuth, tilt, kind, stage)
            assert (line.trend, line.plunge) == pytest.approx(expected)


def test_line_from_strike_in_excel():
    for strike in range(1, 360):
        for side in "NS":
            if strike % 90:
                line = parse_line(f"{strike:03d}/30{side}")
                assert line.trend == fabric8.line_from_strike_excel(strike, side)
