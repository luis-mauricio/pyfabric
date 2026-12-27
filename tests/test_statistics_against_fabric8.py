"""Compare statistics, rose diagrams and densities with the original algorithms.

The tests called "wrong" record errors of Fabric8 that pyfabric does not repeat.
They are explained in docs/fabric8_errors.en-US.md.
"""

from pathlib import Path

import fabric8_reference as fabric8
import numpy as np
import pytest

from pyfabric import (
    Line,
    Plane,
    Stereonet,
    angle_between,
    circular_statistics,
    density,
    mean_orientation,
    principal_axes,
    rose_sectors,
    unproject,
    read_directions,
    read_lines,
    read_planes,
)
from pyfabric.density import contour_levels, count_maximum, density, density_grid

DATA = Path(__file__).parents[1] / "data"

ROOT2 = np.sqrt(2)


def cluster(rng, spread, n, limits=(15, 75), kind=Line):
    """Whole-degree measurements around a random centre, as Fabric8 stores them."""
    centre = Line(rng.uniform(0, 360), rng.uniform(*limits)).vector
    data = kind.from_vector(centre + rng.normal(0, np.radians(spread), (n, 3)))
    a, i = (data.trend, data.plunge) if kind is Line else (data.dip_direction, data.dip)
    return [(int(x) % 360, int(y)) for x, y in zip(np.round(a), np.round(i))]


def lines(data):
    return Line(*zip(*data))


@pytest.mark.parametrize("kind", [Line, Plane])
@pytest.mark.parametrize("confidence", [90, 95, 99])
def test_mean_orientation(kind, confidence):
    rng = np.random.default_rng(confidence)
    for _ in range(100):
        data = cluster(rng, rng.uniform(3, 15), 40, kind=kind)
        a, f, rp, k, cone, aperture = fabric8.algorithmus(data, kind is Plane, confidence)
        ours = mean_orientation(kind(*zip(*data)), confidence)
        azimuth = ours.mean.trend if kind is Line else ours.mean.dip_direction
        if azimuth % 180 < 179.5:  # see test_mean_to_the_south_is_wrong
            assert angle_between(ours.mean, kind(a, f)) < 0.72
        assert ours.preferred_orientation == pytest.approx(rp)
        assert ours.concentration == pytest.approx(k)
        assert ours.confidence_cone == pytest.approx(cone)
        assert ours.spherical_aperture == pytest.approx(aperture)


def test_mean_does_not_depend_on_order():
    """In Fabric8, scattered data in another order can give another mean."""
    rng = np.random.default_rng(4)
    changes = 0
    for _ in range(50):
        data = [(int(a), int(i)) for a, i in zip(rng.integers(0, 360, 30), rng.integers(0, 90, 30))]
        mixed = [data[i] for i in rng.permutation(30)]
        ours = [mean_orientation(lines(d)) for d in (data, mixed)]
        assert angle_between(ours[0].mean, ours[1].mean) == pytest.approx(0, abs=1e-6)
        first, second = (fabric8.algorithmus(d, False, limit=ROOT2) for d in (data, mixed))
        assert ours[0].preferred_orientation > max(first[2], second[2]) - 6
        changes += abs(first[2] - second[2]) > 1e-6
    assert changes > 0


def test_order_of_directions_is_wrong():
    first, second = [20, 30, 80, 170], [80, 170, 20, 30]
    assert fabric8.ausgabe6(first)[0] == pytest.approx(29.1, abs=0.1)
    assert fabric8.ausgabe6(second)[0] == pytest.approx(173.1, abs=0.1)
    assert circular_statistics(first).mean == pytest.approx(29.1, abs=0.1)
    assert circular_statistics(second).mean == pytest.approx(29.1, abs=0.1)


def test_steep_mean_is_wrong():
    data = [(55, 5), (60, 4), (57, 6), (52, 5), (59, 5)]
    assert fabric8.algorithmus(data, True)[:2] == (0, 5)
    assert str(mean_orientation(Plane(*zip(*data))).mean) == "056.5/05"


def test_mean_to_the_south_is_wrong():
    """Rounded before finding the quadrant, 179.7 becomes 0 and 359.7 becomes 180."""
    for data, wrong, right in [([(179, 30), (180, 30), (180, 31)], 0, 179.7),
                               ([(359, 30), (0, 30), (0, 31)], 180, 359.7)]:
        assert fabric8.algorithmus(data, False)[0] == wrong
        assert mean_orientation(lines(data)).mean.trend == pytest.approx(right, abs=0.05)


def test_negative_cone_is_wrong():
    data = [(120, 40), (148, 40)]
    assert fabric8.algorithmus(data, False)[4] < 0
    assert np.isnan(mean_orientation(lines(data)).confidence_cone)


