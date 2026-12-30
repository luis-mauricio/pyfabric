from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import (
    Line,
    Plane,
    Stereonet,
    angle_between,
    circular_statistics,
    girdle_axis,
    mean_orientation,
    principal_axes,
    read_directions,
    read_lines,
    read_planes,
    rotate,
)

DATA = Path(__file__).parents[1] / "data"


def test_example_data():
    foliation = mean_orientation(read_planes(DATA / "foliation.csv"))
    assert angle_between(foliation.mean, Plane(120, 30)) < foliation.confidence_cone
    lineation = mean_orientation(read_lines(DATA / "lineation.csv"))
    assert angle_between(lineation.mean, Line(210, 25)) < lineation.confidence_cone
    fold = principal_axes(read_planes(DATA / "fold.csv"))
    assert fold.is_girdle
    assert angle_between(fold.axes[0], Line(40, 20)) < 2
    assert angle_between(fold.girdle, Line(40, 20)) == pytest.approx(90, abs=2)
    assert not principal_axes(read_planes(DATA / "foliation.csv")).is_girdle


def test_known_mean():
    result = mean_orientation(Line([80, 100], [0, 0]))
    assert angle_between(result.mean, Line(90, 0)) == pytest.approx(0, abs=1e-6)
    assert result.resultant == pytest.approx(2 * np.cos(np.radians(10)))


def test_mean_across_the_horizontal():
    """Lines that plunge slightly north and slightly south have a horizontal mean."""
    result = mean_orientation(Line([0, 180, 0, 180], [5, 5, 2, 2]))
    assert angle_between(result.mean, Line(0, 0)) == pytest.approx(0, abs=1e-6)


def test_identical_data():
    result = mean_orientation(Plane([120] * 5, [30] * 5))
    assert np.isinf(result.concentration)
    assert result.confidence_cone == result.spherical_aperture == 0
    assert result.preferred_orientation == pytest.approx(100)
    principal_axes(Plane([120] * 5, [30] * 5))


def test_scattered_data_have_no_cone():
    result = mean_orientation(Line([0, 90, 0], [0, 0, 90]))
    assert np.isnan(result.confidence_cone) and np.isnan(result.spherical_aperture)
    assert "not defined" in str(result)


def test_rotation_moves_the_results():
    planes = read_planes(DATA / "foliation.csv")
    turned = rotate(planes, Line(70, 35), 80)
    a, b = mean_orientation(planes), mean_orientation(turned)
    assert angle_between(rotate(a.mean, Line(70, 35), 80), b.mean) == pytest.approx(0, abs=1e-6)
    assert a.confidence_cone == pytest.approx(b.confidence_cone)
    np.testing.assert_allclose(principal_axes(planes).eigenvalues,
                               principal_axes(turned).eigenvalues)


def test_known_eigenvalues():
    result = principal_axes(Line([0, 90, 0], [0, 0, 90]))
    np.testing.assert_allclose(result.eigenvalues, [1 / 3] * 3)
    girdle = principal_axes(Line(np.arange(0, 180, 10), np.zeros(18)))
    np.testing.assert_allclose(girdle.eigenvalues, [0, 0.5, 0.5], atol=1e-12)
    assert girdle.cylindricity == pytest.approx(100)
    assert girdle.circular_aperture == pytest.approx(180, abs=1e-4)
    assert girdle.axes[0].plunge == pytest.approx(90)


def test_input_errors():
    with pytest.raises(ValueError, match="at least 2"):
        mean_orientation(Plane(120, 30))
    with pytest.raises(TypeError):
        principal_axes([(120, 30)])
    with pytest.raises(ValueError, match="confidence"):
        mean_orientation(Plane([1, 2], [3, 4]), confidence=100)
    for azimuths, lengths in [([], None), ([400], None), ([10], [1, 2]), ([10], [-1]), ([10], [0])]:
        with pytest.raises(ValueError):
            circular_statistics(azimuths, lengths)


def test_circular_statistics():
    polar = circular_statistics([350, 10], polar=True)
    assert min(polar.mean, 360 - polar.mean) == pytest.approx(0, abs=1e-9)
    assert polar.skewness == pytest.approx(0, abs=1e-9)
    assert circular_statistics([100, 120], lengths=[1, 1]).mean == pytest.approx(110)
    # A length of 3 counts as three directions.
    a, b = circular_statistics([10, 50], [3, 1]), circular_statistics([10, 10, 10, 50])
    assert (a.mean, a.skewness, a.kurtosis) == pytest.approx((b.mean, b.skewness, b.kurtosis))
    even = circular_statistics(np.arange(0, 360, 10), polar=True)
    assert np.isnan(even.mean) and even.preferred_orientation == pytest.approx(0, abs=1e-9)
    assert np.isnan(circular_statistics([30, 30]).skewness)
    axes = circular_statistics(np.arange(0, 180, 1))
    assert axes.preferred_orientation == pytest.approx(0, abs=0.1)


