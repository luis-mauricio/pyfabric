"""Data sets shown in the window. This file does not depend on the window."""

import copy
import re
import warnings
from pathlib import Path

import numpy as np

from ..coordinates import DATUMS, coordinate_system, utm_parts
from ..faults import Fault
from ..folds import fold_shape
from ..geometry import correct_declination
from ..gis import is_gis, write_stations
from ..maps import GEOGRAPHIC, Stations
from ..notation import (
    format_coordinate, parse_coordinate, parse_line, parse_metres, parse_number, parse_plane,
)
from ..orientation import Line, Plane
from ..tables import (
    _ALIASES, _FOLD_PARTS, _PARSERS, _SENSES, _TEXT, _TYPES, DataError, _find_columns, _letters,
    _load, _read, _simplify, read_boundaries, read_centres, read_directions,
    read_ellipses, read_ellipsoids, read_faults, read_lines, read_markers, read_outlines,
    read_planes, read_profile, read_stations, read_thicknesses, read_veins, write_boundaries,
    write_data,
)

#: Kinds of data and the names of their columns.
COLUMNS = {
    "planes": ("dip direction", "dip"),
    "lines": ("trend", "plunge"),
    "directions": ("azimuth", "length"),
    "faults": ("dip direction", "dip", "trend", "plunge", "sense"),
    "folds": ("x 1", "y 1", "x 2", "y 2", "x 3", "y 3", "vergence"),
    "boundary": ("x", "y"),
    "thicknesses": ("dip", "thickness"),
    "ellipses": ("ratio", "angle"),
    "centres": ("x", "y", "radius"),
    "outlines": ("object", "x", "y"),
    "line pairs": ("angle 1", "angle 2"),
    "ellipsoids": ("long", "middle", "short"),
    "veins": ("trend", "plunge", "strain"),
}
#: Kinds with only numbers, such as "30 0.9", and an example of each.
NUMBERS = {"directions": "45", "folds": "33 75 67 130 100 150 0", "boundary": "10 20",
           "thicknesses": "30 0.9", "ellipses": "2.5 30", "centres": "10 20",
           "outlines": "1 10 20", "line pairs": "30 -45", "ellipsoids": "140 120 80"}
#: Kinds shown in the tab Folds.
FOLD_KINDS = ("folds", "boundary", "thicknesses")
#: Kinds shown in the tab Strain.
STRAIN_KINDS = ("ellipses", "centres", "outlines", "line pairs", "ellipsoids", "veins")
#: Columns with one of two texts: for 1, and for the other number in the values.
_TEXTS = {"sense": ("reverse", "normal"), "strain": ("extension", "shortening")}
#: Kinds with an optional last column: lengths of directions and radii of centres.
_OPTIONAL_LAST = ("directions", "centres")

#: Columns with azimuths, which change with the magnetic declination.
AZIMUTHS = {"planes": [0], "lines": [0], "directions": [0], "faults": [0, 2], "veins": [0]}
#: Column of the saved files that tells the correction that the data already have.
DECLINATION = "declination_applied"

#: Kinds that keep the other columns of their files, such as the outcrop and the lithology.
#: In the others, one row is not one measurement, or they are only shapes.
WITH_EXTRA = ("planes", "lines", "directions", "faults", "veins", "ellipses")
#: What is read for each of these kinds, and the names of the columns that are saved.
_PARTS = {"planes": (Plane,), "lines": (Line,), "directions": ("azimuth", "length"),
          "faults": (Plane, "striation"), "veins": (Line, "strain"),
          "ellipses": ("ratio", "phi"), "stations": ("typed",)}
_SAVED = {"planes": ("dip_direction", "dip"), "lines": ("trend", "plunge"),
          "directions": ("azimuth", "length"),
          "faults": ("dip_direction", "dip", "trend", "plunge", "sense"),
          "veins": ("trend", "plunge", "strain"), "ellipses": ("ratio", "phi")}
#: Names of columns with azimuths, which are not corrected if they are not the measurement.
_ANY_AZIMUTH = set().union(*_TEXT.values(), *(_ALIASES[key] for key in (
    "dip_direction", "strike", "trend", "azimuth", "orientation", "bearing")))
