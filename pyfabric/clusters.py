"""Separate planes or lines into clusters, as in the Clodat program of Fabric8.

Each measurement gets a small circle whose area holds, on average, one
measurement when the density is `density` times an even distribution.
Measurements whose circles touch are linked, and a chain of links is a cluster.

References:
Wallbrecher, E. (1978). Ein Cluster-Verfahren zur richtungsstatistischen Analyse
tektonischer Daten. Geol. Rundsch. 67, 840-857.
Wallbrecher, E. (1986). Tektonische und gefuegeanalytische Arbeitsweisen. Enke.
"""

from dataclasses import dataclass

import numpy as np

from .statistics import (
    MeanOrientation,
    PrincipalAxes,
    _show,
    _vectors,
    mean_orientation,
    principal_axes,
)

#: Smallest number of measurements in a cluster.
MINIMUM = 5
#: Radius given to girdles, in degrees, when groups are compared.
_GIRDLE_RADIUS = 0.1


@dataclass(frozen=True)
class Cluster:
    """A group of measurements and its statistics."""

    members: np.ndarray  #: positions in the data, starting at 0
    mean: MeanOrientation
    axes: PrincipalAxes

    @property
    def n(self):
        return len(self.members)

    @property
    def radius(self):
        """Cone of confidence plus spherical aperture, in degrees."""
        if self.axes.is_girdle:
            return _GIRDLE_RADIUS
        return self.mean.confidence_cone + self.mean.spherical_aperture


@dataclass(frozen=True)
class ClusterAnalysis:
    """Result of find_clusters."""

    groups: tuple[Cluster, ...]  #: accepted clusters and girdles
    #: Groups that are not separated from each other, as numbers starting at 1.
    pools: tuple[tuple[int, ...], ...]
    pooled: tuple[Cluster, ...]  #: the data of each pool, taken together
    rejected: tuple[np.ndarray, ...]  #: members of clusters that were not accepted
    isolated: np.ndarray  #: positions of the data in no cluster
    density: float
    link_angle: float  #: degrees: closer measurements are linked
    n: int

    def __str__(self):
        def row(name, group):
            mean, axes = group.mean, group.axes
            shape = "girdle" if axes.is_girdle else "cluster"
            return (
                f"{name}: {shape}, n = {group.n}, mean {mean.mean}, "
                f"R% = {mean.preferred_orientation:.0f}, k = {mean.concentration:.1f}, "
                f"cone {_show(mean.confidence_cone, '°')}, "
                f"aperture {_show(mean.spherical_aperture, '°')}, "
                f"cylindricity {axes.cylindricity:.0f}%"
            )

        lines = [
            f"{self.n} measurements, {self.density:g} × an even distribution, "
            f"linked up to {self.link_angle:.1f}°",
            *(row(f"Group {i}", g) for i, g in enumerate(self.groups, 1)),
        ]
        for pool, group in zip(self.pools, self.pooled):
            lines.append(row(f"Not separated {'+'.join(map(str, pool))}", group))
        if len(self.groups) > 1 and not self.pools:
            lines.append("All groups are separated")
        if self.rejected:
            sizes = ", ".join(str(len(r)) for r in self.rejected)
            lines.append(f"Rejected (k below 4, or cone wider than aperture): n = {sizes}")
        lines.append(f"In no cluster: {len(self.isolated)}")
        return "\n".join(lines)


def _chains(linked):
    """Connected parts of a symmetric table of links, in the order of the data."""
    free = np.ones(len(linked), dtype=bool)
    chains = []
    for start in range(len(linked)):
        if not free[start]:
            continue
        free[start] = False
        chain, waiting = [], [start]
        while waiting:
            current = waiting.pop()
            chain.append(current)
            new = np.flatnonzero(linked[current] & free)
            free[new] = False
            waiting.extend(new)
        chains.append(np.sort(chain))
    return chains


def find_clusters(data, density=2, confidence=99):
    """Separate planes (by their poles) or lines into clusters.

    density: multiple of an even distribution, at least 1. Higher values give
        smaller and denser clusters. Fabric8 goes from 1 to 50.
    confidence: level of the cones of confidence, in percent.

    A cluster needs at least 5 measurements. It is rejected if it is not a girdle
    and k is below 4, or its cone is wider than its aperture. Two groups are "not
    separated" when their circles, with radius cone + aperture, overlap. This is
    a practical rule of Fabric8, not a formal statistical test.
    """
    if not (np.isfinite(density) and density >= 1):
        raise ValueError(f"density must be at least 1, got {density}")
    vectors = _vectors(data, MINIMUM)
    n = len(vectors)

    def describe(members):
        part = data[members]
        return Cluster(members, mean_orientation(part, confidence), principal_axes(part))

    link_cosine = 2 * (1 - 1 / (n * density)) ** 2 - 1  # twice the radius of the circles
    chains = _chains(np.abs(vectors @ vectors.T) >= link_cosine - 1e-12)

    groups, rejected = [], []
    for chain in chains:
        if len(chain) < MINIMUM:
            continue
        group = describe(chain)
        # The cone is NaN for scattered data, so the comparison is then false.
        clear = group.mean.confidence_cone <= group.mean.spherical_aperture
        if group.axes.is_girdle or clear:
            groups.append(group)
        else:
            rejected.append(chain)

    pools = []
    if groups:
        centres = np.array([g.mean.mean.vector for g in groups])
        radii = np.array([g.radius for g in groups])
        angles = np.degrees(np.arccos(np.clip(np.abs(centres @ centres.T), 0, 1)))
        pools = [p for p in _chains(angles <= radii[:, None] + radii) if len(p) > 1]
    isolated = [c for c in chains if len(c) < MINIMUM]
    return ClusterAnalysis(
        groups=tuple(groups),
        pools=tuple(tuple(int(i) + 1 for i in p) for p in pools),
        pooled=tuple(
            describe(np.sort(np.concatenate([groups[i].members for i in p]))) for p in pools
        ),
        rejected=tuple(rejected),
        isolated=np.sort(np.concatenate(isolated)) if isolated else np.array([], dtype=int),
        density=density, link_angle=float(np.degrees(np.arccos(link_cosine))), n=n,
    )
