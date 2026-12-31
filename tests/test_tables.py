from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pyfabric import (
    DataError,
    Line,
    Plane,
    angle_between,
    read_boundaries,
    read_directions,
    read_lines,
    read_pairs,
    read_planes,
    read_small_circles,
    write_boundaries,
    write_data,
)

DATA = Path(__file__).parents[1] / "data"


def text(data):
    return [str(x) for x in data]


@pytest.fixture
def csv(tmp_path):
    def write(content, encoding="utf-8"):
        path = tmp_path / "data.csv"
        path.write_bytes(content.encode(encoding))
        return path

    return write


def test_example_files():
    assert len(read_planes(DATA / "foliation.csv")) == 50
    assert len(read_lines(DATA / "lineation.csv")) == 50


@pytest.mark.parametrize(
    "content",
    [
        "dip_direction,dip\n120,30\n60,45\n",
        "Dip Direction,DIP\r\n120,30\r\n60,45\r\n",
        "site,dip_dir,dip,note\nA,120,30,x\nB,60,45,\n",
        "dip_direction;dip\n120,0;30,0\n60;45\n",
        "dip_direction\tdip\n120\t30\n60\t45\n",
        "sentido de mergulho;mergulho\n120;30\n60;45\n",
        "strike,dip\nN30E,30SE\nN30W,45NE\n",
        "strike,dip\n030,30SE\n330,45NE\n",
        "orientation\n120/30\nN30W/45NE\n",
        "dip_direction,dip\n120,30\n\n60,45\n\n",
    ],
)
def test_csv_variants(csv, content):
    assert text(read_planes(csv(content))) == ["120/30", "060/45"]


def test_encodings(csv):
    content = "Direção;Mergulho\nN30E;30SE\n"
    for encoding in ("utf-8", "utf-8-sig", "cp1252"):
        assert text(read_planes(csv(content, encoding))) == ["120/30"]


def test_strike_without_side(csv):
    path = csv("strike,dip\n30,30\n")
    with pytest.raises(DataError, match="fit two planes"):
        read_planes(path)
    assert text(read_planes(path, right_hand_rule=True)) == ["120/30"]


def test_vertical_plane_needs_no_side(csv):
    assert text(read_planes(csv("strike,dip\n30,90\nN30E,90\n"))) == ["120/90", "120/90"]


def test_all_errors_are_listed_with_row_numbers(csv):
    path = csv("dip_direction,dip\n120,30\n120,95\n\n,20\nabc,10\n60,45\n")
    with pytest.raises(DataError) as error:
        read_planes(path)
    assert [row for row, _ in error.value.problems] == [3, 5, 6]
    with pytest.warns(UserWarning, match="row 3"):
        assert text(read_planes(path, on_error="skip")) == ["120/30", "060/45"]


def test_excel(tmp_path):
    path = tmp_path / "data.xlsx"
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"dip_direction": [120, None, 60.5, 10], "dip": [30, None, 45, 95]}).to_excel(
            writer, sheet_name="planes", index=False
        )
        pd.DataFrame({"trend": [210], "plunge": [25]}).to_excel(
            writer, sheet_name="lines", index=False
        )
    with pytest.raises(DataError) as error:
        read_planes(path)
    assert [row for row, _ in error.value.problems] == [5]
    with pytest.warns(UserWarning):
        assert text(read_planes(path, on_error="skip")) == ["120/30", "060.5/45"]
    assert text(read_lines(path, sheet="lines")) == ["210/25"]


@pytest.mark.parametrize("content", ["a,b\n1,2\n", "dip_direction,dip\n"])
def test_unusable_file(csv, content):
    with pytest.raises(ValueError):
        read_planes(csv(content))


def test_unsupported_type(tmp_path):
    with pytest.raises(ValueError, match="unsupported"):
        read_planes(tmp_path / "data.pdf")


@pytest.mark.parametrize(
    "content",
    [
        "dip_direction,dip\n120.5,30.5\n",
        "dip_direction;dip\n120,5;30,5\n",
        'dip_direction,dip\n"120,5","30,5"\n',
    ],
)
def test_decimal_separators(csv, content):
    assert text(read_planes(csv(content))) == ["120.5/30.5"]


@pytest.mark.parametrize("row", ["120,5,30,5", "120,5,30", "120,30,5"])
def test_comma_as_decimal_and_column_separator(csv, row):
    """These rows must never be read as other values without an error."""
    path = csv(f"dip_direction,dip\n60,45\n{row}\n")
    with pytest.raises(DataError, match="separate the columns with ;") as error:
        read_planes(path)
    assert [number for number, _ in error.value.problems] == [3]


