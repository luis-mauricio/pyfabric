"""Read measurements in CSV, Excel and GIS files, and save them in CSV and Excel."""

import csv
import io
import re
import warnings
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from .faults import Fault
from .folds import fold_shape
from .gis import is_gis, read_layer
from .maps import GEOGRAPHIC, Stations
from .notation import (
    _simplify, parse_coordinate, parse_line, parse_metres, parse_number, parse_plane, to_degrees,
)
from .orientation import Line, Plane

# Column names are compared without accents, case, spaces or underscores.
_ALIASES = {
    "dip_direction": {"dipdirection", "dipdir", "sentidodemergulho", "sentidomergulho"},
    "dip": {"dip", "mergulho"},
    "strike": {"strike", "direcao"},
    "trend": {"trend", "sentidodecaimento", "sentidocaimento"},
    "plunge": {"plunge", "caimento"},
    "side": {"side", "dipside", "lado", "ladodomergulho", "ladodocaimento"},
    "pitch": {"pitch", "rake", "obliquidade"},
    "angle": {"angle", "angulo"},
    "azimuth": {"azimuth", "azimute", "direction", "strike", "direcao", "trend"},
    "length": {"length", "comprimento"},
    "sense": {"sense", "movement", "sentido", "movimento", "sentidodomovimento"},
    "x": {"x"},
    "y": {"y"},
    "boundary": {"boundary", "horizon", "horizonte", "limite", "layer", "camada", "name", "nome"},
    "vergence": {"vergence", "vergencia"},
    "thickness": {"thickness", "espessura"},
    "ratio": {"ratio", "axialratio", "rf", "razao", "razaoaxial"},
    "phi": {"phi", "angle", "angulo"},
    "radius": {"radius", "raio"},
    "object": {"object", "grain", "objeto", "grao"},
    "long": {"long", "longaxis", "x", "longo", "eixolongo", "maior"},
    "middle": {"middle", "middleaxis", "intermediate", "y", "intermediario",
               "eixointermediario", "medio"},
    "short": {"short", "shortaxis", "z", "curto", "eixocurto", "menor"},
    "e1": {"e1"},
    "e2": {"e2"},
    "e3": {"e3"},
    "strain": {"strain", "change", "deformacao", "variacao"},
    "orientation": {"orientation", "attitude", "atitude", "orientacao"},
    "latitude": {"latitude", "lat"},
    "longitude": {"longitude", "long", "lon", "lng"},
    "easting": {"easting", "east", "e", "utme", "x", "este", "leste"},
    "northing": {"northing", "north", "n", "utmn", "y", "norte"},
    "type": {"type", "kind", "tipo"},
    "bearing": {"bearing", "azimuth", "azimute", "dipdirection", "dipdir", "trend",
                "sentidodemergulho", "sentidomergulho", "sentidodecaimento", "sentidocaimento"},
    "inclination": {"inclination", "inclinacao", "dip", "plunge", "mergulho", "caimento"},
}
_COORDINATES = ("latitude", "longitude", "easting", "northing")
_AXES, _ELONGATIONS = ("long", "middle", "short"), ("e1", "e2", "e3")
_TEXT = {Plane: {"plane", "plano"}, Line: {"line", "linha"}}


class DataError(ValueError):
    """Invalid measurements. `problems` is a list of (row, message)."""

    def __init__(self, file, problems):
        self.problems = problems
        lines = [f"  row {row}: {message}" for row, message in problems[:20]]
        if len(problems) > 20:
            lines.append(f"  ... and {len(problems) - 20} more")
        super().__init__(f"{len(problems)} invalid row(s) in {file}:\n" + "\n".join(lines))


def _read_csv(path, header):
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    lines = text.splitlines()
    if not lines:
        raise ValueError(f"{path.name} is empty")
    names = lines[header - 1] if header <= len(lines) else ""
    # With a single column, a comma can only be a decimal comma.
    separator = next((s for s in (";", "\t", ",") if s in names), ";")
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=separator)), separator


def _read(path, sheet, header, rows):
    """Column names, {row: cells} and {row: message} for rows with extra values.

    Rows have the same numbers as in a spreadsheet.
    """
    separator, problems = None, {}
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        table = pd.read_excel(path, sheet_name=sheet, header=None, dtype=str)
        cells = [[None if pd.isna(c) else c for c in row] for row in table.to_numpy(dtype=object)]
    elif is_gis(path):
        if header != 1:
            raise ValueError("a GIS file has the names of its columns: leave out the header")
        layer = read_layer(path, sheet)
        cells = [layer.names, *layer.rows]
    elif path.suffix.lower() in (".csv", ".txt", ".tsv", ".dat"):
        if header is None:
            raise ValueError("header=None works only with Excel files; add a header row to the CSV")
        cells, separator = _read_csv(path, header)
    else:
        raise ValueError(
            f"unsupported file type: {path.name} (use .csv, .xlsx, .geojson, "
            ".gpkg or .shp)")
    if header is not None and header > len(cells):
        raise ValueError(f"{path.name} has no row {header}")
    width = max(map(len, cells), default=0) if separator is None else len(cells[header - 1])
    names = [None] * width if header is None else cells[header - 1]
    first, last = rows or ((header or 0) + 1, len(cells))
    body = {}
    for number, row in enumerate(cells[first - 1 : last], start=first):
        if separator and any(cell.strip() for cell in row[width:]):
            # Typical cause: 120,5,30,5 in a file that separates columns with commas.
            problems[number] = f"{len(row)} values for {width} columns" + (
                "; if the comma is also the decimal separator, separate the columns with ;"
                if separator == "," else ""
            )
        row = [cell if cell and cell.strip() else None for cell in row[:width]]
        if any(row) or number in problems:
            body[number] = row + [None] * (width - len(row))
    return names, body, problems


