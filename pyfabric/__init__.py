"""PyFabric: structural geology data analysis, based on the methods of Fabric8."""

__version__ = "0.9.0"

from .clusters import find_clusters
from .coordinates import convert_coordinates, coordinate_system
from .density import density
from .ellipsoid import FlinnDiagram, HsuDiagram, ellipsoid_shape
from .fabric_shape import (
    OrientationCylindricityDiagram,
    SignificanceDiagram,
    VollmerDiagram,
    WoodcockDiagram,
    fabric_indices,
    significance,
)
from .fault_tensors import kinematic_axes, stress_inversion
from .faults import (
    Fault,
    resolved_stress,
    right_dihedra,
    stress_axes,
    stress_ratio,
    theoretical_striations,
)
from .folds import FourierDiagram, ThicknessDiagram, dip_isogons, fold_shape
from .geometry import (
    angle_between,
    correct_declination,
    intersection,
    line_from_pitch,
    pitch,
    plane_from_lines,
    rotate,
    symmetry_plane,
)
from .gis import write_stations
from .maps import Stations, StructuralMap
from .mohr import MohrDiagram, StrainMohrDiagram, strain_along_line, stress_on_plane
from .notation import parse_line, parse_plane, to_compass
from .orientation import Line, Plane
from .pictures import (
    click_points,
    ellipse_axes,
    line_angles,
    line_directions,
    picture_points,
    picture_stations,
    stereonet_points,
)
from .projection import project, unproject
from .rose import RoseDiagram, rose_sectors
from .shear import flatten, flatten_image, simple_shear, simple_shear_image
from .statistics import circular_statistics, girdle_axis, mean_orientation, principal_axes
from .stereonet import Stereonet
from .strain import (
    FryDiagram, WellmanDiagram, matrix_strain, outline_centres, projection_strain, rf_phi,
)
from .tables import (
    DataError,
    read_boundaries,
    read_centres,
    read_directions,
    read_ellipses,
    read_ellipsoids,
    read_faults,
    read_folds,
    read_lines,
    read_markers,
    read_outlines,
    read_pairs,
    read_planes,
    read_profile,
    read_thicknesses,
    read_small_circles,
    read_stations,
    read_veins,
    write_boundaries,
    write_data,
)
from .talbot import talbot, vein_axes

__all__ = [
    "DataError",
    "Fault",
    "FlinnDiagram",
    "FourierDiagram",
    "FryDiagram",
    "HsuDiagram",
    "Line",
    "MohrDiagram",
    "OrientationCylindricityDiagram",
    "Plane",
    "RoseDiagram",
    "SignificanceDiagram",
    "Stations",
    "Stereonet",
    "StrainMohrDiagram",
    "StructuralMap",
    "ThicknessDiagram",
    "VollmerDiagram",
    "WellmanDiagram",
    "WoodcockDiagram",
    "angle_between",
    "circular_statistics",
    "click_points",
    "convert_coordinates",
    "coordinate_system",
    "correct_declination",
    "density",
    "dip_isogons",
    "ellipse_axes",
    "ellipsoid_shape",
    "fabric_indices",
    "find_clusters",
    "flatten",
    "flatten_image",
    "fold_shape",
    "girdle_axis",
    "intersection",
    "kinematic_axes",
    "line_angles",
    "line_directions",
    "line_from_pitch",
    "matrix_strain",
    "mean_orientation",
    "outline_centres",
    "parse_line",
    "parse_plane",
    "picture_points",
    "picture_stations",
    "pitch",
    "plane_from_lines",
    "principal_axes",
    "project",
    "projection_strain",
    "read_boundaries",
    "read_centres",
    "read_directions",
    "read_ellipses",
    "read_ellipsoids",
    "read_faults",
    "read_folds",
    "read_lines",
    "read_markers",
    "read_outlines",
    "read_pairs",
    "read_planes",
    "read_profile",
    "read_thicknesses",
    "read_small_circles",
    "read_stations",
    "read_veins",
    "resolved_stress",
    "rf_phi",
    "right_dihedra",
    "rose_sectors",
    "rotate",
    "significance",
    "simple_shear",
    "simple_shear_image",
    "stereonet_points",
    "strain_along_line",
    "stress_axes",
    "stress_inversion",
    "stress_on_plane",
    "stress_ratio",
    "symmetry_plane",
    "talbot",
    "theoretical_striations",
    "to_compass",
    "unproject",
    "vein_axes",
    "write_boundaries",
    "write_data",
    "write_stations",
]
