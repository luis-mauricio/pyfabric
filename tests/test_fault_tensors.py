"""Linear stress inversion, and shortening and extension axes."""

import matplotlib.pyplot as plt
import numpy as np
import pytest
from test_faults import DATA, REGIMES, simulated

from pyfabric import (
    Fault, Line, Plane, Stereonet, angle_between, kinematic_axes, project, read_faults,
    resolved_stress, right_dihedra, stress_inversion, stress_ratio,
)
from pyfabric import margins as margins_file
from pyfabric.fault_tensors import _iterated_ratios
from pyfabric.faults import _up

# Angelier (1990, Geophys. J. Int. 103, 363-376), site AVB in Crete, normal faults:
# strike, dip and its side, pitch and its side. His result: σ1 076/72, σ3 331/05, and R 0.47
# or 0.30, by two methods.
AVB = """59 71N 74E, 45 65W 69N, 42 70W 68N, 47 63N 84E, 44 56E 83S, 72 65S 81E, 63 70S 81E,
46 61N 83E, 70 73N 85E, 72 72N 89W, 53 86N 72E, 60 74N 71E, 47 77N 61E, 55 65N 60E, 75 52S 62E,
39 85W 71N, 42 71W 69N, 59 63N 71E, 49 58N 69E, 47 57N 78E, 84 56S 67E, 49 40N 68E, 69 51S 64E,
77 32S 67E, 52 54N 55E, 59 67S 73E, 47 65N 61E, 61 86S 67E, 47 74N 49E, 31 69W 45N, 59 65S 85W,
56 56S 79E, 80 80N 89W"""
AZIMUTHS = {"N": 0, "E": 90, "S": 180, "W": 270}


def published(text):
    """Normal faults from strike, dip and pitch, each with its side."""
    def side(options, letter):
        return min(options, key=lambda a: abs((a - AZIMUTHS[letter] + 180) % 360 - 180)) % 360

    planes, lines = [], []
    for row in text.split(","):
        strike, dip, pitch = row.split()
        strike, angle, turn = float(strike), np.radians(float(dip[:-1])), np.radians(
            float(pitch[:-1]))
        down, along = (np.radians(side(options, value[-1])) for options, value in (
            ((strike + 90, strike + 270), dip), ((strike, strike + 180), pitch)))
        planes.append((np.degrees(down), float(dip[:-1])))
        lines.append(np.cos(turn) * np.array([np.cos(along), np.sin(along), 0]) + np.sin(turn)
                     * np.array([np.cos(down) * np.cos(angle), np.sin(down) * np.cos(angle),
                                 np.sin(angle)]))
    return Fault(Plane(*np.transpose(planes)), Line.from_vector(np.array(lines)), "normal")


def noisy(faults, degrees, seed=0):
    """The slips turned in their planes by normal errors."""
    turn = np.radians(np.random.default_rng(seed).normal(0, degrees, len(faults)))[:, None]
    slips = np.cos(turn) * faults.slip + np.sin(turn) * np.cross(faults.plane.vector, faults.slip)
    up = slips[:, 2] < 0
    return Fault(faults.plane, Line.from_vector(np.where(up[:, None], -slips, slips)),
                 np.where(up, 1, -1))


# Stress inversion


@pytest.mark.parametrize("regime", REGIMES)
def test_known_stress(regime):
    for ratio in (0.1, 0.35, 0.5, 0.8):
        faults, s1, s3 = simulated(regime, ratio, n=400)
        result = stress_inversion(faults)
        # Not exact: the method takes all shear stresses as equal.
        assert angle_between(result.sigma1, s1) < 6 and angle_between(result.sigma3, s3) < 6
        assert result.ratio == pytest.approx(ratio, abs=0.06)
        axes = np.array([result.sigma1.vector, result.sigma2.vector, result.sigma3.vector])
        np.testing.assert_allclose(axes @ axes.T, np.eye(3), atol=1e-9)


def test_exact_with_equal_shear():
    """Exact if all shear stresses have the same size, as the method takes them."""
    faults, s1, s3 = simulated("strike-slip", 0.5, n=4000)
    shear = resolved_stress(faults.plane, s1, s3, 0.5)[1]
    faults = faults[np.flatnonzero(np.abs(shear - 0.4) < 0.004)]
    result = stress_inversion(faults)
    assert len(faults) > 30
    assert angle_between(result.sigma1, s1) < 0.5 and angle_between(result.sigma3, s3) < 0.5


