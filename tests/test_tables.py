from pathlib import Path

import pandas as pd
import pytest

from pyfabric import DataError, read_lines, read_planes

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
