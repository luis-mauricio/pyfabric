"""Density of planes and lines on the stereonet.

Densities are multiples of an even distribution: 1 is the density that the data
would have if they were spread evenly over the hemisphere. For the scalar product,
the mean density is found as in Fabric8, from the pixels of its plot.

Reference: Schmidt, W. (1925). Gefuegestatistik. Tschermaks Mineral. Petrogr.
Mitt. 38, 392-423.
"""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .orientation import Line, Plane
from .statistics import _vectors

METHODS = ("count", "scalar_product")

# Radius of the plot of Fabric8, in pixels: 660 / 2 - 24. The scalar product uses
# the pixels up to 2 pixels from the edge.
PLOT_RADIUS = 306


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
        return _power_sums(vectors, positions, smoothing) / _plot_sums(vectors, smoothing)[0]
    else:
        raise ValueError(f"method must be one of {METHODS}, got {method!r}")
    return factor * _sums(
        vectors, positions, lambda cosine: np.count_nonzero(np.abs(cosine) > limit, axis=1))


def _sums(vectors, positions, function):
    positions = np.asarray(positions)
    flat = positions.reshape(-1, 3)
    result = np.empty(len(flat))
    step = max(1, 1_000_000 // len(vectors))  # limits the memory used by large data sets
    for i in range(0, len(flat), step):
        result[i : i + step] = function(flat[i : i + step] @ vectors.T)
    return result.reshape(positions.shape[:-1])


def _power_sums(vectors, positions, smoothing):
    """Sum over the data of cos ** (2 ** (11 - smoothing))."""
    if smoothing not in range(1, 11):
        raise ValueError(f"smoothing must be a whole number from 1 to 10, got {smoothing}")

    def function(cosine):
        for _ in range(11 - smoothing):
            cosine *= cosine
        return cosine.sum(axis=1)

    return _sums(vectors, positions, function)


@lru_cache(maxsize=1)
def _plot_pixels():
    """Vectors of the pixels of the plot of Fabric8, from the top left."""
    along = np.arange(-PLOT_RADIUS, PLOT_RADIUS + 1)
    x, y = np.meshgrid(along, along[::-1])
    inside = x**2 + y**2 <= (PLOT_RADIUS - 2) ** 2
    x, y = x[inside] / PLOT_RADIUS, y[inside] / PLOT_RADIUS
    r2 = x**2 + y**2
    scale = np.sqrt(2 - r2)
    return np.column_stack([y * scale, x * scale, 1 - r2])


def _plot_sums(vectors, smoothing):
    """Mean and maximum of the sums over the plot of Fabric8, and vector of the maximum."""
    pixels = _plot_pixels()
    sums = _power_sums(vectors, pixels, smoothing)
    top = np.argmax(sums)
    return sums.mean(), sums[top], pixels[top]


@dataclass(frozen=True)
class Contours:
    """Result of Stereonet.contours."""

    maximum: float  #: highest density
    position: Plane | Line  #: orientation with the highest density, or the centre of the area
    levels: np.ndarray
    #: "×" for multiples of an even distribution, "%" for percent of the data, "sum" for
    #: the sum of the powers of the cosines
    unit: str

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
    have the same density, the centre of the largest area that they form is given.
    """
    nodes = _nodes().vector
    vectors = _vectors(data, 1)
    values = _density(vectors, nodes, "count", cell, None)
    best = values.max()
    top = _largest_area(nodes[values >= best - 1e-9])
    centre = np.linalg.eigh(top.T @ top)[1][:, -1]
    centre = centre if centre[2] >= 0 else -centre
    if _density(vectors, centre[None], "count", cell, None)[0] < best - 1e-9:
        # The centre of a curved area can be outside it: use the nearest point.
        centre = top[np.argmax(np.abs(top @ centre))]
    return float(best), type(data).from_vector(centre)


def _largest_area(points):
    """The largest group of neighbouring points of _nodes (the first one, if equal)."""
    near = np.abs(points @ points.T) > np.cos(np.radians(4.5))
    left, largest = np.ones(len(points), dtype=bool), np.array([], dtype=int)
    while left.any():
        area = np.zeros(len(points), dtype=bool)
        new = np.arange(len(points)) == np.argmax(left)
        while new.any():
            area |= new
            new = near[new].any(axis=0) & ~area
        left &= ~area
        if area.sum() > len(largest):
            largest = np.flatnonzero(area)
    return points[largest]


def scalar_product_mean(data, smoothing=4):
    """Mean over the plot of the sum of the powers of the cosines, as in Fabric8."""
    return float(_plot_sums(_vectors(data, 1), smoothing)[0])


def density_grid(data, method="count", cell=None, smoothing=4, size=301):
    """Densities on a square grid over the equal-area, lower-hemisphere net.

    Returns the coordinates of the grid, the densities, the maximum inside the
    net and its position. For the scalar product, the maximum is the one of the
    pixels of the plot of Fabric8.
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
    if method == "scalar_product" and cell is None:
        mean, maximum, top = _plot_sums(vectors, smoothing)
        values[inside] = _power_sums(vectors, points[inside], smoothing) / mean
        return along, values, float(maximum / mean), type(data).from_vector(top)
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
