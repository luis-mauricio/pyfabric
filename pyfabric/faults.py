"""Faults with striations: dihedra, theoretical striations and stress ratio.

The stress axes are lines: sigma 1 is the largest compression and sigma 3 the
smallest. The stress ratio is R = (sigma 2 - sigma 3) / (sigma 1 - sigma 3).

References:
Bott, M. H. P. (1959). The mechanics of oblique slip faulting. Geological Magazine 96.
Angelier, J. and Mechler, P. (1977). Bull. Soc. Geol. France 7, 19.
Wallbrecher, E., Fritz, H. and Unzog, W. (1996). Tectonophysics 255.
"""

import warnings
from dataclasses import dataclass, field

import matplotlib.pyplot as plt
import numpy as np

from .orientation import Line, Plane
from .projection import unproject

METHODS = ("iteration", "eigenvalues", "direct")
_SENSES = {"reverse": 1, "normal": -1, 1: 1, -1: -1}
_LARGE_CORRECTION = 20  # degrees
_BLUE, _ORANGE = "#0072B2", "#D55E00"


def _to_sense(value):
    try:
        return _SENSES[value]
    except (KeyError, TypeError):
        raise ValueError(f'sense must be "reverse" (1) or "normal" (-1), got {value!r}') from None


class Fault:
    """Fault plane with a striation and a sense, for one fault or many.

    Fault(Plane(120, 60), Line(120, 60), "normal")

    sense: movement of the hanging wall, "normal" (or -1) if it moved down along
        the striation, "reverse" (or 1) if it moved up; one for all faults or one
        for each. For a horizontal striation, "normal" means that the hanging wall
        moved towards the trend given, and "reverse" away from it.

    The striation is moved to the nearest direction in the plane, and
    `correction` is the angle of this change. If this makes the line plunge to the
    other side, the sense changes as well, to keep the same movement.
    """

    def __init__(self, plane, striation, sense):
        for value, kind in ((plane, Plane), (striation, Line)):
            if not isinstance(value, kind):
                raise TypeError(f"expected a {kind.__name__}, got {type(value).__name__}")
        shape = plane.dip.shape
        if striation.plunge.shape != shape:
            raise ValueError("give one striation for each plane")
        if isinstance(sense, str) or np.ndim(sense) == 0:
            sign = np.full(shape, _to_sense(sense))
        else:
            sign = np.array([_to_sense(s) for s in sense])
            if sign.shape != shape:
                raise ValueError("give one sense, or one for each fault")
        given, normal = striation.vector, plane.vector
        line = given - np.sum(given * normal, axis=-1, keepdims=True) * normal
        length = np.linalg.norm(line, axis=-1, keepdims=True)
        if np.any(length < 1e-6):
            raise ValueError("a striation is perpendicular to its fault plane")
        line = line / length
        self.correction = np.degrees(np.arccos(np.clip(length[..., 0], 0, 1)))
        large = np.count_nonzero(self.correction > _LARGE_CORRECTION)
        if large:
            warnings.warn(
                f"{large} striation(s) more than {_LARGE_CORRECTION} degrees away from the fault "
                "plane; check the measurements (see correction)", stacklevel=2)
        up = line[..., 2] < -1e-12
        line, sign = np.where(up[..., None], -line, line), np.where(up, -sign, sign)
        self.plane = plane
        self.striation = Line.from_vector(line)
        self.sense = sign  #: 1 for reverse, -1 for normal
        #: movement of the hanging wall, as unit vectors (north, east, down)
        self.slip = -line * sign[..., None]

    @classmethod
    def from_signed(cls, dip_direction, dip, trend, plunge):
        """Faults with the notation of Fabric8: a negative plunge is a normal fault."""
        plunge = np.asarray(plunge, dtype=float)
        sense = np.where(np.signbit(plunge), -1, 1)
        return cls(Plane(dip_direction, dip), Line(trend, np.abs(plunge)),
                   sense if sense.ndim else int(sense))

    @property
    def signed_plunge(self):
        """Plunge of the striation, negative for normal faults, as in Fabric8."""
        return self.striation.plunge * self.sense

    def __len__(self):
        return len(self.plane)

    def __getitem__(self, index):
        if self.plane.dip.ndim == 0:
            raise TypeError("a single fault cannot be indexed")
        sense = self.sense[index]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            part = Fault(self.plane[index], self.striation[index],
                         sense if np.ndim(sense) else int(sense))
        part.correction = self.correction[index]
        return part

    def __str__(self):
        if self.plane.dip.ndim:
            return f"{len(self)} faults"
        return f"{self.plane}, {self.striation} {'reverse' if self.sense > 0 else 'normal'}"

    def __repr__(self):
        return f"Fault({self})"


