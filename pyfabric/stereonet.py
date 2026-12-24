"""Draw stereonets."""

from itertools import cycle

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle

from .orientation import Line, Plane
from .projection import (
    _check_hemisphere,
    _check_projection,
    great_circle,
    project_vectors,
    small_circle,
    small_circle_area,
)

# Okabe-Ito colours, distinguishable by people with colour blindness.
_COLOURS = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000")
_NAMES = {
    "equal_area": "Equal area",
    "equal_angle": "Equal angle",
    "orthographic": "Orthographic",
    "kavraiskii": "Kavraiskii",
}


def _with_count(label, n):
    return label if label is None or n == 1 else f"{label} (n = {n})"


def _each(data):
    return [data] if data.vector.ndim == 1 else data


class Stereonet:
    """Stereonet.

    net = Stereonet()
    net.poles(Plane(120, 30), label="Bedding")
    net.legend()
    net.save("figure.png")

    projection: "equal_area" (Schmidt, the default), "equal_angle" (Wulff),
        "orthographic" or "kavraiskii".
    hemisphere: "lower" (the default) or "upper".
    grid: spacing of the grid in degrees, such as 10. The default is no grid.
    grid_tilt: plunge of the north-south axis of the grid, from -90 to 90.
        Positive values tilt it down to the north; 90 gives a polar grid.
    equator_color: colour of the equator of the grid, to highlight it.
    degrees: numbers around the stereonet, every 10 degrees: "clockwise",
        "counterclockwise" or None (the default).
    ax: existing Matplotlib axes, to combine several plots in one figure.

    The drawing methods accept Matplotlib options such as color, marker,
    markersize, linewidth and alpha. For other changes, use net.ax and net.figure.
    """

    def __init__(
        self, projection="equal_area", hemisphere="lower", grid=None, grid_tilt=0,
        equator_color=None, degrees=None, ax=None,
    ):
        _check_projection(projection)
        _check_hemisphere(hemisphere)
        if grid is not None and not 0 < grid <= 90:
            raise ValueError("grid must be greater than 0 and at most 90, or None")
        if not -90 <= grid_tilt <= 90:
            raise ValueError("grid_tilt must be between -90 and 90")
        if equator_color is not None and grid is None:
            raise ValueError("equator_color needs a grid, such as grid=10")
        if degrees not in (None, "clockwise", "counterclockwise"):
            raise ValueError('degrees must be "clockwise", "counterclockwise" or None')
        self.projection = projection
        self.hemisphere = hemisphere
        self.ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        self.figure = self.ax.figure
        self._colours = cycle(_COLOURS)
        self._draw_frame(grid, grid_tilt, equator_color, degrees)

    def _draw_frame(self, grid, grid_tilt, equator_color, degrees):
        ax = self.ax
        ax.set_aspect("equal")
        ax.set_axis_off()
        limit = 1.12 if degrees is None else 1.2
        ax.set_xlim(-limit, limit)
        ax.set_ylim(-limit, limit)
        ax.add_patch(Circle((0, 0), 1, facecolor="white", edgecolor="none", zorder=0))
        if grid is not None:
            style = {"color": "0.85", "linewidth": 0.5, "zorder": 1}
            axis = Line(0 if grid_tilt >= 0 else 180, abs(grid_tilt))
            east = np.array([0.0, 1.0, 0.0])
            for angle in np.arange(grid, 90, grid):
                for curve in small_circle(axis, angle):
                    self._curve(curve, **style)
            equator = dict(style)
            if equator_color is not None:
                equator.update(color=equator_color, linewidth=1)
            self._curve(great_circle(Plane.from_vector(axis.vector)), **equator)
            # Great circles that contain the axis, on both sides of the vertical one.
            half = np.arange(0, 90, grid)
            for angle in np.radians(np.concatenate([half, -half[1:], [90]])):
                pole = np.cos(angle) * east + np.sin(angle) * np.cross(axis.vector, east)
                self._curve(great_circle(Plane.from_vector(pole)), **style)
        ax.add_patch(Circle((0, 0), 1, fill=False, edgecolor="black", linewidth=1.2, zorder=4))
        for angle in range(0, 360, 90 if degrees is None else 10):
            x, y = np.sin(np.radians(angle)), np.cos(np.radians(angle))
            end = 1.03 if angle % 90 == 0 else 1.015
            ax.plot([x, end * x], [y, end * y], color="black", linewidth=1.2, zorder=4)
            if degrees is not None and angle != 0:  # N marks the zero
                number = angle if degrees == "clockwise" else 360 - angle
                ax.text(1.08 * x, 1.08 * y, number, ha="center", va="center", fontsize=7)
        ax.text(0, 1.05, "N", ha="center", va="bottom", fontsize=12)
        ax.text(
            0, -1.07 if degrees is None else -1.13,
            f"{_NAMES[self.projection]}, {self.hemisphere} hemisphere",
            ha="center", va="top", fontsize=8, color="0.35",
        )

    def _curve(self, vectors, **style):
        return self.ax.plot(*project_vectors(vectors, self.projection, self.hemisphere), **style)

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

    def small_circle(self, axis, angle, label=None, fill=None, **options):
        """Plot a cone around an axis; angle is measured from the axis to the cone.

        For several cones, give several axes, and one angle for all or one for each.
        fill: colour of the area inside the cone, or True for the colour of the line.
        """
        _require(axis, Line)
        axes = _each(axis)
        angles = np.asarray(angle, dtype=float)
        if angles.shape not in ((), axis.trend.shape):
            raise ValueError("give one angle, or one angle for each axis")
        curves = [(one, a, small_circle(one, a))
                  for one, a in zip(axes, np.broadcast_to(angles, len(axes)))]
        label = _with_count(label, len(axes))
        style = self._style(options, linewidth=1.2, linestyle="--", zorder=3)
        for one, a, parts in curves:
            for curve in parts:
                line, = self._curve(curve, label=label, **style)
                label = None
            if fill is not None and fill is not False:
                for area in small_circle_area(one, a):
                    self.ax.fill(
                        *project_vectors(area, self.projection, self.hemisphere),
                        facecolor=line.get_color() if fill is True else fill,
                        edgecolor="none", alpha=0.3, zorder=2,
                    )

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
