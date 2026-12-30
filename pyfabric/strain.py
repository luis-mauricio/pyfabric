"""Strain from objects in a plane: Rf/φ, Fry, projection (Panozzo) and Wellman methods.

Seen in the plane of the section: x to the right and y upwards. Angles are measured
from the horizontal, counterclockwise, from -90 to 90 degrees. If the coordinates
come from the pixels of a picture, where y grows downwards, change the sign of y.

References:
Erslev, E. A. (1988). Normalized center-to-center strain analysis of packed
aggregates. J. Struct. Geol. 10, 201-209.
Fry, N. (1979). Random point distributions and strain measurement in rocks.
Tectonophysics 60, 89-105.
Lisle, R. J. (1985). Geological Strain Analysis: A Manual for the Rf/φ Method.
Pergamon.
Michael, A. J. (1987): see margins.py, for the error margins.
Mulchrone, K. F., O'Sullivan, F., Meere, P. A. (2003). Finite strain estimation using
the mean radial length of elliptical objects with bootstrap confidence intervals.
J. Struct. Geol. 25, 529-539.
Panozzo, R. H. (1984). Two-dimensional strain from the orientation of lines in a
plane. J. Struct. Geol. 6, 215-221.
Shimamoto, T., Ikeda, Y. (1976). A simple algebraic method for strain estimation
from deformed ellipsoidal objects. 1. Basic theory. Tectonophysics 36, 315-337.
Wellman, H. W. (1962). A graphical method for analysing fossil distortion caused by
tectonic deformation. Geol. Mag. 99, 348-352.
"""

from dataclasses import dataclass, field

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator

from .fabric_shape import _COLOURS
from .margins import FEW, SAMPLES, draws, limits

# Critical values of the symmetry index (Lisle, 1985, table 4.1): lower values show an
# initial preferred orientation. The classes are from Fabric8. Rows: harmonic mean of Rf
# up to 2, 3, 4, 5 and above. Columns: number of objects up to 29, 47, 80, 150 and above.
_SYMMETRY_LIMITS = {
    5: ((0.3, 0.51, 0.60, 0.74, 0.82), (0.5, 0.63, 0.73, 0.80, 0.86),
        (0.5, 0.63, 0.73, 0.80, 0.87), (0.5, 0.63, 0.73, 0.82, 0.87),
        (0.6, 0.63, 0.73, 0.82, 0.87)),
    10: ((0.4, 0.63, 0.67, 0.78, 0.85), (0.5, 0.63, 0.77, 0.82, 0.88),
         (0.6, 0.63, 0.77, 0.82, 0.88), (0.6, 0.63, 0.77, 0.82, 0.88),
         (0.6, 0.63, 0.77, 0.84, 0.89)),
}


def _wrap(angles):
    """Angles of axes, from -90 (excluded) to 90."""
    return 90 - (90 - np.asarray(angles, dtype=float)) % 180


