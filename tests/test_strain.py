"""Rf/φ, Fry and projection methods: known strains, and comparison with Fabric8."""

import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import FryDiagram, outline_centres, projection_strain, rf_phi
from pyfabric.strain import _SYMMETRY_LIMITS, _initial_angles, _wrap


def stretch(ratio, angle):
    """Strain with the same area: axial ratio, and long axis counterclockwise from x."""
    a = np.radians(angle)
    axes = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return axes @ np.diag([ratio**0.5, ratio**-0.5]) @ axes.T


def ellipses(rng, n, strain, angle, initial=(1.2, 2.5)):
    """Rf and φ of ellipses with any orientation, after a strain."""
    ratios, angles = [], []
    for a, r in zip(rng.uniform(0, 180, n), rng.uniform(*initial, n)):
        long, size, _ = np.linalg.svd(stretch(strain, angle) @ stretch(r, a))
        ratios.append(size[0] / size[1])
        angles.append(np.degrees(np.arctan2(long[1, 0], long[0, 0])))
    return np.array(ratios), np.array(angles)


def outline(ratio, angle, size=60, corners=72, centre=(300, 300)):
    t = np.linspace(0, 2 * np.pi, corners, endpoint=False)
    circle = size * np.column_stack([np.cos(t), np.sin(t)])
    return np.array(centre) + circle @ stretch(ratio, angle).T


def spaced_points(rng, width, height, n=150):
    """Points that are not too close to each other, without strain."""
    points, distance = [], 0.75 * np.sqrt(width * height / n)
    for p in rng.uniform((0, 0), (width, height), (20 * n, 2)):
        if all(np.hypot(*(p - q)) >= distance for q in points):
            points.append(p)
    return np.array(points)


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


# Rf/φ


@pytest.mark.parametrize("angle", (0, 30, 60, -20, -60, -75, 90))
def test_known_strain(angle):
    result = rf_phi(*ellipses(np.random.default_rng(3), 2000, 2.5, angle))
    assert abs(_wrap(result.mean_angle - angle)) < 1.5
    assert result.strain_ratio == pytest.approx(2.5, abs=0.15)
    assert result.harmonic_mean > 2.5
    assert result.is_symmetric


@pytest.mark.parametrize("n, tolerance", ((30, 0.12), (49, 0.12), (60, 0.1)))
def test_strain_is_right_on_average(n, tolerance):
    rng = np.random.default_rng(5)
    results = [rf_phi(*ellipses(rng, n, 2.5, 20)).strain_ratio for _ in range(100)]
    assert np.mean(results) == pytest.approx(2.5, abs=tolerance)


def test_fabric8_strain_is_low_with_few_objects():  # error 52
    rng, theirs, ours = np.random.default_rng(1), [], []
    for _ in range(60):
        rf, phi = ellipses(rng, 30, 4, 20)
        phi = [round(float(p)) for p in _wrap(phi)]
        theirs.append(fabric8.rf_chi2(rf, phi))
        ours.append(rf_phi(rf, phi).strain_ratio)
    assert np.mean(theirs) < 3.6
    assert np.mean(ours) == pytest.approx(4, abs=0.2)


def test_initial_angles_against_fabric8():
    rng = np.random.default_rng(2)
    for ratio, angle, strain in zip(
        rng.uniform(1.1, 6, 200), rng.uniform(-89, 89, 200), rng.uniform(1.1, 5, 200)
    ):
        # Fabric8 measures from the short axis of the strain.
        theirs = fabric8.rf_theta(ratio, angle, strain) + 90
        ours = _initial_angles(np.array([ratio]), np.array([angle + 90]), strain)[0]
        assert abs(_wrap(theirs - ours)) < 1e-4


def test_mean_angle_against_fabric8():  # errors 49 and 50
    rng = np.random.default_rng(4)
    for angle in (-80, -60, -40, -20, 0, 20, 40, 60, 80):
        rf, phi = ellipses(rng, 60, 3, angle)
        phi = [round(float(p)) for p in _wrap(phi)]
        drawn, shown = fabric8.rf_mean(phi)
        ours = rf_phi(rf, phi).mean_angle
        steep = abs(ours) > 45
        assert (abs(drawn - ours) > 20) == steep
        assert (abs(shown - ours) <= 1) == (not steep or ours > 0)