def test_thousands_separator_is_not_an_angle(csv):
    for value in ("1.120,5", "1,120.5"):
        with pytest.raises(DataError, match="not a number"):
            read_planes(csv(f"dip_direction;dip\n{value};30\n"))


def test_empty_extra_cells_are_ignored(csv):
    assert text(read_planes(csv("dip_direction,dip\n120,30,,\n"))) == ["120/30"]


def test_gon(csv):
    assert text(read_planes(csv("dip_direction,dip\n100,50\n"), unit="gon")) == ["090/45"]
    assert text(read_lines(csv("orientation\n300/10\n"), unit="gon")) == ["270/09"]
    with pytest.raises(DataError):
        read_planes(csv("dip_direction,dip\n350,50\n410,50\n"), unit="gon")


def test_mixed_decimal_separators_give_a_warning(csv):
    path = csv("dip_direction;dip\n120.5;30\n60,5;45\n10.5;20\n90;10\n")
    with pytest.warns(UserWarning, match='use ",": 3$'):
        assert text(read_planes(path)) == ["120.5/30", "060.5/45", "010.5/20", "090/10"]
    with pytest.warns(UserWarning, match='use ",": 2$'):
        assert text(read_planes(csv("dip_direction;dip\n120.5;30,5\n"))) == ["120.5/30.5"]


def test_same_result_with_point_or_comma(csv, recwarn):
    content = (DATA / "foliation.csv").read_text()
    expected = text(read_planes(DATA / "foliation.csv"))
    assert text(read_planes(csv(content.replace(",", ";").replace(".", ",")))) == expected
    assert not recwarn


@pytest.mark.parametrize(
    "content", ["strike,dip,side\n30,30,S\n150,45,N\n", "strike;dip;side\n030;30;SE\n330;45;NE\n"]
)
def test_side_column(csv, content):
    path = csv(content)
    assert text(read_planes(path)) == ["120/30", "060/45"]
    with pytest.raises(ValueError, match="right_hand_rule"):
        read_planes(path, right_hand_rule=True)


def test_missing_side(csv):
    with pytest.raises(DataError) as error:
        read_planes(csv("strike,dip,side\n30,30,S\n30,30,\n30,90,\n"))
    assert [row for row, _ in error.value.problems] == [3]


def test_lines_from_strike_and_side(csv):
    path = csv("strike,plunge,side\n30,25,S\n30,25,N\n120,10,NW\n30,90,\n")
    assert text(read_lines(path)) == ["210/25", "030/25", "300/10", "000/90"]
    with pytest.raises(DataError, match="missing the side"):
        read_lines(csv("strike,plunge\n30,25\n"))
    with pytest.raises(ValueError, match="already has a direction"):
        read_lines(csv("trend,plunge,side\n30,25,S\n"))


def test_side_of_a_plane_is_not_used_for_the_line(csv):
    path = csv("strike,dip,side,trend,plunge\n30,30,SE,40,5\n")
    assert text(read_lines(path)) == ["040/05"]
    assert [text(x) for x in read_pairs(path, "plane_line")] == [["120/30"], ["040/05"]]
    with pytest.raises(ValueError, match="not recognised"):
        read_lines(csv("strike,dip,side,plunge\n30,30,SE,5\n"))


def test_choose_columns(csv):
    path = csv("Site;Az;Inc\nA;120,5;30\nB;60;45\n")
    for columns in ({"dip_direction": "Az", "dip": "inc"}, {"dip_direction": "b", "dip": "C"}):
        assert text(read_planes(path, columns=columns)) == ["120.5/30", "060/45"]
    with pytest.raises(ValueError, match="no column 'D'"):
        read_planes(path, columns={"dip_direction": "B", "dip": "D"})
    with pytest.raises(ValueError, match="unknown measurement"):
        read_planes(path, columns={"azimuth": "Az"})


def test_choose_rows_and_header(csv):
    path = csv("Field book\ndip_direction,dip\n120,30\n60,45\n10,95\n")
    assert text(read_planes(path, header=2, rows=(3, 4))) == ["120/30", "060/45"]
    with pytest.raises(DataError) as error:
        read_planes(path, header=2)
    assert [row for row, _ in error.value.problems] == [5]
    with pytest.raises(ValueError, match="after the header"):
        read_planes(path, header=2, rows=(2, 4))
    with pytest.raises(ValueError, match="only with Excel"):
        read_planes(path, header=None, columns={"dip_direction": "A", "dip": "B"})


