"""Read and save points with measurements in the files of GIS programs, such as QGIS.

GeoJSON follows RFC 7946, and GeoPackage follows the standard of the OGC, which is a
SQLite database. Shapefiles are only read, because they cut the names of the columns.
"""

import codecs
import json
import math
import sqlite3
import struct
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

try:
    import shapefile
except ModuleNotFoundError as error:
    raise ModuleNotFoundError(
        "PyFabric now needs pyshp. Install it with: pip install -r requirements.txt",
        name=error.name) from None
from pyproj import CRS
from pyproj.exceptions import CRSError

from .coordinates import convert_coordinates, coordinate_system
from .maps import GEOGRAPHIC, Stations
from .notation import _simplify
from .orientation import Plane

SUFFIXES = (".geojson", ".json", ".gpkg", ".shp")
_NOT_POINTS = "{} has lines, polygons or groups of points. Only single points can be read"
_ENVELOPES = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}  # bytes before the geometry
#: Names of columns that a shapefile cuts to 10 characters.
_CUT = {name[:10]: name for name in ("dip_direction", "inclination", "orientation")}
#: Names of attributes that would be confused with the coordinates of the points.
_PLACES = {
    ("longitude", "latitude"): {"longitude", "long", "lon", "lng", "latitude", "lat"},
    ("easting", "northing"): {"easting", "east", "e", "utme", "x", "este", "leste",
                              "northing", "north", "n", "utmn", "y", "norte"},
}


def is_gis(path):
    """Whether the file is of a GIS program, by its extension."""
    return Path(path).suffix.lower() in SUFFIXES


@dataclass(frozen=True)
class Layer:
    """Points of a file as a table of texts, with the coordinates in the last two columns."""

    names: list
    rows: list
    system: str | None  #: "geographic", the name of a system in metres, or None if not known
    datum: str | None  #: of latitudes and longitudes


def layer_names(path):
    """Names of the layers with points. Only a GeoPackage can have more than one."""
    path = Path(path)
    if path.suffix.lower() != ".gpkg":
        return [path.stem]
    with closing(_connect(path)) as base:
        return [name for name, *_ in _point_layers(base, path)]


def read_layer(path, layer=0):
    """The points of a layer, given by its position or name."""
    path = Path(path)
    if path.suffix.lower() == ".gpkg":
        names, rows, points, system = _read_geopackage(path, layer)
    elif path.suffix.lower() == ".shp":
        names, rows, points, system = _read_shapefile(path)
    else:
        names, rows, points, system = _read_geojson(path)
    if system is None or system == GEOGRAPHIC:  # not known
        datum = None
    else:
        system = coordinate_system(system)
        datum = system.name if system.geographic else None
        system = GEOGRAPHIC if system.geographic else system.name
    places = ("longitude", "latitude") if system == GEOGRAPHIC else ("easting", "northing")
    names = [f"{name}_original" if _simplify(name) in _PLACES[places] else name for name in names]
    rows = [[*map(_text, row), *map(_text, point or (None, None))]
            for row, point in zip(rows, points)]
    return Layer([*names, *places], rows, system, datum)


def _text(value):
    """A value as it would be in a CSV file."""
    if value is None or isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float) and math.isfinite(value):
        return np.format_float_positional(value, trim="-")
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _point(values):
    """x and y, or None if they are empty."""
    x, y = map(float, values[:2])
    return None if math.isnan(x) or math.isnan(y) else (x, y)


# GeoJSON

