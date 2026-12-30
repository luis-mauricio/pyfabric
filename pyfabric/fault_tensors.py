"""Tensors from faults with striations: linear stress inversion, and shortening and
extension axes. These methods are not in Fabric8.

References:
Marrett, R., Allmendinger, R. W. (1990). Kinematic analysis of fault-slip data.
J. Struct. Geol. 12, 973-986.
Michael, A. J. (1984). Determination of stress from slip data: faults and folds.
J. Geophys. Res. 89(B13), 11517-11526.
Michael, A. J. (1987): see margins.py, for the error margins.
"""

from dataclasses import dataclass, field

import numpy as np

from .faults import StressRatio, _require_faults, _up, stress_ratio
from .margins import FEW, SAMPLES, draws
from .margins import limits as margin_limits
from .orientation import Line

# Tensors without a mean stress: any of them is a sum of these five.
_BASIS = np.array([
    [[1, 0, 0], [0, 0, 0], [0, 0, -1]], [[0, 1, 0], [1, 0, 0], [0, 0, 0]],
    [[0, 0, 1], [0, 0, 0], [1, 0, 0]], [[0, 0, 0], [0, 1, 0], [0, 0, -1]],
    [[0, 0, 0], [0, 0, 1], [0, 1, 0]]], dtype=float)


@dataclass(frozen=True)
class StressInversion:
    """Result of stress_inversion."""

    n: int
    sigma1: Line
    sigma2: Line
    sigma3: Line
    result: StressRatio  #: of stress_ratio, by iteration, with these axes
    #: Angle (°) around each axis with 95% of the draws, or None without margins.
    sigma1_margin: float | None = None
    sigma3_margin: float | None = None
    ratio_margin: tuple[float, float] | None = None  #: limits of R (95%)
    #: Sigma 1 and sigma 3 of the draws inside the margins, as unit vectors.
    sigma1_draws: np.ndarray | None = field(default=None, repr=False)
    sigma3_draws: np.ndarray | None = field(default=None, repr=False)

    @property
    def ratio(self):
        """R = (sigma 2 - sigma 3) / (sigma 1 - sigma 3)."""
        return self.result.ratio

    def axes_text(self):
        return (f"Linear inversion of {self.n} faults: σ1 {self.sigma1}, σ2 {self.sigma2}, "
                f"σ3 {self.sigma3}")

    def margins_text(self, ratio=True):
        """The margins as text, or an empty text without them. ratio: False to leave R out."""
        if self.sigma1_margin is None:
            return ""
        text = (f"95% margins, from {SAMPLES} draws: σ1 within {self.sigma1_margin:.0f}°, "
                f"σ3 within {self.sigma3_margin:.0f}°")
        if ratio:
            text += ", R from {:.2f} to {:.2f}".format(*self.ratio_margin)
        if self.n < FEW:
            text += f"\nWith fewer than {FEW} faults, the margins may be too narrow"
        return text

    def __str__(self):
        parts = self.axes_text(), str(self.result), self.margins_text()
        return "\n".join(part for part in parts if part)


def _equations(normals, slips):
    """Sums of each fault for the least squares: 5 x 5 matrices and 5 values."""
    traction = np.einsum("bij,kj->kib", _BASIS, normals)
    across = np.einsum("ki,kib->kb", normals, traction)
    shear = traction - normals[:, :, None] * across[:, None, :]
    return np.einsum("kib,kic->kbc", shear, shear), np.einsum("kib,ki->kb", shear, slips)


def _solve(matrices, values):
    """Sigma 1, 2 and 3 as rows, for each group of equations."""
    # The pseudo-inverse is for draws with fewer than three different faults.
    inverse = np.linalg.pinv(matrices, rcond=1e-10, hermitian=True)
    tensors = np.einsum("...b,bij->...ij", np.einsum("...bc,...c->...b", inverse, values), _BASIS)
    return np.swapaxes(np.linalg.eigh(tensors)[1], -1, -2)  # tension is positive


