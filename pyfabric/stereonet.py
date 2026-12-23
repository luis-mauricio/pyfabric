"""Draw stereonets."""

from itertools import cycle

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle

from .orientation import Line, Plane
from .projection import _check_projection, great_circle, project_vectors, small_circle

# Okabe-Ito colours, distinguishable by people with colour blindness.
_COLOURS = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000")
_NAMES = {"equal_area": "Equal area", "equal_angle": "Equal angle"}


def _with_count(label, n):
    return label if label is None or n == 1 else f"{label} (n = {n})"


def _each(data):
    return [data] if data.dip.ndim == 0 else data


class Stereonet:
    """Lower-hemisphere stereonet.

    net = Stereonet()
    net.poles(Plane(120, 30), label="Bedding")
    net.legend()
    net.save("figure.png")

    projection: "equal_area" (Schmidt, the default) or "equal_angle" (Wulff).
    grid: spacing of the grid in degrees, or None for no grid.
    ax: existing Matplotlib axes, to combine several plots in one figure.

    The drawing methods accept Matplotlib options such as color, marker,
    markersize, linewidth and alpha. For other changes, use net.ax and net.figure.
    """

    def __init__(self, projection="equal_area", grid=10, ax=None):
        _check_projection(projection)
        if grid is not None and not 0 < grid <= 90:
            raise ValueError("grid must be greater than 0 and at most 90, or None")
        self.projection = projection
        self.ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        self.figure = self.ax.figure
        self._colours = cycle(_COLOURS)
        self._draw_frame(grid)

    def _draw_frame(self, grid):
        ax = self.ax
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_xlim(-1.12, 1.12)
        ax.set_ylim(-1.12, 1.12)
        ax.add_patch(Circle((0, 0), 1, facecolor="white", edgecolor="none", zorder=0))
        if grid is not None:
            style = {"color": "0.85", "linewidth": 0.5, "zorder": 1}
            north = Line(0, 0)
            for angle in np.arange(grid, 90, grid):
                for curve in small_circle(north, angle):
                    self._curve(curve, **style)
                for side in (90, 270):
                    self._curve(great_circle(Plane(side, angle)), **style)
            self._curve(great_circle(Plane(90, 90)), **style)
            self._curve(great_circle(Plane(0, 90)), **style)
        ax.add_patch(Circle((0, 0), 1, fill=False, edgecolor="black", linewidth=1.2, zorder=4))
        for x, y in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            ax.plot([x, 1.03 * x], [y, 1.03 * y], color="black", linewidth=1.2, zorder=4)
        ax.text(0, 1.05, "N", ha="center", va="bottom", fontsize=12)
        ax.text(
            0, -1.07, f"{_NAMES[self.projection]}, lower hemisphere",
            ha="center", va="top", fontsize=8, color="0.35",
        )

    def _curve(self, vectors, **style):
        return self.ax.plot(*project_vectors(vectors, self.projection), **style)

    def _style(self, options, **defaults):
        if "color" not in options and "c" not in options:
            defaults["color"] = next(self._colours)
        return {**defaults, **options}

    def _points(self, vectors, label, options):
        vectors = np.atleast_2d(vectors)
        style = self._style(
            options, marker="o", markersize=5, linestyle="none", markeredgecolor="white",
            markeredgewidth=0.5, zorder=5, clip_on=False,
        )
        self._curve(vectors, label=_with_count(label, len(vectors)), **style)

    def poles(self, planes, label=None, **options):
        """Plot the poles of planes as points."""
        _require(planes, Plane)
        self._points(planes.vector, label, options)

    def lines(self, lines, label=None, **options):
        """Plot lines as points."""
        _require(lines, Line)
        self._points(lines.vector, label, options)

    def planes(self, planes, label=None, **options):
        """Plot planes as great circles."""
        _require(planes, Plane)
        items = _each(planes)
        label = _with_count(label, len(items))
        style = self._style(options, linewidth=1.2, zorder=3)
        for i, plane in enumerate(items):
            self._curve(great_circle(plane), label=label if i == 0 else None, **style)

    def small_circle(self, axis, angle, label=None, **options):
        """Plot a cone around an axis; angle is measured from the axis to the cone."""
        _require(axis, Line)
        if axis.trend.ndim:
            raise ValueError("axis must be a single line")
        style = self._style(options, linewidth=1.2, linestyle="--", zorder=3)
        for i, curve in enumerate(small_circle(axis, angle)):
            self._curve(curve, label=label if i == 0 else None, **style)

    def legend(self, **options):
        """Show the legend, to the right of the stereonet by default."""
        self.ax.legend(
            **{"loc": "upper left", "bbox_to_anchor": (1.0, 1.0), "frameon": False, **options}
        )

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


def _require(value, kind):
    if not isinstance(value, kind):
        raise TypeError(f"expected a {kind.__name__}, got {type(value).__name__}")
