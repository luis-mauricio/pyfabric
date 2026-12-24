from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from significance_limits import simulate

from pyfabric import (
    Line,
    OrientationCylindricityDiagram,
    SignificanceDiagram,
    VollmerDiagram,
    WoodcockDiagram,
    fabric_indices,
    mean_orientation,
    principal_axes,
    read_planes,
    significance,
)
from pyfabric.fabric_shape import significance_limits

DATA = Path(__file__).parents[1] / "data"
FOLIATION = read_planes(DATA / "foliation.csv")
FOLD = read_planes(DATA / "fold.csv")


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_known_indices():
    r = fabric_indices((0.7, 0.1, 0.2))  # any order
    assert (r.girdle_ratio, r.cluster_ratio) == pytest.approx((np.log(2), np.log(3.5)))
    assert r.shape == pytest.approx(np.log(3.5) / np.log(2))
    assert r.strength == pytest.approx(np.log(7))
    assert (r.point, r.girdle, r.random) == pytest.approx((0.5, 0.2, 0.3))


def test_example_data_match_apsg():
    """K calculated with APSG 2.1.1."""
    assert fabric_indices(FOLIATION).shape == pytest.approx(6.5817, abs=1e-3)
    assert fabric_indices(principal_axes(FOLD)).shape == pytest.approx(0.0192, abs=1e-3)


@pytest.mark.parametrize("values, message", [
    ((0, 0.3, 0.7), "more decimal places"),
    ((0.1, 0.2, 0.3), "sum"),
    ((0.5, 0.5), "three eigenvalues"),
])
def test_wrong_eigenvalues(values, message):
    with pytest.raises(ValueError, match=message):
        fabric_indices(values)


@pytest.mark.parametrize("n, samples, tolerance", [(8, 40_000, 0.06), (50, 40_000, 0.03),
                                                   (70, 20_000, 0.03), (300, 5_000, 0.02)])
def test_limits_match_simulation(n, samples, tolerance):
    """Also between the sizes of the table, with other random numbers."""
    np.testing.assert_allclose(
        significance_limits(n), simulate(n, samples, seed=1), rtol=tolerance)


def test_limits_match_publication():
    """Limits of 95% from Woodcock and Naylor, quoted in a paper on till fabrics.

    N = 50: S1 0.46 and S3 0.22, which have only two decimal places.
    """
    assert significance_limits(50)[1] == pytest.approx(0.46 / 0.22, abs=0.07)


def test_significance():
    assert significance(FOLIATION).confidence == 99
    assert significance(((0.25, 0.34, 0.41), 10)).confidence == 0
    assert significance(((0.2, 0.386, 0.414), 50)).confidence == 90
    rng = np.random.default_rng(5)
    found = [significance(Line.from_vector(rng.normal(size=(30, 3)))).confidence
             for _ in range(1000)]
    assert np.mean(np.array(found) >= 95) == pytest.approx(0.05, abs=0.02)


def test_significance_needs_five_data():
    with pytest.raises(ValueError, match="at least 5"):
        significance(Line([10, 20, 30, 40], [5, 5, 5, 5]))
    with pytest.raises(ValueError, match="number of data"):
        significance((0.1, 0.2, 0.7))


def test_diagram_positions():
    samples = {"Foliation": FOLIATION, "Fold": FOLD}
    indices = [fabric_indices(s) for s in samples.values()]
    assert WoodcockDiagram(samples).points == pytest.approx(
        np.array([[i.girdle_ratio, i.cluster_ratio] for i in indices]))
    triangle = VollmerDiagram([(1 / 3, 1 / 3, 1 / 3), (1e-9, 1e-9, 1 - 2e-9)])
    assert triangle.points[0] == pytest.approx([0, 0, 1])
    corners = [np.ravel(triangle._position(p)) for p in triangle.points]
    np.testing.assert_allclose(corners, [[0.5, 0], [0, np.sqrt(3) / 2]], atol=1e-6)
    both = OrientationCylindricityDiagram(FOLIATION).points[0]
    assert both == pytest.approx([principal_axes(FOLIATION).cylindricity,
                                  mean_orientation(FOLIATION).preferred_orientation])
    assert OrientationCylindricityDiagram([(80, 20)]).points[0] == pytest.approx([20, 80])
    assert SignificanceDiagram(((0.1, 0.2, 0.7), 40)).points[0] == pytest.approx([40, 7])


@pytest.mark.parametrize("diagram", [WoodcockDiagram, VollmerDiagram,
                                     OrientationCylindricityDiagram, SignificanceDiagram])
def test_diagrams_can_be_saved(diagram, tmp_path):
    plot = diagram({"Foliation": FOLIATION, "Fold": FOLD}, markersize=5)
    plot.save(tmp_path / "plot.png", dpi=50)
    assert (tmp_path / "plot.png").stat().st_size > 1000
    with pytest.raises(ValueError, match="at least one"):
        diagram([])