#: Shown for an empty cell of another column.
BLANK = "(blank)"


def declination_text(value):
    """A declination such as 21.5° W."""
    return f"{abs(value):g}°" + (" E" if value > 0 else " W" if value < 0 else "")


def declination_report(sets):
    """Tells which data were corrected, or "" if none was."""
    sets = [item for item in sets if item.kind in AZIMUTHS and len(item)]
    done = [f"{item.name} {declination_text(item.declination)}"
            for item in sets if item.declination]
    if not done:
        return ""
    report = f"Magnetic declination applied: {', '.join(done)}"
    others = [item.name for item in sets if not item.declination]
    return report + (f"\nNot applied: {', '.join(others)}" if others else "")


def filter_report(sets):
    """Tells which data have rows left out by a filter, or ""."""
    lines = []
    for item in sets:
        if item.filter is None or len(item) == item.total:
            continue
        name, values = item.filter
        shown = [value or BLANK for value in item.choices(name) if value in values]
        text = ", ".join(shown[:5]) + (f" and {len(shown) - 5} more" if len(shown) > 5 else "")
        lines.append(f"Filter: {item.name}, {name} = {text or 'none'}: "
                     f"{len(item)} of {item.total} rows")
    return "\n".join(lines)


def _sense(text):
    try:
        return _SENSES[str(text).strip().lower()]
    except KeyError:
        raise ValueError(f'the sense must be "normal" or "reverse", got {text!r}') from None


def _strain(text):
    """1 for a stretched vein and 0 for a shortened one."""
    text = str(text).strip().lower()
    for value, words in ((1, ("extension", "e", "1")), (0, ("shortening", "s", "0"))):
        if text in words:
            return value
    raise ValueError(f'the strain must be "extension" or "shortening", got {text!r}')


def _vein_row(text):
    """Values of a vein such as "120/30 extension"."""
    parts = text.replace(";", " ").split()
    if len(parts) != 2:
        raise ValueError("write it as 120/30 extension: line and strain (extension or shortening)")
    line = parse_line(parts[0])
    return [float(line._azimuth), float(line._inclination), _strain(parts[1])]


def _fault_row(text):
    """Values of a fault such as "120/60 110/58 normal" or, as in Fabric8, "120/60 110/-58"."""
    parts = text.replace(";", " ").split()
    if len(parts) == 2 and "/-" in parts[1]:
        parts = [parts[0], parts[1].replace("/-", "/"), "normal"]
    if len(parts) != 3:
        raise ValueError("write it as 120/60 110/58 normal: plane, striation and movement of "
                         "the hanging wall (normal or reverse)")
    plane, line = parse_plane(parts[0]), parse_line(parts[1])
    return [float(plane._azimuth), float(plane._inclination),
            float(line._azimuth), float(line._inclination), _sense(parts[2])]


def place_names(system):
    """Names of the columns with the coordinates."""
    return ("latitude", "longitude") if system == GEOGRAPHIC else ("easting", "northing")


def parse_place(text, name):
    """One coordinate, from the name of its column."""
    if name in ("latitude", "longitude"):
        return parse_coordinate(text, name)
    return parse_metres(str(text))