def _read_geojson(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        raise ValueError(f"{path.name} is not a valid GeoJSON file: {error}") from None
    kind = data.get("type") if isinstance(data, dict) else None
    features = data.get("features") if kind == "FeatureCollection" else (
        [data] if kind == "Feature" else None)
    if not isinstance(features, list) or not all(isinstance(one, dict) for one in features):
        raise ValueError(f"{path.name} is not a GeoJSON file with features")
    points = [_geojson_point(one.get("geometry"), path) for one in features]
    attributes = [one.get("properties") or {} for one in features]
    names = list(dict.fromkeys(name for one in attributes for name in one))
    system = _geojson_system(data.get("crs"), path)
    if coordinate_system(system).geographic and any(
            abs(x) > 180 or abs(y) > 90 for x, y in filter(None, points)):
        raise ValueError(f"the coordinates of {path.name} are not longitudes and latitudes, and "
                         "it does not tell their system. Save it again in WGS 84")
    return names, [[one.get(name) for name in names] for one in attributes], points, system


def _geojson_point(geometry, path):
    if geometry is None:
        return None
    try:
        kind, places = geometry["type"], geometry["coordinates"]
        if kind == "MultiPoint" and len(places) == 1:
            kind, places = "Point", places[0]
        if kind == "Point":
            return _point(places) if places else None
    except (KeyError, TypeError, ValueError):
        if not isinstance(geometry, dict) or geometry.get("type") != "GeometryCollection":
            raise ValueError(f"{path.name} has a geometry that cannot be read") from None
    raise ValueError(_NOT_POINTS.format(path.name))


def _geojson_system(crs, path):
    """WGS 84 in the standard. Files of before 2016, and some of QGIS, can have another one."""
    if crs is None:
        return "WGS 84"
    try:
        name = str(crs["properties"]["name"])
    except (KeyError, TypeError):
        name = ""
    if name.upper().endswith("CRS84"):
        return "WGS 84"
    code = name.rsplit(":", 1)[-1]
    if "EPSG" not in name.upper() or not code.isdecimal():
        raise ValueError(f"the coordinate system of {path.name} is not known: {name or crs}")
    return f"EPSG:{code}"


def _write_geojson(path, stations, columns):
    # 8 decimal places are about 1 mm.
    features = [{"type": "Feature", "properties": dict(zip(columns, row)),
                 "geometry": {"type": "Point", "coordinates": [round(x, 8), round(y, 8)]}}
                for x, y, row in zip(stations.x.tolist(), stations.y.tolist(),
                                     zip(*columns.values()))]
    lines = ",\n".join(json.dumps(one, ensure_ascii=False, allow_nan=False) for one in features)
    path.write_text(f'{{"type": "FeatureCollection", "features": [\n{lines}\n]}}\n',
                    encoding="utf-8")


# GeoPackage

def _connect(path):
    """Open only to read. sqlite3 would create a file that does not exist."""
    if not path.exists():
        raise FileNotFoundError(f"there is no file {path}")
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)


def _quoted(name):
    return '"' + name.replace('"', '""') + '"'


def _all_layers(base, path):
    """Name, column of the geometry, its type and system of each layer."""
    try:
        return base.execute(
            "SELECT c.table_name, g.column_name, g.geometry_type_name, g.srs_id "
            "FROM gpkg_contents c JOIN gpkg_geometry_columns g ON "
            "lower(c.table_name) = lower(g.table_name) WHERE c.data_type = 'features' "
            "ORDER BY c.rowid").fetchall()
    except sqlite3.Error as error:
        raise ValueError(f"{path.name} is not a valid GeoPackage: {error}") from None


def _point_layers(base, path):
    found = [one for one in _all_layers(base, path)
             if one[2].upper() in ("POINT", "MULTIPOINT", "GEOMETRY")]
    if not found:
        raise ValueError(f"{path.name} has no layer with points")
    return found


def _read_geopackage(path, layer):
    with closing(_connect(path)) as base:
        layers = _point_layers(base, path)
        try:
            table, geometry, _, srs = layers[layer] if isinstance(layer, int) else next(
                one for one in layers if one[0] == layer)
        except (IndexError, StopIteration):
            raise ValueError(f"{path.name} has no layer {layer!r} with points. It has "
                             f"{', '.join(name for name, *_ in layers)}") from None
        try:
            # The key only numbers the rows, and binary values have no text.
            names = [name for _, name, kind, _, _, key in base.execute(
                f"PRAGMA table_info({_quoted(table)})")
                if not key and name.lower() != geometry.lower() and "BLOB" not in kind.upper()]
            rows = base.execute(
                f"SELECT {', '.join(map(_quoted, [geometry, *names]))} "
                f"FROM {_quoted(table)}").fetchall()
            system = base.execute(
                "SELECT organization, organization_coordsys_id, definition "
                "FROM gpkg_spatial_ref_sys WHERE srs_id = ?", (srs,)).fetchone()
        except sqlite3.Error as error:
            raise ValueError(f"{path.name} cannot be read: {error}") from None
    points = [_geopackage_point(row[0], path) for row in rows]
    return names, [row[1:] for row in rows], points, _geopackage_system(srs, system, path)