def _finite(values, name):
    values = np.asarray(values, dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(f"{name} has missing or infinite values")
    return values


# Rf/φ


@dataclass(frozen=True)
class RfPhi:
    """Results of rf_phi. Angles in degrees, from the horizontal, counterclockwise."""

    ratios: np.ndarray = field(repr=False)
    angles: np.ndarray = field(repr=False)
    #: Harmonic mean of the axial ratios: a quick estimate, above the real strain.
    harmonic_mean: float
    #: Mean direction of the long axes.
    mean_angle: float
    #: From 0 to 1. Symmetrical data have high values.
    symmetry: float
    symmetry_limit: float
    level: int
    #: Axial ratio of the strain ellipse: the one with the smallest χ².
    strain_ratio: float
    chi2: float
    #: Number of classes minus 3, as in Lisle (1985).
    degrees_of_freedom: int
    #: Strain ratios that were tested, and the χ² of each one.
    tested_ratios: np.ndarray = field(repr=False)
    tested_chi2: np.ndarray = field(repr=False)

    @property
    def is_symmetric(self):
        """False if the objects probably had a preferred orientation before the strain.

        True is not a proof: objects aligned parallel or perpendicular to the strain
        before it also look symmetrical, and then the strain ratio is wrong.
        """
        return self.symmetry >= self.symmetry_limit - 1e-9  # the same value also passes

    def plot(self, ax=None, **options):
        """Draw the Rf/φ diagram, with both means. Returns the Matplotlib axes."""
        ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        style = {"linestyle": "none", "marker": "o", "markersize": 5, "color": _COLOURS[0]}
        ax.plot(self.ratios, self.angles, **{**style, **options})
        ax.axvline(self.harmonic_mean, color="0.4", linewidth=1, zorder=1)
        ax.axhline(self.mean_angle, color="0.4", linewidth=1, linestyle="--", zorder=1)
        ax.set_xscale("log")
        top = max(2.0, 1.1 * self.ratios.max())
        ticks = [t for t in (1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20, 30, 50, 100) if t <= top]
        ax.xaxis.set_major_locator(FixedLocator(ticks))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_xticklabels([f"{t:g}" for t in ticks])
        ax.set_xlim(1, top)
        ax.set_ylim(-90, 90)
        ax.set_yticks(range(-90, 91, 30))
        ax.set_xlabel("Rf (logarithmic scale)")
        ax.set_ylabel("φ (°)")
        return ax

    def plot_chi2(self, ax=None, **options):
        """Draw χ² for each strain ratio. Returns the Matplotlib axes."""
        ax = plt.subplots(figsize=(6, 4))[1] if ax is None else ax
        ax.plot(self.tested_ratios, self.tested_chi2, **{"color": _COLOURS[0], **options})
        ax.axvline(self.strain_ratio, color="0.4", linewidth=1, linestyle="--", zorder=1)
        ax.set_ylim(bottom=0)
        ax.set_xlabel("Strain ratio Rs")
        ax.set_ylabel("χ²")
        return ax

    def __str__(self):
        sign, meaning = ("≥", "symmetrical") if self.is_symmetric else ("<", "not symmetrical")
        return "\n".join([
            f"{len(self.ratios)} objects: harmonic mean of Rf {self.harmonic_mean:.2f}, "
            f"mean angle {self.mean_angle:.0f}°",
            f"Symmetry {self.symmetry:.2f} {sign} {self.symmetry_limit:.2f} "
            f"({self.level}% level): {meaning}",
            f"Strain ratio Rs = {self.strain_ratio:.1f} "
            f"(χ² = {self.chi2:.1f}, {self.degrees_of_freedom} "
            f"degree{'s' if self.degrees_of_freedom > 1 else ''} of freedom)",
        ])


def _symmetry_limit(n, ratio, level):
    row = int(np.searchsorted((2, 3, 4, 5), ratio))
    column = int(np.searchsorted((29, 47, 80, 150), n))
    return _SYMMETRY_LIMITS[level][row][column]


def _initial_angles(ratios, angles, strain):
    """Long axes before a strain with the long axis at 0. Angles from -90 to 90."""
    a = np.radians(angles)
    # The shape matrix of each object, after the opposite of the strain.
    long, short = ratios, 1 / ratios
    xx = (long * np.cos(a) ** 2 + short * np.sin(a) ** 2) / strain
    yy = (long * np.sin(a) ** 2 + short * np.cos(a) ** 2) * strain
    xy = (long - short) * np.sin(a) * np.cos(a)
    return np.degrees(np.arctan2(2 * xy, xx - yy)) / 2


def _chi2(ratios, angles, strain):
    """χ² of the angles before the strain, compared with an even distribution."""
    n = len(ratios)
    classes = 10 if n >= 50 else 4
    initial = _initial_angles(ratios, angles, strain)
    index = np.floor(initial / (180 / classes) + 1e-9).astype(int) % classes
    counts = np.bincount(index, minlength=classes)
    return float(((counts - n / classes) ** 2).sum() / (n / classes))


def _objects(ratios, angles):
    """Ratios and angles as arrays, after checking them."""
    ratios, angles = np.atleast_1d(_finite(ratios, "ratios")), np.atleast_1d(
        _finite(angles, "angles"))
    if ratios.shape != angles.shape or ratios.ndim != 1:
        raise ValueError(f"{ratios.size} ratios and {angles.size} angles: give one for each object")
    n = len(ratios)
    if n < 5:
        raise ValueError(f"at least 5 objects are needed, got {n}")
    if (ratios < 1).any():
        raise ValueError("ratios must be at least 1: long axis divided by short axis")
    return ratios, _wrap(angles)


def rf_phi(ratios, angles, level=5):
    """Strain from the shape and the orientation of elliptical objects (Rf/φ method).

    ratios: long axis divided by short axis of each object (Rf), at least 1.
    angles: long axes, in degrees from the horizontal, counterclockwise (φ).
    level: 5 or 10, the significance level of the symmetry test, in percent.

    The strain ratio is the one that best spreads the objects over all directions
    when the strain is removed (smallest χ²). As in Fabric8, it is searched in steps
    of 0.1, from 1 above to 2 below the harmonic mean, and the directions are divided
    into 10 classes, or 4 with fewer than 50 objects.

    It is only valid for objects without a preferred orientation before the strain.
    The symmetry test does not notice every case: see RfPhi.is_symmetric.
    """
    ratios, angles = _objects(ratios, angles)
    n = len(ratios)
    if level not in _SYMMETRY_LIMITS:
        raise ValueError(f"level must be 5 or 10, got {level!r}")
    harmonic = float(n / (1 / ratios).sum())
    double = np.radians(2 * angles)
    sine, cosine = np.sin(double).sum(), np.cos(double).sum()
    if np.hypot(sine, cosine) < 1e-9 * n:
        raise ValueError("the objects have no mean direction")
    mean = float(_wrap(np.degrees(np.arctan2(sine, cosine)) / 2))

    relative = _wrap(angles - mean)
    above, low = relative > 0, ratios < harmonic
    difference = sum(abs(int((above & side).sum()) - int((~above & side).sum()))
                     for side in (low, ~low))

    tested = harmonic + 1 - 0.1 * np.arange(30)
    tested = tested[tested > 1]
    values = np.array([_chi2(ratios, relative, strain) for strain in tested])
    best = len(values) - 1 - int(np.argmin(values[::-1]))  # the smallest ratio, in a tie
    return RfPhi(
        ratios, angles, harmonic, mean, 1 - difference / n,
        _symmetry_limit(n, harmonic, level), level, float(tested[best]),
        float(values[best]), 7 if n >= 50 else 1, tested, values,
    )


# Mean of the shape matrices


@dataclass(frozen=True)
class MatrixStrain:
    """Results of matrix_strain. Angles in degrees, from the horizontal, counterclockwise."""

    ratios: np.ndarray = field(repr=False)
    angles: np.ndarray = field(repr=False)
    strain_ratio: float  #: axial ratio of the strain ellipse
    angle: float  #: long axis of the strain ellipse
    #: Limits of the strain ratio (95%), or None if the margins were not asked for.
    ratio_margin: tuple[float, float] | None = None
    #: Limits of the long axis, from the first one counterclockwise to the second one.
    #: None also if the direction is not defined, because there may be no strain.
    angle_margin: tuple[float, float] | None = None
    #: Strain ratio and long axis of each draw.
    draws: np.ndarray | None = field(default=None, repr=False)

    @property
    def may_have_no_strain(self):
        """True if the margins include a circle, and None without margins."""
        return None if self.ratio_margin is None else self.ratio_margin[0] == 1

    def plot(self, ax, color="black", **options):
        """Mark the strain on an Rf/φ diagram, with the margins. Returns the axes."""
        ax.plot(self.strain_ratio, self.angle, **{
            "marker": "D", "markersize": 7, "color": color, "markeredgecolor": "white",
            "linestyle": "none", "zorder": 5, **options})
        if self.ratio_margin is not None:
            ax.plot(self.ratio_margin, [self.angle] * 2, color=color, linewidth=2, zorder=4)
        if self.angle_margin is not None:
            low, high = self.angle_margin
            pieces = [(low, high)] if low <= high else [(low, 90), (-90, high)]
            for piece in pieces:
                ax.plot([self.strain_ratio] * 2, piece, color=color, linewidth=2, zorder=4)
        return ax

    def plot_ellipse(self, ax=None, color="black", **options):
        """Draw the strain ellipse over those of 100 draws. Returns the Matplotlib axes."""
        ax = plt.subplots(figsize=(4, 4))[1] if ax is None else ax
        largest = self.strain_ratio
        if self.draws is not None:
            some = self.draws[:100]
            largest = max(largest, some[:, 0].max())
            for ratio, angle in some:
                ax.plot(*_ellipse(np.sqrt(ratio), 1 / np.sqrt(ratio), angle), color="0.6",
                        linewidth=0.5, alpha=0.5)
        size = np.sqrt(self.strain_ratio)
        ax.plot(*_ellipse(size, 1 / size, self.angle),
                **{"color": color, "linewidth": 1.8, **options})
        limit = 0.55 * np.sqrt(largest)
        ax.set(xlim=(-limit, limit), ylim=(-limit, limit), aspect="equal")
        ax.set_axis_off()
        return ax

    def __str__(self):
        lines = [f"Mean of the shape matrices of {len(self.ratios)} objects: strain ratio "
                 f"Rs = {self.strain_ratio:.2f}, long axis at φ = {self.angle:.0f}°"]
        if self.ratio_margin is not None:
            low, high = self.ratio_margin
            text = f"95% margins, from {SAMPLES} draws: Rs from {low:.2f} to {high:.2f}"
            if self.angle_margin is not None:
                text += " and φ from {:.0f}° to {:.0f}°".format(*self.angle_margin)
            lines.append(text)
            if self.may_have_no_strain:
                lines.append("There may be no strain, so φ has no meaning")
            if len(self.ratios) < FEW:
                lines.append(f"With fewer than {FEW} objects, the margins may be too narrow")
        return "\n".join(lines)


def _matrix_mean(ratios, angles):
    """Ratio and long axis of the ellipse with the mean of the shape matrices, by rows."""
    a = np.radians(2 * angles)
    # Components of the shape matrix [[f, h], [h, g]]: (f + g) / 2, (g - f) / 2 and -h.
    half = (ratios - 1 / ratios) / 2
    mean = ((ratios + 1 / ratios) / 2).mean(axis=-1)
    x, y = (half * np.cos(a)).mean(axis=-1), (half * np.sin(a)).mean(axis=-1)
    size = np.hypot(x, y)
    return np.sqrt((mean + size) / (mean - size)), np.degrees(np.arctan2(y, x)) / 2


def matrix_strain(ratios, angles, margins=False):
    """Strain from elliptical objects, by the mean of their shape matrices.

    ratios: long axis divided by short axis of each object (Rf), at least 1.
    angles: long axes, in degrees from the horizontal, counterclockwise (φ).
    margins: True to calculate also the 95% error margins, by resampling.

    Method of Shimamoto and Ikeda (1976), which is not in Fabric8. It gives the ratio
    and the direction directly, without testing values and without classes of angles.
    As in rf_phi, it is only valid for objects without a preferred orientation before
    the strain. The symmetry test of rf_phi can show some of the cases that are not.

    The lower limit of the ratio is 1 if a circle is among the 95% of the draws that
    are closest to the result: then the direction of the strain is not defined.
    """
    ratios, angles = _objects(ratios, angles)
    ratio, angle = map(float, _matrix_mean(ratios, angles))
    if not margins:
        return MatrixStrain(ratios, angles, ratio, angle)
    found = np.concatenate([np.column_stack(_matrix_mean(ratios[i], angles[i]))
                            for i in draws(len(ratios))])
    low, high = limits(found[:, 0])
    turn = _wrap(found[:, 1] - angle)
    angle_margin = tuple(float(_wrap(angle + one)) for one in limits(turn))
    if _reaches_circle(found, ratio, angle):
        low, angle_margin = 1.0, None
    return MatrixStrain(ratios, angles, ratio, angle, (low, high), angle_margin, found)


def _reaches_circle(found, ratio, angle):
    """True if a circle is as close to the result as 95% of the draws.

    Each ellipse is a point at the distance ln(ratio) from the circle, in the direction
    of twice its angle. The distances are measured in relation to the scatter.
    """
    def points(ratio, angle):
        a = np.radians(2 * np.asarray(angle))
        return np.log(ratio) * np.array([np.cos(a), np.sin(a)])

    away = points(*found.T) - points(ratio, angle)[:, None]
    weights = np.linalg.inv(np.cov(away) + 1e-12 * np.eye(2))  # also for equal objects
    distances = np.einsum("in,ij,jn->n", away, weights, away)
    circle = points(ratio, angle)
    return bool(circle @ weights @ circle <= np.quantile(distances, 0.95))


# Fry


class _EllipseDiagram:
    """Points around the centre (0, 0), to be compared with an ellipse."""

    def ellipse(self, ratio, angle, long_axis, **options):
        """Draw an ellipse, to be compared with the points.

        ratio: long axis divided by short axis. This is the strain ratio.
        angle: long axis, in degrees from the horizontal, counterclockwise.
        long_axis: total length of the long axis, in the units of the plot.
        """
        if not ratio >= 1:
            raise ValueError(f"ratio must be at least 1, got {ratio}")
        if not long_axis > 0:
            raise ValueError(f"long_axis must be greater than 0, got {long_axis}")
        style = {"color": _COLOURS[1], "linewidth": 1.5,
                 "label": f"R = {ratio:.2f}, φ = {float(_wrap(angle)):.0f}°"}
        self.ax.plot(*_ellipse(long_axis, long_axis / ratio, angle), **{**style, **options})
        self.ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False)

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