class DataSet:
    """Measurements of one kind, which can be corrected and undone.

    values: one row for each measurement. Directions without lengths have one column, and
        centres without radii have two. Planes and lines with a coordinate system have two
        more columns, with the place of each one.
    extra: names of the other columns of the file, and their texts, one row for each
        measurement.

    With a filter, everything here is about the rows that it keeps, except for save.
    system: None, "geographic" or the name of a system in metres, such as "UTM 23K".
    """

    def __init__(self, name, kind, values=None, path=None, color="#0072B2", marker="o",
                 system=None, extra=None):
        if kind not in COLUMNS:
            raise ValueError(f"kind must be one of {tuple(COLUMNS)}, got {kind!r}")
        if system is not None and kind not in ("planes", "lines"):
            raise ValueError("only planes and lines can have coordinates")
        self.system = system
        if values is None:
            values = np.empty((0, len(COLUMNS[kind]) - (kind in _OPTIONAL_LAST)
                               + 2 * (system is not None)))
        self.name, self.kind, self.path = name, kind, path
        self.color, self.marker, self.visible = color, marker, True
        #: Kind of plane, for its symbol on the map.
        self.surface = "bedding"
        #: Datum of the latitudes and longitudes, if it is known. That of metres is in system.
        self.datum = None
        self.changed = False
        self._values = np.array(values, dtype=float)
        names, texts = extra or ((), ())
        if names and kind not in WITH_EXTRA:
            raise ValueError(f"{kind} cannot have other columns")
        self.extra_names = tuple(names)
        self._extra = np.empty((len(self._values), len(names)), dtype=object)
        if names:
            self._extra[:] = np.asarray(texts, dtype=object).reshape(self._extra.shape)
        #: None, or the name of another column and the texts of the rows to be used.
        self.filter, self._rows = None, None
        #: Magnetic declination already added to the azimuths: positive to the east.
        self.declination = 0.0
        #: False for the measurements left out of the calculations. Only for faults.
        self._used = np.ones(len(self._values), dtype=bool)
        #: Only for the upper boundary of a layer: options of dip_isogons.
        self.tilt, self.tolerance = 0.0, 0.0
        #: Diagram that the user chose for this data, or None for that of its kind.
        self.diagram = None
        #: Ellipses adjusted by hand to this data, for each diagram of strain.
        self.ellipses = {}
        #: Ends of the cone of the Talbot method, for each type of vein inside it.
        self.cones = {}
        #: Boundaries with the same section are in order: each one is beside the next one.
        self.section = None
        #: Picture and settings of the clicks, to add more of the same.
        self.source = None
        self._check(self._values)
        self._past = []

    def __len__(self):
        return len(self.values)

    @property
    def rows(self):
        """Positions of the rows that the filter keeps."""
        if self._rows is None:
            if self.filter is None:
                self._rows = np.arange(len(self._values))
            else:
                name, values = self.filter
                texts = self._extra[:, self.extra_names.index(name)]
                self._rows = np.array([i for i, text in enumerate(texts) if text in values],
                                      dtype=int)
        return self._rows

    @property
    def numbers(self):
        """Number of each row, which does not change with the filter."""
        return self.rows + 1

    @property
    def total(self):
        """Number of rows, also of those left out by the filter."""
        return len(self._values)

    @property
    def values(self):
        return self._values if self.filter is None else self._values[self.rows]

    @property
    def used(self):
        return self._used if self.filter is None else self._used[self.rows]

    @property
    def extra(self):
        """Texts of the other columns."""
        return self._extra if self.filter is None else self._extra[self.rows]

    @property
    def extra_titles(self):
        """Names of the other columns. It tells if they have azimuths that were not corrected."""
        return tuple(
            f"{name}_not_corrected" if self.declination and _simplify(name) in _ANY_AZIMUTH
            else name for name in self.extra_names)

    @property
    def whole(self):
        """The same data without the filter."""
        if self.filter is None:
            return self
        whole = copy.copy(self)
        whole.filter, whole._rows, whole._past = None, None, []
        return whole

    def choices(self, name):
        """Texts of another column and the number of rows of each one, in order."""
        texts = self._extra[:, self.extra_names.index(name)]
        found = {}
        for text in texts:
            found[text] = found.get(text, 0) + 1

        def order(text):  # 2 before 10, and the empty cells at the end
            return (not text, [(0, int(part), "") if part.isdecimal() else (1, 0, part.lower())
                               for part in re.split(r"(\d+)", text) if part])
        return {text: found[text] for text in sorted(found, key=order)}

    def set_filter(self, name, values=()):
        """Use only the rows with these texts in another column; None uses all of them."""
        if name is not None and name not in self.extra_names:
            raise ValueError(f"there is no column {name!r}")
        self.filter = None if name is None else (name, frozenset(values))
        self._rows = None

    def derive(self, name, values=None, rows=slice(None), system=None):
        """A new data set with some of the rows, or with new values for them.

        system: of the coordinates, if it is another one.
        """
        result = DataSet(name, self.kind, self.values[rows] if values is None else values,
                         system=system or self.system,
                         extra=(self.extra_names, self.extra[rows]))
        result._used = self.used[rows].copy()
        result.changed, result.declination = True, self.declination
        result.surface, result.datum = self.surface, self.datum
        return result

    @property
    def count(self):
        """Number of measurements. An outline has several rows."""
        return len(np.unique(self.values[:, 0])) if self.kind == "outlines" else len(self)

    @property
    def columns(self):
        places = () if self.system is None else place_names(self.system)
        return (*COLUMNS[self.kind], *places)[:self.values.shape[1]]

    @property
    def stations(self):
        """The measurements with their places, for StructuralMap."""
        x_y = dict(zip(place_names(self.system), self.values[:, 2:].T))
        system = {} if self.system == GEOGRAPHIC else {"system": self.system}
        return Stations(self.data, **x_y, **system, datum=self.datum)

    def full_system(self, answer=None):
        """Name of the coordinate system with its datum, or None if the datum is not known.

        answer: the datum, or the EPSG code of the system.
        """
        if answer is None:
            name = self.datum if self.system == GEOGRAPHIC else self.system
        elif self.system != GEOGRAPHIC and answer in DATUMS:
            _, zone, side = utm_parts(self.system) or (None, None, None)
            if zone is None or side is None:
                raise ValueError(f"{self.system} does not tell the UTM zone with N or S: write "
                                 "the EPSG code of the system instead of the datum")
            name = f"{answer} / UTM {zone}{side}"
        else:
            name = answer
        try:
            system = None if name is None else coordinate_system(name)
        except ValueError:
            if answer is None:
                return None
            raise
        if system is not None and system.geographic != (self.system == GEOGRAPHIC):
            raise ValueError(f"{system} does not fit these coordinates")
        return None if system is None else str(system)

    @property
    def data(self):
        """The measurements as Plane, Line, Fault, results of fold_shape or numbers."""
        return self._convert(self.values)

    @property
    def used_data(self):
        """The checked measurements."""
        return self._convert(self.values[self.used])

    def text(self, row, column):
        """One value, as shown in the table."""
        value = self.values[row, column]
        if self.columns[column] in _TEXTS:
            return _TEXTS[self.columns[column]][0 if value > 0 else 1]
        if self.columns[column] in ("latitude", "longitude"):
            return format_coordinate(value, self.columns[column])
        return f"{value:.10g}"

    @property
    def lengths(self):
        """Lengths of the directions, or None."""
        has_lengths = self.kind == "directions" and self.values.shape[1] == 2
        return self.values[:, 1] if has_lengths else None

    @property
    def azimuths(self):
        """Azimuths for the rose diagram: strikes, trends or directions."""
        if self.kind == "planes":
            return self.data.strike
        if self.kind == "faults":
            return self.used_data.plane.strike
        return self.values[:, 0]

    def _convert(self, values):
        if self.kind == "directions":
            return values[:, 0]
        if self.kind == "faults":
            with warnings.catch_warnings():  # draw_faults tells about large corrections
                warnings.simplefilter("ignore")
                return Fault(Plane(*values[:, :2].T), Line(*values[:, 2:4].T), values[:, 4])
        if self.kind == "folds":
            return [fold_shape(row[:6].reshape(3, 2), vergence=row[6]) for row in values]
        if self.kind == "outlines":
            return [values[values[:, 0] == one, 1:] for one in dict.fromkeys(values[:, 0])]
        if self.kind == "veins":
            return Line(*values[:, :2].T), values[:, 2] > 0
        if self.kind in (*FOLD_KINDS, *STRAIN_KINDS):
            return values
        return (Plane if self.kind == "planes" else Line)(*values[:, :2].T)

    def _check(self, values):
        if self.kind in (*FOLD_KINDS, *STRAIN_KINDS) and not np.isfinite(values).all():
            raise ValueError("the values must be numbers")
        if self.kind == "thicknesses":
            if not np.all((values[:, 0] >= 0) & (values[:, 0] <= 90)):
                raise ValueError("dip must be between 0 and 90")
            if not np.all(values[:, 1] > 0):
                raise ValueError("thickness must be greater than 0")
        if self.kind == "ellipses" and not np.all(values[:, 0] >= 1):
            raise ValueError("ratio must be at least 1: long axis divided by short axis")
        if self.kind == "centres" and not np.all(values[:, 2:] > 0):
            raise ValueError("radius must be greater than 0")
        if self.kind == "ellipsoids" and not np.all(
                (values[:, 0] >= values[:, 1]) & (values[:, 1] >= values[:, 2])
                & (values[:, 2] > 0)):
            raise ValueError("the axes must be in order, long >= middle >= short, and above 0")
        if self.system is not None:
            if not np.isfinite(values[:, 2:]).all():
                raise ValueError("the coordinates must be numbers")
            if self.system == GEOGRAPHIC and not np.all(abs(values[:, 2:]) <= (90, 180)):
                raise ValueError("a latitude goes up to 90° and a longitude up to 180°")
        if self.kind != "directions":
            self._convert(values)
            return
        if not np.all((values[:, 0] >= 0) & (values[:, 0] <= 360)):
            raise ValueError("azimuth must be between 0 and 360")
        if not np.all(np.isfinite(values) & (values >= 0)):
            raise ValueError("length must be 0 or greater")

    def _remember(self):
        self._past.append((self._values, self._used, self._extra, self.changed,
                           self.declination))

    def set_declination(self, declination):
        """Correct the azimuths for this declination. It replaces a previous one."""
        if self.kind not in AZIMUTHS:
            raise ValueError(f"{self.kind} have no azimuths to correct")
        if not abs(declination) <= 180:
            raise ValueError("the declination must be at most 180°")
        if declination == self.declination:
            return
        values, columns = self._values.copy(), AZIMUTHS[self.kind]
        # The difference is at most 360, for the change from 180 E to 180 W.
        change = (declination - self.declination + 180) % 360 - 180
        values[:, columns] = correct_declination(values[:, columns], change)
        self._change(values)
        self.declination = float(declination)

    def set_extra(self, row, column, text):
        """Correct a text of another column. The row stays in the filter."""
        row, text = self.rows[row], str(text).strip()
        if text == self._extra[row, column]:
            return
        extra = self._extra.copy()
        extra[row, column] = text
        self._change(self._values, extra=extra)
        if self.filter is not None and self.filter[0] == self.extra_names[column]:
            self.set_filter(self.filter[0], self.filter[1] | {text})

    def _change(self, values, used=None, extra=None):
        self._check(values)
        self._remember()
        self._values, self.changed, self._rows = values, True, None
        if used is not None:
            self._used = used
        if extra is not None:
            self._extra = extra

    def set_used(self, row, used):
        """Check or uncheck a measurement. The measurements themselves do not change."""
        if self.used[row] != used:
            self._remember()
            self._used = self._used.copy()
            self._used[self.rows[row]] = used

    def set_value(self, row, column, text):
        """Correct one value, with a decimal point or comma."""
        name = self.columns[column]
        if name in ("latitude", "longitude") and str(text).strip() == self.text(row, column):
            return  # the text has fewer decimal places than the value
        row, values = self.rows[row], self._values.copy()
        if name in ("latitude", "longitude", "easting", "northing"):
            values[row, column] = parse_place(text, name)
        else:
            values[row, column] = {"sense": _sense, "strain": _strain}.get(
                name, parse_number)(text)
        if values[row, column] != self._values[row, column]:
            self._change(values)

    def add(self, text):
        """Add a measurement such as "120/30", "N30E/30SE" or, for directions, "45"."""
        if self.kind in NUMBERS:
            parts = text.replace(";", " ").split()
            if self.kind == "folds" and len(parts) == 6:
                parts.append("0")  # the vergence is optional
            # The first centre tells if the others also have a radius.
            first = self.kind == "centres" and not self.total and len(parts) == 3
            if len(parts) != self.values.shape[1] and not first:
                example = NUMBERS[self.kind]
                if self.kind in _OPTIONAL_LAST and self.columns == COLUMNS[self.kind]:
                    example += {"directions": " 120", "centres": " 5"}[self.kind]
                raise ValueError(f"write it as {example} ({', '.join(self.columns)})")
            row = [parse_number(part) for part in parts]
        elif self.kind == "faults":
            row = _fault_row(text)
        elif self.kind == "veins":
            row = _vein_row(text)
        else:
            places = []
            if self.system is not None:
                text, *places = text.replace(";", " ").split()
                names = place_names(self.system)
                if len(places) != 2:
                    raise ValueError(f"write it as {self.example} (orientation, "
                                     f"{names[0]} and {names[1]})")
                places = [parse_place(*one) for one in zip(places, names)]
            item = (parse_plane if self.kind == "planes" else parse_line)(text)
            row = [float(item._azimuth), float(item._inclination), *places]
        self.append(row)

    @property
    def example(self):
        """A measurement with its place, as it can be typed."""
        place = "22°57.1'S 43°10.5'W" if self.system == GEOGRAPHIC else "683200 7461300"
        return f"{'120/30' if self.kind == 'planes' else '210/25'} {place}"

    def append(self, row, extra=None):
        """Add a row of values, or several rows, and the texts of the other columns.

        Without them, only the column of the filter is filled, so that the rows are shown.
        """
        row = np.atleast_2d(np.asarray(row, dtype=float))
        if extra is None:
            extra = np.full((len(row), len(self.extra_names)), "", dtype=object)
            if self.filter is not None:
                name, values = self.filter
                if len(values) != 1:
                    raise ValueError(f"choose only one value of {name}, or remove the filter, "
                                     "to add measurements")
                extra[:, self.extra_names.index(name)] = next(iter(values))
        values = np.vstack([self._values, row]) if self.total else row
        self._change(values, np.append(self._used, np.full(len(row), True)),
                     np.vstack([self._extra, extra]))

    def remove(self, rows):
        """Remove measurements, given by their positions."""
        if len(rows):
            rows = self.rows[list(rows)]
            self._change(np.delete(self._values, rows, axis=0), np.delete(self._used, rows),
                         np.delete(self._extra, rows, axis=0))

    @property
    def can_undo(self):
        return bool(self._past)

    def undo(self):
        """Undo the last change."""
        if self._past:
            (self._values, self._used, self._extra, self.changed,
             self.declination) = self._past.pop()
            self._rows = None

    def part(self, used):
        """A new data set with the checked or with the unchecked measurements."""
        return self.whole.derive(self.name, rows=self._used == used)

    def separate(self, name):
        """One data set for each text of another column, with the rows of the filter."""
        texts = self.extra[:, self.extra_names.index(name)]
        parts = [(text, np.flatnonzero(texts == text)) for text in self.choices(name)]
        return [self.derive(f"{self.name}, {text or BLANK}", rows=rows)
                for text, rows in parts if len(rows)]

    def _other_columns(self, path):
        """The other columns to be saved, with names that are not read as measurements."""
        own = [*_SAVED.get(self.kind, ()), *place_names(self.system)[:2 * bool(self.system)]]
        taken = set().union({_simplify(DECLINATION)}, *(_ALIASES[key] | {_simplify(key)}
                                                       for key in own))
        columns = {}
        for name, texts in zip(self.extra_titles, self._extra.T):
            if _simplify(name) in taken or name in (
                    "path", "stations", "system", "decimal", "overwrite"):
                name = f"{name}_original"
            as_numbers = is_gis(path) or Path(path).suffix.lower() == ".xlsx"
            columns[name] = _as_numbers(texts) if as_numbers else texts
        return columns

    def save(self, path, decimal=".", system=None):
        """Save all the measurements, also those left out by a filter.

        An existing file is replaced. system: for a GIS file, if the data do not tell it. If
        the coordinates had to be converted, returns the Conversion.
        """
        if self.filter is not None:
            done = self.whole.save(path, decimal, system)
            self._saved(path)
            return done
        if is_gis(path) and self.system is None:
            raise ValueError("only planes and lines with coordinates can be saved for a GIS")
        if not len(self):
            raise ValueError("there are no measurements to save")
        done = self._other_columns(path)
        if self.declination:
            done[DECLINATION] = self.declination
        if is_gis(path):
            result = write_stations(path, self.stations, system=system or self.full_system(),
                                    overwrite=True, **done)
            self._saved(path)
            return result
        if self.kind in NUMBERS:
            columns = dict(zip((name.replace(" ", "_") for name in self.columns), self.values.T))
            write_data(path, decimal=decimal, overwrite=True, **columns, **done)
        elif self.kind == "veins":
            lines, _ = self.data
            strain = [self.text(row, 2) for row in range(len(self))]
            write_data(path, lines, decimal=decimal, overwrite=True, strain=strain, **done)
        else:
            places = {} if self.system is None else dict(
                zip(place_names(self.system), self.values[:, 2:].T))
            write_data(path, self.data, decimal=decimal, overwrite=True, **places,
                       **done)
        self._saved(path)

    def _saved(self, path):
        self.path = Path(path)
        self.keep_as_saved()

    def keep_as_saved(self):
        """There are no changes to be saved now, but there are if something is undone."""
        self.changed = False
        self._past = [(*data, True, declination) for *data, _, declination in self._past]


