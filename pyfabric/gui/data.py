"""Data sets shown in the window. This file does not depend on the window."""

from pathlib import Path

import numpy as np

from ..notation import parse_line, parse_number, parse_plane
from ..orientation import Line, Plane
from ..tables import read_directions, read_lines, read_planes, write_data

#: Kinds of data and the names of their columns.
COLUMNS = {
    "planes": ("dip direction", "dip"),
    "lines": ("trend", "plunge"),
    "directions": ("azimuth", "length"),
}


class DataSet:
    """Measurements of one kind, which can be corrected and undone.

    values: one row for each measurement. Directions without lengths have one column.
    """

    def __init__(self, name, kind, values=None, path=None, color="#0072B2", marker="o"):
        if kind not in COLUMNS:
            raise ValueError(f"kind must be one of {tuple(COLUMNS)}, got {kind!r}")
        if values is None:
            values = np.empty((0, 1 if kind == "directions" else 2))
        self.name, self.kind, self.path = name, kind, path
        self.color, self.marker, self.visible = color, marker, True
        self.changed = False
        self.values = np.array(values, dtype=float)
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
    def lengths(self):
        """Lengths of the directions, or None."""
        has_lengths = self.kind == "directions" and self.values.shape[1] == 2
        return self.values[:, 1] if has_lengths else None

    @property
    def azimuths(self):
        """Azimuths for the rose diagram: strikes, trends or directions."""
        if self.kind == "planes":
            return self.data.strike
        return self.values[:, 0]

    def _convert(self, values):
        if self.kind == "directions":
            return values[:, 0]
        return (Plane if self.kind == "planes" else Line)(*values.T)

    def _check(self, values):
        if self.kind != "directions":
            self._convert(values)
            return
        if not np.all((values[:, 0] >= 0) & (values[:, 0] <= 360)):
            raise ValueError("azimuth must be between 0 and 360")
        if not np.all(np.isfinite(values) & (values >= 0)):
            raise ValueError("length must be 0 or greater")

    def _change(self, values):
        self._check(values)
        self._past.append((self.values, self.changed))
        self.values, self.changed = values, True

    def set_value(self, row, column, text):
        """Correct one value, with a decimal point or comma."""
        values = self.values.copy()
        values[row, column] = parse_number(text)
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
        else:
            item = (parse_plane if self.kind == "planes" else parse_line)(text)
            row = [float(item._azimuth), float(item._inclination)]
        self._change(np.vstack([self.values, row]))

    def remove(self, rows):
        """Remove measurements, given by their positions."""
        if len(rows):
            self._change(np.delete(self.values, list(rows), axis=0))

    @property
    def can_undo(self):
        return bool(self._past)

    def undo(self):
        """Undo the last change."""
        if self._past:
            self.values, self.changed = self._past.pop()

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
        self._past = [(values, True) for values, _ in self._past]


def read_data(path, kind, **options):
    """Data set from a file. The options are those of read_planes and similar functions."""
    path = Path(path)
    if kind == "planes":
        data = read_planes(path, **options)
        values = np.column_stack([data.dip_direction, data.dip])
    elif kind == "lines":
        data = read_lines(path, **options)
        values = np.column_stack([data.trend, data.plunge])
    else:
        lengths = "length" in (options.get("columns") or {})
        data = read_directions(path, lengths=lengths, **options)
        values = np.column_stack(data) if lengths else np.asarray(data)[:, None]
    return DataSet(path.stem, kind, values, path)