def _letters(index):
    text = ""
    while index >= 0:
        text, index = chr(65 + index % 26) + text, index // 26 - 1
    return text


def _locate(names, wanted):
    """Position of a column given by its name or by its spreadsheet letter."""
    for same in (lambda n: n == wanted, lambda n: _simplify(n) == _simplify(wanted)):
        found = [i for i, name in enumerate(names) if name is not None and same(name)]
        if len(found) > 1:
            raise ValueError(f"more than one column is named {wanted!r}; use its letter")
        if found:
            return found[0]
    letters = [_letters(i) for i in range(len(names))]
    if str(wanted).upper() in letters:
        return letters.index(str(wanted).upper())
    raise ValueError(f"there is no column {wanted!r}")


def _keys(kind):
    """Columns that a kind of measurement can use."""
    single = ("azimuth", "length", "x", "y", "boundary", "vergence", "strain", *_COORDINATES)
    if kind in single:
        return [kind]
    if kind == "striation":
        return ["trend", "plunge", "sense"]
    if kind == "layer":
        return ["dip", "thickness"]
    if kind == "ellipsoid":
        return [*_AXES, *_ELONGATIONS]
    if kind == "typed":
        return ["type", "bearing", "inclination", "orientation"]
    others = (*single, *_AXES, *_ELONGATIONS, "sense", "thickness", "type", "bearing",
              "inclination")
    return [key for key in _ALIASES if key not in others]


def _find_columns(names, kind, suffix, columns):
    """Position of each known column. suffix: "", "1" or "2"."""
    found = {}
    if columns is not None:
        for key, wanted in columns.items():
            if key in [f"{k}_{suffix}" if suffix else k for k in _keys(kind)]:
                found[key.removesuffix(f"_{suffix}")] = _locate(names, wanted)
        return found
    for i, name in enumerate(names):
        for key in _keys(kind):
            aliases = _ALIASES[key]
            if key == "orientation":
                aliases = aliases | _TEXT.get(kind, set())
            if name is not None and _simplify(name) in {alias + suffix for alias in aliases}:
                if key in found:
                    raise ValueError(f"two columns for {key}: {names[found[key]]!r} and {name!r}")
                found[key] = i
    if kind == "y" and not found:  # sections are often measured as x and z
        same = [i for i, name in enumerate(names)
                if name is not None and _simplify(name) == f"z{suffix}"]
        if len(same) == 1:
            found["y"] = same[0]
    return found


def _plane_parser(found, unit, right_hand_rule):
    def number(text):
        return to_degrees(parse_number(text), unit)

    def from_strike(strike, dip, side=""):
        if right_hand_rule:
            return Plane.from_strike(number(strike), number(dip))
        if side or dip.strip()[-1].isalpha() or strike.strip()[0].isalpha():
            return parse_plane(f"{strike}/{dip}{side}", unit)
        if number(dip) in (0, 90):  # both sides give the same plane
            return Plane.from_strike(number(strike), number(dip))
        raise ValueError(
            f"strike {strike} and dip {dip} fit two planes: add the side of the dip "
            "(30SE) or use right_hand_rule=True"
        )

    if "dip_direction" in found and "dip" in found:
        return ("dip_direction", "dip"), lambda a, b: Plane(number(a), number(b))
    if "strike" in found and "dip" in found:
        if "side" not in found:
            return ("strike", "dip"), from_strike
        if right_hand_rule:
            raise ValueError("right_hand_rule=True cannot be used with a column for the side")
        return ("strike", "dip", "side"), from_strike
    if "orientation" in found:
        return ("orientation",), lambda text: parse_plane(text, unit)
    return None, "dip_direction and dip, strike and dip, or orientation"