def _as_numbers(texts):
    """Numbers instead of texts for an Excel file, if none of them would change."""
    numbers = []
    for text in texts:
        try:
            number = float(text) if text else None
        except ValueError:
            return texts
        if number is not None and f"{number:.10g}" != text:
            return texts  # such as 007
        numbers.append(number)
    return np.array(numbers, dtype=object)


def _read_extra(path, parts, *, columns=None, sheet=0, header=1, rows=None, unit="deg",
                right_hand_rule=False, skipped=(), **_):
    """Names and texts of the columns that are not read as measurements."""
    names, body, _ = _read(path, sheet, header, rows)
    read = set()
    for kind in parts:
        found = _find_columns(names, kind, "", columns)
        keys, _ = _PARSERS[kind](found, unit, right_hand_rule)
        read.update(found[key] for key in keys or ())
    lines = [[re.sub(r" 00:00:00$", "", (cell or "").strip()) for cell in cells]
             for number, cells in body.items() if number not in skipped]
    kept, titles = [], []
    for i, name in enumerate(names):
        name = (name or "").strip()
        if i in read or _simplify(name) == _simplify(DECLINATION) \
                or not (name or any(line[i] for line in lines)):
            continue
        name = name or f"column {_letters(i)}"
        kept.append(i)
        titles.append(name if name not in titles else f"{name} {_letters(i)}")
    return titles, [[line[i] for i in kept] for line in lines]