def test_excel_without_header(tmp_path):
    path = tmp_path / "data.xlsx"
    table = [[None] * 3, ["x", 120, 30], ["x", 60.5, 45], ["x", 10, 95]]
    pd.DataFrame(table).to_excel(path, header=False, index=False)
    columns = {"dip_direction": "B", "dip": "C"}
    assert text(read_planes(path, columns=columns, header=None, rows=(1, 3))) == [
        "120/30", "060.5/45"
    ]
    with pytest.raises(DataError) as error:
        read_planes(path, columns=columns, header=None)
    assert [row for row, _ in error.value.problems] == [4]
    with pytest.raises(ValueError, match="give the columns"):
        read_planes(path, header=None)


def test_several_files(csv, tmp_path):
    first = csv("dip_direction,dip\n120,30\n")
    second = tmp_path / "second.csv"
    second.write_text("orientation\nN30W/45NE\n")
    assert text(read_planes([first, second])) == ["120/30", "060/45"]
    with pytest.raises(ValueError, match="no files"):
        read_planes([])


def test_pairs(csv):
    path = csv("dip_direction_1,dip_1,dip_direction_2,dip_2\n120,30,270,60\n60,45,10,20\n")
    first, second = read_pairs(path, "planes")
    assert text(first) == ["120/30", "060/45"]
    assert text(second) == ["270/60", "010/20"]
    first, second = read_pairs(csv("line 1;line 2\n210/25;S30W/10\n"), "lines")
    assert text(first) + text(second) == ["210/25", "210/10"]
    planes, angles = read_pairs(csv("dip_direction,dip,pitch\n120,30,150\n"), "plane_pitch")
    assert text(planes) == ["120/30"] and angles.tolist() == [150]


def test_pair_errors(csv):
    path = csv("dip_direction,dip,pitch\n120,30,150\n120,30,\n120,30,190\n")
    with pytest.raises(DataError) as error:
        read_pairs(path, "plane_pitch")
    assert [row for row, _ in error.value.problems] == [3, 4]
    with pytest.warns(UserWarning, match="skipped"):
        planes, angles = read_pairs(path, "plane_pitch", on_error="skip")
    assert len(planes) == len(angles) == 1  # the pairs stay together
    with pytest.raises(ValueError, match="end in _1"):
        read_pairs(path, "planes")
    with pytest.raises(ValueError, match="kind"):
        read_pairs(path, "plane")


def test_pairs_with_chosen_columns(csv):
    path = csv("a,b,c,d\n120,30,270,60\n")
    columns = {"dip_direction_1": "a", "dip_1": "b", "dip_direction_2": "c", "dip_2": "d"}
    first, second = read_pairs(path, "planes", columns=columns)
    assert text(first) + text(second) == ["120/30", "270/60"]


def test_read_small_circles(csv):
    axes, angles = read_small_circles(csv("trend,plunge,angle\n40,20,15\n210,60,40\n"))
    assert text(axes) == ["040/20", "210/60"] and angles.tolist() == [15, 40]
    with pytest.raises(DataError, match="angle must be"):
        read_small_circles(csv("trend,plunge,angle\n40,20,0\n40,20,95\n"))


@pytest.mark.parametrize("name, decimal", [("a.csv", "."), ("a.csv", ","), ("a.xlsx", ".")])
def test_write_and_read_again(tmp_path, name, decimal):
    path = tmp_path / name
    first, second = Plane([120.25, 60], [30, 45.123456]), Plane([270, 10], [60, 20])
    angles = angle_between(first, second)
    write_data(path, first, second, decimal=decimal, angle=angles)
    for original, copy in zip((first, second), read_pairs(path, "planes")):
        assert copy.vector == pytest.approx(original.vector, abs=1e-7)
    header = pd.read_excel(path) if name.endswith("xlsx") else pd.read_csv(
        path, sep=";" if decimal == "," else ",", decimal=decimal)
    assert list(header) == ["dip_direction_1", "dip_1", "dip_direction_2", "dip_2", "angle"]
    assert header["angle"].tolist() == pytest.approx(angles.tolist(), abs=1e-6)


def test_write_errors(tmp_path):
    path = tmp_path / "a.csv"
    write_data(path, Line(210, 25))
    with pytest.raises(FileExistsError):
        write_data(path, Line(30, 5))
    assert text(read_lines(path)) == ["210/25"]
    write_data(path, Line(30, 5), overwrite=True)
    assert text(read_lines(path)) == ["030/05"]
    with pytest.raises(ValueError, match="different lengths"):
        write_data(tmp_path / "b.csv", Line([1, 2], [3, 4]), Plane([1, 2, 3], [1, 2, 3]))
    with pytest.raises(ValueError, match="nothing"):
        write_data(tmp_path / "b.csv")
    with pytest.raises(TypeError):
        write_data(tmp_path / "b.csv", [1, 2])
    with pytest.raises(ValueError, match="unsupported"):
        write_data(tmp_path / "b.pla", Line(1, 2))


