import pytest

from pyfabric import Line, Plane, parse_line, parse_plane, to_compass


@pytest.mark.parametrize(
    "text, expected",
    [
        ("120/30", "120/30"), ("005/7", "005/07"), ("120 / 30", "120/30"), ("120;30", "120/30"),
        ("120,5/30,5", "120.5/30.5"), ("120°/30°", "120/30"),
        ("N30E/30SE", "120/30"), ("n30e/30se", "120/30"), ("N30E 30SE", "120/30"),
        ("N30E/30NW", "300/30"), ("N30W/45NE", "060/45"), ("N30W/45SW", "240/45"),
        ("S30W/30SE", "120/30"), ("S30E/45NE", "060/45"), ("030/30SE", "120/30"),
        ("N-S/60E", "090/60"), ("NS/60W", "270/60"), ("E-W/45N", "000/45"), ("EW/45S", "180/45"),
        ("N45E/20SE", "135/20"), ("N80E/20S", "170/20"), ("N30E/90", "120/90"),
    ],
)
def test_plane(text, expected):
    assert str(parse_plane(text)) == expected


@pytest.mark.parametrize(
    "text",
    ["", "abc", "120", "120/95", "400/30", "N30E/30", "N30E/30NE", "N30E/30SW", "N-S/30N",
     "N95E/30SE", "-10/30", "120/-30", "1/2/3"],
)
def test_invalid_plane(text):
    with pytest.raises(ValueError):
        parse_plane(text)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("210/25", "210/25"),
        ("S30W/25", "210/25"),
        ("N30W/5", "330/05"),
        ("030/25S", "210/25"),
        ("030/25/N", "030/25"),
        ("N30E/25SW", "210/25"),
        ("N-S/10S", "180/10"),
    ],
)
def test_line(text, expected):
    assert str(parse_line(text)) == expected


@pytest.mark.parametrize("text", ["210/25SE", "090/25S", "N-S/10", "210/91", ""])
def test_invalid_line(text):
    with pytest.raises(ValueError):
        parse_line(text)


def test_gon():
    assert str(parse_plane("100/50", unit="gon")) == "090/45"
    assert str(parse_plane("N50E/50SE", unit="gon")) == "135/45"
    assert str(parse_line("300/10", unit="gon")) == "270/09"
    with pytest.raises(ValueError):
        parse_plane("100/50", unit="rad")


@pytest.mark.parametrize(
    "plane, expected",
    [("120/30", "N30E/30SE"), ("300/30", "N30E/30NW"), ("060/45", "N30W/45NE"),
     ("240/45", "N30W/45SW"), ("090/60", "N-S/60E"), ("180/45", "E-W/45S"), ("120/90", "N30E/90")],
)
def test_plane_to_compass(plane, expected):
    assert to_compass(parse_plane(plane)) == expected


def test_compass_round_trip():
    for azimuth in range(360):
        plane, line = Plane(azimuth, 35), Line(azimuth, 35)
        assert str(parse_plane(to_compass(plane))) == str(plane)
        assert str(parse_line(to_compass(line))) == str(line)
    assert to_compass(Line([210, 330], [25, 5])) == ["S30W/25", "N30W/5"]