def _skipped_rows(function, *args, on_error="raise", **options):
    """Rows of a file that on_error="skip" leaves out."""
    if on_error == "skip":
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                function(*args, **options)
        except DataError as error:
            return {row for row, _ in error.problems}
    return ()


def read_data(path, kind, **options):
    """Data set from a file. The options are those of read_planes and similar functions."""
    path = Path(path)
    if kind == "planes":
        data = read_planes(path, **options)
        values = np.column_stack([data.dip_direction, data.dip])
    elif kind == "lines":
        data = read_lines(path, **options)
        values = np.column_stack([data.trend, data.plunge])
    elif kind == "faults":
        data = read_faults(path, **options)
        values = np.column_stack([
            data.plane.dip_direction, data.plane.dip, data.striation.trend,
            data.striation.plunge, data.sense])
    elif kind == "folds":
        values = np.column_stack(_load(path, _FOLD_PARTS, **{
            "columns": None, "sheet": 0, "header": 1, "rows": None, "right_hand_rule": False,
            "unit": "deg", "on_error": "raise", **options}))
    elif kind == "boundary":
        values = read_profile(path, **options)
    elif kind == "thicknesses":
        values = np.column_stack(read_thicknesses(path, **options))
    elif kind == "ellipses":
        values = np.column_stack(read_ellipses(path, **options))
    elif kind == "centres":
        radii = "radius" in (options.get("columns") or {})
        data = read_centres(path, radii=radii, **options)
        values = np.column_stack(data) if radii else data
    elif kind == "outlines":
        outlines = read_outlines(path, **options)
        values = np.vstack([np.insert(outline, 0, number, axis=1)
                            for number, outline in enumerate(outlines, start=1)])
    elif kind == "line pairs":
        values = np.column_stack(read_markers(path, **options))
    elif kind == "ellipsoids":
        values = read_ellipsoids(path, **options)
    elif kind == "veins":
        lines, extended = read_veins(path, **options)
        values = np.column_stack([lines.trend, lines.plunge, extended])
    else:
        lengths = "length" in (options.get("columns") or {})
        data = read_directions(path, lengths=lengths, **options)
        values = np.column_stack(data) if lengths else np.asarray(data)[:, None]
    extra = None
    if kind in WITH_EXTRA:
        parts = _PARTS[kind][:1 if kind == "directions" and not lengths else None]
        extra = _read_extra(path, parts, skipped=_skipped_rows(
            read_data, path, kind, **options), **options)
    return DataSet(path.stem, kind, values, path, extra=extra)