def test_strain_tables(tmp_path):
    from pyfabric import read_centres, read_ellipses, read_outlines

    path = tmp_path / "e.csv"
    path.write_text("Rf;ângulo\n2,5;-30\n1,2;150\n", encoding="utf-8")
    ratios, angles = read_ellipses(path)
    assert (ratios.tolist(), angles.tolist()) == ([2.5, 1.2], [-30, 150])
    path.write_text("ratio,phi\n0.5,10\n", encoding="utf-8")
    with pytest.raises(DataError, match="at least 1"):
        read_ellipses(path)
    path.write_text("x,y,radius\n1,-2,3\n4,5,6\n", encoding="utf-8")
    assert read_centres(path).tolist() == [[1, -2], [4, 5]]
    assert read_centres(path, radii=True)[1].tolist() == [3, 6]
    path.write_text("grain,x,y\n7,0,0\n7,1,0\n2,5,5\n7,1,1\n2,6,5\n", encoding="utf-8")
    first, second = read_outlines(path)
    assert first.tolist() == [[0, 0], [1, 0], [1, 1]] and len(second) == 2


def test_one_column_with_decimal_comma(tmp_path):
    path = tmp_path / "azimuths.csv"
    write_data(path, decimal=",", azimuth=[12.5, 100])
    np.testing.assert_allclose(read_directions(path), [12.5, 100])


def test_boundaries_in_one_file(csv):
    found = read_boundaries(csv("Horizonte;X;Y\nb;0;1,5\n10;0;3\nb;1;2\n10;1;4\n"))
    assert {name: points.tolist() for name, points in found.items()} == {
        "b": [[0, 1.5], [1, 2]], "10": [[0, 3], [1, 4]]}
    # Separated by tabs, with z instead of y, and decimals in the names, which are not numbers.
    found = read_boundaries(csv("x\tz\tHorizon\n0\t1.5\tA 1,5\n1\t2.5\tA 1,5\n"))
    assert found["A 1,5"].tolist() == [[0, 1.5], [1, 2.5]]
    found = read_boundaries(csv("a,b,c\nm,0,1\nm,2,3\n"), columns={
        "boundary": "a", "x": "b", "y": "C"})
    assert found["m"].tolist() == [[0, 1], [2, 3]]


def test_boundaries_in_several_files(tmp_path):
    paths = []
    for name, header in (("h2.csv", "x,y"), ("h10.dat", "x,z"), ("more.csv", "layer,x,y")):
        paths.append(tmp_path / name)
        first = "top," if "layer" in header else ""
        paths[-1].write_text(f"{header}\n{first}0,1\n{first}1,2\n")
    assert list(read_boundaries(paths)) == ["h2", "h10", "top"]
    with pytest.raises(ValueError, match="more.csv: another file also has the boundary 'top'"):
        read_boundaries([*paths, paths[-1]])
    with pytest.raises(ValueError, match="no files"):
        read_boundaries([])


@pytest.mark.parametrize("content, message", [
    ("name,x,y\na,0,1\n,1,2\na,2,3\n", "row 3: missing value"),
    ("name,x,y\na,0,1\nb,1,2\n", "'a' has only one point"),
    ("name,layer,x,y\na,b,0,1\n", "two columns for boundary"),
    ("name,x\na,0\n", "columns not recognised")])
def test_wrong_boundaries(csv, content, message):
    with pytest.raises(ValueError, match=message):
        read_boundaries(csv(content))


@pytest.mark.parametrize("name, decimal", [("a.csv", "."), ("a.csv", ","), ("a.xlsx", ".")])
def test_write_boundaries_and_read_again(tmp_path, name, decimal):
    path = tmp_path / name
    original = {"Top; São, 1": np.array([[0, 1.25], [2, 3]]), "2": np.array([[5, 6], [7, -8.5]])}
    write_boundaries(path, original, decimal=decimal)
    copy = read_boundaries(path)
    assert list(copy) == list(original)
    for key, points in original.items():
        np.testing.assert_allclose(copy[key], points)
    with pytest.raises(FileExistsError):
        write_boundaries(path, original)
    with pytest.raises(ValueError, match="nothing"):
        write_boundaries(tmp_path / "b.csv", {})
