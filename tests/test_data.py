"""Check that the synthetic data recover the known answers."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

DATA = Path(__file__).parents[1] / "data"
sys.path.insert(0, str(DATA))

from generate_data import ANSWERS, generate, to_vector  # noqa: E402


def vectors(azimuth, inclination):
    return np.array([to_vector(a, i) for a, i in zip(azimuth, inclination)])


def eigenvectors(v):
    """Eigenvectors of the orientation tensor, smallest eigenvalue first."""
    return np.linalg.eigh(v.T @ v)[1].T


def axial_angle(a, b):
    return np.degrees(np.arccos(np.clip(abs(a @ b), 0, 1)))


@pytest.mark.parametrize("name", ANSWERS)
def test_files_match_generator(name):
    header, values = generate()[name]
    table = pd.read_csv(DATA / f"{name}.csv")
    assert ",".join(table.columns) == header
    np.testing.assert_allclose(table.to_numpy(), values, atol=0.0501)


def test_foliation():
    t, a = pd.read_csv(DATA / "foliation.csv"), ANSWERS["foliation"]
    poles = vectors(t.dip_direction + 180, 90 - t.dip)
    expected = to_vector(a["dip_direction"] + 180, 90 - a["dip"])
    assert axial_angle(eigenvectors(poles)[-1], expected) < 4


def test_lineation():
    t, a = pd.read_csv(DATA / "lineation.csv"), ANSWERS["lineation"]
    lines = vectors(t.trend, t.plunge)
    assert axial_angle(eigenvectors(lines)[-1], to_vector(a["trend"], a["plunge"])) < 4


def test_fold():
    t, a = pd.read_csv(DATA / "fold.csv"), ANSWERS["fold"]
    poles = vectors(t.dip_direction + 180, 90 - t.dip)
    assert axial_angle(eigenvectors(poles)[0], to_vector(a["trend"], a["plunge"])) < 3


def test_fractures():
    t, a = pd.read_csv(DATA / "fractures.csv"), ANSWERS["fractures"]
    for i, strike in enumerate(a["strikes"]):
        one_set = t.strike[i * a["n"] : (i + 1) * a["n"]]
        assert abs(one_set.mean() - strike) < 4


def test_joints():
    t, a = pd.read_csv(DATA / "joints.csv"), ANSWERS["joints"]
    poles = vectors(t.dip_direction + 180, 90 - t.dip)
    start = 0
    for (direction, dip), n in zip(a["planes"], a["n"]):
        expected = to_vector(direction + 180, 90 - dip)
        assert axial_angle(eigenvectors(poles[start:start + n])[-1], expected) < 4
        start += n
    assert len(t) == start + a["scattered"]


def test_faults():
    """The striations are in the fault planes, and most faults agree with the stress."""
    t, a = pd.read_csv(DATA / "faults.csv"), ANSWERS["faults"]
    normals = -vectors(t.dip_direction + 180, 90 - t.dip)
    lines = vectors(t.trend, abs(t.plunge))
    assert np.abs(np.sum(normals * lines, axis=1)).max() < 0.01
    slips = lines * -np.sign(t.plunge.to_numpy())[:, None]
    # Compressional dihedra: sigma 1 is on opposite sides of the plane and of its auxiliary.
    first, third = to_vector(*a["sigma1"]), to_vector(*a["sigma3"])
    assert np.mean((normals @ first) * (slips @ first) < 0) > 0.9
    assert np.mean((normals @ third) * (slips @ third) > 0) > 0.9


def test_folds():
    a, table = ANSWERS["quarter_folds"], pd.read_csv(DATA / "quarter_folds.csv")
    hinge = table.x_3 - table.y_3 * np.tan(np.radians(table.vergence))
    np.testing.assert_allclose(hinge, a["width"], atol=0.1)
    upper, lower = (pd.read_csv(DATA / f"fold_{side}.csv") for side in ("upper", "lower"))
    middle = abs(upper.x) < 150  # vertical thickness is constant in a similar fold
    height = np.interp(upper.x, lower.x, lower.y)
    assert np.mean((upper.y - height)[middle]) == pytest.approx(100, abs=1)
