"""Shape of folds: Fourier coefficients, layer thickness and dip isogons.

Profiles are seen in a section perpendicular to the fold axis: x to the right and
y upwards, in any unit of length.

References:
Hudleston, P. J. (1973). Fold morphology and some geometrical implications of
theories of fold development. Tectonophysics 16, 1-46.
Ramsay, J. G. (1967). Folding and Fracturing of Rocks. McGraw-Hill.
"""

from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np

from .fabric_shape import _COLOURS, _Diagram, _note


@dataclass(frozen=True)
class FoldShape:
    """Fourier coefficients of a quarter fold: y = b1 sin x + b3 sin 3x + b5 sin 5x."""

    #: Amplitude: grows with the height of the fold.
    b1: float
    #: Shape: negative in chevron folds, 0 in a sine curve, positive in rounder folds.
    b3: float
    b5: float

    @property
    def ratio(self):
        """b3/b1, the shape without the effect of the amplitude."""
        return self.b3 / self.b1

    def __str__(self):
        return (f"b1 = {self.b1:.2f}, b3 = {self.b3:.2f}, b5 = {self.b5:.2f}, "
                f"b3/b1 = {self.ratio:.3f}")


def _points(values, minimum, name):
    points = np.asarray(values, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < minimum:
        raise ValueError(f"{name} must be a list of at least {minimum} points (x, y)")
    if not np.isfinite(points).all():
        raise ValueError(f"{name} has missing or infinite values")
    return points


def fold_shape(points, inflection=(0, 0), vergence=0):
    """Fourier coefficients of a quarter fold, from three points of a folded surface.

    points: three points (x, y) from the inflection point to the hinge. The third
        must be the hinge. The best places for the others are 1/3 and 2/3 of the
        horizontal distance.
    inflection: position of the inflection point.
    vergence: angle between the axial plane and the vertical, in degrees: positive
        if the axial plane leans to the right, going up. The fold is sheared back
        until it is upright.
    """
    points = _points(points, 3, "points")
    if len(points) != 3:
        raise ValueError(f"give three points, and not {len(points)}")
    if not -90 < vergence < 90:
        raise ValueError(f"vergence must be between -90 and 90, got {vergence:g}")
    x, y = (points - np.asarray(inflection, dtype=float)).T
    x = x - y * np.tan(np.radians(vergence))
    x, y = x * np.sign(x[2]), y
    if not 0 < x[0] < x[1] < x[2]:
        raise ValueError("the points must go from the inflection point to the hinge, in order")
    scale = np.pi / (2 * x[2])
    angles = np.outer(x * scale, (1, 3, 5))
    coefficients = np.linalg.solve(np.sin(angles), y * scale)
    if abs(coefficients[0]) < 1e-12:
        raise ValueError("the points have no fold: b1 is zero")
    return FoldShape(*map(float, coefficients * np.sign(coefficients[0])))


class FourierDiagram(_Diagram):
    __doc__ = """Fold shapes in the diagram b3-b1, with the lines of Hudleston (1973).

    Letters show the shape: F chevron, E between chevron and sine, D parabola,
    C semi-ellipse, A box. Numbers show the amplitude, from 2 (low) to 5 (high).
    Samples: results of fold_shape.
    """ + _Diagram.__doc__

    # Lines of Fabric8: b3 on a boundary of the diagram, and b1 there.
    _SHAPES = {"F": (-1.1, 8), "E": (-0.5, 15), "": (0, 15), "D": (0.5, 15),
               "C": (1.1, 7.5), "B": (1.1, 6), "A": (1.1, 4)}
    _AMPLITUDES = {
        "5": ([-1.1, -0.4, 0, 0.45, 1.1], [10, 12, 13, 13.5, 14]),
        "4": ([-0.63, -0.19, 0, 0.2, 1.1], [4.6, 5.7, 6, 6.3, 7]),
        "3": ([-0.33, 0.1, 1.1], [2.5, 3, 4]),
        "2": ([-0.2, 0.55], [1.5, 2]),
    }

    def _point(self, sample):
        if not isinstance(sample, FoldShape):
            raise TypeError(f"expected a result of fold_shape, got {type(sample).__name__}")
        return sample.b3, sample.b1

    def _draw_frame(self):
        ax = self.ax
        width = max(1.1, 1.05 * np.abs(self.points[:, 0]).max())
        ax.set_xlim(-width, width)
        ax.set_ylim(max(15, 1.05 * self.points[:, 1].max()), 0)
        label = {"fontsize": 9, "ha": "center", "va": "center", "clip_on": True,
                 "bbox": {"boxstyle": "circle,pad=0.15", "facecolor": "white", "edgecolor": "0.7"}}
        for name, (b3, b1) in self._SHAPES.items():
            ax.plot([0, b3], [0, b1], color="0.6", linewidth=0.8, zorder=1)
            if name:
                _note(ax, 0.72 * b3, 0.72 * b1, name, **label)
        for name, (b3, b1) in self._AMPLITUDES.items():
            ax.plot(b3, b1, color="0.8", linewidth=0.8, zorder=1)
            _note(ax, (b3[-1] + b3[-2]) / 2, (b1[-1] + b1[-2]) / 2, name, **label)
        ax.set_xlabel("b3")
        ax.set_ylabel("b1")


class ThicknessDiagram:
    """Relative thickness of a folded layer (t'α) for each dip (α), after Ramsay (1967).

    The dashed lines are a parallel fold (class 1B: constant thickness) and a
    similar fold (class 2: thickness = cos α).

    ax: existing Matplotlib axes, to combine several plots in one figure.
    """

    def __init__(self, ax=None):
        self.ax = plt.subplots(figsize=(6, 5))[1] if ax is None else ax
        self.figure = self.ax.figure
        self._count = 0
        dips = np.linspace(0, 90, 91)
        self.ax.plot(dips, np.ones(91), "--", color="0.5", linewidth=1, zorder=1)
        self.ax.plot(dips, np.cos(np.radians(dips)), "--", color="0.5", linewidth=1, zorder=1)
        _note(self.ax, 2, 1.02, "Parallel (1B)", fontsize=8)
        _note(self.ax, 72, np.cos(np.radians(72)) + 0.05, "Similar (2)", fontsize=8)
        self.ax.set_xlim(0, 90)
        self.ax.set_ylim(0, 1.5)
        self.ax.set_xticks(range(0, 91, 10))
        self.ax.set_xlabel("Dip α (°)")
        self.ax.set_ylabel("Relative thickness t'α")

    def add(self, dips, ratios, label=None, **options):
        """Draw one curve. It starts at the hinge, where t'α is 1.

        dips: angles between the layer and the hinge, from 0 to 90.
        ratios: thickness at each dip divided by the thickness at the hinge. Use
            None or nan where there is no measurement.
        """
        dips = np.atleast_1d(np.asarray(dips, dtype=float))
        ratios = np.atleast_1d(np.asarray(ratios, dtype=float))
        if dips.shape != ratios.shape or dips.ndim != 1:
            raise ValueError(f"{dips.size} dips and {ratios.size} ratios: give one for each dip")
        known = np.isfinite(ratios)
        dips, ratios = dips[known], ratios[known]
        if not dips.size:
            raise ValueError("there are no thicknesses to draw")
        if not ((0 <= dips) & (dips <= 90)).all():
            raise ValueError("dips must be between 0 and 90")
        if not (ratios > 0).all():
            raise ValueError("thicknesses must be greater than 0; use nan for missing ones")
        order = np.argsort(dips)
        dips, ratios = dips[order], ratios[order]
        if dips[0] > 0:
            dips, ratios = np.append(0, dips), np.append(1, ratios)
        style = {"marker": "o", "markersize": 5}
        if "color" not in options and "c" not in options:
            style["color"] = _COLOURS[self._count % len(_COLOURS)]
        self.ax.plot(dips, ratios, label=label, **{**style, **options})
        self._count += 1
        self.ax.set_ylim(0, max(self.ax.get_ylim()[1], 1.05 * ratios.max()))
        if label is not None:
            self.ax.legend(frameon=False)

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


@dataclass(frozen=True, eq=False)
class DipIsogons:
    """Dip isogons of a folded layer. Each array has one value for each isogon."""

    #: Dip of the layer: positive on the limb that dips to the right.
    dips: np.ndarray
    #: Points (x, y) of the isogons on the upper and on the lower boundary.
    upper: np.ndarray
    lower: np.ndarray
    #: Distance between the two tangents, perpendicular to the layer.
    thickness: np.ndarray
    #: Boundaries, with the axial plane vertical.
    upper_profile: np.ndarray
    lower_profile: np.ndarray
    #: Distance allowed between the points and the boundaries: 0 if they pass through the points.
    tolerance: float = 0
    #: Angle between the axial plane and the vertical, in the points that were given.
    tilt: float = 0

    @property
    def ratios(self):
        """Relative thickness t'α: thickness divided by the thickness at the hinge."""
        return self.thickness / self.thickness[self.dips == 0]

    @property
    def lengths(self):
        """Length of each isogon."""
        return np.hypot(*(self.upper - self.lower).T)

    def limb(self, side):
        """Dips from 0 to 90 and ratios of one limb ("left" or "right"), for ThicknessDiagram."""
        if side not in ("left", "right"):
            raise ValueError('side must be "left" or "right"')
        dips = self.dips if side == "right" else -self.dips
        chosen = (dips >= 0) & (dips <= 90)
        return dips[chosen], self.ratios[chosen]

    def plot(self, ax=None, *, color=None, label=None, dips=True, upright=True):
        """Draw the layer and its isogons. Returns the Matplotlib axes.

        ax: existing Matplotlib axes. Use the same ones to draw several layers together.
        color, label: colour of the isogons, and their name in a legend.
        dips: write the dip of each isogon.
        upright: turn the layer until its axial plane is vertical. False keeps the position
            of the points that were given: use it for several layers, if they lean.
        """
        ax = plt.subplots(figsize=(7, 5))[1] if ax is None else ax
        turn = np.eye(2) if upright else _upright(self.tilt).T
        for profile in (self.upper_profile, self.lower_profile):
            ax.plot(*(profile @ turn).T, color="black", linewidth=1.5)
        for dip, a, b in zip(self.dips, self.upper @ turn, self.lower @ turn):
            ax.plot(*zip(a, b), color=color or _COLOURS[0], linewidth=1, label=label)
            label = None  # one line in the legend
            if dips:
                away = 11 * np.array([np.sin(np.radians(dip)), np.cos(np.radians(dip))]) @ turn
                ax.annotate(f"{abs(dip):g}°", a, xytext=away, textcoords="offset points",
                            ha="center", va="center", fontsize=8, color="0.35")
        ax.set_aspect("equal")
        ax.set_axis_off()
        return ax

    def __str__(self):
        lines = [" dip  thickness   t'α"]
        lines += [f"{d:4g}  {t:9.3f}  {r:.3f}"
                  for d, t, r in zip(self.dips, self.thickness, self.ratios)]
        return "\n".join(lines)


def _smooth(points, tolerance, samples=61):
    """Smoothest curve at this distance (root mean square) from the points.

    It is a natural cubic smoothing spline of x and of y along the boundary.
    """
    n = len(points)
    t = np.append(0, np.cumsum(np.hypot(*np.diff(points, axis=0).T)))
    t /= t[-1]
    h = np.diff(t)
    second, weights = np.zeros((n, n - 2)), np.zeros((n - 2, n - 2))
    for j in range(n - 2):
        second[j:j + 3, j] = 1 / h[j], -1 / h[j] - 1 / h[j + 1], 1 / h[j + 1]
        weights[j, j] = (h[j] + h[j + 1]) / 3
        if j < n - 3:
            weights[j, j + 1] = weights[j + 1, j] = h[j + 1] / 6
    values, vectors = np.linalg.eigh(second @ np.linalg.solve(weights, second.T))
    parts = vectors.T @ points
    for strength in np.logspace(2, -9, 111):  # from a straight line to the points
        keep = 1 / (1 + strength * np.clip(values, 0, None))[:, None]
        if np.sqrt(np.sum(((1 - keep) * parts) ** 2) / (2 * n)) <= tolerance:
            break
    knots = vectors @ (keep * parts)
    bend = np.zeros((n, 2))
    bend[1:-1] = np.linalg.solve(weights, second.T @ knots)
    u = np.linspace(0, 1, samples)
    i = np.clip(np.searchsorted(t, u) - 1, 0, n - 2)
    a = ((t[i + 1] - u) / h[i])[:, None]
    b = 1 - a
    return (a * knots[i] + b * knots[i + 1]
            + ((a**3 - a) * bend[i] + (b**3 - b) * bend[i + 1]) * h[i, None] ** 2 / 6)


def _curve(points, tolerance=0, samples=40):
    """Smooth curve through the points, and its dip: positive to the right."""
    if points[0, 0] > points[-1, 0]:
        points = points[::-1]
    steps = np.hypot(*np.diff(points, axis=0).T)
    if not steps.all():
        raise ValueError("a boundary has the same point twice in a row")
    if tolerance > 0:
        points = _smooth(points, tolerance)
        steps = np.hypot(*np.diff(points, axis=0).T)
    distance = np.append(0, np.cumsum(steps))
    slopes = np.gradient(points, distance, axis=0, edge_order=2)
    t = np.linspace(0, 1, samples, endpoint=False)[:, None, None]
    h = steps[None, :, None]
    a, b, da, db = points[:-1], points[1:], slopes[:-1] * h, slopes[1:] * h
    curve = ((2 * t**3 - 3 * t**2 + 1) * a + (t**3 - 2 * t**2 + t) * da
             + (3 * t**2 - 2 * t**3) * b + (t**3 - t**2) * db)
    tangent = ((6 * t**2 - 6 * t) * (a - b) + (3 * t**2 - 4 * t + 1) * da
               + (3 * t**2 - 2 * t) * db)
    curve = np.vstack([curve.transpose(1, 0, 2).reshape(-1, 2), points[-1]])
    tangent = np.vstack([tangent.transpose(1, 0, 2).reshape(-1, 2), slopes[-1]])
    return curve, -np.degrees(np.unwrap(np.arctan2(tangent[:, 1], tangent[:, 0])))


def _at_dip(dips, dip):
    """Positions of a curve with this dip, as indices with decimals."""
    difference = dips - dip
    side = np.where(np.abs(difference) < 0.01, 0, np.sign(difference))
    zeros = np.flatnonzero(side == 0)
    runs = np.split(zeros, np.flatnonzero(np.diff(zeros) > 1) + 1)
    places = [run.mean() for run in runs if run.size]
    for i in np.flatnonzero(side[:-1] * side[1:] < 0):
        places.append(i + difference[i] / (difference[i] - difference[i + 1]))
    return np.array(places)


def _isogon_ends(curve, dips, wanted, name):
    """Point of the curve with each dip: the nearest to the hinge, going along the layer."""
    hinges = _at_dip(dips, 0)
    if len(hinges) != 1:
        raise ValueError(
            f"{name} must have one hinge, where the dip is 0, and has {len(hinges)}. Give one "
            "fold, between its inflection points; if it is only one, use a tolerance"
        )
    ends = {}
    for dip in wanted:
        places = _at_dip(dips, dip)
        if places.size:
            place = places[np.argmin(np.abs(places - hinges[0]))]
            i = min(int(place), len(curve) - 2)
            ends[dip] = curve[i] + (place - i) * (curve[i + 1] - curve[i])
    return ends


def _upright(tilt):
    """Matrix that makes a leaning axial plane vertical, for points in rows."""
    a = np.radians(tilt)
    return np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


def _with_one_hinge(boundaries, most=400):
    """The boundaries and the smallest tolerance that leaves one hinge in each one.

    The tolerance goes up to 1% of their size. It is 0 if they already have one hinge, or if
    no tolerance is enough. Long traces are smoothed with fewer points, to be fast.
    """
    def one_hinge(traces, tolerance):
        return all(len(_at_dip(_curve(points, tolerance)[1], 0)) == 1 for points in traces)

    if one_hinge(boundaries, 0):
        return boundaries, 0
    size = max(np.hypot(*np.ptp(points, axis=0)) for points in boundaries)
    fewer = [points[np.linspace(0, len(points) - 1, min(len(points), most)).round().astype(int)]
             for points in boundaries]
    for part in np.logspace(-5, -2, 19):
        tolerance = float(f"{part * size:.2g}")
        if one_hinge(fewer, tolerance):
            return fewer, tolerance
    return boundaries, 0


def dip_isogons(upper, lower, step=10, tilt=0, tolerance=0):
    """Dip isogons and thickness of a folded layer, from points of its two boundaries.

    upper, lower: points (x, y) along each boundary, in order, with one hinge: from
        one inflection point to the other. Points at regular distances, closer
        where the layer is more curved, give the best results.
    step: angle between the isogons, in degrees.
    tilt: angle between the axial plane and the vertical: positive if the axial
        plane leans to the right, going up. The layer is turned until it is upright.

    tolerance: error of the points, in the same unit as them. The boundaries are the
        smoothest curves at this distance from the points (root mean square), and not
        curves through them. Use about 2 for points clicked on a picture, in pixels: on
        long limbs, where the dip changes slowly, small errors move the isogons a lot.
        None: the smallest one that leaves one hinge in each boundary, up to 1% of the
        size of the fold. The result has the value, in ``tolerance``.

    Dips that only one of the boundaries reaches are left out.
    """
    if tolerance is not None and not tolerance >= 0:
        raise ValueError(f"tolerance must be 0 or greater, got {tolerance:g}")
    if not 0 < step <= 90:
        raise ValueError(f"step must be greater than 0 and at most 90, got {step:g}")
    boundaries = [_points(p, 3, name) @ _upright(tilt)
                  for p, name in ((upper, "upper"), (lower, "lower"))]
    if tolerance is None:
        boundaries, tolerance = _with_one_hinge(boundaries)
    curves = [_curve(points, tolerance) for points in boundaries]
    last = int(180 // step)
    wanted = [float(step * i) for i in range(-last, last + 1)]
    ends = [_isogon_ends(curve, dips, wanted, name)
            for (curve, dips), name in zip(curves, ("upper", "lower"))]
    dips = np.array([dip for dip in wanted if dip in ends[0] and dip in ends[1]])
    top, base = (np.array([side[dip] for dip in dips]) for side in ends)
    a = np.radians(dips)
    thickness = np.abs(np.sum((top - base) * np.column_stack([np.sin(a), np.cos(a)]), axis=1))
    if not thickness[dips == 0].all():
        raise ValueError("the thickness at the hinge is zero")
    return DipIsogons(dips, top, base, thickness, curves[0][0], curves[1][0], tolerance,
                      tilt)
