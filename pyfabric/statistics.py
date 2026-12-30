"""Statistics of planes, lines and directions.

Planes and lines have no polarity, so before adding their vectors each one is
turned to the side of the mean. For planes, the vectors are the poles.

References:
Fisher, R. A. (1953). Dispersion on a sphere. Proc. R. Soc. London A 217, 295-305.
Michael, A. J. (1987): see margins.py, for the error margins.
Mardia, K. V. (1972). Statistics of Directional Data. Academic Press.
Wallbrecher, E. (1986). Tektonische und gefuegeanalytische Arbeitsweisen. Enke.
Woodcock, N. H. (1977). Specification of fabric shapes using an eigenvalue
method. Geol. Soc. Am. Bull. 88, 1231-1236.
"""

from dataclasses import dataclass, field

import numpy as np

from .margins import FEW, SAMPLES, around, draws
from .orientation import Line, Plane

_ZERO = 1e-9


def _vectors(data, minimum):
    if not isinstance(data, (Plane, Line)):
        raise TypeError(f"expected a Plane or Line, got {type(data).__name__}")
    vectors = np.atleast_2d(data.vector)
    if len(vectors) < minimum:
        raise ValueError(f"at least {minimum} measurements are needed, got {len(vectors)}")
    return vectors


def _axial_sum(vectors, start):
    """Sum of vectors without polarity, each on the side of the sum.

    `vectors` may have different lengths. It starts from a direction that does
    not depend on the order of the data, and repeats until no vector changes side.
    """
    total = start
    side = None
    while True:
        new = np.where(vectors @ total < 0, -1.0, 1.0)
        if side is not None and np.array_equal(new, side):
            return total
        # Each change makes the sum longer, so this always ends.
        if side is not None and np.linalg.norm(new @ vectors) <= np.linalg.norm(total) + _ZERO:
            return total
        side, total = new, new @ vectors


def _show(value, unit="", digits=1):
    return "not defined" if np.isnan(value) else f"{value:.{digits}f}{unit}"


@dataclass(frozen=True)
class MeanOrientation:
    """Result of mean_orientation. Values that cannot be defined are NaN."""

    mean: Plane | Line  #: centre of gravity
    n: int
    resultant: float  #: length of the vector sum
    preferred_orientation: float  #: percent: 0 is random, 100 is parallel
    concentration: float  #: concentration parameter k of the Fisher distribution
    confidence: float  #: confidence level, in percent
    confidence_cone: float  #: degrees from the mean to the cone
    spherical_aperture: float  #: degrees from the mean to the cone

    def __str__(self):
        return "\n".join([
            f"Mean orientation: {self.mean} (n = {self.n})",
            f"Preferred orientation: {self.preferred_orientation:.1f}%",
            f"Concentration parameter: {self.concentration:.1f}",
            f"Cone of confidence ({self.confidence:g}%): {_show(self.confidence_cone, '°')}",
            f"Spherical aperture: {_show(self.spherical_aperture, '°')}",
        ])


def mean_orientation(data, confidence=99):
    """Mean of planes or lines that form one cluster.

    confidence: level of the cone of confidence, in percent. Fabric8 offers 90,
        95 and 99.

    The cone and the aperture are not defined (NaN) for scattered data, where
    the concentration parameter is below 4, and the cone also for very few data.
    """
    if not 0 < confidence < 100:
        raise ValueError(f"confidence must be between 0 and 100, got {confidence}")
    vectors = _vectors(data, 2)
    n = len(vectors)
    main = np.linalg.eigh(vectors.T @ vectors)[1][:, 2]
    total = _axial_sum(vectors, main)
    r = min(float(np.linalg.norm(total)), n)
    spread = n - r if n - r > _ZERO * n else 0.0
    k = (n - 1) / spread if spread else np.inf
    cone = aperture = np.nan
    if k >= 4:
        aperture = np.degrees(np.arcsin(np.sqrt(2 * (1 - 1 / n) / k)))
        cosine = 1 - spread / r * ((100 / (100 - confidence)) ** (1 / (n - 1)) - 1)
        if cosine >= 0:  # wider than 90 degrees has no meaning without polarity
            cone = np.degrees(np.arccos(cosine))
    return MeanOrientation(
        mean=type(data).from_vector(total), n=n, resultant=r,
        preferred_orientation=100 * (2 * r - n) / n, concentration=float(k),
        confidence=confidence, confidence_cone=float(cone), spherical_aperture=float(aperture),
    )


