import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import (
    DataError,
    FourierDiagram,
    ThicknessDiagram,
    dip_isogons,
    fold_shape,
    read_folds,
    read_profile,
)

THIRDS = np.array([1, 2, 3]) / 3
SHAPES = {
    "chevron": THIRDS,
    "sine": np.sin(THIRDS * np.pi / 2),
    "parabola": 1 - (1 - THIRDS) ** 2,
    "semi-ellipse": np.sqrt(1 - (1 - THIRDS) ** 2),
    "box": np.ones(3),
}


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def arc(radius, height=0, limit=80, n=41):
    a = np.radians(np.linspace(-limit, limit, n))
    return np.column_stack([radius * np.sin(a), radius * np.cos(a) + height])


def parabola(height=0, limit=2.0, n=41):
    x = np.linspace(-limit, limit, n)
    return np.column_stack([x, height - x**2 / 2])


# Fourier coefficients

@pytest.mark.parametrize("seed", range(20))
def test_fourier_agrees_with_fabric8(seed):
    rng = np.random.default_rng(seed)
    x = np.sort(rng.choice(np.arange(20, 400), 3, replace=False))
    y = np.sort(rng.choice(np.arange(20, 400), 3, replace=False))
    points = [(int(a), int(b)) for a, b in zip(x, y)]
    shape = fold_shape(points)
    if fabric8_b1_is_positive(points):
        assert (shape.b1, shape.b3, shape.b5) == pytest.approx(fabric8.fourier(points))


def fabric8_b1_is_positive(points):
    b1, b3, b5 = fabric8.fourier(points)
    x, y = np.array(points, dtype=float).T * np.pi / (2 * points[2][0])
    return np.allclose(b1 * np.sin(x) + b3 * np.sin(3 * x) + b5 * np.sin(5 * x), y)


@pytest.mark.parametrize("name", SHAPES)
def test_formula_for_thirds(name):
    # Solution of the three equations for x = 30, 60 and 90 degrees.
    y1, y2, y3 = SHAPES[name] * np.pi / 2
    shape = fold_shape(np.column_stack([THIRDS, SHAPES[name]]))
    expected = [(y1 + 3**0.5 * y2 + y3) / 3, (2 * y1 - y3) / 3, (y1 - 3**0.5 * y2 + y3) / 3]
    assert [shape.b1, shape.b3, shape.b5] == pytest.approx(expected)


def test_shapes_follow_the_lines_of_the_diagram():
    ratios = [fold_shape(np.column_stack([THIRDS, y])).ratio for y in SHAPES.values()]
    assert ratios == sorted(ratios)
    lines = FourierDiagram._SHAPES
    for ratio, letter in zip(ratios, ("F", "", "D", "C", "A")):
        assert ratio == pytest.approx(lines[letter][0] / lines[letter][1], abs=0.01)


def test_size_position_and_direction_do_not_change_the_shape():
    points = np.column_stack([THIRDS, SHAPES["parabola"]])
    first = fold_shape(points)
    for other in (fold_shape(points * 50 + 7, inflection=(7, 7)), fold_shape(points * [-1, 1]),
                  fold_shape(points * [1, -1])):
        assert (other.b1, other.b3, other.b5) == pytest.approx((first.b1, first.b3, first.b5))


def test_negative_heights_keep_the_shape():
    down = [(1000, -1000), (2000, -2000), (3000, -3000)]
    assert fabric8.fourier(down)[1] == pytest.approx(0.1745, abs=1e-4)
    assert fold_shape(down).b3 == pytest.approx(-0.1745, abs=1e-4)


def test_vergence():  # error 47
    upright = np.column_stack([THIRDS, SHAPES["sine"]]) * 1000
    leaning = upright + np.column_stack([upright[:, 1] * np.tan(np.radians(20)), np.zeros(3)])
    expected = fold_shape(upright)
    assert fold_shape(leaning, vergence=20).b1 == pytest.approx(expected.b1)
    assert fold_shape(leaning * [-1, 1], vergence=-20).b1 == pytest.approx(expected.b1)
    assert fabric8.fourier(leaning, -20)[0] == pytest.approx(expected.b1)
    assert fabric8.fourier(leaning, 20)[0] < 0.7 * expected.b1


