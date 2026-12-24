"""Shape and strength of fabrics from their eigenvalues, and the diagrams.

References:
Vollmer, F. W. (1990). An application of eigenvalue methods to structural domain
analysis. Geol. Soc. Am. Bull. 102, 786-791.
Woodcock, N. H. (1977). Specification of fabric shapes using an eigenvalue
method. Geol. Soc. Am. Bull. 88, 1231-1236.
Woodcock, N. H. and Naylor, M. A. (1983). Randomness testing in three-dimensional
orientation data. J. Struct. Geol. 5, 539-548.
"""

from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np

from .orientation import Line, Plane
from .statistics import PrincipalAxes, mean_orientation, principal_axes

_COLOURS = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000")
_MARKERS = "osD^vP*"

CONFIDENCE = (90, 95, 99)

# Ratio of the largest to the smallest eigenvalue that random data exceed in 10, 5
# and 1% of the samples, for each number of data. Made by
# tests/significance_limits.py: 1,000,000 samples up to n = 50, 200,000 above.
_LIMITS = {
    5: (21.773, 35.825, 108.844),
    6: (12.958, 19.147, 45.136),
    7: (9.276, 12.851, 25.893),
    8: (7.367, 9.709, 17.722),
    9: (6.212, 7.905, 13.393),
    10: (5.443, 6.750, 10.721),
    12: (4.473, 5.350, 7.879),
    15: (3.680, 4.268, 5.821),
    20: (3.005, 3.387, 4.317),
    30: (2.402, 2.630, 3.151),
    50: (1.947, 2.081, 2.376),
    100: (1.592, 1.667, 1.819),
    200: (1.387, 1.431, 1.521),
    500: (1.229, 1.253, 1.301),
    1000: (1.157, 1.173, 1.205),
}


def _eigenvalues(sample):
    """Three increasing eigenvalues with sum 1."""
    if isinstance(sample, (Plane, Line)):
        sample = principal_axes(sample)
    if isinstance(sample, PrincipalAxes):
        return np.maximum(sample.eigenvalues, 1e-5)  # as in principal_axes
    values = np.asarray(sample, dtype=float)
    if values.shape != (3,) or not np.all(np.isfinite(values)):
        raise ValueError("give three eigenvalues, such as (0.1, 0.2, 0.7)")
    if values.min() <= 0:
        raise ValueError(
            "eigenvalues must be greater than 0; if one was rounded to 0, give more decimal places"
        )
    if abs(values.sum() - 1) > 0.0051:
        raise ValueError(f"the sum of the eigenvalues must be 1, got {values.sum():g}")
    return np.sort(values)


@dataclass(frozen=True)
class FabricIndices:
    """Result of fabric_indices."""

    eigenvalues: np.ndarray  #: smallest first
    girdle_ratio: float  #: ln(λ2/λ1): horizontal axis of the Woodcock diagram
    cluster_ratio: float  #: ln(λ3/λ2): vertical axis of the Woodcock diagram
    shape: float  #: K of Woodcock: above 1 is a cluster, below 1 a girdle
    strength: float  #: C of Woodcock, ln(λ3/λ1): 0 is an even distribution
    point: float  #: P of Vollmer; P + G + R = 1
    girdle: float  #: G of Vollmer
    random: float  #: R of Vollmer

    def __str__(self):
        return "\n".join([
            "Eigenvalues: " + ", ".join(f"{v:.3f}" for v in self.eigenvalues),
            f"Woodcock: K = {self.shape:.2f}, C = {self.strength:.2f}",
            f"Vollmer: P = {self.point:.2f}, G = {self.girdle:.2f}, R = {self.random:.2f}",
        ])


def fabric_indices(sample):
    """Indices of Woodcock and Vollmer.

    sample: planes, lines, the result of principal_axes or three eigenvalues.
    """
    values = _eigenvalues(sample)
    low, middle, high = values
    x, y = np.log(middle / low), np.log(high / middle)
    return FabricIndices(
        eigenvalues=values, girdle_ratio=float(x), cluster_ratio=float(y),
        shape=float(y / x) if x else np.inf if y else np.nan, strength=float(x + y),
        point=float(high - middle), girdle=float(2 * (middle - low)), random=float(3 * low),
    )


def significance_limits(n):
    """Ratios λ3/λ1 that random data exceed in 10, 5 and 1% of the cases.

    n: number of data, 5 or more. For several n, the result has one row for each.
    """
    n = np.asarray(n, dtype=float)
    if not np.all(n >= 5):
        raise ValueError("the significance test needs at least 5 measurements")
    # ln(ratio) × √n changes little with n, and is constant for many data.
    sizes, table = np.array(list(_LIMITS)), np.log(list(_LIMITS.values()))
    scaled = table * np.sqrt(sizes)[:, None]
    curves = [np.interp(np.log(n), np.log(sizes), column) for column in scaled.T]
    return np.exp(np.stack(curves, axis=-1) / np.sqrt(n)[..., None])