def _line_parser(found, unit, right_hand_rule):
    def number(text):
        return to_degrees(parse_number(text), unit)

    def from_strike(strike, plunge, side=""):
        if not side and not plunge.strip()[-1].isalpha():
            if number(plunge) != 90:
                raise ValueError(f"missing the side of the plunge for strike {strike}")
            return Line(0, 90)
        return parse_line(f"{strike}/{plunge}{side}", unit)

    # In a file that also has planes, the strike and the side belong to them.
    planes = "dip" in found
    if "trend" in found and "plunge" in found:
        if "side" in found and not planes:
            raise ValueError("a trend already has a direction: with a side, name the column strike")
        return ("trend", "plunge"), lambda a, b: Line(number(a), number(b))
    if "strike" in found and "plunge" in found and not planes:
        keys = ("strike", "plunge", "side") if "side" in found else ("strike", "plunge")
        return keys, from_strike
    if "orientation" in found:
        return ("orientation",), lambda text: parse_line(text, unit)
    return None, "trend and plunge, strike, plunge and side, or orientation"


_SENSES = {
    "reverse": 1, "r": 1, "inversa": 1, "inverso": 1, "reversa": 1, "i": 1, "1": 1, "+1": 1,
    "+": 1, "normal": -1, "n": -1, "-1": -1, "-": -1,
}


def _striation_parser(found, unit, right_hand_rule):
    """Trend, plunge and sense. Without a column for the sense, the sign of the plunge."""
    def parse(trend, plunge, sense=None):
        plunge = plunge.strip()
        negative = plunge[0] in "-−"
        line = Line(to_degrees(parse_number(trend), unit),
                    to_degrees(parse_number(plunge.lstrip("-−+")), unit))
        if sense is None:
            return float(line.trend), float(line.plunge), -1 if negative else 1
        if negative:
            raise ValueError(f"with a column for the sense, the plunge {plunge} cannot be negative")
        key = sense.strip().lower().removesuffix(".0")
        if key not in _SENSES:
            raise ValueError(f'the sense must be "normal" or "reverse", got {sense!r}')
        return float(line.trend), float(line.plunge), _SENSES[key]

    if "trend" in found and "plunge" in found:
        return ("trend", "plunge", *(["sense"] if "sense" in found else [])), parse
    return None, "trend and plunge, and sense (optional)"


_VEINS = {
    **dict.fromkeys(("extension", "extended", "stretched", "boudin", "boudinaged", "extensao",
                     "estiramento", "estirado", "boudinado", "e", "1"), 1),
    **dict.fromkeys(("shortening", "shortened", "folded", "encurtamento", "encurtado",
                     "dobrado", "s", "0"), 0),
}


def _strain_parser(found, unit, right_hand_rule):
    def parse(text):
        key = _simplify(text.strip().removesuffix(".0"))
        if key not in _VEINS:
            raise ValueError(f'the strain must be "extension" or "shortening", got {text!r}')
        return _VEINS[key]

    return (("strain",), parse) if "strain" in found else (None, "strain")


def _coordinate_parser(key, optional=False):
    def choose(found, unit, right_hand_rule):
        if key in found:
            return (key,), parse_number
        return ((), lambda: 0.0) if optional else (None, key)

    return choose


def _number_parser(key, maximum, zero, is_angle=True):
    def parse(text, unit):
        value = parse_number(text)
        if is_angle:
            value = to_degrees(value, unit)
        if not 0 <= value <= maximum or (value == 0 and not zero):
            limits = f"between 0 and {maximum}" if zero else "greater than 0"
            if not zero and maximum < np.inf:
                limits += f" and at most {maximum}"
            raise ValueError(f"{key} must be {limits}, got {value:g}")
        return value

    def choose(found, unit, right_hand_rule):
        if key in found:
            return (key,), lambda text: parse(text, unit)
        return None, key

    return choose


def _ratio_parser(found, unit, right_hand_rule):
    def parse(text):
        value = parse_number(text)
        if value < 1:
            raise ValueError(f"ratio must be at least 1 (long axis / short axis), got {value:g}")
        return value

    return (("ratio",), parse) if "ratio" in found else (None, "ratio")


def _ellipsoid_parser(found, unit, right_hand_rule):
    def axes(*texts):
        values = [parse_number(text) for text in texts]
        if not values[0] >= values[1] >= values[2] > 0:
            raise ValueError("the axes must be in order, long >= middle >= short, and above 0")
        return values

    def elongations(*texts):
        values = [100 + parse_number(text) for text in texts]
        if not values[0] >= values[1] >= values[2] > 0:
            raise ValueError("the elongations must be in order, e1 >= e2 >= e3, and above -100%")
        return values

    if all(key in found for key in _AXES):
        return _AXES, axes
    if all(key in found for key in _ELONGATIONS):
        return _ELONGATIONS, elongations
    return None, "long, middle and short, or e1, e2 and e3 (in %)"


_TYPES = {
    **dict.fromkeys(("p", "plane", "plano", "s"), Plane),
    **dict.fromkeys(("l", "line", "linear", "lineation", "linha", "lineacao"), Line),
}


