"""Check that the synthetic data recover the known answers."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

DATA = Path(__file__).parents[1] / "data"
sys.path.insert(0, str(DATA))

from generate_data import (  # noqa: E402
    ANSWERS,
    THICKNESS,
    STEREONET,
    MAP,
    fold_picture,
    generate,
    lineament_ends,
    lineament_picture,
    map_picture,
    map_points,
    stereonet_picture,
    to_vector,
)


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
    is_text = values.dtype.kind == "U"
    table = pd.read_csv(DATA / f"{name}.csv", dtype=str if is_text else None)
    assert ",".join(table.columns) == header
    if is_text:
        assert table.to_numpy().tolist() == values.tolist()
        return
    np.testing.assert_allclose(table.to_numpy(), values, atol=0.0501)


def test_outcrops():
    t, a = pd.read_csv(DATA / "outcrops.csv"), ANSWERS["outcrops"]
    assert len(t) == 50 and t.groupby("outcrop").lithology.nunique().eq(1).all()
    for rock, rows in t.groupby("lithology"):
        expected = to_vector(a[rock][0] + 180, 90 - a[rock][1])
        poles = vectors(rows.dip_direction + 180, 90 - rows.dip)
        assert len(rows) == 25 and axial_angle(eigenvectors(poles)[-1], expected) < 4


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


def test_horizons():
    from pyfabric import dip_isogons, read_boundaries

    a = ANSWERS["horizons"]
    points = list(read_boundaries(DATA / "horizons.csv").values())
    assert len(points) == len(a["classes"]) + 1
    for upper, lower, name, thickness in zip(points, points[1:], a["classes"], a["thickness"]):
        isogons = dip_isogons(upper, lower)
        for side in ("left", "right"):
            dips, ratios = isogons.limb(side)
            assert len(dips) >= 6
            np.testing.assert_allclose(
                ratios, THICKNESS[name](np.radians(dips)), atol=0.02)
        assert isogons.thickness[isogons.dips == 0] == pytest.approx(thickness, abs=0.3)


def test_strained_objects():
    from pyfabric import (
        FryDiagram,
        outline_centres,
        projection_strain,
        read_centres,
        read_ellipses,
        read_outlines,
        rf_phi,
    )

    result = rf_phi(*read_ellipses(DATA / "ellipses.csv"))
    assert result.strain_ratio == pytest.approx(2, abs=0.2)
    assert result.mean_angle == pytest.approx(30, abs=6)
    assert result.is_symmetric
    outlines = read_outlines(DATA / "outlines.csv")
    assert len(outlines) == 60
    result = projection_strain(outlines)
    assert result.ratio == pytest.approx(2, abs=0.2)
    assert result.angle == pytest.approx(30, abs=6)
    assert len(outline_centres(outlines)[1]) == 60
    points, radii = read_centres(DATA / "centres.csv", radii=True)
    a = np.radians(30)
    offsets = FryDiagram(points, radii).offsets @ [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    # Circles that almost touch: 1.05 / 0.5**0.5 before the strain.
    distance = np.hypot(offsets[:, 0] / 2**0.5, offsets[:, 1] * 2**0.5)
    assert distance.min() == pytest.approx(1.05 * 2**0.5, rel=0.02)


def test_markers_and_ellipsoids():
    from pyfabric import WellmanDiagram, ellipsoid_shape, read_ellipsoids, read_markers

    points = WellmanDiagram(*read_markers(DATA / "markers.csv")).points
    # Conic through the points: a x² + b x y + c y² = 1.
    x, y = points.T
    a, b, c = np.linalg.lstsq(np.column_stack([x**2, x * y, y**2]), np.ones(len(x)), rcond=None)[0]
    values, vectors_ = np.linalg.eigh([[a, b / 2], [b / 2, c]])
    assert (values[1] / values[0]) ** 0.5 == pytest.approx(2, abs=0.15)
    angle = np.degrees(np.arctan2(vectors_[1, 0], vectors_[0, 0]))
    assert (angle - 30 + 90) % 180 - 90 == pytest.approx(0, abs=4)
    shape = ellipsoid_shape(read_ellipsoids(DATA / "ellipsoids.csv"))
    assert np.exp(np.log(shape.xy).mean()) == pytest.approx(1.5, abs=0.1)
    assert np.exp(np.log(shape.yz).mean()) == pytest.approx(2, abs=0.13)


def test_veins():
    from pyfabric import Line, angle_between, read_veins, talbot

    a = ANSWERS["veins"]
    veins, extended = read_veins(DATA / "veins.csv")
    assert (len(veins), extended.sum()) == (120, 22)
    result = talbot(veins, extended, "extension", 50, 30)
    assert (result.xy, result.yz) == pytest.approx((a["xy"], a["yz"]), abs=0.1)
    assert angle_between(result.axes[0], Line(*a["x"])) < 8
    assert angle_between(result.axes[1], Line(*a["y"])) < 8


def test_stations():
    t, a = pd.read_csv(DATA / "stations.csv"), ANSWERS["stations"]
    planes, lines = t[t.type == "plane"], t[t.type == "line"]
    poles = vectors(planes.azimuth + 180, 90 - planes.inclination)
    assert axial_angle(eigenvectors(poles)[0], to_vector(*a["axis"])) < 5
    measured = vectors(lines.azimuth, lines.inclination)
    assert axial_angle(eigenvectors(measured)[-1], to_vector(*a["axis"])) < 5


def test_stereonet_picture():
    """The points of the picture, found by their colour, are the lines of the answer."""
    from pyfabric import Line, angle_between, stereonet_points

    picture = np.rint(plt.imread(DATA / "stereonet.png")[..., 0] * 255)
    assert np.array_equal(picture, stereonet_picture())
    lines = Line(*zip(*STEREONET["lines"]))
    west, east = STEREONET["west"], STEREONET["east"]
    y, x = np.nonzero(picture < 128)
    centre, radius = (west[0] + east[0]) / 2, (east[0] - west[0]) / 2
    distance = np.hypot(x - centre, y - west[1])
    inside = (distance > 10) & (distance < radius - 3)
    found = stereonet_points(np.column_stack([x, y])[inside], west, east)
    for line in lines:
        near = angle_between(found, line) < 1.2
        assert near.sum() >= 20
    assert all(angle_between(lines, line).min() < 2.5 for line in found)


def test_lineament_picture():
    """The lineaments are dark along their whole length, and end where they should."""
    picture = np.rint(plt.imread(DATA / "lineaments.png")[..., 0] * 255)
    # The colour map can change a grey level by 1.
    assert abs(picture - lineament_picture()).max() <= 1
    for first, second in lineament_ends():
        along = (second - first) / np.hypot(*(second - first))
        columns, rows = np.rint(np.linspace(first, second, 50)).astype(int).T
        assert picture[rows, columns].max() <= 31
        for x, y in (first - 5 * along, second + 5 * along):
            assert picture[round(y), round(x)] > 100


def test_fold_picture():
    picture = np.rint(plt.imread(DATA / "fold.png")[..., 0] * 255)
    assert np.array_equal(picture, fold_picture())


def test_map_pictures():
    """The numbered points are planes of stations.csv, also on the mirrored back side."""
    stations = generate()["stations"][1]
    for name, back in (("map", False), ("map_back", True)):
        picture = np.rint(plt.imread(DATA / f"{name}.png")[..., 0] * 255)
        assert np.array_equal(picture, map_picture(stations, back))
        for x, y in map_points(stations):
            x = MAP["size"][0] - 1 - x if back else x
            assert picture[round(y), round(x)] == 0
    planes = pd.read_csv(DATA / "map_planes.csv")
    table = pd.read_csv(DATA / "stations.csv").iloc[list(MAP["rows"])]
    assert (table.type == "plane").all()
    assert np.array_equal(planes, table[["azimuth", "inclination"]])
