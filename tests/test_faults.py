"""Faults, also compared with the original routines of Fabric8.

The tests called "wrong" record errors of Fabric8 that pyfabric does not repeat.
They are explained in docs/fabric8_errors.en-US.md.
"""

import warnings
from pathlib import Path

import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import (
    DataError,
    Fault,
    Line,
    MohrDiagram,
    Plane,
    Stereonet,
    angle_between,
    pitch,
    read_faults,
    resolved_stress,
    right_dihedra,
    stress_axes,
    stress_on_plane,
    stress_ratio,
    theoretical_striations,
    write_data,
)
from pyfabric.faults import METHODS, compression_count

DATA = Path(__file__).parents[1] / "data"
REGIMES = {
    "normal": ((0, 90), (120, 0)),
    "reverse": ((60, 0), (0, 90)),
    "strike-slip": ((30, 0), (120, 0)),
}


def random_planes(rng, n, whole=False):
    planes = Plane.from_vector(rng.normal(size=(n, 3)))
    if whole:
        return Plane(np.round(planes.dip_direction), np.clip(np.round(planes.dip), 5, 85))
    return planes


def simulated(regime, ratio, n=60, seed=0, whole=False):
    s1, s3 = (Line(*x) for x in REGIMES[regime])
    rng = np.random.default_rng(seed)
    planes = random_planes(rng, 4 * n, whole)
    planes = planes[np.flatnonzero(resolved_stress(planes, s1, s3, ratio)[1] > 0.15)[:n]]
    return theoretical_striations(planes, s1, s3, ratio), s1, s3


def as_fabric8(faults):
    """Whole degrees, without the horizontal striations, where the sign is lost."""
    keep = np.round(faults.striation.plunge) > 0
    planes = np.round(np.column_stack([faults.plane.dip_direction, faults.plane.dip]))[keep]
    lines = np.round(np.column_stack([faults.striation.trend, faults.signed_plunge]))[keep]
    return [tuple(map(int, p)) for p in planes], [(int(a) % 360, int(f)) for a, f in lines]


# Data


def test_movement_of_the_hanging_wall():
    normal = Fault(Plane(90, 60), Line(90, 60), "normal")
    np.testing.assert_allclose(normal.slip, Line(90, 60).vector, atol=1e-9)
    reverse = Fault(Plane(90, 60), Line(90, 60), "reverse")
    np.testing.assert_allclose(reverse.slip, -Line(90, 60).vector, atol=1e-9)
    # Horizontal striation: towards the trend (normal) or away from it (reverse).
    horizontal = Fault(Plane(90, 90), Line(0, 0), "reverse")
    np.testing.assert_allclose(horizontal.slip, [-1, 0, 0], atol=1e-9)
    assert str(normal) == "090/60, 090/60 normal"


def test_striation_moved_to_the_plane():
    fault = Fault(Plane(120, 60), Line(110, 50), "normal")
    assert angle_between(fault.plane, fault.striation) == pytest.approx(0, abs=1e-6)
    assert fault.correction == pytest.approx(
        angle_between(Plane(120, 60), Line(110, 50)), abs=1e-6)
    with pytest.warns(UserWarning, match="more than 20 degrees"):
        Fault(Plane(120, 60), Line(300, 0), "normal")
    with pytest.raises(ValueError, match="perpendicular"):
        Fault(Plane(120, 60), Line(300, 30), "normal")


def test_movement_kept_when_the_plunge_changes_side():
    fault = Fault.from_signed(70, 37, 165, -2)
    assert fault.sense == 1 and fault.striation.trend == pytest.approx(343, abs=2)
    assert fault.slip @ Line(165, 2).vector > 0.99


def test_signed_notation():
    faults = Fault.from_signed([90, 90, 90], [60, 60, 90], [90, 90, 0], [60, -60, -0.0])
    assert faults.sense.tolist() == [1, -1, -1]
    assert faults.signed_plunge.tolist() == pytest.approx([60, -60, 0])
    assert len(faults) == 3 and faults[1].sense == -1 and len(faults[:2]) == 2


@pytest.mark.parametrize("sense", ["left", 0, None, ["normal", "up"]])
def test_invalid_sense(sense):
    planes = Plane([90, 90], [60, 60])
    with pytest.raises(ValueError, match="sense must be"):
        Fault(planes, Line([90, 90], [60, 60]), sense)