@pytest.mark.parametrize("points, options, message", [
    ([(1, 1), (2, 2)], {}, "at least 3"),
    ([(1, 1), (2, 2), (3, 3), (4, 4)], {}, "three points"),
    ([(2, 1), (1, 2), (3, 3)], {}, "in order"),
    ([(1, 1), (1, 2), (3, 3)], {}, "in order"),
    ([(-1, 1), (2, 2), (3, 3)], {}, "in order"),
    ([(1, 0), (2, 0), (3, 0)], {}, "no fold"),
    ([(1, 1), (2, 2), (3, np.nan)], {}, "missing"),
    ([(1, 1), (2, 2), (3, 3)], {"vergence": 90}, "vergence"),
])
def test_invalid_quarter_folds(points, options, message):
    with pytest.raises(ValueError, match=message):
        fold_shape(points, **options)


def test_fourier_diagram(tmp_path):
    shapes = {name: fold_shape(np.column_stack([THIRDS, y])) for name, y in SHAPES.items()}
    diagram = FourierDiagram(shapes)
    assert diagram.points[0] == pytest.approx([shapes["chevron"].b3, shapes["chevron"].b1])
    assert diagram.ax.get_ylim() == (15, 0)
    diagram.save(tmp_path / "fourier.png")
    tall = FourierDiagram(fold_shape(np.column_stack([THIRDS, 20 * THIRDS])))
    assert tall.ax.get_ylim()[0] > tall.points[0, 1]
    with pytest.raises(TypeError, match="fold_shape"):
        FourierDiagram([1.0])


# Thickness and isogons

def test_parallel_fold():
    isogons = dip_isogons(arc(3), arc(2))
    assert list(isogons.dips) == list(range(-80, 81, 10))
    assert isogons.ratios == pytest.approx(np.ones(17), abs=1e-3)
    a = np.radians(isogons.dips)
    assert isogons.upper == pytest.approx(3 * np.column_stack([np.sin(a), np.cos(a)]), abs=5e-3)


def test_similar_fold():
    isogons = dip_isogons(parabola(1), parabola(0))
    assert isogons.ratios == pytest.approx(np.cos(np.radians(isogons.dips)), abs=1e-3)
    assert isogons.lengths == pytest.approx(np.ones(len(isogons.dips)), abs=1e-3)


def test_fabric8_does_not_separate_similar_from_parallel():  # error 45
    dips = np.arange(0, 81, 10)
    a = np.radians(dips)
    outer, inner = (r * np.column_stack([np.sin(a), np.cos(a)]) for r in (300, 200))
    top = np.column_stack([100 * np.tan(a), -50 * np.tan(a) ** 2])
    parallel = fabric8.isogon_ratios(outer, inner)
    similar = fabric8.isogon_ratios(top, top - [0, 100])
    assert parallel == pytest.approx([1] * 8)
    assert similar == pytest.approx([1] * 8)


def test_class_3_is_below_the_similar_curve():
    isogons = dip_isogons(parabola(1), parabola(0) * [1.3, 0.8])
    dips, ratios = isogons.limb("right")
    assert (ratios[1:] < np.cos(np.radians(dips[1:]))).all()


def test_synform_direction_and_tilt():
    expected = dip_isogons(arc(3), arc(2))
    synform = dip_isogons(arc(2) * [1, -1], arc(3) * [1, -1])
    assert synform.ratios == pytest.approx(expected.ratios, abs=1e-3)
    backwards = dip_isogons(arc(3)[::-1], arc(2))
    assert backwards.thickness == pytest.approx(expected.thickness)
    a = np.radians(25)  # lean to the right
    lean = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    tilted = dip_isogons(parabola(1) @ lean, parabola(0) @ lean, tilt=25)
    upright = dip_isogons(parabola(1), parabola(0))
    assert (parabola(1) @ lean)[20, 0] > 0
    assert tilted.ratios == pytest.approx(upright.ratios)


