"""Files of GIS programs. They were also compared with GDAL, which the tests do not use."""

import json
import sqlite3
import struct

import numpy as np
import pytest
import shapefile
from pyproj import CRS

from pyfabric import (
    Line, Plane, Stations, coordinate_system, read_planes, read_stations, write_stations,
)
from pyfabric.gis import layer_names, read_layer


def places(**options):
    return Stations(Plane([120, 135.5], [30, 40]), latitude=[-22.95, 0.000004],
                    longitude=[-43.2, 7], **options)


def metres(system="SIRGAS 2000 / UTM 23S"):
    return Stations(Line([10, 20], [30, 40]), easting=[683000.25, 684000],
                    northing=[7461000, 7462345.678], system=system)


def test_geojson(tmp_path):
    path = tmp_path / "a.geojson"
    assert write_stations(path, places(datum="WGS 84"), site=["é", ""], number=[1, 2]) is None
    data = json.loads(path.read_text("utf-8"))
    assert "crs" not in data and data["features"][0] == {
        "type": "Feature", "geometry": {"type": "Point", "coordinates": [-43.2, -22.95]},
        "properties": {"dip_direction": 120, "dip": 30, "site": "é", "number": 1}}
    assert data["features"][1]["properties"]["site"] is None
    new = read_stations(path, "planes")
    np.testing.assert_allclose((new.y, new.x), ([-22.95, 0.000004], [-43.2, 7]))
    np.testing.assert_allclose(new.data.dip_direction, [120, 135.5])
    assert (new.system, new.datum) == ("geographic", "WGS 84")
    np.testing.assert_allclose(read_planes(path).dip, [30, 40])


def test_geojson_is_always_in_wgs_84(tmp_path):
    path = tmp_path / "a.geojson"
    done = write_stations(path, metres("SAD 69 / UTM 23S"))
    assert done.accuracy == 5 and done.target.name == "WGS 84"
    new = read_stations(path, "lines")
    np.testing.assert_allclose(new.x, done.stations.x, atol=1e-8)
    assert -43.3 < new.x[0] < -43.2 and new.datum == "WGS 84"


@pytest.mark.parametrize("stations, kind, system, datum, code", [
    (metres(), "lines", "SIRGAS 2000 / UTM 23S", None, 31983),
    (metres("EPSG:2056"), "lines", "EPSG:2056", None, 2056),
    (metres("SAD 69 / UTM 23K"), "lines", "SAD 69 / UTM 23S", None, 29193),
    (places(datum="SIRGAS 2000"), "planes", "geographic", "SIRGAS 2000", 4674),
    (places(datum="EPSG:4230"), "planes", "geographic", "EPSG:4230", 4230),
])
def test_geopackage(tmp_path, stations, kind, system, datum, code):
    path = tmp_path / "my beds.gpkg"
    assert write_stations(path, stations, site=["a", None], Dip=[1.5, np.nan], fid=[7, 8]) is None
    new = read_stations(path, kind, columns=None if kind == "lines" else {
        "dip_direction": "dip_direction", "dip": "dip", "latitude": "latitude",
        "longitude": "longitude"})
    np.testing.assert_array_equal((new.x, new.y), (stations.x, stations.y))
    np.testing.assert_allclose(new.data._azimuth, stations.data._azimuth)
    assert (new.system, new.datum) == (system, datum)
    raw = path.read_bytes()
    assert raw[:15] == b"SQLite format 3" and raw[68:72] == b"GPKG"
    base = sqlite3.connect(path)
    assert base.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert not base.execute("PRAGMA foreign_key_check").fetchall()
    assert base.execute("SELECT srs_id FROM gpkg_contents").fetchall() == [(code,)]
    assert {0, -1, 4326, code} == {
        row[0] for row in base.execute("SELECT srs_id FROM gpkg_spatial_ref_sys")}
    base.close()
    names = read_layer(path).names
    assert "fid_original" in names and layer_names(path) == ["my beds"]
    assert ("Dip_original" in names) == (kind == "planes")


