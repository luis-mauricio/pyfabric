"""Read planes and lines from CSV and Excel files."""

import csv
import io
import re
import unicodedata
import warnings
from pathlib import Path

import pandas as pd

from .notation import parse_line, parse_number, parse_plane, to_degrees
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
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    header = text.split("\n", 1)[0]
    separator = next((s for s in (";", "\t") if s in header), ",")
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=separator))
    if not rows:
        raise ValueError(f"{path.name} is empty")
    names, body, problems = rows[0], [], {}
    for number, row in enumerate(rows[1:], start=2):
        if any(cell.strip() for cell in row[len(names):]):
            # Typical cause: 120,5,30,5 in a file that separates columns with commas.
            problems[number] = f"{len(row)} values for {len(names)} columns" + (
                "; if the comma is also the decimal separator, separate the columns with ;"
                if separator == "," else ""
            )
        cells = [cell if cell.strip() else None for cell in row[: len(names)]]
        body.append(cells + [None] * (len(names) - len(cells)))
    return pd.DataFrame(body, columns=names, dtype=object), problems


def _read(path, sheet):
    """Table of text, and a dictionary {row: message} of rows with extra values."""
    path, problems = Path(path), {}
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        table = pd.read_excel(path, sheet_name=sheet, dtype=str)
    elif path.suffix.lower() in (".csv", ".txt", ".tsv"):
        table, problems = _read_csv(path)
    else:
        raise ValueError(f"unsupported file type: {path.name} (use .csv or .xlsx)")
    table.index = range(2, len(table) + 2)  # row numbers as shown in a spreadsheet
    return table.dropna(how="all"), problems


def _find_columns(table):
    found = {}
    for column in table.columns:
        for key, names in _ALIASES.items():
            if _simplify(column) in names:
                if key in found:
                    raise ValueError(f"two columns for {key}: {found[key]!r} and {column!r}")
                found[key] = column
    return found


def _warn_mixed_decimals(name, decimals):
    """decimals: {".": rows, ",": rows} with the rows that use each separator."""
    if decimals["."] and decimals[","]:
        fewer = min((",", "."), key=lambda separator: len(decimals[separator]))
        rows = ", ".join(map(str, decimals[fewer][:20]))
        if len(decimals[fewer]) > 20:
            rows += f" and {len(decimals[fewer]) - 20} more"
        warnings.warn(
            f"{name} uses both the point and the comma as decimal separator. All values "
            f'were read as decimals; check the rows that use "{fewer}": {rows}',
            stacklevel=4,
        )


def _load(path, sheet, on_error, choose_parser):
    if on_error not in ("raise", "skip"):
        raise ValueError('on_error must be "raise" or "skip"')
    table, too_long = _read(path, sheet)
    columns, parse = choose_parser(_find_columns(table), list(table.columns))
    values, problems, decimals = [], [], {".": [], ",": []}
    for row, cells in zip(table.index, table[columns].itertuples(index=False, name=None)):
        try:
            if row in too_long:
                raise ValueError(too_long[row])
            if any(pd.isna(c) or not c.strip() for c in cells):
                raise ValueError("missing value")
            item = parse(*cells)
            values.append((float(item._azimuth), float(item._inclination)))
            for separator, rows in decimals.items():
                if re.search(rf"\d{re.escape(separator)}\d", " ".join(cells)):
                    rows.append(row)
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
    _warn_mixed_decimals(name, decimals)
    return zip(*values)


def read_planes(path, *, sheet=0, right_hand_rule=False, unit="deg", on_error="raise"):
    """Read planes from a CSV or Excel file with one header row.

    Accepted columns:
    - dip_direction and dip
    - strike and dip, where the dip has a side ("30SE") or right_hand_rule=True
    - orientation, with text such as "120/30" or "N30E/30SE"

    Decimals can use a point or a comma. If they use a comma, separate the
    columns of a CSV file with ";". A file that uses both gives a warning.

    unit: "deg" or "gon" (400 in a full circle).
    on_error="raise" stops and lists every invalid row; "skip" ignores those
    rows and shows a warning.
    """

    def number(text):
        return to_degrees(parse_number(text), unit)

    def from_strike(strike, dip):
        has_side = dip.strip()[-1].isalpha()
        if right_hand_rule:
            return Plane.from_strike(number(strike), number(dip))
        if has_side or strike.strip()[0].isalpha():
            return parse_plane(f"{strike}/{dip}", unit)
        if number(dip) in (0, 90):  # both sides give the same plane
            return Plane.from_strike(number(strike), number(dip))
        raise ValueError(
            f"strike {strike} and dip {dip} fit two planes: add the side of the dip "
            "(30SE) or use right_hand_rule=True"
        )

    def choose(found, names):
        if "dip_direction" in found and "dip" in found:
            return [found["dip_direction"], found["dip"]], (
                lambda a, b: Plane(number(a), number(b))
            )
        if "strike" in found and "dip" in found:
            return [found["strike"], found["dip"]], from_strike
        if "text" in found:
            return [found["text"]], lambda text: parse_plane(text, unit)
        raise ValueError(
            f"columns not recognised: {names}. Use dip_direction and dip, strike and dip, "
            "or orientation"
        )

    return Plane(*map(list, _load(path, sheet, on_error, choose)))


def read_lines(path, *, sheet=0, unit="deg", on_error="raise"):
    """Read lines from a CSV or Excel file with one header row.

    Accepted columns: trend and plunge, or orientation with text such as
    "210/25" or "S30W/25". See read_planes for decimals, unit
    and on_error.
    """

    def number(text):
        return to_degrees(parse_number(text), unit)

    def choose(found, names):
        if "trend" in found and "plunge" in found:
            return [found["trend"], found["plunge"]], (
                lambda a, b: Line(number(a), number(b))
            )
        if "text" in found:
            return [found["text"]], lambda text: parse_line(text, unit)
        raise ValueError(
            f"columns not recognised: {names}. Use trend and plunge, or orientation"
        )

    return Line(*map(list, _load(path, sheet, on_error, choose)))