def test_symmetry_in_fabric8():  # errors 50 and 51
    rng, gentle, steep, ours = np.random.default_rng(6), [], [], []
    for _ in range(50):
        for angle, values in ((0, gentle), (60, steep)):
            rf, phi = ellipses(rng, 60, 2.5, angle)
            phi = [round(float(p)) for p in _wrap(phi)]
            values.append(fabric8.rf_symmetry(rf, phi))
            ours.append(rf_phi(rf, phi).symmetry)
    assert np.mean(steep) < 0.3 < 0.73 < np.mean(gentle) < np.mean(ours) - 0.03


def test_symmetry_limits():
    assert rf_phi([3.5] * 29, range(29)).symmetry_limit == 0.5
    assert rf_phi([3.5] * 30, range(30)).symmetry_limit == 0.63
    assert rf_phi([3.5] * 80, range(80), level=10).symmetry_limit == 0.77
    assert rf_phi([1.5] * 151, range(-75, 76)).symmetry_limit == 0.82
    assert all(a <= b for level in _SYMMETRY_LIMITS.values() for row in level
               for a, b in zip(row, row[1:]))


def test_symmetry_equal_to_the_limit():  # error 90
    ratios, angles = [3] * 10 + [2] * 10, [5] * 10 + [10] * 5 + [-25] * 5
    result = rf_phi(ratios, angles)
    assert result.symmetry == result.symmetry_limit == 0.5 == fabric8.rf_symmetry(ratios, angles)
    assert result.is_symmetric and "Symmetry 0.50 ≥ 0.50" in str(result)
    result = rf_phi([5] * 10 + [3] * 10, angles, level=10)
    assert not result.is_symmetric and "Symmetry 0.50 < 0.60" in str(result)


def test_degrees_of_freedom():  # error 91
    # The mean of χ² is close to the degrees of freedom: classes minus 3.
    rng = np.random.default_rng(12)
    for n, freedom in ((40, 1), (100, 7)):
        results = [rf_phi(*ellipses(rng, n, 2, 0)) for _ in range(200)]
        assert {r.degrees_of_freedom for r in results} == {freedom}
        assert freedom - 1.5 < np.mean([r.chi2 for r in results]) < freedom + 0.5


def test_preferred_orientation_is_not_symmetrical():
    rng = np.random.default_rng(8)
    ratios, angles = [], []
    for a in rng.normal(40, 30, 100):  # objects aligned before the strain
        long, size, _ = np.linalg.svd(stretch(2, 0) @ stretch(rng.uniform(1.5, 4), a))
        ratios.append(size[0] / size[1])
        angles.append(np.degrees(np.arctan2(long[1, 0], long[0, 0])))
    assert not rf_phi(ratios, angles).is_symmetric


def test_rf_phi_turns_with_the_data():
    rf, phi = ellipses(np.random.default_rng(9), 80, 2, 0)
    first, second = rf_phi(rf, phi), rf_phi(rf, phi + 77)
    assert (first.strain_ratio, first.symmetry) == (second.strain_ratio, second.symmetry)


def test_rf_phi_plots_and_text():
    result = rf_phi(*ellipses(np.random.default_rng(1), 40, 2, 10))
    assert "Strain ratio Rs" in str(result) and "1 degree of freedom)" in str(result)
    assert result.plot().get_ylim() == (-90, 90)
    result.plot_chi2()


@pytest.mark.parametrize("ratios, angles, message", [
    ([2, 2, 2, 2], [1, 2, 3, 4], "at least 5"),
    ([2] * 5, [1] * 4, "one for each"),
    ([0.5, 2, 2, 2, 2], [1] * 5, "at least 1"),
    ([2, 2, 2, 2, np.nan], [1] * 5, "missing"),
])
def test_rf_phi_errors(ratios, angles, message):
    with pytest.raises(ValueError, match=message):
        rf_phi(ratios, angles)
    with pytest.raises(ValueError, match="level"):
        rf_phi([2] * 5, [1] * 5, level=1)


# Fry


def test_fry_offsets():
    diagram = FryDiagram([(0, 0), (10, 0), (0, 5)])
    assert {tuple(o) for o in diagram.offsets} == {
        (10, 0), (-10, 0), (0, 5), (0, -5), (10, -5), (-10, 5)}


def test_normalised_fry_is_one_for_objects_that_touch():
    diagram = FryDiagram([(0, 0), (3, 4), (20, 0)], radii=[2, 3, 1])
    assert np.hypot(*diagram.offsets.T).min() == pytest.approx(1)


