"""pyfabric: structural geology data analysis, based on the methods of Fabric8."""

from .geometry import (
    angle_between,
    intersection,
    line_from_pitch,
    pitch,
    plane_from_lines,
    rotate,
    symmetry_plane,
)
from .notation import parse_line, parse_plane, to_compass
from .orientation import Line, Plane
from .projection import project, unproject
from .stereonet import Stereonet
from .tables import (
    DataError,
    read_lines,
    read_pairs,
    read_planes,
    read_small_circles,
    write_data,
)

__all__ = [
    "DataError",
    "Line",
    "Plane",
    "Stereonet",
    "angle_between",
    "intersection",
    "line_from_pitch",
    "parse_line",
    "parse_plane",
    "pitch",
    "plane_from_lines",
    "project",
    "read_lines",
    "read_pairs",
    "read_planes",
    "read_small_circles",
    "rotate",
    "symmetry_plane",
    "to_compass",
    "unproject",
    "write_data",
]