def natural_order(path):
    """To sort files by name, with 2 before 10."""
    return [(0, int(part), "") if part.isdecimal() else (1, 0, part.lower())
            for part in re.split(r"(\d+)", Path(path).name) if part]


def read_section(paths, **options):
    """One data set for each boundary of a file, or of several files, in order."""
    paths = [Path(path) for path in paths]
    section = paths[0].stem if len(paths) == 1 else paths[0].resolve().parent.name
    sets = []
    for path in paths:
        try:
            found = read_boundaries(path, **options)
        except ValueError as error:
            raise error if path.name in str(error) else ValueError(f"{path.name}: {error}")
        sets += [DataSet(name, "boundary", points, path) for name, points in found.items()]
    names = [item.name for item in sets]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(f"more than one file has the boundary {name!r}")
    for item in sets:
        item.section = section
    return sets


def save_section(path, sets, decimal="."):
    """Save several boundaries in one file. An existing file is replaced."""
    boundaries = {}
    for item in sets:
        name, number = item.name, 1
        while name in boundaries:
            number += 1
            name = f"{item.name} ({number})"
        boundaries[name] = item.values
    write_boundaries(path, boundaries, decimal=decimal, overwrite=True)
    for item in sets:
        item._saved(path)


def _types(path, *, columns=None, sheet=0, header=1, rows=None, skipped=(), **_):
    """"planes" or "lines" for each row of a file with both."""
    names, body, _ = _read(path, sheet, header, rows)
    column = _find_columns(names, "typed", "", columns)["type"]
    return np.array(["planes" if _TYPES[_simplify(cells[column])] is Plane else "lines"
                     for number, cells in body.items() if number not in skipped])