@pytest.mark.parametrize("ratio, angle", ((2, 0), (2, 30), (3, -60)))
def test_empty_area_has_the_shape_of_the_strain(ratio, angle):
    points = spaced_points(np.random.default_rng(1), 1000, 1000, 400)
    offsets = FryDiagram(points @ stretch(ratio, angle).T).offsets
    distance = np.hypot(*(offsets @ np.linalg.inv(stretch(ratio, angle)).T).T)
    assert distance.min() > 0.74 * 50  # nothing inside the ellipse...
    a = np.degrees(np.arctan2(*(offsets @ np.linalg.inv(stretch(ratio, angle)).T).T[::-1])) % 180
    assert all((distance[(a >= d) & (a < d + 30)] < 45).any() for d in range(0, 180, 30))


def test_fabric8_ellipse_is_the_shape_of_the_picture():  # errors 53 and 54
    rng = np.random.default_rng(2)
    wide = spaced_points(rng, 600, 300)
    ratio, angle = fabric8.fry_curve(wide * [1, -1])
    assert ratio > 1.7 and abs(angle) < 10  # no strain at all
    square = spaced_points(rng, 600, 600)
    assert fabric8.fry_curve(square * [1, -1])[0] < 1.3
    far = spaced_points(rng, 900, 900, 500) - 450
    turned = far @ stretch(1, 0) @ np.array([[np.cos(0.5236), np.sin(0.5236)],
                                             [-np.sin(0.5236), np.cos(0.5236)]]).T
    long = far[(turned[:, 0] / 450) ** 2 + (turned[:, 1] / 225) ** 2 < 1]
    expected = np.degrees(np.arctan2(*np.linalg.svd(long - long.mean(0))[2][0][::-1]))
    assert abs(_wrap(fabric8.fry_curve(long * [1, -1])[1] + expected)) < 8  # opposite sign


def test_fry_ellipse_and_errors():
    diagram = FryDiagram([(0, 0), (10, 0), (0, 5)])
    diagram.ellipse(2, 30, 8)
    x, y = diagram.ax.lines[-1].get_data()
    assert np.hypot(x, y).max() == pytest.approx(4)
    assert np.hypot(x, y).min() == pytest.approx(2)
    assert np.degrees(np.arctan2(y[0], x[0])) == pytest.approx(30)
    with pytest.raises(ValueError, match="ratio"):
        diagram.ellipse(0.5, 0, 8)
    with pytest.raises(ValueError, match="same centre"):
        FryDiagram([(0, 0), (0, 0), (1, 1)])
    with pytest.raises(ValueError, match="one for each"):
        FryDiagram([(0, 0), (1, 0), (1, 1)], radii=[1, 2])


# Outlines


def test_centres_and_radii():
    square = [(10, 10), (20, 10), (20, 20), (10, 20)]
    centres, radii = outline_centres([square, square[::-1], outline(3, 20, centre=(50, 80))])
    np.testing.assert_allclose(centres, [(15, 15), (15, 15), (50, 80)], atol=1e-9)
    assert radii[:2] == pytest.approx([5, 5])
    assert radii[2] == pytest.approx(60 / 3**0.5, rel=0.01)
    assert fabric8.polygon_radius(square) == pytest.approx(5 * 2**0.5)  # error 55
    with pytest.raises(ValueError, match="no area"):
        outline_centres([[(0, 0), (1, 1), (2, 2)]])


@pytest.mark.parametrize("ratio, angle", ((2, 0), (2, 30), (1.5, -60), (3, 90)))
def test_projection_of_equal_ellipses(ratio, angle):
    result = projection_strain([outline(ratio, angle)] * 3)
    assert result.ratio == pytest.approx(ratio, rel=0.003)
    assert result.angle == angle


def test_projection_against_fabric8():
    rng = np.random.default_rng(3)
    for _ in range(20):
        shapes = [np.rint(outline(rng.uniform(1, 3), rng.uniform(0, 180), corners=20))
                  for _ in range(8)]
        ratio, angle = fabric8.panozzo([o * [1, -1] + [0, 1000] for o in shapes])
        ours = projection_strain(shapes)
        assert ours.ratio == pytest.approx(ratio)
        assert abs(_wrap(ours.angle - angle)) < 1e-9


def test_projection_of_strained_objects():
    rng = np.random.default_rng(4)
    shapes = [outline(r, a) @ stretch(2, 30).T
              for r, a in zip(rng.uniform(1, 2.5, 500), rng.uniform(0, 180, 500))]
    result = projection_strain(shapes)
    assert result.ratio == pytest.approx(2, abs=0.1)
    assert result.angle == pytest.approx(30, abs=3)
    result.plot()
    result.plot_ellipse()
    assert "500 outlines" in str(result)
