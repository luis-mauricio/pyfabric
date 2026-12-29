"""Angles, intersections and rotations of planes and lines.

Every function accepts single measurements or data sets. Two data sets of the
same length are combined in pairs; a single measurement is combined with every
item of a data set.

Reference: Ragan, D. M. (2009). Structural Geology: An Introduction to
Geometrical Techniques, 4th ed. Cambridge University Press.
"""

import warnings

import numpy as np

from .faults import Fault
from .orientation import Line, Plane

_PARALLEL = 1e-9


def _require(value, kind, name):
    if not isinstance(value, kind):
        expected = kind.__name__ if isinstance(kind, type) else "Plane or Line"
        raise TypeError(f"{name} must be a {expected}, got {type(value).__name__}")


def angle_between(a, b):
    """Smallest angle between two planes, two lines, or a plane and a line (0 to 90)."""
    _require(a, (Plane, Line), "a")
    _require(b, (Plane, Line), "b")
    va, vb = a.vector, b.vector
    # arctan2 stays accurate for very small angles, unlike arccos.
    cross = np.linalg.norm(np.cross(va, vb), axis=-1)
    angle = np.degrees(np.arctan2(cross, np.abs(np.sum(va * vb, axis=-1))))
    return angle if type(a) is type(b) else 90 - angle


def _perpendicular(a, b, message):
    cross = np.cross(a.vector, b.vector)
    if np.any(np.linalg.norm(cross, axis=-1) < _PARALLEL):
        raise ValueError(message)
    return cross


def intersection(plane1, plane2):
    """Line where two planes meet."""
    _require(plane1, Plane, "plane1")
    _require(plane2, Plane, "plane2")
    return Line.from_vector(
        _perpendicular(plane1, plane2, "parallel planes have no intersection line")
    )


def plane_from_lines(line1, line2):
    """Plane that contains two lines."""
    _require(line1, Line, "line1")
    _require(line2, Line, "line2")
    return Plane.from_vector(
        _perpendicular(line1, line2, "parallel lines do not define a single plane")
    )


def symmetry_plane(plane1, plane2):
    """Plane halfway between two planes: it bisects their acute angle."""
    _require(plane1, Plane, "plane1")
    _require(plane2, Plane, "plane2")
    a, b = plane1.vector, plane2.vector
    dot = np.sum(a * b, axis=-1, keepdims=True)
    if np.any(np.abs(dot) < _PARALLEL):
        raise ValueError("perpendicular planes have two symmetry planes")
    return Plane.from_vector(a + np.sign(dot) * b)


def pitch(plane, line, clockwise=True):
    """Pitch of a line on a plane: its angle from the strike (0 to 180).

    It is measured from the right-hand-rule strike, clockwise as seen from
    above. With clockwise=False, it is measured from the opposite end of the
    strike, counterclockwise. The line should lie on the plane; check it with
    angle_between(plane, line).
    """
    _require(plane, Plane, "plane")
    _require(line, Line, "line")
    start = Line(plane.strike if clockwise else (plane.strike + 180) % 360, 0).vector
    v = line.vector
    cross = np.linalg.norm(np.cross(start, v), axis=-1)
    return np.degrees(np.arctan2(cross, np.sum(start * v, axis=-1)))


def line_from_pitch(plane, pitch, clockwise=True):
    """Line on a plane from its pitch (0 to 180); the inverse of pitch."""
    _require(plane, Plane, "plane")
    pitch = np.asarray(pitch, dtype=float)
    if not np.all((pitch >= 0) & (pitch <= 180)):
        raise ValueError("pitch must be between 0 and 180")
    t = np.radians(pitch)[..., None]
    start = Line(plane.strike if clockwise else (plane.strike + 180) % 360, 0).vector
    down_dip = Line(plane.dip_direction, plane.dip).vector
    return Line.from_vector(np.cos(t) * start + np.sin(t) * down_dip)


def correct_declination(data, declination):
    """Change azimuths measured from the magnetic north to the true north.

    data: Plane, Line, Fault or a list of azimuths, such as directions for a rose diagram.
    declination: positive if the magnetic north is east of the true north, and negative if
        it is west. It is added to the azimuths; dips and plunges do not change. For a map
        with the north of a grid, such as UTM, use the angle from the grid north to the
        magnetic north.

    Do it only once: the function cannot know if the data were already corrected.
    """
    if np.ndim(declination) or not abs(declination) <= 180:
        raise ValueError("declination must be a single number from -180 to 180")

    def turned(azimuth):
        # Rounded, so that 120.3 - 21.5 is 98.8 and not 98.80000000000001.
        return np.round(np.asarray(azimuth, dtype=float) + declination, 9) % 360

    if isinstance(data, (Plane, Line)):
        return type(data)(turned(data._azimuth), data._inclination)
    if isinstance(data, Fault):
        with warnings.catch_warnings():  # already given when the faults were made
            warnings.simplefilter("ignore")
            result = Fault(correct_declination(data.plane, declination),
                           correct_declination(data.striation, declination), data.sense)
        result.correction = data.correction  # of the measured striations
        return result
    return turned(data)


def rotate(data, axis, angle):
    """Rotate planes or lines around an axis (a single Line).

    A positive angle is clockwise when looking down the plunge of the axis.
    For a horizontal axis, "down the plunge" means looking towards its trend.
    """
    _require(data, (Plane, Line), "data")
    _require(axis, Line, "axis")
    k = axis.vector
    if k.ndim != 1:
        raise ValueError("axis must be a single line")
    if np.ndim(angle) or not np.isfinite(angle):
        raise ValueError("angle must be a single finite number")
    t = np.radians(angle)
    v = data.vector
    # Rodrigues' rotation formula
    rotated = (
        v * np.cos(t)
        + np.cross(k, v) * np.sin(t)
        + np.sum(k * v, axis=-1, keepdims=True) * k * (1 - np.cos(t))
    )
    return type(data).from_vector(rotated)