def read_located(path, kind, system=None, **options):
    """Data sets with coordinates. The options are those of read_stations.

    kind: "planes", "lines" or "stations", for a file with both and a column for the type.
    """
    path = Path(path)
    if kind == "stations":
        found = zip(("planes", "lines"), read_stations(path, "both", system=system, **options))
    else:
        found = [(kind, read_stations(path, kind, system=system, **options))]
    found = list(found)
    system = next(stations.system for _, stations in found if stations is not None)
    parts = (*_PARTS[kind], *place_names(system))
    skipped = _skipped_rows(read_located, path, kind, system, **options)
    names, texts = _read_extra(path, parts, skipped=skipped, **options)
    texts = np.array(texts, dtype=object).reshape(len(texts), len(names))
    if kind == "stations":
        of_kind = _types(path, skipped=skipped, **options)
    sets = []
    for one, stations in found:
        if stations is None:
            continue
        places = (stations.y, stations.x) if system == GEOGRAPHIC else (stations.x, stations.y)
        values = np.column_stack([stations.data._azimuth, stations.data._inclination, *places])
        name = f"{path.stem}, {one}" if kind == "stations" else path.stem
        chosen = of_kind == one if kind == "stations" else slice(None)
        sets.append(DataSet(name, one, values, path, system=system,
                            extra=(names, texts[chosen])))
        sets[-1].datum = stations.datum
    return sets
