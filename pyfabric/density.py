"""Density of planes and lines on the stereonet.

Densities are multiples of an even distribution: 1 is the density that the data
would have if they were spread evenly over the hemisphere.

Reference: Schmidt, W. (1925). Gefuegestatistik. Tschermaks Mineral. Petrogr.
Mitt. 38, 392-423.
"""

from dataclasses import dataclass

import numpy as np

from .orientation import Line, Plane
from .statistics import _vectors

METHODS = ("count", "scalar_product")


def cell_angle(cell):
    """Radius, in degrees, of a counting cell given in percent of the hemisphere."""
    if not 0 < cell <= 100:
        raise ValueError(f"cell must be greater than 0 and at most 100, got {cell}")
    return float(np.degrees(np.arccos(1 - cell / 100)))


def density(data, positions, method="count", cell=None, smoothing=4):
    """Density of planes (their poles) or lines at some positions (a Line).

    method:
    - "count": number of data inside a circular cell around each position
    - "scalar_product": sum over the data of a power of the cosine of their
      angle to the position
    cell: size of the cell, in percent of the hemisphere. The default is 1, or
        100 / n with fewer than 100 data.
    smoothing: from 1 to 10, for the scalar product. The power is 2 ** (11 - smoothing).
    """
    if not isinstance(positions, Line):
        raise TypeError(f"positions must be a Line, got {type(positions).__name__}")
    return _density(_vectors(data, 1), positions.vector, method, cell, smoothing)


def _density(vectors, positions, method, cell, smoothing):
    n = len(vectors)
    if method == "count":
        cell = max(1, 100 / n) if cell is None else cell
        limit = np.cos(np.radians(cell_angle(cell)))
        factor = 100 / (n * cell)
    elif method == "scalar_product":
        if cell is not None:
            raise ValueError('cell is only for method="count"')
        if smoothing not in range(1, 11):
            raise ValueError(f"smoothing must be a whole number from 1 to 10, got {smoothing}")
        power = 2 ** (11 - smoothing)
        factor = (power + 1) / n  # the mean of cos ** p over the hemisphere is 1 / (p + 1)
    else:
        raise ValueError(f"method must be one of {METHODS}, got {method!r}")
    positions = np.asarray(positions)
    flat = positions.reshape(-1, 3)
    result = np.empty(len(flat))
    step = max(1, 4_000_000 // n)  # limits the memory used by large data sets
    for i in range(0, len(flat), step):
        cosine = np.abs(flat[i : i + step] @ vectors.T)
        if method == "count":
            result[i : i + step] = np.count_nonzero(cosine > limit, axis=1)
        else:
            result[i : i + step] = np.sum(cosine**power, axis=1)
    return factor * result.reshape(positions.shape[:-1])


@dataclass(frozen=True)
class Contours:
    """Result of Stereonet.contours."""

    maximum: float  #: highest density
    position: Plane | Line  #: orientation with the highest density (one of them, if several)
    levels: np.ndarray
    unit: str  #: "×" for multiples of an even distribution, "%" for percent of the data

    def __str__(self):
        levels = ", ".join(f"{level:.1f}" for level in self.levels)
        return (f"Maximum: {self.maximum:.1f} {self.unit} at {self.position}\n"
                f"Levels ({self.unit}): {levels}")


def _nodes():
    """Counting points of Fabric8: every 3 degrees, with fewer azimuths near the centre."""
    steps = [(range(0, 48, 3), 3), (range(48, 72, 3), 6), (range(72, 84, 3), 12),
             (range(84, 90, 3), 24)]
    nodes = [(a, i) for rows, step in steps for i in rows for a in range(0, 360, step)]
    return Line(*zip((0, 90), *sorted(nodes)))


def count_maximum(data, cell=None):
    """Highest density by counting, on the points used by Fabric8, and its position.

    Between these points, the density can be slightly higher. If several points
    have the same density, the last one is given, as in Fabric8.
    """
    nodes = _nodes()
    values = density(data, nodes, cell=cell)
    top = np.flatnonzero(values >= values.max() - 1e-9)[-1]
    return float(values[top]), type(data).from_vector(nodes[top].vector)


def density_grid(data, method="count", cell=None, smoothing=4, size=301):
    """Densities on a square grid over the equal-area, lower-hemisphere net.

    Returns the coordinates of the grid, the densities, the maximum inside the
    net and its position.
    """
    vectors = _vectors(data, 1)
    along = np.linspace(-1.01, 1.01, size)
    x, y = np.meshgrid(along, along)
    r2 = x**2 + y**2
    # Just outside the edge, this gives the upper hemisphere, where the density
    # of data without polarity continues, so contours reach the edge.
    inside = r2 <= 1.03**2
    r2 = np.where(inside, r2, 0)
    scale = np.sqrt(2 - r2)
    points = np.stack([y * scale, x * scale, 1 - r2], axis=-1)
    values = np.full(x.shape, np.nan)
    values[inside] = _density(vectors, points[inside], method, cell, smoothing)
    net = np.where(x**2 + y**2 <= 1, values, -np.inf)
    top = np.unravel_index(np.argmax(net), net.shape)
    return along, values, float(net[top]), type(data).from_vector(points[top])


def contour_levels(maximum):
    """Five levels on a logarithmic scale, from 1 to 80% of the maximum of count_maximum."""
    if 0.8 * maximum <= 1:
        raise ValueError(
            f"the maximum density is only {maximum:.1f} times an even distribution, too low "
            "for the default levels; choose them with levels"
        )
    return np.geomspace(1, 0.8 * maximum, 5)