def test_read_and_write(tmp_path):
    signed, named = tmp_path / "a.csv", tmp_path / "b.csv"
    signed.write_text("dip_direction,dip,trend,plunge\n90,60,90,-60\n90,60,90,60\n90,90,0,-0\n")
    faults = read_faults(signed)
    assert faults.sense.tolist() == [-1, 1, -1]
    for path in (named, tmp_path / "b.xlsx"):
        write_data(path, faults)
        again = read_faults(path)
        np.testing.assert_allclose(again.slip, faults.slip, atol=1e-6)
    portuguese = tmp_path / "c.csv"
    portuguese.write_text("Sentido de mergulho;Mergulho;Sentido de caimento;Caimento;Sentido\n"
                          "90;60,5;90;60,5;Inversa\n")
    assert read_faults(portuguese).sense.tolist() == [1]


@pytest.mark.parametrize("row, message", [
    ("90,60,90,-60,normal", "cannot be negative"), ("90,60,90,60,up", "sense must be"),
    ("90,60,90,60,", "missing value"),
])
def test_invalid_rows(tmp_path, row, message):
    path = tmp_path / "a.csv"
    path.write_text("dip_direction,dip,trend,plunge,sense\n" + row)
    with pytest.raises(DataError, match=message):
        read_faults(path)


def test_correction_matches_fabric8():
    rng = np.random.default_rng(3)
    changed = 0
    for _ in range(500):
        plane = (int(rng.integers(0, 360)), int(rng.integers(10, 86)))
        turn = rng.uniform(0, 180)
        line = theoretical = Line.from_vector(
            np.cos(np.radians(turn)) * Line((plane[0] + 90) % 360, 0).vector
            + np.sin(np.radians(turn)) * Line(*plane).vector + rng.normal(0, 0.05, 3))
        plunge = max(1, round(float(theoretical.plunge))) * int(rng.choice([-1, 1]))
        given = (round(float(line.trend)) % 360, plunge)
        ours, (a, f) = Fault.from_signed(*plane, *given), fabric8.korrdaten(plane, given)
        assert angle_between(ours.striation, Line(a, abs(f))) < 1.5
        # Wrong: when the line changes side, Fabric8 keeps the sign and reverses the movement.
        reversed_ = f != 0 and Line(a, abs(f)).vector * -np.sign(f) @ ours.slip < 0
        assert not reversed_ or abs(f) <= 6
        changed += reversed_
    assert changed > 0


# Dihedra


@pytest.mark.parametrize("regime", REGIMES)
def test_dihedra_match_fabric8(regime):
    faults, s1, s3 = simulated(regime, 0.5, 40)
    planes, lines = as_fabric8(faults)
    # The same whole-degree data, moved to the plane by neither.
    rng = np.random.default_rng(1)
    points = Line.from_vector(rng.normal(size=(300, 3)))
    points = Line(np.round(points.trend), np.round(points.plunge))
    ours = compression_count(Fault.from_signed(*zip(*planes), *zip(*lines)), points.vector)
    theirs = np.array(fabric8.al2(planes, lines, list(zip(points.trend, points.plunge))))
    assert np.abs(ours - theirs).max() <= 2 and np.mean(ours != theirs) < 0.2
    result = right_dihedra(faults)
    assert compression_count(faults, s1.vector) == 40 and compression_count(faults, s3.vector) == 0
    assert result.maximum >= 38 and result.minimum <= 2
    assert angle_between(result.sigma1, s1) < 12 and angle_between(result.sigma3, s3) < 12


def test_dihedra_of_one_fault():
    """The centres of the areas are the P and T axes, at 45 degrees to the plane."""
    result = right_dihedra(Fault(Plane(90, 45), Line(90, 45), "normal"))
    assert angle_between(result.sigma1, Line(0, 90)) < 1
    assert angle_between(result.sigma3, Line(90, 0)) < 1
    assert result.n == 1 and "1 faults" in str(result)


def test_wrong_dihedra_levels():
    levels = fabric8.dihedra_levels(0, 40, 40)
    assert np.round(np.array(levels) / 40 * 100).tolist() == [2, 27, 51, 75, 99]


# Theoretical striations and stress


