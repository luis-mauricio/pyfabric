"""Data sets shown in the window. This file does not depend on the window."""

import warnings
from pathlib import Path

import numpy as np

from ..faults import Fault
from ..folds import fold_shape
from ..notation import parse_line, parse_number, parse_plane
from ..orientation import Line, Plane
from ..tables import (
    _FOLD_PARTS, _SENSES, _load, read_centres, read_directions, read_ellipses,
    read_ellipsoids, read_faults, read_lines, read_markers, read_outlines, read_planes,
    read_profile, read_thicknesses, read_veins, write_data,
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


class DataSet:
    """Measurements of one kind, which can be corrected and undone.

    values: one row for each measurement. Directions without lengths have one column, and
        centres without radii have two.
    """

    def __init__(self, name, kind, values=None, path=None, color="#0072B2", marker="o"):
        if kind not in COLUMNS:
            raise ValueError(f"kind must be one of {tuple(COLUMNS)}, got {kind!r}")
        if values is None:
            values = np.empty((0, len(COLUMNS[kind]) - (kind in _OPTIONAL_LAST)))
        self.name, self.kind, self.path = name, kind, path
        self.color, self.marker, self.visible = color, marker, True
        self.changed = False
        self.values = np.array(values, dtype=float)
        #: False for the measurements left out of the calculations. Only for faults.
        self.used = np.ones(len(self.values), dtype=bool)
        #: Only for the upper boundary of a layer: options of dip_isogons.
        self.tilt, self.tolerance = 0.0, 0.0
        #: Diagram that the user chose for this data, or None for that of its kind.
        self.diagram = None
        #: Ellipses adjusted by hand to this data, for each diagram of strain.
        self.ellipses = {}
        #: Ends of the cone of the Talbot method, for each type of vein inside it.
        self.cones = {}
        #: Picture and settings of the clicks, to add more of the same.
        self.source = None
        self._check(self.values)
        self._past = []

    def __len__(self):
        return len(self.values)

    @property
    def count(self):
        """Number of measurements. An outline has several rows."""
        return len(np.unique(self.values[:, 0])) if self.kind == "outlines" else len(self)

    @property
    def columns(self):
        return COLUMNS[self.kind][:self.values.shape[1]]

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
        return (Plane if self.kind == "planes" else Line)(*values.T)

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
        if self.kind != "directions":
            self._convert(values)
            return
        if not np.all((values[:, 0] >= 0) & (values[:, 0] <= 360)):
            raise ValueError("azimuth must be between 0 and 360")
        if not np.all(np.isfinite(values) & (values >= 0)):
            raise ValueError("length must be 0 or greater")

    def _change(self, values, used=None):
        self._check(values)
        self._past.append((self.values, self.used, self.changed))
        self.values, self.changed = values, True
        if used is not None:
            self.used = used

    def set_used(self, row, used):
        """Check or uncheck a measurement. The measurements themselves do not change."""
        if self.used[row] != used:
            self._past.append((self.values, self.used, self.changed))
            self.used = self.used.copy()
            self.used[row] = used

    def set_value(self, row, column, text):
        """Correct one value, with a decimal point or comma."""
        values = self.values.copy()
        parse = {"sense": _sense, "strain": _strain}.get(self.columns[column], parse_number)
        values[row, column] = parse(text)
        if values[row, column] != self.values[row, column]:
            self._change(values)

    def add(self, text):
        """Add a measurement such as "120/30", "N30E/30SE" or, for directions, "45"."""
        if self.kind in NUMBERS:
            parts = text.replace(";", " ").split()
            if self.kind == "folds" and len(parts) == 6:
                parts.append("0")  # the vergence is optional
            # The first centre tells if the others also have a radius.
            first = self.kind == "centres" and not len(self) and len(parts) == 3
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
            item = (parse_plane if self.kind == "planes" else parse_line)(text)
            row = [float(item._azimuth), float(item._inclination)]
        self.append(row)

    def append(self, row):
        """Add a row of values, or several rows."""
        row = np.atleast_2d(np.asarray(row, dtype=float))
        values = np.vstack([self.values, row]) if len(self) else row
        self._change(values, np.append(self.used, np.full(len(row), True)))

    def remove(self, rows):
        """Remove measurements, given by their positions."""
        if len(rows):
            self._change(np.delete(self.values, list(rows), axis=0),
                         np.delete(self.used, list(rows)))

    @property
    def can_undo(self):
        return bool(self._past)

    def undo(self):
        """Undo the last change."""
        if self._past:
            self.values, self.used, self.changed = self._past.pop()

    def part(self, used):
        """A new data set with the checked or with the unchecked measurements."""
        return DataSet(self.name, self.kind, self.values[self.used == used])

    def save(self, path, decimal="."):
        """Save the measurements. An existing file is replaced."""
        if not len(self):
            raise ValueError("there are no measurements to save")
        if self.kind in NUMBERS:
            columns = dict(zip((name.replace(" ", "_") for name in self.columns), self.values.T))
            write_data(path, decimal=decimal, overwrite=True, **columns)
        elif self.kind == "veins":
            lines, _ = self.data
            strain = [self.text(row, 2) for row in range(len(self))]
            write_data(path, lines, decimal=decimal, overwrite=True, strain=strain)
        else:
            write_data(path, self.data, decimal=decimal, overwrite=True)
        self.path, self.changed = Path(path), False
        self._past = [(values, used, True) for values, used, _ in self._past]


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
    return DataSet(path.stem, kind, values, path)
