"""Lower-hemisphere projections and curves on the stereonet.

Projected coordinates: x = east, y = north, inside a circle of radius 1.

Reference: Lisle, R. J. and Leyshon, P. R. (2004). Stereographic Projection
Techniques for Geologists and Civil Engineers, 2nd ed. Cambridge University Press.
"""

import numpy as np

from .orientation import Line

PROJECTIONS = ("equal_area", "equal_angle")


def _check_projection(projection):
    if projection not in PROJECTIONS:
        raise ValueError(f"projection must be one of {PROJECTIONS}, got {projection!r}")


def project_vectors(vectors, projection="equal_area"):
    """Project unit vectors (north, east, down) that point downwards."""
    _check_projection(projection)
    v = np.asarray(vectors, dtype=float)
    scale = 1 + v[..., 2]
    if projection == "equal_area":
        scale = np.sqrt(scale)
    return v[..., 1] / scale, v[..., 0] / scale


def project(line, projection="equal_area"):
    """Position (x, y) of lines on the stereonet. For planes, use plane.pole."""
    if not isinstance(line, Line):
        raise TypeError(f"line must be a Line, got {type(line).__name__}")
    return project_vectors(line.vector, projection)


def unproject(x, y, projection="equal_area"):
    """Line at the position (x, y) of the stereonet; the inverse of project."""
    _check_projection(projection)
    x, y = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(y, dtype=float))
    r2 = x**2 + y**2
    if not np.all(r2 <= 1 + 1e-9):
        raise ValueError("the point is outside the stereonet")
    r2 = np.minimum(r2, 1)
    if projection == "equal_area":
        down, scale = 1 - r2, np.sqrt(2 - r2)
    else:
        down, scale = (1 - r2) / (1 + r2), 2 / (1 + r2)
    return Line.from_vector(np.stack([y * scale, x * scale, down], axis=-1))


def great_circle(plane, points=181):
    """Vectors along the trace of a single plane."""
    strike = Line(plane.strike, 0).vector
    down_dip = Line(plane.dip_direction, plane.dip).vector
    # A horizontal plane follows the whole edge of the stereonet.
    t = np.linspace(0, 2 * np.pi if plane.dip == 0 else np.pi, points)[:, None]
    return np.cos(t) * strike + np.sin(t) * down_dip


def small_circle(axis, angle, points=361):
    """Vectors along a cone around a single axis, as a list of curves.

    `angle` is measured from the axis to the surface of the cone (half the
    opening of the cone). Lines have no polarity, so the part of the cone in the
    upper hemisphere appears on the opposite side, as a second curve.
    """
    if not 0 < angle <= 90:
        raise ValueError(f"angle must be greater than 0 and at most 90, got {angle}")
    k = axis.vector
    u = Line((axis.trend + 90) % 360, 0).vector  # horizontal
    w = np.cross(k, u)
    w = w if w[2] >= 0 else -w
    a = np.radians(angle)

    def cone(start, end):
        t = np.linspace(start, end, points)[:, None]
        return np.cos(a) * k + np.sin(a) * (np.cos(t) * u + np.sin(t) * w)

    # Down component of the cone: cos(a) k_z + sin(a) w_z sin(t)
    centre, swing = np.cos(a) * k[2], np.sin(a) * w[2]
    if centre >= swing:
        return [cone(0, 2 * np.pi)]
    t0 = np.arcsin(-centre / swing)
    return [cone(t0, np.pi - t0), -cone(np.pi - t0, 2 * np.pi + t0)]