def _require_faults(faults, minimum=1):
    if not isinstance(faults, Fault):
        raise TypeError(f"expected a Fault, got {type(faults).__name__}")
    n = np.atleast_2d(faults.slip).shape[0]
    if n < minimum:
        raise ValueError(f"at least {minimum} faults are needed, got {n}")


def _up(planes):
    """Normals that point up, into the hanging wall."""
    return -np.atleast_2d(planes.vector)


def _axes_matrix(sigma1, sigma3):
    """Vectors of sigma 1, 2 and 3 as rows. Sigma 3 is made perpendicular to sigma 1."""
    for name, value in (("sigma1", sigma1), ("sigma3", sigma3)):
        if not isinstance(value, Line) or value.vector.ndim != 1:
            raise TypeError(f"{name} must be a single Line")
    first, third = sigma1.vector, sigma3.vector
    off = np.degrees(np.arcsin(np.clip(abs(first @ third), 0, 1)))
    if off > 45:
        raise ValueError(
            f"sigma 1 and sigma 3 must be perpendicular; they are {90 - off:.0f}° apart")
    if off > 10:
        warnings.warn(f"sigma 1 and sigma 3 are {90 - off:.0f} degrees apart, not 90; "
                      "sigma 3 was moved", stacklevel=3)
    third = third - (third @ first) * first
    third /= np.linalg.norm(third)
    return np.array([first, np.cross(third, first), third])


def stress_axes(sigma1, sigma3):
    """Sigma 1, 2 and 3 as three perpendicular lines. Sigma 1 is not changed."""
    return Line.from_vector(_axes_matrix(sigma1, sigma3))


def _check_ratio(ratio):
    ratio = np.asarray(ratio, dtype=float)
    if not np.all((ratio >= 0) & (ratio <= 1)):
        raise ValueError("the stress ratio must be between 0 and 1")
    return ratio


def _traction(normals, axes, ratio):
    """Normal stress and shear vectors, for sigma 1 = 1 and sigma 3 = 0."""
    n = normals @ axes.T
    t = np.column_stack([n[:, 0], ratio * n[:, 1], np.zeros(len(n))])
    normal = np.sum(t * n, axis=1)
    return normal, (t - normal[:, None] * n) @ axes


def resolved_stress(planes, sigma1, sigma3, ratio):
    """Normal and shear stress on planes, for sigma 1 = 1 and sigma 3 = 0.

    ratio: one stress ratio for all planes, or one for each.
    """
    if not isinstance(planes, Plane):
        raise TypeError(f"expected a Plane, got {type(planes).__name__}")
    normal, shear = _traction(_up(planes), _axes_matrix(sigma1, sigma3), _check_ratio(ratio))
    shear = np.linalg.norm(shear, axis=1)
    return (normal, shear) if planes.vector.ndim > 1 else (float(normal[0]), float(shear[0]))


def theoretical_striations(planes, sigma1, sigma3, ratio):
    """Striations in the direction of the largest shear stress (Bott, 1959).

    Returns a Fault with the same planes. Real faults do not always slip exactly
    in this direction.
    """
    if not isinstance(planes, Plane):
        raise TypeError(f"expected a Plane, got {type(planes).__name__}")
    _, shear = _traction(_up(planes), _axes_matrix(sigma1, sigma3), _check_ratio(ratio))
    length = np.linalg.norm(shear, axis=1)
    if np.any(length < 1e-9):
        i = int(np.argmin(length))
        name = planes if planes.vector.ndim == 1 else planes[i]
        raise ValueError(f"there is no shear stress on plane {name}, so it has no striation")
    slip = -shear / length[:, None]  # the compression pushes against the normal
    up = slip[:, 2] < 0
    lines, sense = Line.from_vector(np.where(up[:, None], -slip, slip)), np.where(up, 1, -1)
    if planes.vector.ndim == 1:
        return Fault(planes, lines[0], int(sense[0]))
    return Fault(planes, lines, sense)


