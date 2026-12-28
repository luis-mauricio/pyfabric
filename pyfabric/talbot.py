"""Strain in three dimensions from stretched and shortened veins (Talbot, 1970).

Veins that were stretched (boudins) and veins that were shortened (folds) are separated
by a cone of lines that kept their length. The shape of this cone gives the shape of the
strain ellipsoid, if the volume did not change.

X >= Y >= Z are the long, middle and short axes.

Reference:
Talbot, C. J. (1970). The minimum strain ellipsoid using deformed quartz veins.
Tectonophysics 9, 47-76.
"""

from dataclasses import dataclass

import numpy as np

from .geometry import angle_between
from .orientation import Line
from .statistics import principal_axes

_INSIDE = ("extension", "shortening")


@dataclass(frozen=True)
class VeinStrain:
    """Results of talbot."""

    #: Orientation of X, Y and Z.
    axes: Line
    #: Which veins are inside the cone: "extension" (cone around X) or "shortening" (Z).
    inside: str
    #: Angles from the axis of the cone to its two ends, in degrees.
    long_angle: float
    short_angle: float
    #: X, Y and Z divided by the diameter of a sphere with the same volume.
    lengths: tuple
    #: Positions of the veins on the wrong side of the cone, and number of veins.
    misplaced: np.ndarray
    n: int

    @property
    def xy(self):
        """X/Y, for the Flinn diagram."""
        return self.lengths[0] / self.lengths[1]

    @property
    def yz(self):
        """Y/Z, for the Flinn diagram."""
        return self.lengths[1] / self.lengths[2]

    @property
    def cone(self):
        """Lines that kept their length, as an array of vectors around the cone."""
        t = np.linspace(0, 2 * np.pi, 361)[:, None]
        centre, long, short = self._frame()
        return (centre + np.tan(np.radians(self.long_angle)) * np.cos(t) * long
                + np.tan(np.radians(self.short_angle)) * np.sin(t) * short)

    def _frame(self):
        x, y, z = self.axes.vector
        return (x, y, z) if self.inside == "extension" else (z, y, x)

    def __str__(self):
        percent = [f"{100 * (length - 1):+.0f}%" for length in self.lengths]
        return "\n".join([
            f"X/Y = {self.xy:.2f}, Y/Z = {self.yz:.2f}",
            *(f"{name}: {axis}, {change}"
              for name, axis, change in zip("XYZ", self.axes, percent)),
            f"Cone around {'X' if self.inside == 'extension' else 'Z'}: "
            f"{self.long_angle:.0f}° and {self.short_angle:.0f}°",
            f"On the wrong side of the cone: {len(self.misplaced)} of {self.n} veins",
        ])


def _check(veins, extended, inside):
    if not isinstance(veins, Line):
        raise TypeError(f"veins must be Line, got {type(veins).__name__}")
    if inside not in _INSIDE:
        raise ValueError(f"inside must be one of {_INSIDE}, got {inside!r}")
    vectors = np.atleast_2d(veins.vector)
    extended = np.atleast_1d(np.asarray(extended))
    if extended.shape != (len(vectors),) or not np.isin(extended, (0, 1)).all():
        raise ValueError("extended must have True (stretched) or False (shortened) for each vein")
    return vectors, extended.astype(bool)


def vein_axes(veins, extended, inside):
    """X, Y and Z of the strain, from the eigenvectors of the veins inside the cone.

    veins: directions of the veins on the outcrop surface, as Line. Do not use the poles
        of the veins, as in most of Talbot (1970): their cone has other angles.
    extended: True for each stretched vein and False for each shortened one.
    inside: the veins inside the cone, "extension" or "shortening".

    Works best with veins in every direction: if some directions were not measured,
    the axes move away from them.
    """
    _, extended = _check(veins, extended, inside)
    chosen = extended if inside == "extension" else ~extended
    if chosen.sum() < 3:
        raise ValueError(f"at least 3 veins with {inside} are needed")
    # From the smallest to the largest eigenvalue. The veins spread more towards Y.
    axes = principal_axes(veins[chosen]).axes
    return axes[[2, 1, 0]] if inside == "extension" else axes