def test_published_faults():
    faults = published(AVB)
    result = stress_inversion(faults, margins=True)
    assert len(faults) == 33
    assert angle_between(result.sigma1, Line(76, 72)) < 4
    assert angle_between(result.sigma3, Line(331, 5)) < 4
    # R depends on what is taken as the best fit: 0.15 here, between 0.03 and 0.40.
    assert result.ratio_margin[0] <= 0.30 <= result.ratio_margin[1]


def test_opposite_movement_exchanges_the_axes():
    faults = read_faults(DATA / "faults.csv")
    result = stress_inversion(faults)
    other = stress_inversion(Fault(faults.plane, faults.striation, -faults.sense))
    assert angle_between(result.sigma1, other.sigma3) < 1e-4
    assert angle_between(result.sigma3, other.sigma1) < 1e-4


def test_ratio_is_that_of_the_iteration():
    faults = noisy(simulated("normal", 0.3)[0], 8)
    result = stress_inversion(faults)
    expected = stress_ratio(faults, result.sigma1, result.sigma3)
    assert result.ratio == expected.ratio and str(expected) in str(result)


def test_ratios_of_the_draws():
    """The fast calculation for the draws gives the ratios of stress_ratio."""
    rng, axes, counts, expected = np.random.default_rng(3), [], [], []
    faults = noisy(simulated("reverse", 0.6, n=25)[0], 10)
    for _ in range(20):
        index = rng.integers(0, 25, 25)
        frame = Plane.from_vector(rng.normal(size=3)).vector, rng.normal(size=3)
        first = frame[0]
        third = np.cross(first, frame[1])
        third /= np.linalg.norm(third)
        axes.append([first, np.cross(third, first), third])
        counts.append(np.bincount(index, minlength=25))
        expected.append(stress_ratio(
            faults[index], Line.from_vector(first), Line.from_vector(third)).ratio)
    ratios = _iterated_ratios(
        _up(faults.plane), faults.slip, np.array(axes), np.array(counts))
    np.testing.assert_allclose(ratios, expected, atol=1e-9)


def test_margins_hold_the_real_stress():
    """In about 95% of the samples: here, at least 85% of 60."""
    inside = np.zeros(3)
    for seed in range(60):
        faults, s1, s3 = simulated("strike-slip", 0.4, n=30, seed=seed)
        result = stress_inversion(noisy(faults, 8, seed), margins=True)
        low, high = result.ratio_margin
        inside += (angle_between(result.sigma1, s1) <= result.sigma1_margin,
                   angle_between(result.sigma3, s3) <= result.sigma3_margin,
                   low <= 0.4 <= high)
    assert (inside >= 51).all()


def test_same_margins_every_time_and_in_blocks(monkeypatch):
    faults = read_faults(DATA / "faults.csv")
    first = stress_inversion(faults, margins=True)
    assert str(first) == str(stress_inversion(faults, margins=True))
    assert len(first.sigma1_draws) == 1900 and "too narrow" not in str(first)
    monkeypatch.setattr(margins_file, "_AT_ONCE", 40 * 300)
    blocks = stress_inversion(faults, margins=True)
    assert blocks.sigma1_margin == pytest.approx(first.sigma1_margin, rel=0.1)
    assert "too narrow" in str(stress_inversion(faults[:14], margins=True))
    assert np.isfinite(stress_inversion(faults[:5], margins=True).sigma3_margin)


def test_inversion_errors():
    faults = read_faults(DATA / "faults.csv")
    with pytest.raises(ValueError, match="at least 5 faults are needed, got 4"):
        stress_inversion(faults[:4])
    with pytest.raises(ValueError, match="too few different directions"):
        stress_inversion(Fault(Plane([120] * 6, [60] * 6), Line([120] * 6, [60] * 6), "normal"))
    with pytest.raises(TypeError):
        stress_inversion("faults")
    with pytest.raises(ValueError, match="margins=True"):
        Stereonet().stress_margins(stress_inversion(faults))
    plt.close("all")


