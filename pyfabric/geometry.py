"""Angles, intersections and rotations of planes and lines.

Every function accepts single measurements or data sets. Two data sets of the
same length are combined in pairs; a single measurement is combined with every
item of a data set.

Reference: Ragan, D. M. (2009). Structural Geology: An Introduction to
Geometrical Techniques, 4th ed. Cambridge University Press.
"""

import numpy as np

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