@dataclass(frozen=True)
class Dihedra:
    """Result of right_dihedra."""

    n: int
    #: highest and lowest number of faults with the same point in compression, at the
    #: points of a square grid with 10 steps from the centre to the edge, as in Fabric8
    maximum: int
    minimum: int
    sigma1: Line  #: centre of the area with the highest number, a possible sigma 1
    sigma2: Line
    sigma3: Line  #: centre of the area with the lowest number, a possible sigma 3

    def __str__(self):
        return (f"{self.n} faults: compression in at most {self.maximum} and at least "
                f"{self.minimum} at the same point\n"
                f"Centres of the areas: σ1 {self.sigma1}, σ2 {self.sigma2}, σ3 {self.sigma3}")


def compression_count(faults, vectors):
    """Number of faults whose compressional dihedra contain each unit vector."""
    normals, slips = _up(faults.plane), np.atleast_2d(faults.slip)
    flat = np.asarray(vectors).reshape(-1, 3)
    result = np.empty(len(flat), dtype=int)
    step = max(1, 1_000_000 // len(normals))
    for i in range(0, len(flat), step):
        part = flat[i:i + step]
        result[i:i + step] = np.count_nonzero((part @ normals.T) * (part @ slips.T) < 0, axis=1)
    return result.reshape(np.shape(vectors)[:-1])


def _square_grid(steps):
    along = np.arange(-steps, steps + 1) / steps
    x, y = (a.ravel() for a in np.meshgrid(along, along))
    inside = x**2 + y**2 <= 1
    return unproject(x[inside], y[inside]).vector


def _centre(points):
    """Mean axis of an area; if it is outside the area, the nearest point inside."""
    mean = np.linalg.eigh(points.T @ points)[1][:, -1]
    nearest = points[np.argmax(np.abs(points @ mean))]
    return mean if abs(nearest @ mean) > np.cos(np.radians(1.5)) else nearest


def right_dihedra(faults):
    """Possible directions of sigma 1 and sigma 3 (Angelier and Mechler).

    Each fault has two compressional dihedra, where sigma 1 can be, and two
    extensional ones, where sigma 3 can be. The program counts how many faults
    have each direction in compression.

    The method shows areas, not a single solution. The axes returned are the
    centres of the best areas, with sigma 3 made perpendicular to sigma 1.
    """
    _require_faults(faults)
    counts = compression_count(faults, _square_grid(10))
    fine = _square_grid(100)
    values = compression_count(faults, fine)
    first = _centre(fine[values == values.max()])
    third = _centre(fine[values == values.min()])
    third = third - (third @ first) * first
    axes = Line.from_vector(np.array([first, np.cross(third, first), third])
                            / np.array([1, *[np.linalg.norm(third)] * 2])[:, None])
    return Dihedra(len(np.atleast_2d(faults.slip)), int(counts.max()), int(counts.min()),
                   axes[0], axes[1], axes[2])


@dataclass(frozen=True)
class StressRatio:
    """Result of stress_ratio."""

    ratio: float  #: R = (sigma 2 - sigma 3) / (sigma 1 - sigma 3)
    method: str
    #: mean angle between the measured and the theoretical striations, calculated from
    #: the mean of the sines as in Fabric8 ("fluctuation")
    fluctuation: float
    deviations: np.ndarray = field(repr=False)  #: this angle for each fault, from 0 to 90
    #: False for faults that moved against the sense expected from the stress
    sense_agrees: np.ndarray = field(repr=False)
    #: "direct": ratio of each fault, or NaN if no ratio from 0 to 1 explains it
    ratios: np.ndarray | None = field(default=None, repr=False)
    #: "iteration": fluctuation for each ratio from 0 to 1, in steps of 0.01
    curve: np.ndarray | None = field(default=None, repr=False)
    #: "eigenvalues": rows for R = 0, 0.1 ... 1, and the measured striations in the last
    eigenvalues: np.ndarray | None = field(default=None, repr=False)

    def __str__(self):
        n = len(self.deviations)
        used = "" if self.ratios is None else (
            f", from {np.count_nonzero(~np.isnan(self.ratios))} of {n} faults")
        text = f"R = {self.ratio:.2f} ({self.method}{used}), fluctuation {self.fluctuation:.1f}°"
        against = np.count_nonzero(~self.sense_agrees)
        return text + (f"\n{against} of {n} faults moved against the expected sense"
                       if against else "")

    def plot(self, ax=None):
        """Plot what the method calculated.

        "iteration": fluctuation for each ratio. "direct": histogram of the ratios of
        the faults. "eigenvalues": triangle with the theoretical striations for
        R = 0, 0.1 ... 1 and the measured ones. Returns the Matplotlib axes.
        """
        if ax is None:
            ax = plt.subplots(figsize=(6, 4))[1]
        if self.method == "eigenvalues":
            self._plot_triangle(ax)
            return ax
        if self.method == "direct":
            values = np.minimum(self.ratios[~np.isnan(self.ratios)], 1)
            ax.hist(values, bins=np.linspace(0, 1, 21), color=_BLUE, edgecolor="white")
            ax.yaxis.get_major_locator().set_params(integer=True)
            ax.set_ylabel("Number of faults")
        else:
            ax.plot(np.linspace(0, 1, 101), self.curve, color=_BLUE, linewidth=2)
            ax.set_ylim(0, None)
            ax.set_ylabel("Fluctuation (°)")
        ax.axvline(self.ratio, color=_ORANGE, linewidth=1.5, linestyle="--",
                   label=f"R = {self.ratio:.2f}")
        ax.set_xlim(0, 1)
        ax.set_xlabel("Stress ratio R")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1, 1))
        return ax

    def _plot_triangle(self, ax):
        # Corners: only the second, only the third or only the first (smallest) eigenvalue.
        height = np.sqrt(3) / 2
        x = self.eigenvalues[:, 1] + self.eigenvalues[:, 0] / 2
        y = self.eigenvalues[:, 0] * height
        # The smallest eigenvalue comes first, so the data use only part of the triangle.
        ax.fill([0, 0.5, 0.5], [0, 0, height / 3], facecolor="0.95", edgecolor="0.6", zorder=0)
        ax.plot(x[:-1], y[:-1], color=_BLUE, marker="o", linewidth=1, markersize=5,
                label="Theoretical, R = 0 to 1")
        for i in (0, 5, 10):
            ax.annotate(f"{i / 10:g}", (x[i], y[i]), xytext=(4, 6), textcoords="offset points",
                        fontsize=8)
        ax.plot(x[-1], y[-1], color=_ORANGE, marker="D", linestyle="none",
                label=f"Measured, R = {self.ratio:.2f}")
        for place, name, side in (((0, 0), "Cluster", "right"), ((0.5, 0), "Girdle", "left"),
                                  ((0.5, height / 3), "Random", "left")):
            ax.annotate(name, place, xytext=(-5 if side == "right" else 5, 0),
                        textcoords="offset points", ha=side, va="center", fontsize=9)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.15, 1))