@dataclass(frozen=True)
class PrincipalAxes:
    """Result of principal_axes, in the order of Fabric8: smallest eigenvalue first.

    In a cluster, axis 3 is close to the mean. In a girdle, axis 1 is
    perpendicular to it: for the poles of a cylindrical fold, it is the fold axis.
    """

    axes: Line  #: three lines: axes[0] is axis 1
    eigenvalues: np.ndarray  #: divided by n, so their sum is 1
    n: int
    cylindricity: float  #: percent: cluster below 50, girdle from 50
    circular_aperture: float  #: degrees: index, smaller than the real opening (74 for 90)

    @property
    def is_girdle(self):
        return self.cylindricity >= 50

    @property
    def girdle(self):
        """Plane of the girdle, perpendicular to axis 1."""
        return Plane.from_vector(self.axes[0].vector)

    def __str__(self):
        lines = [
            f"Axis {i + 1}: {self.axes[i]} (eigenvalue {self.eigenvalues[i]:.3f})"
            for i in range(3)
        ]
        shape = "girdle" if self.is_girdle else "cluster"
        return "\n".join([
            *lines,
            f"Cylindricity: {self.cylindricity:.0f}% ({shape})",
            f"Circular aperture: {self.circular_aperture:.0f}°",
        ])


def principal_axes(data):
    """Eigenvalues and eigenvectors of the orientation tensor of planes or lines."""
    vectors = _vectors(data, 2)
    values, axes = np.linalg.eigh(vectors.T @ vectors / len(vectors))
    values = np.clip(values, 0, 1)
    low, middle, high = np.maximum(values, 1e-5)  # avoids the logarithm of zero
    shape = np.degrees(np.arctan2(np.log(middle / low), np.log(high / middle)))
    return PrincipalAxes(
        axes=Line.from_vector(axes.T), eigenvalues=values, n=len(vectors),
        cylindricity=float(shape / 90 * 100),
        circular_aperture=float(2 * np.degrees(np.arcsin(np.sqrt(min(2 * values[1], 1))))),
    )


@dataclass(frozen=True)
class GirdleAxis:
    """Result of girdle_axis."""

    axis: Line  #: axis 1 of principal_axes: the fold axis, for the poles of a fold
    n: int
    margin: float  #: angle (°) around the axis with 95% of the draws
    draws: np.ndarray = field(repr=False)  #: axes of the draws inside it, as unit vectors

    def __str__(self):
        text = (f"Axis 1 (fold axis, for the poles of a fold): {self.axis}\n"
                f"95% margin, from {SAMPLES} draws: within {self.margin:.0f}°")
        if self.n < FEW:
            text += f"\nWith fewer than {FEW} measurements, the margin may be too narrow"
        return text


def girdle_axis(data):
    """Axis of a girdle, such as the fold axis from poles of planes, and its error margin.

    The axis is that of principal_axes. The 95% margin is calculated by resampling, and
    is not in Fabric8. It shows only the scatter of the data: it does not show if the
    fold is not cylindrical, or if there is more than one fold.

    It needs at least 5 measurements in a girdle (cylindricity of 50% or more).
    """
    vectors, result = _vectors(data, 5), principal_axes(data)
    if not result.is_girdle:
        raise ValueError("the margin of axis 1 is only for girdles, and these data are a "
                         f"cluster (cylindricity {result.cylindricity:.0f}%)")
    n = len(vectors)
    products = np.einsum("ki,kj->kij", vectors, vectors).reshape(n, 9)
    found = [np.linalg.eigh(products[i].sum(axis=1).reshape(-1, 3, 3))[1][:, :, 0]
             for i in draws(n)]
    margin, inside = around(result.axes[0].vector, np.concatenate(found))
    return GirdleAxis(result.axes[0], n, margin, inside)