def _typed_parser(found, unit, right_hand_rule):
    """1 for a line or 0 for a plane, azimuth and inclination."""
    def kind_of(text):
        if _simplify(text) not in _TYPES:
            raise ValueError(f'the type must be "plane" or "line", got {text!r}')
        return _TYPES[_simplify(text)]

    def result(item):
        return float(isinstance(item, Line)), float(item._azimuth), float(item._inclination)

    def numbers(kind, azimuth, inclination):
        values = (to_degrees(parse_number(text), unit) for text in (azimuth, inclination))
        return result(kind_of(kind)(*values))

    def text(kind, orientation):
        parse = parse_plane if kind_of(kind) is Plane else parse_line
        return result(parse(orientation, unit))

    if "type" in found and "bearing" in found and "inclination" in found:
        return ("type", "bearing", "inclination"), numbers
    if "type" in found and "orientation" in found:
        return ("type", "orientation"), text
    return None, "type, azimuth and inclination, or type and orientation"


def _layer_parser(found, unit, right_hand_rule):
    def parse(dip, thickness):
        dip, thickness = parse_number(dip), parse_number(thickness)
        if not 0 <= dip <= 90:
            raise ValueError(f"dip must be between 0 and 90, got {dip:g}")
        if not thickness > 0:
            raise ValueError(f"thickness must be greater than 0, got {thickness:g}")
        return dip, thickness

    if "dip" in found and "thickness" in found:
        return ("dip", "thickness"), parse
    return None, "dip and thickness"


def _name_parser(found, unit, right_hand_rule):
    if "boundary" in found:
        return ("boundary",), str.strip
    return None, "boundary"


def _place_parser(key):
    def choose(found, unit, right_hand_rule):
        if key not in found:
            return None, key + (
                "" if key in ("latitude", "longitude")
                else ' (or latitude and longitude, without the option system)'
            )
        if key in ("latitude", "longitude"):
            return (key,), lambda text, sector, decimal: parse_coordinate(text, key, sector)
        return (key,), lambda text, sector, decimal: parse_metres(text, decimal)

    return choose


_PARSERS = {
    Plane: _plane_parser,
    Line: _line_parser,
    "striation": _striation_parser,
    "pitch": _number_parser("pitch", 180, zero=True),
    "angle": _number_parser("angle", 90, zero=False),
    "azimuth": _number_parser("azimuth", 360, zero=True),
    "length": _number_parser("length", np.inf, zero=False, is_angle=False),
    "x": _coordinate_parser("x"),
    "y": _coordinate_parser("y"),
    "boundary": _name_parser,
    "vergence": _coordinate_parser("vergence", optional=True),
    "layer": _layer_parser,
    "ratio": _ratio_parser,
    "phi": _coordinate_parser("phi"),
    "radius": _number_parser("radius", np.inf, zero=False, is_angle=False),
    "object": _coordinate_parser("object"),
    "ellipsoid": _ellipsoid_parser,
    "strain": _strain_parser,
    "typed": _typed_parser,
    **{key: _place_parser(key) for key in _COORDINATES},
}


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
            stacklevel=5,
        )


def _check_options(parts, columns, header, rows, on_error):
    if on_error not in ("raise", "skip"):
        raise ValueError('on_error must be "raise" or "skip"')
    if header is not None and header < 1:
        raise ValueError("header is a row number, starting at 1, or None")
    if rows is not None:
        if len(rows) != 2 or not 1 <= rows[0] <= rows[1]:
            raise ValueError("rows must be the first and the last row, such as (5, 40)")
        if header is not None and rows[0] <= header:
            raise ValueError(
                f"rows must start after the header (row {header}); "
                "if an Excel file has no header, use header=None"
            )
    if header is None and columns is None:
        raise ValueError('without a header, give the columns: {"dip_direction": "A", "dip": "B"}')
    if columns is not None:
        valid = [f"{key}_{suffix}" if suffix else key for kind, suffix in parts
                 for key in _keys(kind)]
        for key in columns:
            if key not in valid:
                raise ValueError(f"unknown measurement {key!r} in columns; use one of {valid}")


def _load_file(
    path, parts, columns, sheet, header, rows, right_hand_rule, unit, on_error, places=None,
):
    path = Path(path)
    names, body, too_long = _read(path, sheet, header, rows)
    readers = []
    for kind, suffix in parts:
        found = _find_columns(names, kind, suffix, columns)
        keys, parse = _PARSERS[kind](found, unit, right_hand_rule)
        if keys is None:
            expected = f"{parse}, with names that end in _{suffix}" if suffix else parse
            raise ValueError(
                f"columns not recognised in {path.name}: {names}. Use {expected}; "
                "or choose them with columns"
            )
        if kind in _COORDINATES:
            # The numbers of a GIS file always have a decimal point and a sign.
            parse = partial(parse, **(
                {"sector": None, "decimal": "."} if is_gis(path) else places))
        readers.append(([(key, found[key]) for key in keys], parse))
    values, problems, decimals = [], [], {".": [], ",": []}
    for number, row in body.items():
        try:
            if number in too_long:
                raise ValueError(too_long[number])
            items = []
            for cells, parse in readers:
                if any(row[i] is None for key, i in cells if key != "side"):
                    raise ValueError("missing value")
                items.append(parse(*(row[i] or "" for _, i in cells)))
            values.append(items)
            text = " ".join(row[i] or "" for cells, _ in readers for key, i in cells
                            if key not in ("easting", "northing",  # may have thousands
                                           "boundary"))
            for separator, numbers in decimals.items():
                if re.search(rf"\d{re.escape(separator)}\d", text):
                    numbers.append(number)
        except ValueError as error:
            problems.append((number, str(error)))
    if problems:
        error = DataError(path.name, problems)
        if on_error == "raise":
            raise error
        warnings.warn(f"skipped {error}", stacklevel=4)
    if not values:
        raise ValueError(f"no measurements in {path.name}")
    _warn_mixed_decimals(path.name, decimals)
    return values


