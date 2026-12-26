"""Shape of strain ellipsoids: Flinn and Hsü diagrams.

X >= Y >= Z are the long, middle and short axes.

References:
Flinn, D. (1962). On folding during three-dimensional progressive deformation.
Q. J. Geol. Soc. London 118, 385-433.
Hossack, J. R. (1968). Pebble deformation and thrusting in the Bygdin area (Southern
Norway). Tectonophysics 5, 315-339.
Hsu, T. C. (1966). The characteristics of coaxial and non-coaxial strain paths.
J. Strain Anal. 1, 216-222.
"""

from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

from .fabric_shape import _COLOURS, _MARKERS


def _axes(axes):
    axes = np.asarray(axes, dtype=float)
    if axes.shape == (3,):
        axes = axes[None]
    if axes.ndim != 2 or axes.shape[1] != 3 or not len(axes):
        raise ValueError("give three axes (long, middle, short) for each ellipsoid")
    wrong = ~(np.isfinite(axes).all(axis=1) & (axes[:, 0] >= axes[:, 1])
              & (axes[:, 1] >= axes[:, 2]) & (axes[:, 2] > 0))
    if wrong.any():
        raise ValueError(f"ellipsoid {np.flatnonzero(wrong)[0] + 1}: the axes must be in "
                         "order, long >= middle >= short, and above 0")
    return axes


@dataclass(frozen=True)
class EllipsoidShape:
    """Results of ellipsoid_shape: one value, or one row, for each ellipsoid."""

    #: Elongations e1, e2 and e3 (0.5 = 50% longer), if the volume did not change.
    elongations: np.ndarray
    #: X/Y and Y/Z, the axes of the Flinn diagram.
    xy: np.ndarray
    yz: np.ndarray
    #: Flinn's k = (X/Y - 1) / (Y/Z - 1). Above 1: elongated; below 1: flattened.
    k: np.ndarray
    #: Lode's ν, from -1 (elongated) through 0 (plane strain) to 1 (flattened).
    lode: np.ndarray
    #: Amount of strain, εs: 0 without strain.
    intensity: np.ndarray

    def __str__(self):
        lines = ["   X/Y    Y/Z      k      ν     εs"]
        for row in zip(self.xy, self.yz, self.k, self.lode, self.intensity):
            lines.append(" ".join(f"{value:6.2f}" for value in row))
        return "\n".join(lines)


def ellipsoid_shape(axes):
    """Shape and amount of strain of ellipsoids.

    axes: long, middle and short axes, in any unit, for one ellipsoid or for a list.

    k and lode are nan for a sphere, which has no shape to measure.
    """
    axes = _axes(axes)
    natural = np.log(axes)
    natural = natural - natural.mean(axis=1, keepdims=True)  # same volume as a sphere
    e1, e2, e3 = natural.T
    xy, yz = axes[:, 0] / axes[:, 1], axes[:, 1] / axes[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        k = (xy - 1) / (yz - 1)
        lode = np.where(axes[:, 0] > axes[:, 2], (2 * e2 - e1 - e3) / (e1 - e3), np.nan)
    intensity = np.sqrt(((e1 - e2) ** 2 + (e2 - e3) ** 2 + (e3 - e1) ** 2) / 3)
    return EllipsoidShape(np.expm1(natural), xy, yz, k, lode, intensity)


class _EllipsoidDiagram:
    def __init__(self, limit, ax, size):
        if limit is not None and not limit > self._start:
            raise ValueError(f"limit must be greater than {self._start}, got {limit}")
        self._fixed = limit
        self._largest = self._start
        self.ax = plt.subplots(figsize=size)[1] if ax is None else ax
        self.figure = self.ax.figure
        self._count = 0
        self._frame = []
        self._draw(1.0 + self._start if limit is None else limit)

    def add(self, axes, label=None, **options):
        """Draw ellipsoids, from their long, middle and short axes."""
        x, y, largest = self._position(ellipsoid_shape(axes))
        style = {"linestyle": "none", "markersize": 6, "marker": _MARKERS[self._count % 7]}
        if "color" not in options and "c" not in options:
            style["color"] = _COLOURS[self._count % len(_COLOURS)]
        self.ax.plot(x, y, label=label, **{**style, "zorder": 3, **options})
        self._count += 1
        self._largest = max(self._largest, largest)
        if self._fixed is None and self._largest > self._start:
            self._draw(self._start + 1.08 * (self._largest - self._start))
        if label is not None:
            self.ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False)

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