def _directions(azimuths, lengths):
    """Checked azimuths and lengths, as one-dimensional arrays."""
    azimuths = np.atleast_1d(np.asarray(azimuths, dtype=float))
    if azimuths.ndim != 1:
        raise ValueError("azimuths must be a list of numbers, without rows and columns")
    if not len(azimuths):
        raise ValueError("there are no azimuths")
    if not np.all((azimuths >= 0) & (azimuths <= 360)):
        raise ValueError("azimuths must be between 0 and 360")
    if lengths is None:
        return azimuths, np.ones(len(azimuths))
    lengths = np.atleast_1d(np.asarray(lengths, dtype=float))
    if lengths.shape != azimuths.shape:
        raise ValueError("give one length for each azimuth")
    if not np.all((lengths >= 0) & np.isfinite(lengths)) or not lengths.sum():
        raise ValueError("lengths must be positive numbers")
    return azimuths, lengths


@dataclass(frozen=True)
class CircularStatistics:
    """Result of circular_statistics. Values that cannot be defined are NaN."""

    mean: float  #: azimuth: 0 to 360 if polar, 0 to 180 if not
    n: int
    polar: bool
    resultant: float  #: length of the vector sum
    normalized_resultant: float  #: resultant divided by n, or by the total length
    preferred_orientation: float  #: percent
    skewness: float
    kurtosis: float

    def __str__(self):
        return "\n".join([
            f"Mean direction: {_show(self.mean, '°')} (n = {self.n})",
            f"Vector sum: {self.resultant:.1f}",
            f"Normalized vector sum: {self.normalized_resultant:.3f}",
            f"Preferred orientation: {self.preferred_orientation:.1f}%",
            f"Skewness: {_show(self.skewness, digits=2)}",
            f"Kurtosis: {_show(self.kurtosis, digits=2)}",
        ])


def circular_statistics(azimuths, lengths=None, polar=False):
    """Statistics of horizontal directions.

    polar=False: axes such as strikes and photolineaments, where 10 and 190 are
        the same direction.
    polar=True: directions with a sense, such as palaeocurrents.
    lengths: weight of each direction, such as the length of a lineament.
    """
    azimuths, lengths = _directions(azimuths, lengths)
    a = np.radians(azimuths)
    vectors = np.column_stack([np.cos(a), np.sin(a)]) * lengths[:, None]
    weight = lengths.sum()
    if polar:
        total = vectors.sum(axis=0)
    else:
        middle = np.arctan2(lengths @ np.sin(2 * a), lengths @ np.cos(2 * a)) / 2
        total = _axial_sum(vectors, np.array([np.cos(middle), np.sin(middle)]))
    r = float(np.hypot(*total))
    mean_r = min(r / weight, 1.0)
    mean = skewness = kurtosis = np.nan
    if mean_r > _ZERO:
        m = np.arctan2(total[1], total[0])
        mean = np.degrees(m) % (360 if polar else 180)
        if mean_r < 1 - _ZERO:
            # A direction and its opposite have the same double angle.
            second = 2 * (a - m)
            skewness = lengths @ np.sin(second) / weight / (1 - mean_r) ** 1.5
            kurtosis = (lengths @ np.cos(second) / weight - mean_r**4) / (1 - mean_r) ** 2
    preferred = mean_r if polar else (np.pi * mean_r - 2) / (np.pi - 2)
    return CircularStatistics(
        mean=float(mean), n=len(a), polar=polar, resultant=r, normalized_resultant=mean_r,
        preferred_orientation=float(100 * preferred), skewness=float(skewness),
        kurtosis=float(kurtosis),
    )