def test_theoretical_striations_match_fabric8():
    rng = np.random.default_rng(2)
    axes = [*REGIMES.values(), ((40, 30), (130, 0))]
    wrong = []
    for i in range(1600):
        s1, s3 = axes[i % 4]
        ratio = rng.uniform(0.05, 1)
        plane = random_planes(rng, 1, whole=True)[0]
        if resolved_stress(plane, Line(*s1), Line(*s3), ratio)[1] < 0.15:
            continue
        ours = theoretical_striations(plane, Line(*s1), Line(*s3), ratio)
        a, f = fabric8.bott((int(plane.dip_direction) % 360, int(plane.dip)), s1, s3, ratio)
        assert angle_between(ours.striation, Line(a, abs(f))) < 5
        if abs(f) > 5 and np.sign(f) != ours.sense:
            wrong.append(plane)
            # Wrong: the sense is lost when sigma 1 is in the fault plane.
            assert angle_between(plane, Line(*s1)) < 1.5
    assert 0 < len(wrong) < 20


def test_known_striations():
    vertical, east = Line(0, 90), Line(90, 0)
    fault = theoretical_striations(Plane(90, 60), vertical, east, 0.3)
    assert fault.sense == -1 and angle_between(fault.striation, Line(90, 60)) < 1e-6
    fault = theoretical_striations(Plane(90, 30), east, vertical, 0.3)
    assert fault.sense == 1 and angle_between(fault.striation, Line(90, 30)) < 1e-6
    # Uniaxial stress (R = 0): the slip is towards the projection of sigma 1.
    plane = Plane(70, 50)
    slip = theoretical_striations(plane, Line(20, 10), Line(110, 0), 0).slip
    n, s1 = plane.vector, Line(20, 10).vector
    assert abs(np.cross(n, s1) @ slip) < 1e-9
    with pytest.raises(ValueError, match="no shear stress"):
        theoretical_striations(Plane(90, 0), vertical, east, 0.3)


def test_resolved_stress():
    normal, shear = resolved_stress(Plane(90, 60), Line(0, 90), Line(90, 0), 0.5)
    assert (normal, shear) == pytest.approx(stress_on_plane(1, 0, 60))
    ratios = resolved_stress(Plane([10, 10], [40, 40]), Line(0, 90), Line(90, 0), [0, 1])[0]
    assert ratios[1] > ratios[0]


def test_stress_axes():
    axes = stress_axes(Line(40, 30), Line(130, 3))
    vectors = axes.vector
    np.testing.assert_allclose(np.abs(vectors @ vectors.T), np.eye(3), atol=1e-9)
    assert angle_between(axes[0], Line(40, 30)) < 1e-6
    with pytest.warns(UserWarning, match="sigma 3 was moved"):
        stress_axes(Line(0, 0), Line(70, 0))
    with pytest.raises(ValueError, match="perpendicular"):
        stress_axes(Line(0, 0), Line(20, 0))


# Stress ratio


@pytest.mark.parametrize("method", ["iteration", "direct"])
@pytest.mark.parametrize("regime", REGIMES)
def test_ratio_recovered(regime, method):
    for ratio in (0.1, 0.35, 0.5, 0.8, 1):
        result = stress_ratio(*simulated(regime, ratio), method)
        assert result.ratio == pytest.approx(ratio, abs=1e-6)
        assert result.fluctuation < 0.01 and result.sense_agrees.all()


@pytest.mark.parametrize("ratio", [0, 0.2, 0.4, 0.5, 0.7, 1])
def test_ratio_from_eigenvalues(ratio):
    """Compared with the interpolation of Fabric8, which exchanges the eigenvalues
    by their values, and not by the directions of their axes."""
    ours, theirs = [], []
    for regime in REGIMES:
        for seed in range(40):
            faults, s1, s3 = simulated(regime, ratio, seed=seed)
            result = stress_ratio(faults, s1, s3, "eigenvalues")
            ours.append(abs(result.ratio - ratio))
            table = result.eigenvalues
            theirs.append(abs(fabric8.eigenvalue_ratio(table[-1], table[:-1], ratio) - ratio))
    ours, theirs = np.array(ours), np.array(theirs)
    assert ours.max() < 0.02
    # The same result in most of the data sets.
    if ratio != 0.5:
        assert np.mean(theirs < 0.02) > 0.75
    if ratio == 0.2:
        assert theirs.max() > 0.15  # wrong