class FryDiagram(_EllipseDiagram):
    """Fry diagram: the position of every object seen from every other object.

    If the objects were well spaced in all directions before the strain, the empty
    area in the middle has the shape of the strain ellipse. Use ellipse to draw it.

    points: centres of the objects, as a list of (x, y).
    radii: shortest distance from each centre to the edge of the object, for the
        normalised diagram (Erslev, 1988). Distances are divided by the sum of the
        two radii: objects that touch each other are at a distance of 1.
    limit: half of the width of the plot. The default shows the middle of the
        diagram: 4 times the typical distance to the nearest object.
    ax: existing Matplotlib axes, to combine several plots in one figure.
    Other options, such as color and markersize, go to Matplotlib.
    """

    def __init__(self, points, radii=None, limit=None, ax=None, **options):
        points = _finite(points, "points")
        if points.ndim != 2 or points.shape[1] != 2 or len(points) < 3:
            raise ValueError("points must be a list of at least 3 points (x, y)")
        n = len(points)
        first, second = np.nonzero(~np.eye(n, dtype=bool))
        #: Position of each object seen from each of the others.
        self.offsets = points[second] - points[first]
        if not self.offsets.any(axis=1).all():
            raise ValueError("two objects have the same centre")
        if radii is not None:
            radii = _finite(radii, "radii")
            if radii.shape != (n,):
                raise ValueError(f"{n} points and {radii.size} radii: give one for each object")
            if (radii <= 0).any():
                raise ValueError("radii must be greater than 0")
            self.offsets = self.offsets / (radii[first] + radii[second])[:, None]
        nearest = np.hypot(*self.offsets.T).reshape(n, n - 1).min(axis=1)
        limit = 4 * float(np.median(nearest)) if limit is None else limit
        if not limit > 0:
            raise ValueError(f"limit must be greater than 0, got {limit}")
        self.ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        self.figure = self.ax.figure
        shown = self.offsets[(np.abs(self.offsets) <= limit).all(axis=1)]
        style = {"linestyle": "none", "marker": "o", "markersize": 2, "color": _COLOURS[0]}
        self.ax.plot(*shown.T, **{**style, **options})
        self.ax.plot(0, 0, "+", color="black", markersize=8)
        self.ax.set_xlim(-limit, limit)
        self.ax.set_ylim(-limit, limit)
        self.ax.set_aspect("equal")
        unit = "" if radii is None else " (sum of the radii = 1)"
        self.ax.set_xlabel("Δx" + unit)
        self.ax.set_ylabel("Δy" + unit)


