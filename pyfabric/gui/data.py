"""Data sets shown in the window. This file does not depend on the window."""

import warnings
from pathlib import Path

import numpy as np

from ..faults import Fault
from ..notation import parse_line, parse_number, parse_plane
from ..orientation import Line, Plane
from ..tables import (
    _SENSES, read_directions, read_faults, read_lines, read_planes, write_data,
)

#: Kinds of data and the names of their columns.
COLUMNS = {
    "planes": ("dip direction", "dip"),
    "lines": ("trend", "plunge"),
    "directions": ("azimuth", "length"),
    "faults": ("dip direction", "dip", "trend", "plunge", "sense"),
}


def _sense(text):
    try:
        return _SENSES[str(text).strip().lower()]
    except KeyError:
        raise ValueError(f'the sense must be "normal" or "reverse", got {text!r}') from None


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

    values: one row for each measurement. Directions without lengths have one column.
    """

    def __init__(self, name, kind, values=None, path=None, color="#0072B2", marker="o"):
        if kind not in COLUMNS:
            raise ValueError(f"kind must be one of {tuple(COLUMNS)}, got {kind!r}")
        if values is None:
            values = np.empty((0, 1 if kind == "directions" else len(COLUMNS[kind])))
        self.name, self.kind, self.path = name, kind, path
        self.color, self.marker, self.visible = color, marker, True
        self.changed = False
        self.values = np.array(values, dtype=float)
        #: False for the measurements left out of the calculations. Only for faults.
        self.used = np.ones(len(self.values), dtype=bool)
        self._check(self.values)
        self._past = []

    def __len__(self):
        return len(self.values)

    @property
    def columns(self):
        return COLUMNS[self.kind][:self.values.shape[1]]

    @property
    def data(self):
        """The measurements as Plane, Line or, for directions, an array of azimuths."""
        return self._convert(self.values)

    @property
    def used_data(self):
        """The checked measurements."""
        return self._convert(self.values[self.used])

    def text(self, row, column):
        """One value, as shown in the table."""
        value = self.values[row, column]
        if self.columns[column] == "sense":
            return "reverse" if value > 0 else "normal"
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
        return (Plane if self.kind == "planes" else Line)(*values.T)

    def _check(self, values):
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
        values[row, column] = (
            _sense(text) if self.columns[column] == "sense" else parse_number(text))
        if values[row, column] != self.values[row, column]:
            self._change(values)

    def add(self, text):
        """Add a measurement such as "120/30", "N30E/30SE" or, for directions, "45"."""
        if self.kind == "directions":
            parts = text.replace(";", " ").split()
            if len(parts) != self.values.shape[1]:
                example = "45" if self.values.shape[1] == 1 else "45 120 (azimuth and length)"
                raise ValueError(f"write it as {example}")
            row = [parse_number(part) for part in parts]
        elif self.kind == "faults":
            row = _fault_row(text)
        else:
            item = (parse_plane if self.kind == "planes" else parse_line)(text)
            row = [float(item._azimuth), float(item._inclination)]
        self._change(np.vstack([self.values, row]), np.append(self.used, True))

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
        if self.kind == "directions":
            columns = dict(zip(self.columns, self.values.T))
            write_data(path, decimal=decimal, overwrite=True, **columns)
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
    else:
        lengths = "length" in (options.get("columns") or {})
        data = read_directions(path, lengths=lengths, **options)
        values = np.column_stack(data) if lengths else np.asarray(data)[:, None]
    return DataSet(path.stem, kind, values, path)