def test_opposite_sense():
    faults, s1, s3 = simulated("normal", 0.5)
    other = Fault(faults.plane, faults.striation, -faults.sense)
    result = stress_ratio(other, s1, s3)
    assert not result.sense_agrees.any() and "60 of 60 faults moved against" in str(result)
    assert result.ratio == 0.5 and result.fluctuation < 0.01


def test_wrong_ratios_in_fabric8():
    """Perfect striations, in whole degrees: iteration and direct method."""
    iterated, near, total = [], 0, 0
    for i, regime in enumerate(REGIMES):
        faults, s1, s3 = simulated(regime, 0.8, seed=i, whole=True)
        planes, lines = as_fabric8(faults)
        measured = Fault.from_signed(*zip(*planes), *zip(*lines))
        ours = stress_ratio(measured, s1, s3)
        assert ours.ratio == pytest.approx(0.8, abs=0.03) and ours.fluctuation < 1.5
        iterated.append(fabric8.iteration(planes, lines, *REGIMES[regime]))
        for r, _, _ in fabric8.direct(planes, lines, *REGIMES[regime]):
            near += abs(r - 0.8) < 0.05
        total += len(planes)
    assert max(abs(r - 0.8) for r, _ in iterated) > 0.1
    assert min(fluctuation for _, fluctuation in iterated) > 5
    assert near / total < 0.35


def test_direct_formula_matches_fabric8_where_the_pitch_is_right():
    """With poles, and the correct pitch, the formula of Bott gives the same ratio."""
    faults, s1, s3 = simulated("normal", 0.6, 200, whole=True)
    planes, lines = as_fabric8(faults)
    poles = [((a + 180) % 360, 90 - f) for a, f in planes]
    turned = zip(fabric8.sigrot((0, 90), (120, 0), poles),
                 fabric8.sigrot((0, 90), (120, 0), [(a, abs(f)) for a, f in lines]))
    right = [abs(fabric8.measured_angle(p, s) - fabric8.bott_angle(p, 0.6)) % 180
             for p, s in turned]
    right = np.minimum(right, 180 - np.array(right)) <= 3
    # Wrong: the pitch is only right for some of the directions.
    assert 0.2 < right.mean() < 0.8


def test_wrong_slip_lines():
    def error(s1, s3, number):
        rng = np.random.default_rng(4)
        errors = []
        for _ in range(number):
            pole = (int(rng.integers(0, 360)), int(rng.integers(5, 85)))
            (a, f), line = fabric8.glvert(pole, s1, s3, 0.4)
            plane = Plane((a + 180) % 360, 90 - f)
            if resolved_stress(plane, Line(*s1), Line(*s3), 0.4)[1] > 0.15:
                ours = theoretical_striations(plane, Line(*s1), Line(*s3), 0.4)
                errors.append(angle_between(ours.striation, Line(*line)))
        return np.median(errors)

    assert error((30, 0), (120, 0), 100) < 1.5
    assert error((60, 0), (0, 90), 100) > 15
    assert error((30, 0), (300, 0), 100) > 15  # the same axis as 120/0


# Mohr diagram and plots


def test_stress_on_plane():
    assert stress_on_plane(100, 20, 0) == pytest.approx((100, 0))
    assert stress_on_plane(100, 20, 45) == pytest.approx((60, 40))
    assert stress_on_plane(100, 20, -30) == pytest.approx((80, -34.641), abs=1e-3)
    assert stress_on_plane(0, -20, 90) == pytest.approx((-20, 0))
    with pytest.raises(ValueError, match="decreasing"):
        stress_on_plane(20, 100, 30)


def test_mohr_diagrams(tmp_path):
    mohr = MohrDiagram(100, -20)
    assert mohr.angle(0) == pytest.approx((100, 0))
    mohr.save(tmp_path / "mohr.png")
    faults, s1, s3 = simulated("normal", 0.3)
    normal, shear = resolved_stress(faults.plane, s1, s3, 0.3)
    mohr = MohrDiagram(1, 0.3, 0)
    mohr.points(normal, shear)
    # Every plane is between the three circles.
    for high, low, outside in ((1, 0, False), (1, 0.3, True), (0.3, 0, True)):
        distance = np.hypot(normal - (high + low) / 2, shear) - (high - low) / 2
        assert np.all(distance > -1e-9) if outside else np.all(distance < 1e-9)
    for stresses, message in (((1,), "two or three"), ((1, 1), "equal"), ((0, 1), "decreasing")):
        with pytest.raises(ValueError, match=message):
            MohrDiagram(*stresses)
    with pytest.raises(ValueError, match="two stresses"):
        mohr.angle(30)
    plt.close("all")