def _load(path, parts, *, columns, header, rows, on_error, **options):
    """Measurements of each part, from one file or from a list of files."""
    _check_options(parts, columns, header, rows, on_error)
    paths = [path] if isinstance(path, (str, Path)) else list(path)
    if not paths:
        raise ValueError("no files to read")
    values = []
    for one in paths:
        values += _load_file(
            one, parts, columns=columns, header=header, rows=rows, on_error=on_error, **options
        )
    results = []
    for (kind, _), items in zip(parts, zip(*values)):
        if kind in (Plane, Line):
            results.append(kind(*zip(*((float(i._azimuth), float(i._inclination)) for i in items))))
        else:
            results.append(np.array(items, dtype=object if kind == "boundary" else float))
    return results


def read_planes(
    path, *, columns=None, sheet=0, header=1, rows=None, right_hand_rule=False, unit="deg",
    on_error="raise",
):
    """Read planes from a CSV or Excel file, or from a list of files.

    Accepted columns:
    - dip_direction and dip
    - strike and dip, where the dip has a side ("30SE"), or there is a column
      called side ("SE" or "S"), or right_hand_rule=True
    - orientation, with text such as "120/30" or "N30E/30SE"

    columns: for other names, which column has each measurement, by name or by
        spreadsheet letter: {"dip_direction": "Azimuth", "dip": "D"}.
    sheet: name or position of the Excel sheet (0 is the first).
    header: number of the row with the column names, or None if an Excel file
        does not have one.
    rows: first and last row to read, such as (5, 40).
    unit: "deg" or "gon" (400 in a full circle).
    on_error="raise" stops and lists every invalid row; "skip" ignores those
    rows and shows a warning.

    Decimals can use a point or a comma. If they use a comma, separate the
    columns of a CSV file with ";". A file that uses both gives a warning.
    """
    return _load(
        path, [(Plane, "")], columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=right_hand_rule, unit=unit, on_error=on_error,
    )[0]


def read_lines(
    path, *, columns=None, sheet=0, header=1, rows=None, unit="deg", on_error="raise"
):
    """Read lines from a CSV or Excel file, or from a list of files.

    Accepted columns:
    - trend and plunge
    - strike, plunge and side ("S" or "SW")
    - orientation, with text such as "210/25", "S30W/25" or "030/25S"

    See read_planes for the other options.
    """
    return _load(
        path, [(Line, "")], columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=False, unit=unit, on_error=on_error,
    )[0]


_PAIRS = {
    "planes": [(Plane, "1"), (Plane, "2")],
    "lines": [(Line, "1"), (Line, "2")],
    "plane_line": [(Plane, ""), (Line, "")],
    "plane_pitch": [(Plane, ""), ("pitch", "")],
}


def read_pairs(
    path, kind, *, columns=None, sheet=0, header=1, rows=None, right_hand_rule=False,
    unit="deg", on_error="raise",
):
    """Read two measurements from each row and return two data sets.

    kind:
    - "planes": two planes, in columns such as dip_direction_1, dip_1,
      dip_direction_2 and dip_2
    - "lines": two lines, such as trend_1, plunge_1, trend_2 and plunge_2
    - "plane_line": a plane and a line, such as dip_direction, dip, trend and plunge
    - "plane_pitch": a plane and a pitch, such as dip_direction, dip and pitch;
      the second result is an array of numbers, for line_from_pitch

    See read_planes for the other options.
    """
    if kind not in _PAIRS:
        raise ValueError(f"kind must be one of {tuple(_PAIRS)}, got {kind!r}")
    return tuple(_load(
        path, _PAIRS[kind], columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=right_hand_rule, unit=unit, on_error=on_error,
    ))