def test_codes_of_the_utm_zones():
    for name, codes in (("WGS 84", {**{f"{z}N": 32600 + z for z in range(1, 61)},
                                    **{f"{z}S": 32700 + z for z in range(1, 61)}}),
                        ("SIRGAS 2000", {f"{z}S": 31960 + z for z in range(17, 26)}),
                        ("SAD 69", {f"{z}S": 29170 + z for z in range(18, 26)}),
                        ("Corrego Alegre 1970-72", {f"{z}S": 22500 + z for z in range(21, 26)})):
        for zone, code in codes.items():
            system = coordinate_system(f"{name} / UTM {zone}")
            assert system.epsg == code and coordinate_system(f"EPSG:{code}").name == system.name
    assert coordinate_system("SAD 69 / UTM 40N").epsg is None


def test_no_layer_is_lost(tmp_path):
    path = tmp_path / "a.gpkg"
    write_stations(path, metres())
    with pytest.raises(FileExistsError):
        write_stations(path, metres())
    write_stations(path, metres(), overwrite=True)
    other = tmp_path / "b.gpkg"
    path.rename(other)
    before = other.read_bytes()
    with pytest.raises(ValueError, match="other layers.*: a"):
        write_stations(other, metres(), overwrite=True)
    assert other.read_bytes() == before
    write_stations(path, metres())
    (tmp_path / "a.gpkg-wal").touch()
    with pytest.raises(ValueError, match="open in another program"):
        write_stations(path, metres(), overwrite=True)


def test_what_cannot_be_saved(tmp_path):
    with pytest.raises(ValueError, match="datum"):
        write_stations(tmp_path / "a.gpkg", places())
    with pytest.raises(ValueError, match="also the datum"):
        write_stations(tmp_path / "a.gpkg", metres("UTM 23K"))
    with pytest.raises(ValueError, match="in metres"):
        write_stations(tmp_path / "a.gpkg", metres(), system="WGS 84")
    with pytest.raises(ValueError, match="no EPSG code"):
        write_stations(tmp_path / "a.gpkg", metres("SAD 69 / UTM 40N"))
    with pytest.raises(ValueError, match="one value for each"):
        write_stations(tmp_path / "a.gpkg", metres(), site=["a", "b", "c"])
    with pytest.raises(ValueError, match="use .geojson"):
        write_stations(tmp_path / "a.shp", metres())
    assert not list(tmp_path.iterdir())


def feature(geometry, **properties):
    return {"type": "Feature", "geometry": geometry, "properties": properties}


def collection(tmp_path, *features, **others):
    path = tmp_path / "a.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features, **others}))
    return path


def point(*places):
    return {"type": "Point", "coordinates": places}