@pytest.mark.parametrize("hemisphere", ["lower", "upper"])
def test_arrows(hemisphere):
    def arrow(method, fault):
        net = Stereonet(hemisphere=hemisphere)
        getattr(net, method)(fault)
        note = [t for t in net.ax.texts if hasattr(t, "arrow_patch") and t.arrow_patch][0]
        plt.close("all")
        return np.subtract(note.xy, note.xyann)

    normal = Fault(Plane(90, 60), Line(90, 60), "normal")
    reverse = Fault(Plane(90, 60), Line(90, 60), "reverse")
    for method in ("faults", "hoeppener"):
        assert arrow(method, normal)[0] > 0.05 and arrow(method, reverse)[0] < -0.05
        assert abs(arrow(method, normal)[1]) < 1e-9


def test_fault_plots(tmp_path):
    faults = read_faults(DATA / "faults.csv")
    for projection in ("equal_area", "equal_angle"):
        net = Stereonet(projection)
        net.faults(faults, label="Faults")
        net.hoeppener(faults, color="red")
        net.slip_lines(Line(30, 0), Line(120, 0), 0.4)
        net.stress_axes(Line(30, 0), Line(120, 0))
        net.legend()
        net.save(tmp_path / f"{projection}.png")
    net.faults(faults[0], arrows=0)
    with pytest.raises(ValueError, match="equal-area"):
        net.dihedra(faults)
    for method in METHODS:
        stress_ratio(faults, Line(30, 0), Line(120, 0), method).plot().figure.savefig(
            tmp_path / f"{method}.png")
    plt.close("all")


@pytest.mark.parametrize("n", [1, 2, 7, 40])
@pytest.mark.parametrize("options", [{}, {"style": "lines"}, {"smooth": True}])
def test_dihedra_plots(tmp_path, n, options):
    faults = read_faults(DATA / "faults.csv")[:n]
    net = Stereonet()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        net.dihedra(faults, **options)
        net.legend()
        net.save(tmp_path / "net.png")
    plt.close("all")


def test_example_faults():
    faults = read_faults(DATA / "faults.csv")
    s1, s3 = Line(30, 0), Line(120, 0)
    result = right_dihedra(faults)
    assert angle_between(result.sigma1, s1) < 10 and angle_between(result.sigma3, s3) < 10
    for method in METHODS:
        assert stress_ratio(faults, s1, s3, method).ratio == pytest.approx(0.4, abs=0.1)
    assert stress_ratio(faults, s1, s3).fluctuation < 6


def test_values_in_windows_checks():
    """Values of docs/windows_checks, to compare with the original program one day."""
    faults = read_faults(DATA.parent / "docs" / "windows_checks_faults.csv")
    planes, lines = as_fabric8(faults)
    s1, s3 = REGIMES["normal"]
    ratio, fluctuation = fabric8.iteration(planes, lines, s1, s3)
    assert (ratio, round(fluctuation, 1)) == (0.92, 15.6)
    used = [r for r, _, _ in fabric8.direct(planes, lines, s1, s3)]
    assert len(used) == 3 and round(np.mean(used), 2) == 0.83
    for method in METHODS:
        assert round(stress_ratio(faults, Line(*s1), Line(*s3), method).ratio, 2) == 0.80
    # Eigenvalues, with the first estimate of Fabric8 above 0.5.
    poles = fabric8.sigrot(s1, s3, [((a + 180) % 360, 90 - f) for a, f in planes])

    def eigenvalues(data):
        return fabric8.eigenwerte([(a, abs(f)) for a, f in data], False)[0]

    table = [eigenvalues([fabric8.maxscher(p, i / 10) for p in poles]) for i in range(11)]
    assert fabric8.eigenvalue_ratio(eigenvalues(lines), table, 0.79) == 1
    result = right_dihedra(faults)
    assert (result.maximum, result.minimum) == (12, 0)
    assert fabric8.korrdaten((70, 37), (165, -2)) == (342, -1)
    corrected = Fault.from_signed(70, 37, 165, -2)
    assert round(float(corrected.signed_plunge)) == 2