def read_faults(
    path, *, columns=None, sheet=0, header=1, rows=None, right_hand_rule=False, unit="deg",
    on_error="raise",
):
    """Read fault planes with striations and return a Fault.

    Each row has a plane, as in read_planes, the trend and the plunge of the
    striation, and the movement of the hanging wall, in one of two forms:
    - a column sense, with "normal" or "reverse"
    - without this column, the sign of the plunge, as in Fabric8: negative for
      normal faults, positive for reverse ones (-0 is also accepted)

    See Fault for horizontal striations, and read_planes for the other options.
    """
    planes, striations = _load(
        path, [(Plane, ""), ("striation", "")], columns=columns, sheet=sheet, header=header,
        rows=rows, right_hand_rule=right_hand_rule, unit=unit, on_error=on_error,
    )
    return Fault(planes, Line(striations[:, 0], striations[:, 1]), striations[:, 2])


def read_small_circles(
    path, *, columns=None, sheet=0, header=1, rows=None, unit="deg", on_error="raise"
):
    """Read small circles: columns trend, plunge and angle (from the axis to the cone).

    Returns the axes and the angles, for Stereonet.small_circle. See read_planes
    for the other options.
    """
    return tuple(_load(
        path, [(Line, ""), ("angle", "")], columns=columns, sheet=sheet, header=header,
        rows=rows, right_hand_rule=False, unit=unit, on_error=on_error,
    ))


def read_directions(
    path, *, lengths=False, columns=None, sheet=0, header=1, rows=None, unit="deg",
    on_error="raise",
):
    """Read horizontal directions: a column azimuth, direction, strike or trend.

    With lengths=True, it also reads the column length and returns two arrays:
    azimuths and lengths. See read_planes for the other options.
    """
    parts = [("azimuth", ""), ("length", "")] if lengths else [("azimuth", "")]
    results = _load(
        path, parts, columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=False, unit=unit, on_error=on_error,
    )
    return tuple(results) if lengths else results[0]


def read_profile(
    path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"
):
    """Read the points of a profile, columns x and y, for dip_isogons.

    See read_planes for the other options.
    """
    return np.column_stack(_load(
        path, [("x", ""), ("y", "")], columns=columns, sheet=sheet, header=header,
        rows=rows, right_hand_rule=False, unit="deg", on_error=on_error,
    ))