def test_geojson_of_other_programs(tmp_path):
    beds = [feature(point(683000, 7461000, 12.5), dip=30, dip_direction=120, lat=5),
            feature({"type": "MultiPoint", "coordinates": [[683001, 7461000]]},
                    dip="45,5", dip_direction=1e-5, tags=["a"], ok=True)]
    path = collection(tmp_path, *beds, crs={
        "type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::31983"}})
    new = read_stations(path, "planes")
    assert new.system == "SIRGAS 2000 / UTM 23S" and new.x.tolist() == [683000, 683001]
    assert new.data.dip.tolist() == [30, 45.5]
    layer = read_layer(path)
    assert layer.names == ["dip", "dip_direction", "lat", "tags", "ok", "easting", "northing"]
    assert layer.rows[1] == ["45,5", "0.00001", None, '["a"]', "true", "683001", "7461000"]
    with pytest.raises(ValueError, match="leave out"):
        read_stations(path, "planes", system="UTM 23K")
    crs84 = {"properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}}
    assert read_layer(collection(tmp_path, feature(point(1, 2)), crs=crs84)).datum == "WGS 84"
    # A point without a place is a row with a problem, and the others can be read.
    path = collection(tmp_path, feature(None, dip=1, dip_direction=2),
                      feature(point(1, 2), dip=3, dip_direction=4))
    with pytest.raises(ValueError, match="row 2: missing value"):
        read_stations(path, "planes")
    with pytest.warns(UserWarning, match="skipped"):
        assert len(read_stations(path, "planes", on_error="skip")) == 1


@pytest.mark.parametrize("data, message", [
    ("{", "not a valid GeoJSON"), ("[1]", "with features"),
    ('{"type": "Topology"}', "with features"),
    ([feature({"type": "LineString", "coordinates": [[0, 0], [1, 1]]})], "Only single points"),
    ([feature({"type": "MultiPoint", "coordinates": [[0, 0], [1, 1]]})], "Only single points"),
    ([feature({"type": "GeometryCollection", "geometries": []})], "Only single points"),
    ([feature({"type": "Point", "coordinates": ["a", 1]})], "cannot be read"),
    ([feature(point(683000, 7461000))], "are not longitudes and latitudes"),
])
def test_wrong_geojson(tmp_path, data, message):
    path = tmp_path / "a.geojson"
    if isinstance(data, str):
        path.write_text(data)
    else:
        path = collection(tmp_path, *data)
    with pytest.raises(ValueError, match=message):
        read_layer(path)


def change(path, *commands):
    base = sqlite3.connect(path)
    for command in commands:
        base.execute(*command)
    base.commit()
    base.close()


def test_geopackage_of_other_programs(tmp_path):
    path = tmp_path / "a.gpkg"
    write_stations(path, metres(), photo=["x", "y"])
    # Big-endian, with an envelope and the height, inside a group with one point.
    blob = (b"GP\0\x02" + struct.pack(">i4d", 31983, 1, 1, 2, 2) + struct.pack(">BII", 0, 1004, 1)
            + struct.pack(">BI3d", 0, 1001, 5.5, 6.5, 7))
    change(path, ("UPDATE a SET geom = ? WHERE fid = 1", (blob,)))
    assert read_layer(path).rows[0] == ["10", "30", "x", "5.5", "6.5"]
    empty = b"GP\0\x11" + struct.pack("<iBI2d", 31983, 1, 1, np.nan, np.nan)
    change(path, ("UPDATE a SET geom = ? WHERE fid = 1", (empty,)))
    assert read_layer(path).rows[0][-2:] == [None, None]
    line = b"GP\0\x01" + struct.pack("<iBII4d", 31983, 1, 2, 2, 0, 0, 1, 1)
    change(path, ("UPDATE a SET geom = ? WHERE fid = 1", (line,)))
    with pytest.raises(ValueError, match="Only single points"):
        read_layer(path)
    change(path, ("UPDATE a SET geom = ? WHERE fid = 1", (b"GP\0",)))
    with pytest.raises(ValueError, match="cannot be read"):
        read_layer(path)
    with pytest.raises(ValueError, match="no layer 'b'.*It has a"):
        read_layer(path, "b")
    change(path, ("UPDATE gpkg_geometry_columns SET geometry_type_name = 'LINESTRING'",))
    with pytest.raises(ValueError, match="no layer with points"):
        read_layer(path)


def test_geopackage_systems(tmp_path):
    path = tmp_path / "a.gpkg"
    write_stations(path, metres())
    # Another number in the file, but the definition is known.
    change(path, ("UPDATE gpkg_spatial_ref_sys SET organization = 'x' WHERE srs_id = 31983",))
    assert read_layer(path).system == "SIRGAS 2000 / UTM 23S"
    change(path, ("UPDATE gpkg_spatial_ref_sys SET definition = 'x' WHERE srs_id = 31983",))
    with pytest.raises(ValueError, match="no EPSG code"):
        read_layer(path)
    change(path, ("UPDATE gpkg_geometry_columns SET srs_id = -1",))
    with pytest.raises(ValueError, match="does not tell"):
        read_stations(path, "lines")
    assert read_stations(path, "lines", system="UTM 23K").system == "UTM 23K"


def test_damaged_geopackage(tmp_path):
    path = tmp_path / "a.gpkg"
    with pytest.raises(FileNotFoundError):
        read_layer(path)
    assert not path.exists()
    path.write_bytes(b"not a database, but some other file")
    with pytest.raises(ValueError, match="not a valid GeoPackage"):
        layer_names(path)


FIELDS = [("dip_direct", "N", 6, 1), ("dip", "N", 4), ("site", "C", 20)]


def make_shapefile(path, *shapes, kind=shapefile.POINT, system="EPSG:31983", encoding="utf-8",
                   fields=FIELDS, rows=((120, 30, "é"), (130.5, 40, ""))):
    with shapefile.Writer(str(path), shapeType=kind, encoding=encoding) as file:
        for field in fields:
            file.field(*field)
        for shape, row in zip(shapes, rows):
            file.null() if shape is None else getattr(file, shape[0])(*shape[1:])
            file.record(*row)
    if system is not None:
        path.with_suffix(".prj").write_text(CRS(system).to_wkt("WKT1_ESRI"))
    return path


def test_shapefile(tmp_path):
    path = make_shapefile(tmp_path / "beds.shp", ("point", 683000.25, 7461000), ("point", 1, 2))
    new = read_stations(path, "planes")
    assert (new.system, new.datum) == ("SIRGAS 2000 / UTM 23S", None)
    assert (new.x.tolist(), new.y.tolist()) == ([683000.25, 1], [7461000, 2])
    assert new.data.dip_direction.tolist() == [120, 130.5] and new.data.dip.tolist() == [30, 40]
    layer = read_layer(path)  # the name was cut to 10 characters
    assert layer.names == ["dip_direction", "dip", "site", "easting", "northing"]
    assert layer.rows[0][2] == "é" and layer_names(path) == ["beds"]
    for end in ("shp", "dbf", "prj"):
        (tmp_path / f"beds.{end}").rename(tmp_path / f"BEDS.{end.upper()}")
    assert read_layer(tmp_path / "BEDS.SHP") == layer
    with pytest.raises(ValueError, match="cannot save"):
        write_stations(path, new)


@pytest.mark.parametrize("page, encoding", [
    (None, "utf-8"), (None, "latin-1"), ("UTF-8", "utf-8"), ("ISO-8859-1", "latin-1"),
    ("1250", "cp1250"), ("ANSI 1250", "cp1250"), ("what", "utf-8")])
def test_letters_of_a_shapefile(tmp_path, page, encoding):
    text = "Ł" if encoding == "cp1250" else "ção"
    path = make_shapefile(tmp_path / "a.shp", ("point", 1, 2), encoding=encoding,
                          rows=[(1, 2, text)])
    if page is not None:
        path.with_suffix(".cpg").write_text(page)
    assert read_layer(path).rows[0][2] == text


def test_geometries_of_a_shapefile(tmp_path):
    for kind, shape in ((shapefile.POINTZ, ("pointz", 1, 2, 500)),
                        (shapefile.POINTM, ("pointm", 1, 2, 5)),
                        (shapefile.MULTIPOINT, ("multipoint", [[1, 2]]))):
        path = make_shapefile(tmp_path / f"{kind}.shp", shape, None, kind=kind, system="EPSG:4326")
        layer = read_layer(path)
        assert [row[-2:] for row in layer.rows] == [["1", "2"], [None, None]]
        assert (layer.system, layer.datum) == ("geographic", "WGS 84")
    for kind, shape in ((shapefile.MULTIPOINT, ("multipoint", [[1, 2], [3, 4]])),
                        (shapefile.POLYLINE, ("line", [[[1, 2], [3, 4]]]))):
        with pytest.raises(ValueError, match="Only single points"):
            read_layer(make_shapefile(tmp_path / f"other_{kind}.shp", shape, kind=kind))


def test_shapefile_without_a_system(tmp_path):
    path = make_shapefile(tmp_path / "a.shp", ("point", 683000, 7461000), system=None)
    with pytest.raises(ValueError, match="does not tell"):
        read_stations(path, "planes")
    assert read_stations(path, "planes", system="UTM 23K").system == "UTM 23K"
    path = make_shapefile(tmp_path / "b.shp", ("point", -43, -22), system=None)
    new = read_stations(path, "planes")
    assert (new.system, new.datum) == ("geographic", None)
    path.with_suffix(".prj").write_text("LOCAL")
    with pytest.raises(ValueError, match="no EPSG code"):
        read_layer(path)


def test_wrong_shapefiles(tmp_path):
    path = tmp_path / "a.shp"
    with pytest.raises(FileNotFoundError):
        read_layer(path)
    make_shapefile(path, ("point", 1, 2))
    path.write_bytes(b"abc" * 50)
    with pytest.raises(ValueError, match="not a valid shapefile"):
        read_layer(path)
    path.with_suffix(".dbf").unlink()
    with pytest.raises(ValueError, match="needs the file a.dbf"):
        read_layer(path)


def test_cut_names_do_not_repeat(tmp_path):
    path = make_shapefile(
        tmp_path / "a.shp", ("point", 1, 2), rows=[("120/30", "x", 7)],
        fields=[("Orientatio", "C", 9), ("inclinatio", "C", 5), ("lat", "N", 5)])
    assert read_layer(path).names[:3] == ["orientation", "inclination", "lat"]