@dataclass(frozen=True)
class Significance:
    """Result of significance."""

    ratio: float  #: largest eigenvalue divided by the smallest
    n: int
    limits: tuple[float, float, float]  #: for 90, 95 and 99%
    confidence: int  #: highest level reached: 99, 95, 90 or 0

    def __str__(self):
        limits = ", ".join(f"{c}%: {v:.2f}" for c, v in zip(CONFIDENCE, self.limits))
        result = (
            f"Not random, at the {self.confidence}% level" if self.confidence
            else "Cannot be told apart from random data"
        )
        return f"{result}\nλ3/λ1 = {self.ratio:.2f} (n = {self.n}; limits {limits})"


def _ratio_and_n(sample):
    if isinstance(sample, (Plane, Line)):
        sample = principal_axes(sample)
    if isinstance(sample, PrincipalAxes):
        n = sample.n
    else:
        try:
            sample, n = sample
        except (TypeError, ValueError):
            raise ValueError(
                "give the eigenvalues and the number of data, such as ((0.1, 0.2, 0.7), 50)"
            ) from None
        if np.ndim(n) or n != int(n):
            raise ValueError(f"the number of data must be a whole number, got {n}")
    values = _eigenvalues(sample)
    return float(values[2] / values[0]), int(n)


def significance(sample):
    """Test whether planes or lines can be random (Woodcock and Naylor, 1983).

    sample: planes, lines, the result of principal_axes, or typed values as
        (eigenvalues, number of data).
    """
    ratio, n = _ratio_and_n(sample)
    limits = significance_limits(n)
    reached = [c for c, limit in zip(CONFIDENCE, limits) if ratio > limit]
    return Significance(ratio, n, tuple(map(float, limits)), max(reached, default=0))


class _Diagram:
    """Points for one or more samples, on axes drawn by each diagram.

    samples: one sample, a list, or a dictionary {name: sample}. The names go to
        the legend.
    ax: existing Matplotlib axes, to combine several plots in one figure.
    Other options, such as color and markersize, go to Matplotlib.
    """

    def __init__(self, samples, ax=None, **options):
        named = isinstance(samples, dict)
        if named:
            names, items = list(samples), list(samples.values())
        else:
            items = samples if isinstance(samples, list) else [samples]
            names = [None] * len(items)
        if not items:
            raise ValueError("give at least one sample")
        #: Position of each sample, in the units of the diagram.
        self.points = np.array([self._point(item) for item in items], dtype=float)
        self.ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        self.figure = self.ax.figure
        self._draw_frame()
        for i, (name, point) in enumerate(zip(names, self.points)):
            style = {"linestyle": "none", "markersize": 8, "markeredgecolor": "white",
                     "zorder": 5, "clip_on": False}
            if "color" not in options and "c" not in options:
                style["color"] = _COLOURS[i % len(_COLOURS) if named else 0]
            style["marker"] = _MARKERS[i % len(_MARKERS) if named else 0]
            self.ax.plot(*self._position(point), label=name, **{**style, **options})
        if named:
            self.ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False)

    def _position(self, point):
        return [point[0]], [point[1]]

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


def _note(ax, x, y, text, **options):
    ax.text(x, y, text, **{"color": "0.35", "fontsize": 10, "zorder": 2, **options})


class WoodcockDiagram(_Diagram):
    __doc__ = """Woodcock diagram: ln(λ2/λ1) and ln(λ3/λ2).

    Clusters are above the line K = 1, and girdles below it. The distance from
    the origin grows with the strength of the fabric.
    Samples: planes, lines, results of principal_axes or three eigenvalues.
    """ + _Diagram.__doc__

    def _point(self, sample):
        indices = fabric_indices(sample)
        return indices.girdle_ratio, indices.cluster_ratio

    def _draw_frame(self):
        ax, size = self.ax, 1 + int(self.points.sum(axis=1).max())
        ax.set_aspect("equal")
        ax.set_xlim(0, size)
        ax.set_ylim(0, size)
        ax.spines[["top", "right"]].set_visible(False)
        ax.plot([0, size], [size, 0], color="black", linewidth=0.8, zorder=1)
        for angle in range(15, 90, 15):
            a = np.radians(angle)
            end = size / (np.cos(a) + np.sin(a))
            x, y = end * np.cos(a), end * np.sin(a)
            limit = angle == 45
            ax.plot([0, x], [0, y], color="black" if limit else "0.75",
                    linewidth=1.5 if limit else 0.8, zorder=1)
            _note(ax, x + 0.01 * size, y + 0.01 * size, f"K = {np.tan(a):.1f}", fontsize=8)
        _note(ax, 0.2 * size, 0.6 * size, "Clusters", ha="center")
        _note(ax, 0.6 * size, 0.2 * size, "Girdles", ha="center")
        ax.set_xlabel("ln(λ2/λ1)")
        ax.set_ylabel("ln(λ3/λ2)")