def test_read_directions(tmp_path):
    strikes = read_directions(DATA / "fractures.csv")
    assert len(strikes) == 80
    path = tmp_path / "lineaments.csv"
    path.write_text("Direção;Comprimento\n045;1200,5\n360;800\n", encoding="utf-8")
    azimuths, lengths = read_directions(path, lengths=True)
    assert list(azimuths) == [45, 360] and list(lengths) == [1200.5, 800]
    path.write_text("azimuth,length\n100,50\n", encoding="utf-8")
    azimuths, lengths = read_directions(path, lengths=True, unit="gon")
    assert azimuths[0] == 90 and lengths[0] == 50  # the unit does not change the length
    path.write_text("azimuth,length\n10,0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="greater than 0"):
        read_directions(path, lengths=True)


# Checks against theory and publications: see docs/validation.en-US.md.


def test_cylindricity_agrees_with_woodcock():
    for name in ("foliation", "fold"):
        result = principal_axes(read_planes(DATA / f"{name}.csv"))
        low, middle, high = result.eigenvalues
        k = np.log(high / middle) / np.log(middle / low)
        assert result.is_girdle == (k <= 1)
        assert result.cylindricity == pytest.approx(np.degrees(np.arctan(1 / k)) / 0.9)


def test_circular_aperture_is_smaller_than_the_opening():
    for opening, expected in [(60, 49), (90, 74), (120, 100)]:
        t = np.radians(np.linspace(-opening / 2, opening / 2, 2001))
        arc = Line.from_vector(np.column_stack([np.cos(t), np.sin(t), 0 * t]))
        assert principal_axes(arc).circular_aperture == pytest.approx(expected, abs=1)


def test_mean_is_close_to_doubled_angles():
    azimuths = np.random.default_rng(3).normal(120, 10, 40)
    doubled = np.degrees(np.angle(np.exp(2j * np.radians(azimuths)).sum())) / 2 % 180
    assert circular_statistics(azimuths).mean == pytest.approx(doubled, abs=0.2)


def test_universal_stage_published_example():
    """Langway (1958), figure 6: A1 = 60, A2 = 30 W. Which end is zero is a convention."""
    trends = [float(Line.from_universal_stage(60, tilt).trend) for tilt in (30, -30)]
    assert sorted(trends) == [30, 210]
    assert Line.from_universal_stage(60, 30).plunge == 30


# Error margin of the axis of a girdle


def folded_poles(rng, n, spread, noise):
    """Poles around a vertical axis."""
    along = np.radians(rng.uniform(-spread / 2, spread / 2, n))
    off = np.radians(rng.normal(0, noise, n))
    return Plane.from_vector(np.column_stack([
        np.cos(off) * np.cos(along), np.cos(off) * np.sin(along), np.sin(off)]))


def test_margin_of_the_fold_axis():
    fold = read_planes(DATA / "fold.csv")
    result = girdle_axis(fold)
    assert angle_between(result.axis, principal_axes(fold).axes[0]) < 1e-6
    assert angle_between(result.axis, Line(40, 20)) <= result.margin < 5  # made with 040/20
    assert len(result.draws) == 1900 and "too narrow" not in str(result)
    assert str(girdle_axis(fold)) == str(result)
    turned = girdle_axis(rotate(fold, Line(77, 33), 50))
    assert turned.margin == pytest.approx(result.margin, abs=1e-6)


def test_margin_holds_the_real_axis():
    """In about 95% of the samples: here, at least 88% of 100."""
    rng, inside = np.random.default_rng(0), 0
    for _ in range(100):
        result = girdle_axis(folded_poles(rng, 30, 120, 8))
        inside += angle_between(result.axis, Line(0, 90)) <= result.margin
    assert inside >= 88


def test_cases_of_the_margin():
    rng = np.random.default_rng(1)
    assert "too narrow" in str(girdle_axis(folded_poles(rng, 14, 150, 5)))
    exact = girdle_axis(folded_poles(rng, 20, 150, 0))
    assert exact.margin == pytest.approx(0, abs=1e-4)
    with pytest.raises(ValueError, match="at least 5"):
        girdle_axis(folded_poles(rng, 4, 150, 5))
    foliation = read_planes(DATA / "foliation.csv")
    with pytest.raises(ValueError, match="only for girdles"):
        girdle_axis(foliation)
    net = Stereonet()
    net.statistics(read_planes(DATA / "fold.csv"), margin=True)
    assert "Axis 1, 95% of the draws" in net.ax.get_legend_handles_labels()[1]
    with pytest.raises(ValueError, match="only for girdles"):
        net.statistics(foliation, margin=True)
    plt.close("all")