def _ellipse(long_axis, short_axis, angle):
    t, a = np.linspace(0, 2 * np.pi, 361), np.radians(angle)
    x, y = long_axis / 2 * np.cos(t), short_axis / 2 * np.sin(t)
    return x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)


# Outlines


def _outlines(outlines):
    result = []
    for i, outline in enumerate(outlines, start=1):
        outline = _finite(outline, f"outline {i}")
        if outline.ndim != 2 or outline.shape[1] != 2 or len(outline) < 3:
            raise ValueError(f"outline {i} must have at least 3 points (x, y)")
        result.append(outline)
    if not result:
        raise ValueError("there are no outlines")
    return result


def outline_centres(outlines):
    """Centre of gravity of each outline, and its shortest distance to the edge.

    outlines: a list of outlines, each with its corners (x, y) in order. The last
        corner is joined to the first one. Returns the points and the radii for
        FryDiagram.
    """
    centres, radii = [], []
    for i, corners in enumerate(_outlines(outlines), start=1):
        origin = corners.mean(axis=0)  # keeps the precision far from (0, 0)
        a = corners - origin
        b = np.roll(a, -1, axis=0)
        cross = a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]
        if abs(cross.sum()) < 1e-9 * (a**2).sum():
            raise ValueError(f"outline {i} has no area")
        centre = ((a + b) * cross[:, None]).sum(axis=0) / (3 * cross.sum())
        side = b - a
        length = (side**2).sum(axis=1)
        along = ((centre - a) * side).sum(axis=1) / np.where(length > 0, length, 1)
        nearest = a + np.clip(along, 0, 1)[:, None] * side
        centres.append(centre + origin)
        radii.append(np.hypot(*(nearest - centre).T).min())
    return np.array(centres), np.array(radii)