def _geopackage_system(srs, found, path):
    if srs in (0, -1):  # not defined: longitude and latitude, or others
        return GEOGRAPHIC if srs == 0 else None
    if found is not None:
        organization, code, definition = found
        if str(organization).upper() == "EPSG":
            return f"EPSG:{code}"
        return _defined_system(definition, path)
    raise _without_code(path)


def _defined_system(definition, path):
    """EPSG code of a system that is described in WKT."""
    try:
        code = CRS.from_wkt(definition).to_epsg()
    except CRSError:
        code = None
    if code is None:
        raise _without_code(path)
    return f"EPSG:{code}"


def _without_code(path):
    return ValueError(f"the coordinate system of {path.name} has no EPSG code. Save the file "
                      "again in another system, such as WGS 84")


def _geopackage_point(blob, path):
    if blob is None:
        return None
    try:
        if blob[:2] != b"GP":
            raise ValueError
        start = 8 + _ENVELOPES[blob[3] >> 1 & 7]
        if blob[3] & 16:  # empty
            return None
        kind, values = _well_known(blob, start)
        if kind == 4:  # a group of points
            if values != 1:
                raise NotImplementedError
            kind, values = _well_known(blob, start + 9)
        if kind == 1:
            return _point(values)
    except (ValueError, KeyError, IndexError, TypeError, struct.error):
        raise ValueError(f"{path.name} has a geometry that cannot be read") from None
    except NotImplementedError:
        pass
    raise ValueError(_NOT_POINTS.format(path.name))


def _well_known(blob, start):
    """Type of a geometry in WKB, and the x and y of a point or the number of parts."""
    order = "<" if blob[start] else ">"
    kind = (struct.unpack_from(f"{order}I", blob, start + 1)[0] & 0x0FFFFFFF) % 1000
    form = "dd" if kind == 1 else "I"
    values = struct.unpack_from(order + form, blob, start + 5)
    return kind, values if kind == 1 else values[0]


_TABLES = """
PRAGMA application_id = 1196444487;
PRAGMA user_version = 10300;
CREATE TABLE gpkg_spatial_ref_sys (
    srs_name TEXT NOT NULL, srs_id INTEGER PRIMARY KEY, organization TEXT NOT NULL,
    organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT);
CREATE TABLE gpkg_contents (
    table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE,
    description TEXT DEFAULT '',
    last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER,
    CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
CREATE TABLE gpkg_geometry_columns (
    table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL,
    srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL,
    CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name),
    CONSTRAINT uk_gc_table_name UNIQUE (table_name),
    CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name),
    CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys (srs_id));
"""