class VollmerDiagram(_Diagram):
    __doc__ = """Vollmer triangle: point (P), girdle (G) and random (R) fabrics.

    Samples: planes, lines, results of principal_axes or three eigenvalues.
    """ + _Diagram.__doc__

    _CORNERS = np.array([[0, np.sqrt(3) / 2], [1, np.sqrt(3) / 2], [0.5, 0]])

    def _point(self, sample):
        indices = fabric_indices(sample)
        return indices.point, indices.girdle, indices.random

    def _position(self, point):
        x, y = point @ self._CORNERS
        return [x], [y]

    def _draw_frame(self):
        ax, corners = self.ax, self._CORNERS
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_xlim(-0.08, 1.08)
        ax.set_ylim(-0.1, 1.0)
        ax.fill(*corners.T, facecolor="white", edgecolor="black", linewidth=1.2, zorder=1)
        for i in range(3):
            a, b, c = corners[i], corners[(i + 1) % 3], corners[(i + 2) % 3]
            for part in np.arange(0.1, 0.95, 0.1):  # lines of equal value of corner a
                ends = np.array([part * a + (1 - part) * b, part * a + (1 - part) * c])
                ax.plot(*ends.T, color="0.88", linewidth=0.6, zorder=1.5)
        for (x, y), name, side in zip(
            corners, ("Point (P)", "Girdle (G)", "Random (R)"), ("bottom", "bottom", "top")
        ):
            _note(ax, x, y + (0.03 if side == "bottom" else -0.03), name, ha="center", va=side)


class OrientationCylindricityDiagram(_Diagram):
    __doc__ = """R%-G% diagram: cylindricity and preferred orientation, in percent.

    Samples: planes, lines, or typed values as (preferred orientation, cylindricity).
    """ + _Diagram.__doc__

    def _point(self, sample):
        if isinstance(sample, (Plane, Line)):
            strength = mean_orientation(sample).preferred_orientation
            return principal_axes(sample).cylindricity, strength
        values = np.asarray(sample, dtype=float)
        if values.shape != (2,) or not np.all((values >= 0) & (values <= 100)):
            raise ValueError(
                "give planes, lines or (preferred orientation, cylindricity) from 0 to 100"
            )
        return values[1], values[0]

    def _draw_frame(self):
        ax = self.ax
        ax.set_aspect("equal")
        ax.set_xlim(0, 100)
        ax.set_ylim(min(0, 10 * np.floor(self.points[:, 1].min() / 10)), 100)
        ax.set_xticks(range(0, 101, 10))
        ax.set_yticks(range(0, 101, 10))
        ax.grid(color="0.9", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.set_xlabel("Cylindricity G (%)")
        ax.set_ylabel("Preferred orientation R (%)")


class SignificanceDiagram(_Diagram):
    __doc__ = """Significance diagram: λ3/λ1 and the number of data.

    A sample above a curve is not random, at the confidence level of the curve.
    Samples: planes, lines, results of principal_axes, or typed values as
        (eigenvalues, number of data).
    """ + _Diagram.__doc__

    def _point(self, sample):
        ratio, n = _ratio_and_n(sample)
        significance_limits(n)  # checks the number of data
        return n, ratio

    def _draw_frame(self):
        ax = self.ax
        largest, highest = self.points.max(axis=0)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(5, max(1000, 1.5 * largest))
        ax.set_ylim(1, max(100, 1.5 * highest))
        n = np.geomspace(5, ax.get_xlim()[1], 400)
        for curve, level, dash in zip(significance_limits(n).T, CONFIDENCE, (":", "--", "-")):
            ax.plot(n, curve, color="black", linewidth=1.2, linestyle=dash, zorder=2,
                    label=f"{level}% limit")
        _note(ax, 0.95, 0.93, "Not random", ha="right", transform=ax.transAxes)
        _note(ax, 0.05, 0.05, "Random", transform=ax.transAxes)
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_formatter(lambda value, _: f"{value:g}")
        ax.set_xlabel("Number of data")
        ax.set_ylabel("λ3/λ1")