def _deviations(normals, slips, axes, ratio):
    """Angle between the measured and the theoretical slip, from 0 to 180."""
    _, shear = _traction(normals, axes, ratio)
    cross = np.linalg.norm(np.cross(-shear, slips), axis=1)
    return np.degrees(np.arctan2(cross, np.sum(-shear * slips, axis=1)))


def _fluctuation(angles):
    return float(np.degrees(np.arcsin(np.mean(np.sin(np.radians(angles))))))


def _direct(normals, slips, axes):
    """Ratio that gives the measured striation of each fault, or NaN."""
    n, across = normals @ axes.T, np.cross(normals, slips) @ axes.T
    # The shear stress has no component across the striation.
    with np.errstate(divide="ignore", invalid="ignore"):
        ratios = -(across[:, 0] * n[:, 0]) / (across[:, 1] * n[:, 1])
    # As in Fabric8, up to 1.01 because of the rounding of the measurements.
    return np.where((ratios >= 0) & (ratios <= 1.01), ratios, np.nan)


def _eigenvalues(vectors, axes):
    """The smallest eigenvalue, then the ones with the axes closer to sigma 3 and sigma 1."""
    values, frame = np.linalg.eigh(vectors.T @ vectors / len(vectors))
    first, third = np.abs(axes[0] @ frame[:, 1:]), np.abs(axes[2] @ frame[:, 1:])
    if third[0] + first[1] < third[1] + first[0]:
        values = values[[0, 2, 1]]
    return values


