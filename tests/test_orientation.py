import numpy as np
import pytest

from pyfabric import Line, Plane


@pytest.mark.parametrize(
    "line, vector",
    [((0, 0), (1, 0, 0)), ((90, 0), (0, 1, 0)), ((45, 90), (0, 0, 1)),
     ((180, 30), (-np.sqrt(3) / 2, 0, 0.5))],
)
def test_line_vector(line, vector):
    np.testing.assert_allclose(Line(*line).vector, vector, atol=1e-12)


def test_pole_and_strike():
    plane = Plane(120, 30)
    assert str(plane.pole) == "300/60"
    assert plane.strike == 30
    assert str(Plane.from_strike(30, 30)) == "120/30"
    assert str(Plane.from_strike(300, 30)) == "030/30"


@pytest.mark.parametrize("kind", [Plane, Line])
def test_round_trip(kind):
    rng = np.random.default_rng(1)
    a, i = rng.uniform(0, 360, 500), rng.uniform(0.1, 89.9, 500)
    back = kind.from_vector(kind(a, i).vector)
    np.testing.assert_allclose(back._azimuth, a, atol=1e-9)
    np.testing.assert_allclose(back._inclination, i, atol=1e-9)


@pytest.mark.parametrize("azimuth", range(0, 360, 15))
def test_horizontal_line_and_vertical_plane_keep_direction(azimuth):
    assert str(Line.from_vector(Line(azimuth, 0).vector)) == f"{azimuth:03}/00"
    assert str(Plane.from_vector(Plane(azimuth, 90).vector)) == f"{azimuth:03}/90"


def test_upward_vector_goes_to_lower_hemisphere():
    assert str(Line.from_vector([1, 0, -1])) == "180/45"


def test_display():
    assert repr(Plane(5, 7)) == "Plane 005/07"
    assert str(Line(5.25, 7.5)) == "005.2/07.5"
    assert str(Line(359.99, 10)) == "000/10"
    assert repr(Plane([1, 2], [3, 4])) == "Plane (2 measurements): 001/03, 002/04"


def test_data_set():
    planes = Plane([120, 130], [30, 40])
    assert len(planes) == 2
    assert [str(p) for p in planes] == ["120/30", "130/40"]
    with pytest.raises(ValueError):
        planes.dip[0] = 99


@pytest.mark.parametrize("a, i", [(361, 10), (-1, 10), (10, 91), (10, -1), (np.nan, 10), (10, np.nan)])
def test_invalid(a, i):
    for kind in (Plane, Line):
        with pytest.raises(ValueError):
            kind(a, i)


def test_invalid_in_data_set_says_which():
    with pytest.raises(ValueError, match="95 .measurement 2"):
        Plane([10, 20], [30, 95])


@pytest.mark.parametrize("v", [[0, 0, 0], [np.nan, 0, 1], [1, 2]])
def test_invalid_vector(v):
    with pytest.raises(ValueError):
        Line.from_vector(v)


def test_gon():
    assert str(Plane.from_gon(400 / 3, 100)) == "120/90"
    assert str(Line.from_gon([100, 200], [50, 10])[0]) == "090/45"


@pytest.mark.parametrize(
    "azimuth, tilt, kind, stage, expected",
    [  # worked out by hand from the procedure UTisch of Fabric8 (Einausga.pas)
        (30, 20, "axis", "Leitz", "240/20"),
        (30, -20, "axis", "Leitz", "060/20"),
        (30, 0, "axis", "Leitz", "060/00"),
        (30, 20, "axis", "Zeiss", "150/20"),
        (30, 20, "pole", "Leitz", "330/20"),
        (30, -20, "pole", "Leitz", "150/20"),
        (300, -20, "pole", "Zeiss", "150/20"),
    ],
)
def test_universal_stage(azimuth, tilt, kind, stage, expected):
    assert str(Line.from_universal_stage(azimuth, tilt, kind, stage)) == expected


def test_universal_stage_invalid():
    for arguments in ((30, 91), (30, 20, "plane"), (30, 20, "axis", "other"), (400, 20)):
        with pytest.raises(ValueError):
            Line.from_universal_stage(*arguments)
