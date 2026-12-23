"""Read planes and lines from CSV and Excel files."""

import unicodedata
import warnings
from pathlib import Path

import pandas as pd

from .notation import parse_line, parse_number, parse_plane
from .orientation import Line, Plane

# Column names are compared without accents, case, spaces or underscores.
_ALIASES = {
    "dip_direction": {"dipdirection", "dipdir", "sentidodemergulho", "sentidomergulho"},
    "dip": {"dip", "mergulho"},
    "strike": {"strike", "direcao"},
    "trend": {"trend", "sentidodecaimento", "sentidocaimento"},
    "plunge": {"plunge", "caimento"},
    "text": {"orientation", "attitude", "plane", "line", "atitude", "orientacao", "plano", "linha"},
}


class DataError(ValueError):
    """Invalid measurements. `problems` is a list of (row, message)."""

    def __init__(self, file, problems):
        self.problems = problems
        lines = [f"  row {row}: {message}" for row, message in problems[:20]]
        if len(problems) > 20:
            lines.append(f"  ... and {len(problems) - 20} more")
        super().__init__(f"{len(problems)} invalid row(s) in {file}:\n" + "\n".join(lines))


def _simplify(name):
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return "".join(c for c in text.lower() if c.isalnum())


def _read_csv(path):
    raw = path.read_bytes()
    try:
        encoding, text = "utf-8-sig", raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        encoding, text = "cp1252", raw.decode("cp1252")
    header = text.split("\n", 1)[0]
    separator = next((s for s in (";", "\t") if s in header), ",")
    return pd.read_csv(
        path, sep=separator, encoding=encoding, dtype=str, skip_blank_lines=False, index_col=False
    )


def _read(path, sheet):
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        table = pd.read_excel(path, sheet_name=sheet, dtype=str)
    elif path.suffix.lower() in (".csv", ".txt", ".tsv"):
        table = _read_csv(path)
    else:
        raise ValueError(f"unsupported file type: {path.name} (use .csv or .xlsx)")
    table.index = range(2, len(table) + 2)  # row numbers as shown in a spreadsheet
    return table.dropna(how="all")


def _find_columns(table):
    found = {}
    for column in table.columns:
        for key, names in _ALIASES.items():
            if _simplify(column) in names:
                if key in found:
                    raise ValueError(f"two columns for {key}: {found[key]!r} and {column!r}")
                found[key] = column
    return found


def _load(path, sheet, on_error, choose_parser):
    if on_error not in ("raise", "skip"):
        raise ValueError('on_error must be "raise" or "skip"')
    table = _read(path, sheet)
    columns, parse = choose_parser(_find_columns(table), list(table.columns))
    values, problems = [], []
    for row, cells in zip(table.index, table[columns].itertuples(index=False, name=None)):
        try:
            if any(pd.isna(c) or not c.strip() for c in cells):
                raise ValueError("missing value")
            item = parse(*cells)
            values.append((float(item._azimuth), float(item._inclination)))
        except ValueError as error:
            problems.append((row, str(error)))
    name = Path(path).name
    if problems:
        error = DataError(name, problems)
        if on_error == "raise":
            raise error
        warnings.warn(f"skipped {error}", stacklevel=3)
    if not values:
        raise ValueError(f"no measurements in {name}")
    return zip(*values)


def read_planes(path, *, sheet=0, right_hand_rule=False, on_error="raise"):
    """Read planes from a CSV or Excel file with one header row.

    Accepted columns:
    - dip_direction and dip
    - strike and dip, where the dip has a side ("30SE") or right_hand_rule=True
    - orientation, with text such as "120/30" or "N30E/30SE"

    on_error="raise" stops and lists every invalid row; "skip" ignores those
    rows and shows a warning.
    """

    def from_strike(strike, dip):
        has_side = dip.strip()[-1].isalpha()
        if right_hand_rule:
            return Plane.from_strike(parse_number(strike), parse_number(dip))
        if has_side or strike.strip()[0].isalpha():
            return parse_plane(f"{strike}/{dip}")
        if parse_number(dip) in (0, 90):  # both sides give the same plane
            return Plane.from_strike(parse_number(strike), parse_number(dip))
        raise ValueError(
            f"strike {strike} and dip {dip} fit two planes: add the side of the dip "
            "(30SE) or use right_hand_rule=True"
        )

    def choose(found, names):
        if "dip_direction" in found and "dip" in found:
            return [found["dip_direction"], found["dip"]], (
                lambda a, b: Plane(parse_number(a), parse_number(b))
            )
        if "strike" in found and "dip" in found:
            return [found["strike"], found["dip"]], from_strike
        if "text" in found:
            return [found["text"]], parse_plane
        raise ValueError(
            f"columns not recognised: {names}. Use dip_direction and dip, strike and dip, "
            "or orientation"
        )

    return Plane(*map(list, _load(path, sheet, on_error, choose)))


def read_lines(path, *, sheet=0, on_error="raise"):
    """Read lines from a CSV or Excel file with one header row.

    Accepted columns: trend and plunge, or orientation with text such as
    "210/25" or "S30W/25". See read_planes for on_error.
    """

    def choose(found, names):
        if "trend" in found and "plunge" in found:
            return [found["trend"], found["plunge"]], (
                lambda a, b: Line(parse_number(a), parse_number(b))
            )
        if "text" in found:
            return [found["text"]], parse_line
        raise ValueError(
            f"columns not recognised: {names}. Use trend and plunge, or orientation"
        )

    return Line(*map(list, _load(path, sheet, on_error, choose)))