@dataclass(frozen=True)
class ProjectionStrain:
    """Results of projection_strain."""

    n: int
    #: Longest divided by shortest mean projection: the strain ratio.
    ratio: float
    #: Direction of the longest one, in degrees from the horizontal, counterclockwise.
    angle: float
    #: Directions, from -89 to 90, and the mean length of the projections on each one.
    directions: np.ndarray = field(repr=False)
    lengths: np.ndarray = field(repr=False)

    def plot(self, ax=None, **options):
        """Draw the mean length for each direction. Returns the Matplotlib axes."""
        ax = plt.subplots(figsize=(6, 4))[1] if ax is None else ax
        ax.plot(self.directions, self.lengths, **{"color": _COLOURS[0], **options})
        ax.axvline(self.angle, color="0.4", linewidth=1, linestyle="--", zorder=1)
        ax.set_xlim(-90, 90)
        ax.set_xticks(range(-90, 91, 30))
        ax.set_ylim(0, 1.1 * self.lengths.max())
        ax.set_xlabel("Direction (°)")
        ax.set_ylabel("Mean projected length")
        return ax

    def plot_ellipse(self, ax=None):
        """Draw the lengths around a point, and the strain ellipse. Returns the axes."""
        ax = plt.subplots(figsize=(5, 5))[1] if ax is None else ax
        a = np.radians(np.append(self.directions, self.directions + 180))
        r = np.tile(self.lengths, 2) / 2
        x, y = r * np.cos(a), r * np.sin(a)
        ax.plot(np.append(x, x[0]), np.append(y, y[0]), color=_COLOURS[0],
                label="Mean projected length")
        ax.plot(*_ellipse(self.lengths.max(), self.lengths.min(), self.angle),
                color=_COLOURS[1], label="Strain ellipse")
        ax.set_aspect("equal")
        ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False)
        return ax

    def __str__(self):
        return f"{self.n} outlines: R = {self.ratio:.2f}, long axis at {self.angle:.0f}°"