def test_overturned_limb():
    isogons = dip_isogons(arc(3, limit=120, n=61), arc(2, limit=120, n=61))
    assert isogons.dips.max() == 120
    assert isogons.ratios == pytest.approx(np.ones(25), abs=1e-3)
    assert isogons.limb("right")[0].max() == 90


def test_step_and_straight_limbs():
    assert len(dip_isogons(arc(3), arc(2), step=5).dips) == 33
    x = np.linspace(-3, 3, 61)
    limb = -np.where(np.abs(x) < 1, x**2 / 2, np.abs(x) - 0.5)  # straight, with a dip of 45
    layer = np.column_stack([x, limb])
    isogons = dip_isogons(layer + [0, 1], layer, step=15)
    assert list(isogons.dips) == [-45, -30, -15, 0, 15, 30, 45]
    assert isogons.ratios == pytest.approx(np.cos(np.radians(isogons.dips)), abs=5e-3)


def test_digitising_errors():
    rng = np.random.default_rng(1)
    layer = [parabola(h, n=13) + rng.normal(0, 0.01, (13, 2)) for h in (1, 0)]
    isogons = dip_isogons(*layer)
    assert isogons.ratios == pytest.approx(np.cos(np.radians(isogons.dips)), abs=0.06)


def test_invalid_layers():
    x = np.linspace(0, 4 * np.pi, 80)
    folds = np.column_stack([x, np.sin(x)])
    with pytest.raises(ValueError, match="one hinge"):
        dip_isogons(folds + [0, 1], folds)
    with pytest.raises(ValueError, match="hinge"):
        dip_isogons(arc(3)[25:], arc(2)[25:])
    with pytest.raises(ValueError, match="at least 3"):
        dip_isogons([(0, 0), (1, 1)], arc(2))
    with pytest.raises(ValueError, match="twice"):
        dip_isogons(np.repeat(arc(3), 2, axis=0), arc(2))
    for step in (0, 100):
        with pytest.raises(ValueError, match="step"):
            dip_isogons(arc(3), arc(2), step=step)
    with pytest.raises(ValueError, match="side"):
        dip_isogons(arc(3), arc(2)).limb("up")


def test_thickness_diagram(tmp_path):
    diagram = ThicknessDiagram()
    diagram.add([10, 20, 30], [0.98, None, 0.85], label="Layer 1")
    line = diagram.ax.lines[-1]
    assert list(line.get_xdata()) == [0, 10, 30]
    assert list(line.get_ydata()) == [1, 0.98, 0.85]
    diagram.add(*dip_isogons(arc(3), arc(2)).limb("left"), label="Layer 2")
    diagram.add([10], [2.0])
    assert diagram.ax.get_ylim()[1] > 2
    diagram.save(tmp_path / "thickness.png")
    dip_isogons(arc(3), arc(2)).plot()
    for dips, ratios, message in (([10], [1, 2], "one for each"), ([95], [1], "between 0"),
                                  ([10], [0], "greater than 0"), ([10], [None], "no thick")):
        with pytest.raises(ValueError, match=message):
            diagram.add(dips, ratios)


# Files

def test_read_profile_and_folds(tmp_path):
    path = tmp_path / "profile.csv"
    path.write_text("x;y\n-1,5;0\n0;2,25\n1,5;0\n", encoding="utf-8")
    assert read_profile(path) == pytest.approx(np.array([[-1.5, 0], [0, 2.25], [1.5, 0]]))
    path = tmp_path / "folds.csv"
    path.write_text("x_1,y_1,x_2,y_2,x_3,y_3,vergence\n10,10,20,20,30,30,0\n"
                    "10,10,20,20,30,30,-10\n", encoding="utf-8")
    first, second = read_folds(path)
    assert first == fold_shape([(10, 10), (20, 20), (30, 30)])
    assert second == fold_shape([(10, 10), (20, 20), (30, 30)], vergence=-10)
    path.write_text("x1,y1,x2,y2,x3,y3\n10,10,20,20,30,30\n", encoding="utf-8")
    assert read_folds(path) == [first]
    path.write_text("x1,y1,x2,y2,x3,y3\n20,10,10,20,30,30\n", encoding="utf-8")
    with pytest.raises(ValueError, match="fold 1.*in order"):
        read_folds(path)
    path.write_text("x1,y1,x2,y2,x3,y3\na,10,10,20,30,30\n", encoding="utf-8")
    with pytest.raises(DataError, match="row 2"):
        read_folds(path)