def _compare_eigenvalues(normals, slips, axes):
    """Interpolate the ratio in the triangle of the eigenvalues, as in Fabric8.

    From R = 0 to 1, the striations change from a cluster near sigma 1 to one near
    sigma 3, so the two largest eigenvalues exchange places. Fabric8 guesses where
    from the values; here, the directions of their axes show it.
    """
    rows = []
    for ratio in np.linspace(0, 1, 11):
        _, shear = _traction(normals, axes, ratio)
        length = np.linalg.norm(shear, axis=1)
        rows.append(_eigenvalues(shear[length > 1e-9] / length[length > 1e-9, None], axes))
    measured, path = _eigenvalues(slips, axes), np.array(rows)
    table = np.sort([*rows, measured])
    # Position in the triangle. In each step of the path, the ratio is interpolated
    # horizontally, as in Fabric8; the step closest to the measured point is used.
    x, y = path[:, 1] + path[:, 0] / 2, path[:, 0] * np.sqrt(3) / 2
    x0, y0 = measured[1] + measured[0] / 2, measured[0] * np.sqrt(3) / 2
    width = np.diff(x)
    part = np.clip((x0 - x[:-1]) / np.where(width == 0, np.inf, width), 0, 1)
    distance = np.hypot(x[:-1] + part * width - x0, y[:-1] + part * np.diff(y) - y0)
    best = int(np.argmin(distance))
    return float(best + part[best]) / 10, table


def stress_ratio(faults, sigma1, sigma3, method="iteration"):
    """Stress ratio R from the striations, if sigma 1 and sigma 3 are known.

    method:
    - "iteration": the ratio with the smallest mean angle between the measured
      and the theoretical striations
    - "eigenvalues": compares the eigenvalues of the measured striations with
      those of the theoretical ones (Wallbrecher et al., 1996)
    - "direct": the mean of the ratios calculated for each fault. Faults that no
      ratio from 0 to 1 can explain are left out

    R is 0 if sigma 2 = sigma 3, and 1 if sigma 2 = sigma 1.
    """
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}, got {method!r}")
    _require_faults(faults)
    axes, normals = _axes_matrix(sigma1, sigma3), _up(faults.plane)
    slips = np.atleast_2d(faults.slip)
    extra = {}
    if method == "direct":
        ratios = _direct(normals, slips, axes)
        if np.all(np.isnan(ratios)):
            raise ValueError("no ratio from 0 to 1 explains any of the faults with these axes")
        ratio, extra["ratios"] = min(float(np.nanmean(ratios)), 1.0), ratios
    elif method == "eigenvalues":
        ratio, extra["eigenvalues"] = _compare_eigenvalues(normals, slips, axes)
    else:
        curve = np.array([_fluctuation(_deviations(normals, slips, axes, r))
                          for r in np.linspace(0, 1, 101)])
        ratio = float(np.flatnonzero(curve <= curve.min() + 1e-9)[-1] / 100)
        extra["curve"] = curve
    angles = _deviations(normals, slips, axes, ratio)
    return StressRatio(ratio, method, _fluctuation(angles), np.minimum(angles, 180 - angles),
                       angles <= 90, **extra)