class FlinnDiagram(_EllipsoidDiagram):
    """Flinn diagram: X/Y against Y/Z. Use add to draw the ellipsoids.

    The line is k = 1, plane strain if the volume did not change. Elongated
    ellipsoids are above it and flattened ones below it.

    logarithmic: True uses the natural logarithms of the ratios.
    limit: largest value of both axes. By default, it follows the data.
    ax: existing Matplotlib axes, to combine several plots in one figure.
    """

    def __init__(self, logarithmic=False, limit=None, ax=None):
        self.logarithmic = logarithmic
        self._start = 0 if logarithmic else 1
        super().__init__(limit, ax, (6, 6))
        self.ax.set_aspect("equal")
        self.ax.set_xlabel("ln(Y/Z)" if logarithmic else "Y/Z")
        self.ax.set_ylabel("ln(X/Y)" if logarithmic else "X/Y")

    def _position(self, shape):
        x, y = shape.yz, shape.xy
        if self.logarithmic:
            x, y = np.log(x), np.log(y)
        return x, y, float(max(x.max(), y.max()))

    def _draw(self, limit):
        for artist in self._frame:
            artist.remove()
        ends = [self._start, limit]
        self._frame = self.ax.plot(ends, ends, color="0.6", linewidth=1, zorder=1)
        self.ax.set_xlim(ends)
        self.ax.set_ylim(ends)


class HsuDiagram(_EllipsoidDiagram):
    """Hsü diagram: amount of strain (εs) and shape (Lode's ν). Use add for the data.

    The amount of strain is the distance from the lower corner. The shape is the
    direction: elongated ellipsoids to the left, plane strain in the middle and
    flattened ellipsoids to the right.

    limit: largest εs. By default, it follows the data.
    ax: existing Matplotlib axes, to combine several plots in one figure.
    """

    _start = 0

    def __init__(self, limit=None, ax=None):
        super().__init__(limit, ax, (6, 6))
        self.ax.set_aspect("equal")
        self.ax.set_axis_off()

    def _position(self, shape):
        # ν from -1 to 1 in 60 degrees, with even spacing, as in the grid of Fabric8.
        a = np.radians(30 * np.nan_to_num(shape.lode))
        r = shape.intensity
        return r * np.sin(a), r * np.cos(a), float(r.max())

    def _draw(self, limit):
        for artist in self._frame:
            artist.remove()
        frame = self._frame = []
        arc = np.radians(np.linspace(-30, 30, 61))
        for lode in np.linspace(-1, 1, 11):
            a = np.radians(30 * lode)
            edge = abs(lode) > 0.99
            frame += self.ax.plot(
                [0, limit * np.sin(a)], [0, limit * np.cos(a)], zorder=2 if edge else 1,
                color="black" if edge else "0.85", linewidth=1.2 if edge else 0.6)
            frame.append(self.ax.text(
                1.03 * limit * np.sin(a), 1.03 * limit * np.cos(a), f"{lode + 0.0:.1f}",
                ha="center", va="bottom", fontsize=8, rotation=-30 * lode))
        for r in MaxNLocator(4).tick_values(0, limit):
            if 0 < r < 0.97 * limit:
                frame += self.ax.plot(r * np.sin(arc), r * np.cos(arc), color="0.85",
                                      linewidth=0.6, zorder=1)
                frame.append(self.ax.text(r * 0.5 + 0.02 * limit, r * np.cos(arc[-1]), f"{r:g}",
                                          ha="left", va="center", fontsize=8))
        frame += self.ax.plot(limit * np.sin(arc), limit * np.cos(arc), color="black",
                              linewidth=1.2, zorder=2)
        frame.append(self.ax.text(0, 1.12 * limit, "ν", ha="center", va="bottom"))
        frame.append(self.ax.text(0.42 * limit, 0.45 * limit, "εs", ha="center", va="center"))
        self.ax.set_xlim(-0.6 * limit, 0.6 * limit)
        self.ax.set_ylim(-0.03 * limit, 1.2 * limit)