def _lengths(long_angle, short_angle, inside):
    """Length of the axes, for a constant volume and a sphere of diameter 1, or an error."""
    if not _possible(long_angle, short_angle, inside):
        size, other = (("wide", "shortening") if inside == "extension"
                       else ("narrow", "extension"))
        raise ValueError(
            f"a cone of {long_angle:.0f}° and {short_angle:.0f}° is too {size} for {inside} "
            f'inside it, if the volume did not change: check the ends, or try inside="{other}"')
    centre, middle, last = _cone_lengths(long_angle, short_angle)
    return (centre, middle, last) if inside == "extension" else (last, middle, centre)


def _cotangents(long_angle, short_angle):
    return (1 / np.tan(np.radians(angle)) ** 2 for angle in (long_angle, short_angle))


def _possible(long_angle, short_angle, inside):
    """Whether a cone has a solution with a constant volume. Also for arrays."""
    p, q = _cotangents(long_angle, short_angle)
    excess = p + q - 1
    return excess > 1e-9 if inside == "extension" else excess < -1e-9


def _cone_lengths(long_angle, short_angle):
    """Length of the axis of the cone, of Y and of the third axis. Also for arrays.

    With a, b and c = 1/length² of the axis of the cone, of Y and of the third axis, the
    cone gives b = 1 + (1 - a) p and c = 1 + (1 - a) q, where p and q are the squared
    cotangents of its angles. As a b c = 1, this leaves a quadratic equation for 1 - a.
    """
    p, q = _cotangents(long_angle, short_angle)
    excess = p + q - 1
    half = p * q - p - q
    u = (half + np.sqrt(half**2 + 4 * p * q * excess)) / (2 * p * q)
    return 1 / np.sqrt([1 - u, 1 + u * p, 1 + u * q])


def _end(end, centre, name):
    if isinstance(end, Line):
        if end.trend.ndim:
            raise ValueError(f"{name} must be one line")
        end = angle_between(end, centre)
    end = float(end)
    if not 0 < end < 90:
        raise ValueError(f"{name} must be between 0° and 90° from the axis of the cone, "
                         f"got {end:g}°")
    return end


def talbot(veins, extended, inside, long_end, short_end):
    """Shape and orientation of the strain ellipsoid from veins (Talbot, 1970).

    veins, extended, inside: see vein_axes.
    long_end, short_end: ends of the long and of the short diameter of the cone that
        separates the two groups, chosen on the stereonet. Each one is a Line, or its
        angle from the axis of the cone, in degrees.

    If the ends are lines, Y is the axis closest to the direction of the long end.
    Otherwise, it is the one of the middle eigenvalue.

    The volume is assumed to be constant. The result is very sensitive to the two
    angles: try several ends to see the possible range.
    """
    vectors, extended = _check(veins, extended, inside)
    axes = vein_axes(veins, extended, inside)
    centre, y, third = axes if inside == "extension" else axes[::-1]
    long, short = _end(long_end, centre, "long_end"), _end(short_end, centre, "short_end")
    if short > long:
        raise ValueError(f"the long end ({long:.0f}°) must be farther from the axis of the "
                         f"cone than the short end ({short:.0f}°)")
    if isinstance(long_end, Line):
        towards = [abs(axis.vector @ long_end.vector) for axis in (y, third)]
        if towards[1] > towards[0]:
            axes = axes[[0, 2, 1] if inside == "extension" else [1, 0, 2]]
    lengths = _lengths(long, short, inside)
    # Lines with 1/length² = Σ (component / axis)² below 1 became longer.
    stretched = ((vectors @ axes.vector.T / lengths) ** 2).sum(axis=1) < 1
    return VeinStrain(axes, inside, long, short, tuple(float(s) for s in lengths),
                      np.flatnonzero(stretched != extended), len(vectors))
