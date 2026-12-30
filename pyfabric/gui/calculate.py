"""Calculations of the window with one or two inputs. This file does not depend on the window."""

from dataclasses import dataclass

import numpy as np

from ..coordinates import convert_coordinates
from ..geometry import (
    angle_between, intersection, line_from_pitch, pitch, plane_from_lines, rotate, symmetry_plane,
)
from ..notation import parse_line, parse_number, parse_plane
from ..orientation import Line, Plane
from .data import DataSet

#: How to write one value of each kind.
PARSERS = {"planes": parse_plane, "lines": parse_line, "pitch": parse_number}
#: A line this far from its plane, in degrees, is reported.
_OFF_PLANE = 0.5


@dataclass(frozen=True)
class Operation:
    title: str
    first: str  #: kind of the first input
    second: str
    function: object
    result: str  #: "planes", "lines" or "angle"


OPERATIONS = {
    "planes_angle": Operation(
        "Angle between two planes", "planes", "planes", angle_between, "angle"),
    "lines_angle": Operation("Angle between two lines", "lines", "lines", angle_between, "angle"),
    "plane_line_angle": Operation(
        "Angle between a plane and a line", "planes", "lines", angle_between, "angle"),
    "intersection": Operation(
        "Intersection of two planes", "planes", "planes", intersection, "lines"),
    "plane_from_lines": Operation(
        "Plane through two lines", "lines", "lines", plane_from_lines, "planes"),
    "symmetry_plane": Operation(
        "Symmetry plane of two planes", "planes", "planes", symmetry_plane, "planes"),
    "pitch": Operation("Pitch of a line on a plane", "planes", "lines", pitch, "angle"),
    "line_from_pitch": Operation(
        "Line from its pitch on a plane", "planes", "pitch", line_from_pitch, "lines"),
}


def _items(value):
    """The measurements of a data set, or the same single value for every row."""
    if isinstance(value, DataSet):
        data = value.data
        return [data[i] for i in range(len(data))]
    return value


def _show(value):
    return str(value) if isinstance(value, (Plane, Line)) else f"{value:.1f}°"


@dataclass(frozen=True)
class Calculation:
    """Result of calculate: one row for each pair."""

    operation: Operation
    rows: list  #: texts: first input, second input and result, or why there is none
    values: list  #: results without the pairs that have none
    note: str  #: what the user should know, or ""
    declination: float = 0.0  #: already applied to the inputs

    def data_set(self, name):
        """The planes or lines of the result, as a new data set."""
        if self.operation.result == "angle":
            raise ValueError("angles cannot be added to the data")
        if not self.values:
            raise ValueError("there are no results to add")
        result = derived_set(name, self.operation.result, self.values)
        result.declination = self.declination
        return result

    def __str__(self):
        """Table with tabs, which can be pasted in a spreadsheet."""
        return "\n".join("\t".join(row) for row in [("first", "second", "result"), *self.rows])


def derived_set(name, kind, items):
    """Data set with calculated planes or lines. It counts as not saved."""
    result = DataSet(name, kind, [[item._azimuth, item._inclination] for item in items])
    result.changed = True
    return result


def fault_set(name, faults, declination=0.0):
    """Data set with calculated faults."""
    result = DataSet(name, "faults", np.column_stack([
        faults.plane.dip_direction, faults.plane.dip, faults.striation.trend,
        faults.striation.plunge, faults.sense]))
    result.changed, result.declination = True, declination
    return result


def calculate(key, first, second):
    """Combine two inputs. Each one is a DataSet or a single value (see PARSERS).

    Two data sets are combined in pairs, row by row, and must have the same length. A
    single value is combined with every row of a data set.
    """
    operation = OPERATIONS[key]
    for name, value, kind in (
            ("first", first, operation.first), ("second", second, operation.second)):
        if isinstance(value, DataSet):
            if value.kind != kind:
                raise ValueError(f"the {name} input must have {kind}, got {value.kind}")
            if not len(value):
                raise ValueError(f"{value.name} has no measurements")
    applied = {item.declination for item in (first, second) if isinstance(item, DataSet)}
    first, second = _items(first), _items(second)
    lengths = [len(v) for v in (first, second) if isinstance(v, list)]
    if len(set(lengths)) == 2:
        raise ValueError(f"the data sets have {lengths[0]} and {lengths[1]} measurements: "
                         "to combine them in pairs, they must have the same number")
    n = lengths[0] if lengths else 1
    first, second = (v if isinstance(v, list) else [v] * n for v in (first, second))
    rows, values, off = [], [], 0.0
    for a, b in zip(first, second):
        try:
            value = operation.function(a, b)
        except ValueError as error:
            text = str(error)
        else:
            values.append(value)
            text = _show(value)
            if key == "pitch":
                off = max(off, float(angle_between(a, b)))
        rows.append((_show(a), _show(b), text))
    notes = []
    if len(applied) == 2:
        notes.append("The magnetic declination applied to the two data sets is not the same.")
    if off >= _OFF_PLANE:
        notes.append(f"The lines are up to {off:.1f}° away from their planes.")
    if len(values) < n:
        notes.append(f"{n - len(values)} of {n} pairs have no result.")
    return Calculation(operation, rows, values, " ".join(notes),
                       applied.pop() if len(applied) == 1 else 0.0)


def rotated_set(item, axis, angle):
    """The rotated measurements, as a new data set."""
    if item.kind not in ("planes", "lines"):
        raise ValueError("only planes and lines can be rotated")
    if not len(item):
        raise ValueError(f"{item.name} has no measurements")
    data = rotate(item.data, axis, angle)
    return item.derive(f"{item.name}, {angle:g}° around {axis}", np.column_stack(
        [data._azimuth, data._inclination, item.values[:, 2:]]))  # the places do not change


def converted_set(item, source, target):
    """The measurements with coordinates in another system, as a new data set, and a report."""
    done = convert_coordinates(item.stations, source, target)
    places = (done.stations.y, done.stations.x) if done.target.geographic else (
        done.stations.x, done.stations.y)
    result = item.derive(f"{item.name}, {done.target}", np.column_stack(
        [item.values[:, :2], *places]), system=done.stations.system)
    result.datum = done.target.datum if done.target.geographic else None
    return result, str(done)


def group_sets(item, analysis):
    """One data set for each group of find_clusters, and one with the other measurements."""
    parts = [(f"group {i}", group.members) for i, group in enumerate(analysis.groups, 1)]
    if not parts:
        raise ValueError("no groups were found")
    grouped = np.concatenate([members for _, members in parts])
    rest = np.setdiff1d(np.arange(len(item)), grouped)
    if len(rest):
        parts.append(("no group", rest))
    return [item.derive(f"{item.name}, {name}", rows=members) for name, members in parts]