@pytest.mark.parametrize("kind", [Line, Plane])
def test_principal_axes(kind):
    rng = np.random.default_rng(5)
    for spread in [5, 15, 40, 100] * 25:
        data = cluster(rng, spread, 40)
        values, axes, cylindricity, aperture = fabric8.eigenwerte(data, kind is Plane)
        ours = principal_axes(kind(*zip(*data)))
        np.testing.assert_allclose(ours.eigenvalues, values, atol=1e-5)
        assert ours.cylindricity == pytest.approx(cylindricity, abs=0.51)
        assert ours.circular_aperture == pytest.approx(aperture, abs=0.51)
        if np.diff(values).min() > 0.01:  # otherwise the axes are poorly defined
            assert angle_between(ours.axes, Line.from_vector(axes)).max() < 0.1


def test_circular_statistics():
    """Equal while no direction changes side and Fabric8 finds the right quadrant."""
    rng = np.random.default_rng(6)
    for _ in range(100):
        azimuths = np.round(rng.uniform(5, 30) + rng.uniform(0, 30, 30)).astype(int)
        azimuths = azimuths[azimuths < 45]
        mean, rn, rp, skewness, kurtosis = fabric8.ausgabe6(azimuths)
        ours = circular_statistics(azimuths)
        assert ours.mean == pytest.approx(mean)
        assert ours.normalized_resultant == pytest.approx(rn)
        assert ours.preferred_orientation == pytest.approx(rp)
        assert ours.skewness == pytest.approx(skewness, abs=1e-6)
        assert ours.kurtosis == pytest.approx(kurtosis, abs=1e-6)


def test_lineaments_with_length_are_wrong():
    azimuths, lengths = [2, 178, 4, 176, 1, 177], [10] * 6
    assert fabric8.ausgabe6(azimuths, lengths)[0] == pytest.approx(90, abs=2)
    ours = circular_statistics(azimuths, lengths)
    assert min(ours.mean, 180 - ours.mean) < 1
    assert ours.normalized_resultant > 0.99


def test_directions_with_sense_are_wrong():
    azimuths = [80, 85, 90, 95, 100, 270]  # one current against the others
    assert fabric8.ausgabe6(azimuths)[1] > 0.98  # turned around, as if it had no sense
    ours = circular_statistics(azimuths, polar=True)
    assert ours.mean == pytest.approx(90)
    assert ours.normalized_resultant == pytest.approx(0.66, abs=0.01)


def test_skewness_and_kurtosis_are_wrong():
    azimuths = np.array([60, 62, 65, 70, 71, 76, 90])
    turned = np.where(np.arange(7) % 2, azimuths + 180, azimuths)  # the same axes
    ours, same = circular_statistics(azimuths), circular_statistics(turned)
    assert same.skewness == pytest.approx(ours.skewness)
    assert same.kurtosis == pytest.approx(ours.kurtosis)
    assert fabric8.ausgabe6(azimuths)[3] == pytest.approx(-ours.skewness)  # opposite sign
    assert fabric8.ausgabe6(azimuths)[4] == pytest.approx(ours.kurtosis)
    assert abs(fabric8.ausgabe6(turned)[4] - ours.kurtosis) > 10


@pytest.mark.parametrize("polar", [False, True])
def test_rose_sectors(polar):
    azimuths = np.random.default_rng(7).integers(0, 360, 200)
    centres, values = rose_sectors(azimuths, polar=polar)
    assert dict(zip(centres, values)) == fabric8.klassen(azimuths, 20, polar)


def test_azimuth_360_is_wrong():
    for polar in (False, True):
        assert sum(fabric8.klassen([360, 90], 20, polar).values()) == 1
        assert rose_sectors([360, 90], polar=polar)[1].sum() == 2


def test_floating_sectors_are_wrong():
    # One datum belongs to 5 overlapping sectors (20 / 4), not to 6.
    assert sum(fabric8.klassen([90], 20, False, 4).values()) == 6
    assert rose_sectors([90], interval=20, increment=4)[1].sum() == 5
    # With a sense, sectors near north lose data.
    north = [355, 357, 359, 1, 3, 5]
    assert fabric8.klassen(north, 20, True, 4)[358] < 6
    centres, values = rose_sectors(north, polar=True, interval=20, increment=4)
    assert values[centres == 358] == 6


def test_count_density():
    rng = np.random.default_rng(8)
    different = total = 0
    for spread in [5, 15, 40, 100] * 5:
        n = int(rng.integers(20, 150))
        data = cluster(rng, spread, n, (0, 90))
        cell = max(1, 100 / n)
        nodes = [(a, i) for i in range(0, 90, 3)
                 for a in range(0, 360, 6 if i in range(48, 72) else 12 if 72 <= i < 84
                                else 24 if i >= 84 else 3)]
        counts = fabric8.countp(data, cell)
        ours = density(lines(data), lines(nodes)) * n * cell / 100
        expected = np.array([counts.get(node, 0) for node in nodes])
        different += np.count_nonzero(np.abs(ours - expected) > 1e-6)
        total += len(nodes)
    assert different / total < 0.001  # its search sometimes misses a node at the rim of a cell