def read_boundaries(path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"):
    """Read several boundaries of folded layers. Returns {name: points}, in the order of the file.

    read_boundaries("horizons.csv")  # columns boundary, x and y
    read_boundaries(sorted(Path("section").glob("*.csv")))  # one boundary in each file

    The column of the names can also be called horizon, layer or name. A file without it is
    one boundary, with the name of the file. All of them must have the same origin and scale,
    and be in the order of the layers, so that each boundary is beside the next one.
    See read_planes for the other options.
    """
    paths = [path] if isinstance(path, (str, Path)) else list(path)
    if not paths:
        raise ValueError("no files to read")
    found = {}
    for one in map(Path, paths):
        if columns is None:
            _check_options((), None, header, rows, on_error)
            names, _, _ = _read(one, sheet, header, rows)
            has_names = bool(_find_columns(names, "boundary", "", None))
        else:
            has_names = "boundary" in columns
        parts = [("boundary", "")] * has_names + [("x", ""), ("y", "")]
        *names, x, y = _load(
            one, parts, columns=columns, sheet=sheet, header=header, rows=rows,
            right_hand_rule=False, unit="deg", on_error=on_error,
        )
        points, names = np.column_stack([x, y]), names[0] if names else np.full(len(x), one.stem)
        for name in dict.fromkeys(names):
            if name in found:
                raise ValueError(f"{one.name}: another file also has the boundary {name!r}")
            found[name] = points[names == name]
            if len(found[name]) < 2:
                raise ValueError(f"{one.name}: the boundary {name!r} has only one point. The "
                                 "column of the names must be the same in all its points")
    return found


def write_boundaries(path, boundaries, *, decimal=".", overwrite=False):
    """Save several boundaries, {name: points}, in one file that read_boundaries can read.

    See write_data for the other options.
    """
    if not boundaries:
        raise ValueError("nothing to save")
    x, y = np.vstack([np.asarray(points, dtype=float) for points in boundaries.values()]).T
    names = np.repeat(np.array(list(boundaries), dtype=object),
                      [len(points) for points in boundaries.values()])
    write_data(path, decimal=decimal, overwrite=overwrite, boundary=names, x=x, y=y)


def read_thicknesses(path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"):
    """Read the thickness of a folded layer at each dip, for ThicknessDiagram.

    Columns dip, from 0 at the hinge to 90, and thickness, in any unit. Returns both as
    arrays: divide the thicknesses by the one at the hinge. See read_planes for the other
    options.
    """
    layer, = _load(
        path, [("layer", "")], columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=False, unit="deg", on_error=on_error,
    )
    return layer[:, 0], layer[:, 1]


#: x and y of the three points of a quarter fold, and its vergence.
_FOLD_PARTS = [(kind, suffix) for suffix in "123" for kind in "xy"] + [("vergence", "")]


def read_folds(path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"):
    """Read quarter folds and calculate their shapes: one fold in each row.

    Columns x_1, y_1, x_2, y_2, x_3 and y_3, with the inflection point at (0, 0) and
    the hinge as the third point, and vergence (optional, in degrees). Returns a
    list with the result of fold_shape for each row. See read_planes for the other
    options.
    """
    *points, vergences = _load(
        path, _FOLD_PARTS, columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=False, unit="deg", on_error=on_error,
    )
    points = np.array(points).T.reshape(-1, 3, 2)
    shapes = []
    for i, (three, vergence) in enumerate(zip(points, vergences), start=1):
        try:
            shapes.append(fold_shape(three, vergence=vergence))
        except ValueError as error:
            raise ValueError(f"fold {i}: {error}") from None
    return shapes


def read_veins(
    path, *, columns=None, sheet=0, header=1, rows=None, unit="deg", on_error="raise"
):
    """Read veins that were stretched or shortened, for talbot.

    Each row has the direction of the vein, as in read_lines, and a column strain with
    "extension" or "shortening" (or 1 and 0). Returns the lines and an array with True
    for extension. See read_planes for the other options.
    """
    veins, extended = _load(
        path, [(Line, ""), ("strain", "")], columns=columns, sheet=sheet, header=header,
        rows=rows, right_hand_rule=False, unit=unit, on_error=on_error,
    )
    return veins, extended.astype(bool)


def read_ellipses(path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"):
    """Read elliptical objects, for rf_phi. Returns the ratios and the angles.

    Columns ratio (long axis divided by short axis) and phi or angle (long axis, in
    degrees from the horizontal, counterclockwise). See read_planes for the other
    options.
    """
    return tuple(_load(
        path, [("ratio", ""), ("phi", "")], columns=columns, sheet=sheet, header=header,
        rows=rows, right_hand_rule=False, unit="deg", on_error=on_error,
    ))


def read_centres(
    path, *, radii=False, columns=None, sheet=0, header=1, rows=None, on_error="raise"
):
    """Read the centres of objects, columns x and y, for FryDiagram.

    With radii=True, it also reads the column radius and returns the points and the
    radii. See read_planes for the other options.
    """
    parts = [("x", ""), ("y", "")] + ([("radius", "")] if radii else [])
    x, y, *others = _load(
        path, parts, columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=False, unit="deg", on_error=on_error,
    )
    points = np.column_stack([x, y])
    return (points, others[0]) if radii else points


def read_outlines(path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"):
    """Read outlines, for projection_strain and outline_centres.

    One corner in each row: columns object (the number of the outline), x and y.
    Returns a list with the corners of each outline. See read_planes for the other
    options.
    """
    number, x, y = _load(
        path, [("object", ""), ("x", ""), ("y", "")], columns=columns, sheet=sheet,
        header=header, rows=rows, right_hand_rule=False, unit="deg", on_error=on_error,
    )
    corners = np.column_stack([x, y])
    return [corners[number == one] for one in dict.fromkeys(number)]


def read_markers(path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"):
    """Read pairs of lines that were perpendicular, for WellmanDiagram.

    Columns angle_1 and angle_2, in degrees from the reference line, counterclockwise.
    Returns the two lists of angles. See read_planes for the other options.
    """
    return tuple(_load(
        path, [("phi", "1"), ("phi", "2")], columns=columns, sheet=sheet, header=header,
        rows=rows, right_hand_rule=False, unit="deg", on_error=on_error,
    ))


def read_ellipsoids(path, *, columns=None, sheet=0, header=1, rows=None, on_error="raise"):
    """Read ellipsoids, for ellipsoid_shape, FlinnDiagram and HsuDiagram.

    Columns long, middle and short (or x, y and z); or the elongations e1, e2 and e3,
    in %, which are converted to axes: 40, 20 and -20 become 140, 120 and 80.
    Returns one row for each ellipsoid. See read_planes for the other options.
    """
    return _load(
        path, [("ellipsoid", "")], columns=columns, sheet=sheet, header=header, rows=rows,
        right_hand_rule=False, unit="deg", on_error=on_error,
    )[0]


def _file_system(path, sheet, system):
    """Coordinate system and datum. GIS files tell theirs."""
    paths = [path] if isinstance(path, (str, Path)) else list(path)
    found = {(layer.system, layer.datum) for one in paths if is_gis(one)
             for layer in [read_layer(one, sheet)]}
    if not found:
        return system or GEOGRAPHIC, None
    if len(found) > 1 or not all(map(is_gis, paths)):
        raise ValueError("the files have different coordinate systems: read one at a time")
    own, datum = found.pop()
    if own is None and system is None:
        raise ValueError('the file does not tell its coordinate system: use system="UTM 23K", '
                         "for example")
    if None not in (own, system) and own != system:
        raise ValueError(f"the coordinates of the file are in {own}, not in {system}: leave "
                         "out the option system")
    return own or system, datum


def read_stations(
    path, kind, *, system=None, sector=None, decimal=None, columns=None, sheet=0,
    header=1, rows=None, right_hand_rule=False, unit="deg", on_error="raise",
):
    """Read measurements with coordinates, for StructuralMap.

    kind:
    - "planes" or "lines": orientations as in read_planes or read_lines
    - "both": a column type with "plane" or "line" (or P and L), and the columns azimuth
      and inclination, or orientation. The azimuth of a plane is its dip direction.
      Returns the planes and the lines; one of them is None if there are none.

    Coordinates:
    - latitude and longitude, in decimal degrees or as text: "22°57.125'S",
      "22°57'07.5\"S". Without a letter or a sign, sector ("NE", "NW", "SE" or "SW")
      gives the side; the default is north and east.
    - easting and northing (or x and y), in metres, with the name of the system and its
      zone: system="UTM 23K". decimal ("." or ",") is only needed if a value such as
      345.120 can be read in two ways.

    GeoJSON (.geojson), GeoPackage (.gpkg) and shapefiles (.shp, with the .dbf and .prj
    files) tell their system, and only points are read. For a GeoPackage, sheet is the position or the name of the layer.

    See read_planes for the other options.
    """
    kinds = {"planes": Plane, "lines": Line, "both": "typed"}
    if kind not in kinds:
        raise ValueError(f"kind must be one of {tuple(kinds)}, got {kind!r}")
    if kind == "both" and right_hand_rule:
        raise ValueError('right_hand_rule cannot be used with kind="both"')
    system, datum = _file_system(path, sheet, system)
    names = ("latitude", "longitude") if system == GEOGRAPHIC else ("easting", "northing")
    first, second, data = _load(
        path, [(names[0], ""), (names[1], ""), (kinds[kind], "")], columns=columns, sheet=sheet,
        header=header, rows=rows, right_hand_rule=right_hand_rule, unit=unit,
        on_error=on_error, places={"sector": sector, "decimal": decimal},
    )

    def stations(data, chosen=slice(None)):
        return Stations(data, system=system, datum=datum,
                        **dict(zip(names, (first[chosen], second[chosen]))))

    if kind != "both":
        return stations(data)
    is_line = data[:, 0] == 1
    return tuple(
        stations(cls(data[chosen, 1], data[chosen, 2]), chosen) if chosen.any() else None
        for cls, chosen in ((Plane, ~is_line), (Line, is_line))
    )


def write_data(path, *data, decimal=".", overwrite=False, **values):
    """Save planes, lines and other results to a CSV or Excel file.

    write_data("rotated.csv", planes)
    write_data("results.xlsx", planes1, planes2, lines, angle=angles)

    Each item fills columns such as dip_direction and dip, numbered if there is
    more than one of the same kind. Named values become columns with that name.
    Faults fill dip_direction, dip, trend, plunge and sense, as read_faults expects.
    Numbers are saved with up to 6 decimal places.

    decimal: "." or ",". With a comma, the columns of a CSV file are separated
        by ";", as spreadsheets in Portuguese expect.
    overwrite: True replaces an existing file.
    """
    path = Path(path)
    if path.suffix.lower() not in (".csv", ".xlsx"):
        raise ValueError(f"unsupported file type: {path.name} (use .csv or .xlsx)")
    if decimal not in (".", ","):
        raise ValueError('decimal must be "." or ","')
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists; use overwrite=True to replace it")
    table = {}
    faults = [item for item in data if isinstance(item, Fault)]
    if faults:
        if len(data) > 1:
            raise ValueError("save the faults alone, or with named values")
        data, sense = (faults[0].plane, faults[0].striation), faults[0].sense
        values = {"sense": np.where(sense > 0, "reverse", "normal"), **values}
    kinds = [type(item) for item in data]
    for i, item in enumerate(data):
        if not isinstance(item, (Plane, Line)):
            raise TypeError(f"expected a Plane or Line, got {type(item).__name__}")
        number = f"_{kinds[: i + 1].count(kinds[i])}" if kinds.count(kinds[i]) > 1 else ""
        names = ("dip_direction", "dip") if kinds[i] is Plane else ("trend", "plunge")
        table[names[0] + number], table[names[1] + number] = item._azimuth, item._inclination
    for name in values:
        if name in table:
            raise ValueError(f"two columns with the name {name!r}")
    table = {name: np.asarray(column) for name, column in {**table, **values}.items()}
    if not table:
        raise ValueError("nothing to save")
    lengths = {len(column) for column in table.values() if column.ndim}
    if len(lengths) > 1:
        raise ValueError(f"the columns have different lengths: {sorted(lengths)}")
    size = lengths.pop() if lengths else 1
    frame = pd.DataFrame({n: np.broadcast_to(c, size) for n, c in table.items()}).round(6)
    if path.suffix.lower() == ".xlsx":
        frame.to_excel(path, index=False)
    else:
        separator = ";" if decimal == "," else ","
        frame.to_csv(path, index=False, sep=separator, decimal=decimal, encoding="utf-8-sig")