def _iterated_ratios(normals, slips, axes, counts):
    """R by iteration, as in stress_ratio, for each draw and its axes.

    counts: how many times each draw (row) has each fault (column).
    """
    across = np.cross(normals, slips)
    # Shear stress for R: first + R * second, along the slip and across it.
    along, side = ([(axes[:, i] @ normals.T) * (axes[:, i] @ vectors.T) for i in (0, 1)]
                   for vectors in (slips, across))
    sines = np.empty((101, len(axes)))
    for i, ratio in enumerate(np.linspace(0, 1, 101)):
        a, b = along[0] + ratio * along[1], side[0] + ratio * side[1]
        sines[i] = np.sum(
            counts * np.abs(b) / np.sqrt(np.maximum(a * a + b * b, 1e-24)), axis=1)
    best = sines <= sines.min(axis=0) + 1e-9
    return (100 - np.argmax(best[::-1], axis=0)) / 100


def _around(axis, vectors):
    """Margin around an axis, and the vectors inside it."""
    angles = np.degrees(np.arccos(np.clip(np.abs(vectors @ axis), 0, 1)))
    limit = float(np.quantile(angles, 0.95))
    return limit, vectors[angles <= limit]


def stress_inversion(faults, margins=False):
    """Stress axes and stress ratio of a group of faults, at least 5.

    The axes are those of the stress that gives the shear on the faults closest to the
    measured slips (linear inversion of Michael, 1984). It assumes that all faults had
    the same stress, and shear stresses of about the same size. The stress ratio is
    calculated with these axes by the iteration of stress_ratio: in simulations, it was
    closer to the real one than the ratio of the inversion.

    margins: True to calculate also the 95% error margins, by resampling. They do not
    show if the faults come from more than one event.
    """
    _require_faults(faults, 5)
    normals, slips = _up(faults.plane), np.atleast_2d(faults.slip)
    n = len(slips)
    matrices, values = _equations(normals, slips)
    if np.linalg.eigvalsh(matrices.mean(axis=0))[0] < 1e-8:
        raise ValueError("the fault planes have too few different directions for the inversion")
    axes = _solve(matrices.sum(axis=0), values.sum(axis=0))
    lines = Line.from_vector(axes)
    result = stress_ratio(faults, lines[0], lines[2])
    if not margins:
        return StressInversion(n, *(lines[i] for i in range(3)), result)
    found, ratios = [], []
    for index in draws(n):
        rows = np.arange(len(index))[:, None] * n
        counts = np.bincount((index + rows).ravel(), minlength=index.size).reshape(index.shape)
        some = _solve((counts @ matrices.reshape(n, 25)).reshape(-1, 5, 5), counts @ values)
        found.append(some)
        ratios.append(_iterated_ratios(normals, slips, some, counts))
    found = np.concatenate(found)
    first, third = _around(axes[0], found[:, 0]), _around(axes[2], found[:, 2])
    return StressInversion(
        n, *(lines[i] for i in range(3)), result, first[0], third[0],
        margin_limits(np.concatenate(ratios)), first[1], third[1])


@dataclass(frozen=True)
class KinematicAxes:
    """Result of kinematic_axes."""

    n: int
    shortening: Line  #: shortening axis (P) of each fault
    extension: Line  #: extension axis (T) of each fault
    #: Mean shortening, intermediate and extension axes: those of the sum of the tensors.
    axes: Line
    #: Mean shortening, intermediate and extension: -0.5, 0 and 0.5 if all faults agree.
    values: np.ndarray

    def __str__(self):
        return (f"Shortening and extension of {self.n} faults, with the same weight\n"
                f"Mean axes: shortening (P) {self.axes[0]}, intermediate {self.axes[1]}, "
                f"extension (T) {self.axes[2]}\n"
                "Values: {:.2f}, {:.2f} and {:.2f} (−0.50, 0 and 0.50 if all faults agree)"
                .format(*self.values).replace("-", "−")
                + "\nThese axes show strain, not stress")


def kinematic_axes(faults):
    """Shortening (P) and extension (T) axes of faults (Marrett and Allmendinger, 1990).

    Both are in the plane of the slip and the pole of the fault, 45° from the fault. The
    mean axes come from the sum of the tensors of the faults, all with the same weight,
    since their size is not known. They show strain, not stress.
    """
    _require_faults(faults)
    normals, slips = _up(faults.plane), np.atleast_2d(faults.slip)
    tensors = np.einsum("ki,kj->ij", slips, normals) / (2 * len(slips))
    values, axes = np.linalg.eigh(tensors + tensors.T)
    return KinematicAxes(
        len(slips), Line.from_vector((normals - slips) / np.sqrt(2)),
        Line.from_vector((normals + slips) / np.sqrt(2)), Line.from_vector(axes.T), values)