@pytest.mark.parametrize("smoothing", [1, 4, 7, 10])
@pytest.mark.parametrize("dips", [(0, 89), (0, 3)])
def test_scalar_product_density(smoothing, dips):
    """Same values at every pixel of the plot of Fabric8, with its radius of 306 pixels."""
    rng = np.random.default_rng(9)
    data = [(int(a), int(d)) for a, d in zip(rng.integers(0, 360, 6), rng.integers(*dips, 6))]
    expected = fabric8.cospowi(data, smoothing, 306)
    values = np.array(list(expected.values()))
    positions = unproject(*np.array(list(expected)).T)
    ours = density(lines(data), positions, "scalar_product", smoothing=smoothing)
    np.testing.assert_allclose(ours, values, rtol=1e-6, atol=1e-9)
    _, _, maximum, position = density_grid(lines(data), "scalar_product", smoothing=smoothing)
    assert maximum == pytest.approx(values.max())
    assert angle_between(position, unproject(*max(expected, key=expected.get))) < 1e-4


def test_scalar_product_typed_levels():
    """As in Fabric8 (Plotten.pas:1272), they are the plain sum of the powers."""
    data = lines(cluster(np.random.default_rng(9), 15, 20))
    result = Stereonet().contours(data, method="scalar_product", levels=[2, 4])
    cosines = result.position.vector @ data.vector.T
    assert result.unit == "sum"
    assert result.maximum == pytest.approx(np.sum(np.abs(cosines) ** 128))


def test_contour_maximum_and_levels():
    rng = np.random.default_rng(10)
    same = 0
    for _ in range(60):
        n = int(rng.integers(20, 200))
        data = cluster(rng, rng.uniform(5, 30), n, (0, 85))
        cell = max(1, 100 / n)
        count, azimuth, inclination = fabric8.isol(data, cell)
        maximum, position = count_maximum(lines(data))
        assert maximum == pytest.approx(count * 100 / (n * cell))
        # Fabric8 gives a position 3 degrees too high (error 17 of the report), and
        # the last point if several have the maximum; pyfabric gives their centre.
        theirs = Line((azimuth - 3) % 360, inclination - 3)
        same += density(lines(data), theirs, cell=cell) == pytest.approx(maximum)
        # Between the points of the count, the density can be slightly higher.
        assert density(lines(data), position, cell=cell) >= maximum - 1e-9
        expected = [np.exp(np.log(0.8 * maximum) / 4 * i) for i in range(5)]
        np.testing.assert_allclose(contour_levels(maximum), expected)
    # Error 20 of the report: rarely, Fabric8 misses one datum at one of the points.
    assert same >= 59


@pytest.mark.parametrize("name, read", [
    ("foliation", read_planes), ("lineation", read_lines), ("fold", read_planes)])
def test_example_files(name, read):
    """The same file gives the same results in Fabric8 and in pyfabric."""
    data = read(DATA / f"{name}.csv")
    pairs = [(float(a), float(i)) for a, i in zip(data._azimuth, data._inclination)]
    planes = read is read_planes
    values, axes, cylindricity, aperture = fabric8.eigenwerte(pairs, planes)
    ours = principal_axes(data)
    np.testing.assert_allclose(ours.eigenvalues, values, atol=1e-5)
    assert angle_between(ours.axes, Line.from_vector(axes)).max() < 0.1
    assert round(ours.cylindricity) == cylindricity
    assert round(ours.circular_aperture) == aperture
    if name != "fold":  # the mean of a girdle is affected by the constant 1.14148
        a, f, *expected = fabric8.algorithmus(pairs, planes)
        mean = mean_orientation(data)
        assert str(type(mean.mean)(round(float(mean.mean._azimuth)),
                                   round(float(mean.mean._inclination)))) == f"{a:03d}/{f:02d}"
        assert (mean.preferred_orientation, mean.concentration, mean.confidence_cone,
                mean.spherical_aperture) == pytest.approx(tuple(expected))


def test_example_fractures():
    strikes = read_directions(DATA / "fractures.csv")[:40]
    mean, rn, rp, skewness, kurtosis = fabric8.ausgabe6(strikes)
    ours = circular_statistics(strikes)
    assert (ours.mean, ours.normalized_resultant, ours.preferred_orientation, ours.skewness,
            ours.kurtosis) == pytest.approx((mean, rn, rp, skewness, kurtosis))


def test_exact_mean_without_scatter_or_with_many_data():
    """The mean gets closer to the centre of the distribution with more data."""
    assert angle_between(mean_orientation(Plane([120] * 50, [30] * 50)).mean,
                         Plane(120, 30)) == pytest.approx(0, abs=1e-6)
    rng = np.random.default_rng(11)
    centre = Plane(120, 30)
    many = Plane.from_vector(centre.vector + rng.normal(0, 0.14, (100_000, 3)))
    assert angle_between(mean_orientation(many).mean, centre) < 0.15