def _write_geopackage(path, stations, columns, system):
    code = system.epsg
    if code is None:
        raise ValueError(f"{system} has no EPSG code. Convert the coordinates to another system")
    if path.exists():
        with closing(_connect(path)) as base:
            _all_layers(base, path)  # it is a GeoPackage
            others = [name for name, in base.execute("SELECT table_name FROM gpkg_contents")
                      if name != path.stem]
        if others:
            raise ValueError(f"{path.name} has other layers, which would be lost: "
                             f"{', '.join(others)}. Choose another name")
    if any(path.with_name(path.name + end).exists() for end in ("-wal", "-journal")):
        raise ValueError(f"{path.name} is open in another program. Close it there first")
    table, x, y = path.stem, stations.x.tolist(), stations.y.tolist()
    kinds = {int: "INTEGER", float: "REAL", str: "TEXT"}
    with closing(sqlite3.connect(":memory:")) as base:
        base.executescript(_TABLES)
        systems = {-1: ("Undefined cartesian SRS", -1, "NONE", -1, "undefined"),
                   0: ("Undefined geographic SRS", 0, "NONE", 0, "undefined")}
        for one in (4326, code):
            crs = CRS.from_epsg(one)
            systems[one] = (crs.name, one, "EPSG", one, crs.to_wkt("WKT1_GDAL"))
        base.executemany(
            "INSERT INTO gpkg_spatial_ref_sys VALUES (?, ?, ?, ?, ?, NULL)", systems.values())
        fields = "".join(
            f", {_quoted(name)} "
            f"{next((kinds[type(v)] for v in values if v is not None), 'TEXT')}"
            for name, values in columns.items())
        base.execute(f"CREATE TABLE {_quoted(table)} "
                     f"(fid INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, geom POINT{fields})")
        base.execute(
            "INSERT INTO gpkg_contents (table_name, data_type, identifier, min_x, min_y, max_x, "
            "max_y, srs_id) VALUES (?, 'features', ?, ?, ?, ?, ?, ?)",
            (table, table, min(x), min(y), max(x), max(y), code))
        base.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geom', 'POINT', ?, 0, 0)",
                     (table, code))
        header = struct.pack("<2sBBi", b"GP", 0, 1, code)
        points = [header + struct.pack("<BIdd", 1, 1, *one) for one in zip(x, y)]
        names = ", ".join(map(_quoted, ["geom", *columns]))
        base.executemany(
            f"INSERT INTO {_quoted(table)} ({names}) "
            f"VALUES ({', '.join('?' * (len(columns) + 1))})", zip(points, *columns.values()))
        base.commit()
        path.write_bytes(base.serialize())


# Shapefile

def _part(path, suffix):
    """One of the files of a shapefile, or None. The case of the names can be different."""
    return next((one for one in sorted(path.parent.iterdir())
                 if one.stem == path.stem and one.suffix.lower() == suffix), None)


def _read_shapefile(path):
    if not path.exists():
        raise FileNotFoundError(f"there is no file {path}")
    table, page, system = (_part(path, suffix) for suffix in (".dbf", ".cpg", ".prj"))
    if table is None:
        raise ValueError(f"{path.name} needs the file {path.stem}.dbf, which has the "
                         "measurements, in the same folder")
    encodings = ["utf-8", "latin-1"]  # the last one reads everything
    if page is not None:
        name = page.read_text("latin-1").strip().split(" ")[-1]
        try:
            encodings.insert(0, codecs.lookup(f"cp{name}" if name.isdecimal() else name).name)
        except LookupError:
            pass
    for encoding in encodings:
        try:
            names, rows, shapes = _read_shapes(path, table, encoding)
            break
        except UnicodeError:
            continue
        except shapefile.ShapefileException as error:
            if encoding != encodings[-1]:  # the last versions also use it for the encoding
                continue
            raise ValueError(f"{path.name} is not a valid shapefile: {error}") from None
        except (ValueError, KeyError, IndexError, TypeError, struct.error):
            raise ValueError(f"{path.name} is not a valid shapefile") from None
    points = [_shapefile_point(*shape, path) for shape in shapes]
    if system is not None:
        system = _defined_system(system.read_text("latin-1"), path)
    elif all(abs(x) <= 180 and abs(y) <= 90 for x, y in filter(None, points)):
        system = GEOGRAPHIC
    names = [name if _CUT.get(name.lower()) in (None, *names) else _CUT[name.lower()]
             for name in names]
    return names, rows, points, system


def _checked(reader):
    """The reader, if the file starts as all shapefiles do. pyshp does not look at it."""
    reader.shp.seek(0)
    if reader.shp.read(4) != b"\x00\x00\x27\x0a":
        raise ValueError
    return reader