def projection_strain(outlines):
    """Strain from the outlines of objects, with the projection method of Panozzo (1984).

    Every outline is projected on 180 directions. The longest and the shortest mean
    projections give the axes of the ellipse.

    outlines: a list of outlines, each with its corners (x, y) in order. The last
        corner is joined to the first one.
    """
    outlines = _outlines(outlines)
    directions = np.arange(-89, 91)
    a = np.radians(directions)
    axes = np.vstack([np.cos(a), np.sin(a)])
    total = sum(np.abs((np.roll(o, -1, axis=0) - o) @ axes).sum(axis=0) for o in outlines)
    lengths = total / (2 * len(outlines))
    if not lengths.min() > 1e-9 * lengths.max():
        raise ValueError("the outlines have no area")
    return ProjectionStrain(
        len(outlines), float(lengths.max() / lengths.min()),
        float(directions[np.argmax(lengths)]), directions, lengths,
    )


# Wellman


class WellmanDiagram(_EllipseDiagram):
    """Wellman diagram: strain from pairs of lines that were perpendicular.

    An example is the hinge line and the median line of deformed brachiopods. Two
    points are marked on a reference line. For each object, one line is drawn through
    each point, parallel to the lines of the object. They cross on the strain ellipse,
    which has its centre halfway between the two points. Use ellipse to draw it.

    first, second: directions of the two lines of each object, in degrees from the
        reference line, counterclockwise.
    ax: existing Matplotlib axes, to combine several plots in one figure.
    Other options, such as color and markersize, go to Matplotlib.
    """

    def __init__(self, first, second, ax=None, **options):
        first = np.atleast_1d(_finite(first, "first"))
        second = np.atleast_1d(_finite(second, "second"))
        if first.shape != second.shape or first.ndim != 1:
            raise ValueError(f"{first.size} first lines and {second.size} second lines: "
                             "give one of each for each object")
        if not first.size:
            raise ValueError("there are no objects")
        a, b = np.radians(first), np.radians(second)
        crossing = np.sin(b - a)
        parallel = np.flatnonzero(np.abs(crossing) < 1e-9)
        if parallel.size:
            raise ValueError(f"the two lines of object {parallel[0] + 1} are parallel")
        # Lines through (-1, 0) and (1, 0).
        along = 2 * np.sin(b) / crossing
        crossings = np.column_stack([along * np.cos(a) - 1, along * np.sin(a)])
        #: Points of the ellipse: the crossings, and the same points on the other side
        #: of the centre. The two points of the reference line are (-1, 0) and (1, 0).
        self.points = np.vstack([crossings, -crossings])
        self.ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        self.figure = self.ax.figure
        style = {"linestyle": "none", "marker": "o", "markersize": 5, "color": _COLOURS[0]}
        self.ax.plot(*self.points.T, **{**style, **options})
        self.ax.plot([-1, 0, 1], [0, 0, 0], "+-", color="0.5", linewidth=1, zorder=1)
        self.ax.set_aspect("equal")
        self.ax.margins(0.1)
        self.ax.set_xlabel("Along the reference line")
        self.ax.set_ylabel("Across the reference line")

    def ellipse(self, ratio, angle, long_axis=None, **options):
        """Draw an ellipse, to be compared with the points.

        ratio: long axis divided by short axis. This is the strain ratio.
        angle: long axis, in degrees from the reference line, counterclockwise.
        long_axis: total length of the long axis, in the units of the plot. By
            default, the ellipse passes through the two points of the reference line,
            as the strain ellipse does.
        """
        if long_axis is None:
            a = np.radians(angle)
            long_axis = 2 * float(np.hypot(np.cos(a), ratio * np.sin(a)))
        super().ellipse(ratio, angle, long_axis, **options)