@pytest.mark.parametrize("kind", ["similar", "parallel"])
def test_isogons_of_points_with_errors(kind):
    """The tolerance brings the isogons and the thickness closer to those of the exact fold."""
    rng = np.random.default_rng(1)
    x = np.linspace(-150, 150, 13)
    slope = -120 * np.pi / 300 * np.sin(np.pi * x / 300)
    upper = np.column_stack([x, 120 * np.cos(np.pi * x / 300)])
    down = np.array([[0, -50]]) if kind == "similar" else (
        50 * np.column_stack([slope, -np.ones(13)]) / np.hypot(slope, 1)[:, None])
    errors = {0: [], 2: []}
    for _ in range(40):
        points = [side + rng.normal(0, 2, side.shape) for side in (upper, upper + down)]
        for tolerance, values in errors.items():
            try:
                isogons = dip_isogons(*points, tolerance=tolerance)
            except ValueError:  # more than one hinge
                assert tolerance == 0
                continue
            dips = np.radians(isogons.dips)
            values.extend(isogons.ratios - (np.cos(dips) if kind == "similar" else 1))
    raw, smooth = (np.std(errors[t]) for t in (0, 2))
    assert smooth < 0.7 * raw and smooth < 0.05
    exact = dip_isogons(upper, upper + down, tolerance=1e-6)
    np.testing.assert_allclose(
        exact.ratios, dip_isogons(upper, upper + down).ratios, atol=0.02)
    with pytest.raises(ValueError, match="tolerance"):
        dip_isogons(upper, upper + down, tolerance=-1)


def test_automatic_tolerance():
    """Points with small errors have false hinges: the least smoothing leaves one."""
    x = np.linspace(-90, 90, 121)
    upper = np.column_stack([x, 60 * np.cos(np.radians(x))])
    lower = upper - [0, 20]
    exact = dip_isogons(upper, lower)
    assert dip_isogons(upper, lower, tolerance=None).tolerance == 0
    noise = np.random.default_rng(3).normal(0, 0.1, (2, len(x), 2))
    with pytest.raises(ValueError, match="one hinge"):
        dip_isogons(upper + noise[0], lower + noise[1])
    result = dip_isogons(upper + noise[0], lower + noise[1], tolerance=None)
    assert 0 < result.tolerance < 0.5
    common = np.isin(exact.dips, result.dips) & (np.abs(exact.dips) <= 40)
    np.testing.assert_allclose(result.ratios[np.isin(result.dips, exact.dips[common])],
                               exact.ratios[common], atol=0.05)
    # Two real folds are not joined
    train = np.column_stack([np.linspace(-90, 630, 300), np.zeros(300)])
    train[:, 1] = 60 * np.cos(np.radians(train[:, 0]))
    with pytest.raises(ValueError, match="one hinge"):
        dip_isogons(train, train - [0, 20], tolerance=None)


def test_several_layers_in_one_drawing():
    x = np.linspace(-80, 80, 41)
    top = np.column_stack([x, 50 * np.cos(np.radians(x))])
    a = np.radians(15)
    turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])  # leans to the right
    first = dip_isogons(top @ turn, (top - [0, 20]) @ turn, tilt=15)
    second = dip_isogons((top - [0, 20]) @ turn, (top - [0, 50]) @ turn, tilt=15)
    assert first.tilt == 15
    ax = first.plot(color="red", label="first", dips=False, upright=False)
    second.plot(ax, color="blue", label="second", upright=False)
    assert ax.get_legend_handles_labels()[1] == ["first", "second"]
    assert len(ax.texts) == len(second.dips)
    shared = [line.get_xydata() for line in ax.lines if line.get_color() == "black"]
    np.testing.assert_allclose(shared[1], shared[2])  # base of one and top of the other
    np.testing.assert_allclose(shared[0][[0, -1]], (top @ turn)[[0, -1]], atol=1e-9)