def _read_shapes(path, table, encoding):
    """Names, rows, and the type and points of each geometry."""
    with path.open("rb") as shapes, table.open("rb") as records, \
            _checked(shapefile.Reader(shp=shapes, dbf=records, encoding=encoding)) as reader:
        names = [field[0] for field in reader.fields if field[0] != "DeletionFlag"]
        found = [(list(one.record), one.shape.shapeType, list(getattr(one.shape, "points", [])))
                 for one in reader.iterShapeRecords()]
    return names, [row for row, *_ in found], [shape for _, *shape in found]


def _shapefile_point(kind, points, path):
    if kind == shapefile.NULL:
        return None
    if kind % 10 not in (1, 8) or len(points) != 1:  # a point or a group, also with z or m
        raise ValueError(_NOT_POINTS.format(path.name))
    return _point(points[0])


# Both

def _column(values, size):
    """A column with only whole numbers, only numbers or only texts, and None if empty."""
    values = np.broadcast_to(np.asarray(values, dtype=object), size).tolist()
    values = [None if v is None or v == "" or v != v else v for v in values]
    if all(v is None or isinstance(v, (int, float, np.number)) for v in values):
        values = [None if v is None else round(float(v), 6) for v in values]
        if all(v is None or math.isfinite(v) for v in values):
            whole = all(v is None or v.is_integer() and abs(v) < 2**53 for v in values)
            return [int(v) if whole and v is not None else v for v in values]
    return [None if v is None else str(v) for v in values]


def write_stations(path, stations, *, system=None, overwrite=False, **values):
    """Save Stations to a GeoJSON (.geojson) or GeoPackage (.gpkg) file, for a GIS program.

    write_stations("bedding.gpkg", stations, system="SIRGAS 2000 / UTM 23S")
    write_stations("bedding.geojson", stations, lithology=names)

    system: the coordinate system, with its datum, if the stations do not tell it. See
        coordinate_system for the names.
    values: other columns, one value for each station.
    overwrite: True replaces an existing file. A GeoPackage with other layers is never
        replaced.

    A GeoPackage keeps the coordinates. GeoJSON only has latitudes and longitudes in WGS 84,
    so the others are converted, and the result is the Conversion, with its accuracy. If
    nothing was converted, the result is None.
    """
    path = Path(path)
    if path.suffix.lower() not in (".geojson", ".gpkg"):
        raise ValueError(f"cannot save {path.name}: use .geojson or .gpkg")
    if not isinstance(stations, Stations):
        raise TypeError(f"expected Stations, got {type(stations).__name__}")
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists; use overwrite=True to replace it")
    if not len(stations):
        raise ValueError("there are no stations to save")
    system = system or (stations.datum if stations.geographic else stations.system)
    if system is None:
        raise ValueError('the datum of the coordinates is not known: use system="WGS 84", for '
                         "example")
    system = coordinate_system(system)
    if system.geographic != stations.geographic:
        given = "latitudes and longitudes" if stations.geographic else "metres"
        raise ValueError(f"the coordinates are in {given}, and {system} is not")
    data = stations.data
    first = ("dip_direction", "dip") if isinstance(data, Plane) else ("trend", "plunge")
    columns, taken = {}, {"fid", "geom"}
    for name, column in {**dict(zip(first, (data._azimuth, data._inclination))), **values}.items():
        if name in first and name in columns:
            raise ValueError(f"two columns with the name {name!r}")
        while name.lower() in taken:  # GeoPackage does not tell Dip from dip
            name = f"{name}_original"
        taken.add(name.lower())
        try:
            columns[name] = _column(column, len(stations))
        except ValueError:
            raise ValueError(f"{name} needs one value for each of the {len(stations)} "
                             "stations") from None
    done = None
    if path.suffix.lower() == ".gpkg":
        try:
            _write_geopackage(path, stations, columns, system)
        except sqlite3.Error as error:
            raise ValueError(f"{path.name} cannot be saved: {error}") from None
    else:
        if system.name != "WGS 84":
            done = convert_coordinates(stations, system, "WGS 84")
            stations = done.stations
        _write_geojson(path, stations, columns)
    return done