# Shortening and extension


@pytest.mark.parametrize("fault, shortening, extension", [
    (Fault(Plane(90, 45), Line(90, 45), "normal"), Line(0, 90), Line(90, 0)),
    (Fault(Plane(90, 45), Line(90, 45), "reverse"), Line(90, 0), Line(0, 90)),
    (Fault(Plane(90, 60), Line(90, 60), "normal"), Line(270, 75), Line(90, 15)),
    # Vertical plane that strikes north; the hanging wall, to the west, moves north or south.
    (Fault(Plane(90, 90), Line(0, 0), "normal"), Line(135, 0), Line(45, 0)),
    (Fault(Plane(90, 90), Line(0, 0), "reverse"), Line(45, 0), Line(135, 0))])
def test_axes_of_one_fault(fault, shortening, extension):
    result = kinematic_axes(fault)
    assert result.n == 1
    for found, expected in ((result.shortening, shortening), (result.extension, extension),
                            (result.axes[0], shortening), (result.axes[2], extension)):
        assert np.all(angle_between(found, expected) < 1e-4)
    np.testing.assert_allclose(result.values, [-0.5, 0, 0.5], atol=1e-12)


def test_axes_are_in_the_dihedra():
    faults = simulated("reverse", 0.4)[0]
    result = kinematic_axes(faults)
    for lines, sign in ((result.shortening, -1), (result.extension, 1)):
        product = np.sum(lines.vector * _up(faults.plane), axis=1) * np.sum(
            lines.vector * faults.slip, axis=1)
        np.testing.assert_allclose(product, sign * 0.5, atol=1e-9)  # 45° from both
    assert result.values.sum() == pytest.approx(0, abs=1e-12)


def test_mean_axes_of_the_example():
    """The example has a strike-slip stress, so the strain has similar axes."""
    faults = read_faults(DATA / "faults.csv")
    result = kinematic_axes(faults)
    assert angle_between(result.axes[0], Line(30, 0)) < 10
    assert angle_between(result.axes[2], Line(120, 0)) < 10
    assert "strain, not stress" in str(result)


def test_plots():
    faults = read_faults(DATA / "faults.csv")
    net = Stereonet()
    assert str(net.kinematic_axes(faults)) == str(kinematic_axes(faults))
    labels = net.ax.get_legend_handles_labels()[1]
    assert [label.split(" (")[0] for label in labels] == ["Shortening", "Extension"]
    net = Stereonet("equal_angle", "upper")
    net.stress_margins(stress_inversion(faults, margins=True))
    assert len(net.ax.get_legend_handles_labels()[1]) == 2
    net.ax.figure.canvas.draw()
    plt.close("all")


@pytest.mark.parametrize("hemisphere", ["lower", "upper"])
def test_draws_are_inside_the_net(hemisphere):
    """Also those of horizontal axes, where some of the vectors point up."""
    result = stress_inversion(read_faults(DATA / "faults.csv"), margins=True)
    assert (result.sigma3_draws[:, 2] < 0).any()
    net = Stereonet(hemisphere=hemisphere)
    net.stress_margins(result)
    points = [np.column_stack(line.get_data()) for line in net.ax.lines
              if len(line.get_xdata()) == 1900]
    assert len(points) == 2
    for one, axis in zip(points, (result.sigma1, result.sigma3)):
        assert np.hypot(*one.T).max() < 1 + 1e-9
        place = np.array(project(axis, hemisphere=hemisphere))
        distance = np.minimum(np.hypot(*(one - place).T), np.hypot(*(one + place).T))
        assert distance.max() < 0.12  # near the axis, or at the opposite edge
    plt.close("all")


def test_closer_than_the_dihedra():
    """With 30 faults and errors of 8°, the axes of the inversion are closer on average."""
    errors = []
    for seed in range(40):
        faults, s1, s3 = simulated("normal", 0.5, n=30, seed=seed)
        faults = noisy(faults, 8, seed)
        errors.append([max(angle_between(r.sigma1, s1), angle_between(r.sigma3, s3))
                       for r in (stress_inversion(faults), right_dihedra(faults))])
    inversion, dihedra = np.mean(errors, axis=0)
    assert inversion < dihedra
