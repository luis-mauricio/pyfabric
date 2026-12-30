"""Conversion of coordinates between systems, with the library pyproj."""

import re
import warnings
from dataclasses import dataclass

import numpy as np

try:
    from pyproj import CRS
except ModuleNotFoundError as error:
    raise ModuleNotFoundError(
        "PyFabric now needs pyproj. Install it with: pip install -r requirements.txt",
        name=error.name) from None
from pyproj.aoi import AreaOfInterest
from pyproj.crs import ProjectedCRS
from pyproj.crs.coordinate_operation import UTMConversion
from pyproj.exceptions import CRSError
from pyproj.transformer import TransformerGroup

from .maps import GEOGRAPHIC, Stations
from .notation import _simplify, format_coordinate

#: Reference systems (datums) with a name, and their EPSG codes for latitude and longitude.
DATUMS = {
    "SIRGAS 2000": 4674, "WGS 84": 4326, "SAD 69": 4618, "Corrego Alegre 1970-72": 4225,
}
_BY_NAME = {_simplify(name): name for name in DATUMS}
_UTM = re.compile(r"(.*?)[\s/,]*\bUTM\b\s*(?:zone\s*)?(?:(\d{1,2})\s*([A-Z])?)?", re.IGNORECASE)
_HALF_ZONE = 3  # degrees


def utm_parts(text):
    """Datum, zone and side ("N" or "S") of a name such as "SAD 69 / UTM 23K", or None.

    Each part that is missing is None. S is always the south, and the other letters are
    those of the bands of latitude: from C to M in the south, and from N to X in the north.
    """
    found = _UTM.fullmatch(text.strip())
    if found is None:
        return None
    datum, zone, letter = found.groups()
    if zone is not None and not 1 <= int(zone) <= 60:
        raise ValueError(f"the UTM zones go from 1 to 60, got {zone}")
    if letter is not None:
        letter = letter.upper()
        if letter in "ABIOYZ":
            raise ValueError(f"there is no UTM zone {zone}{letter}")
        letter = "S" if letter <= "M" or letter == "S" else "N"
    return _datum(datum) if datum else None, None if zone is None else int(zone), letter


def _datum(text):
    try:
        return _BY_NAME[_simplify(text)]
    except KeyError:
        raise ValueError(
            f"the system {text!r} is not known. Use one of {', '.join(DATUMS)}, or an EPSG "
            'code, such as "EPSG:2056"') from None


@dataclass(frozen=True)
class CoordinateSystem:
    """A coordinate system with a known datum. Its text can be read by coordinate_system."""

    name: str
    crs: CRS
    datum: str
    zone: int | None = None  #: of UTM

    @property
    def geographic(self):
        """Whether it has latitudes and longitudes, and not metres."""
        return self.crs.is_geographic

    @property
    def epsg(self):
        """Its EPSG code, or None."""
        if self.zone is None:
            return self.crs.to_epsg()
        try:
            return CRS.from_user_input(
                f"{self.crs.geodetic_crs.name} / UTM zone {self.zone}{self.name[-1]}").to_epsg()
        except CRSError:
            return None

    def __str__(self):
        return self.name


def coordinate_system(text, longitude=None, latitude=None):
    """The system with a name.

    - "WGS 84", "SIRGAS 2000", "SAD 69" or "Corrego Alegre 1970-72": latitude and longitude
    - "SIRGAS 2000 / UTM 23S": UTM, with the zone and N or S, or the letter of the band
    - "EPSG:2056": any other system in metres or in degrees, by its code in epsg.org

    longitude, latitude: of the data, to choose the zone if it is missing.
    """
    if isinstance(text, CoordinateSystem):
        return text
    text = str(text).strip()
    code = re.fullmatch(r"(?:EPSG\s*:?\s*)?(\d{4,6})", text, re.IGNORECASE)
    if code:
        return _from_code(int(code.group(1)))
    parts = utm_parts(text)
    if parts is None:
        datum = _datum(text)
        return CoordinateSystem(datum, CRS.from_epsg(DATUMS[datum]), datum)
    datum, zone, side = parts
    if datum is None:
        raise ValueError(
            f'write also the datum of {text!r}, such as "SIRGAS 2000 / UTM 23S". The same '
            "coordinates in another datum can be tens of metres away")
    if zone is None and longitude is not None:
        zone, side = int((longitude + 180) // 6) % 60 + 1, "S" if latitude < 0 else "N"
    if zone is None or side is None:
        raise ValueError(f'write the zone and N or S, such as "{datum} / UTM 23S"')
    crs = ProjectedCRS(UTMConversion(zone, side), geodetic_crs=CRS.from_epsg(DATUMS[datum]))
    return CoordinateSystem(f"{datum} / UTM {zone}{side}", crs, datum, zone)


def _from_code(code):
    try:
        crs = CRS.from_epsg(code)
    except CRSError:
        raise ValueError(f"there is no coordinate system EPSG:{code}") from None
    axes = {(axis.direction, axis.unit_name) for axis in crs.axis_info}
    unit = "metre" if crs.is_projected else "degree"
    if axes != {("east", unit), ("north", unit)} or crs.prime_meridian.longitude != 0:
        raise ValueError(
            f"EPSG:{code} ({crs.name}) cannot be used: only systems with latitude and longitude "
            "in degrees from Greenwich, or with easting and northing in metres")
    # The codes of the systems with a name have the same name as the others.
    datum = next((name for name, one in DATUMS.items()
                  if CRS.from_epsg(one) == CRS.from_user_input(crs.geodetic_crs)),
                 crs.geodetic_crs.name)
    if datum in DATUMS and crs.is_geographic:
        return CoordinateSystem(datum, crs, datum)
    if datum in DATUMS and crs.utm_zone:
        return coordinate_system(f"{datum} / UTM {crs.utm_zone}")
    return CoordinateSystem(f"EPSG:{code}", crs, datum)


@dataclass(frozen=True)
class Conversion:
    """Results of convert_coordinates."""

    stations: Stations  #: with the new coordinates and the same measurements
    source: CoordinateSystem
    target: CoordinateSystem
    accuracy: float | None  #: in metres; 0 if the datum is the same, None if not known
    middle: tuple  #: latitude and longitude of the middle of the data
    outside: int = 0  #: stations outside the UTM zone

    def __str__(self):
        latitude, longitude = self.middle
        if self.accuracy == 0:
            accuracy = "the datum is the same, and nothing is lost"
        elif self.accuracy is None:
            accuracy = "not known"
        else:
            accuracy = f"{self.accuracy:g} m"
        text = (f"{len(self.stations)} stations from {self.source} to {self.target}\n"
                f"Accuracy: {accuracy}\n"
                f"Middle of the data: {format_coordinate(latitude, 'latitude')} "
                f"{format_coordinate(longitude, 'longitude')}")
        if self.outside:
            text += (f"\n{self.outside} stations are outside zone {self.target.zone}. The map "
                     "is distorted if they are far from it")
        return text


def convert_coordinates(stations, source, target):
    """Convert the coordinates of Stations to another system. The azimuths do not change.

    result = convert_coordinates(stations, "SAD 69 / UTM 23S", "SIRGAS 2000")
    result.stations  # with latitudes and longitudes
    print(result)  # with the accuracy

    source: system of the coordinates, with its datum, even if they are latitudes and
        longitudes. See coordinate_system for the names.
    target: the new system. "SIRGAS 2000 / UTM", without a zone, uses that of the middle.

    It stops if there is no conversion with a known method for the place of the data.
    """
    source = coordinate_system(source)
    if source.geographic != stations.geographic:
        given = "latitudes and longitudes" if stations.geographic else "metres"
        raise ValueError(f"the coordinates are in {given}, and {source} is not")
    if not len(stations):
        raise ValueError("there are no stations to convert")
    longitude, latitude = _transform(
        source.crs, source.crs.geodetic_crs, None, stations.x, stations.y)[0]
    west, east, south, north = (
        longitude.min(), longitude.max(), latitude.min(), latitude.max())
    middle = (south + north) / 2, (west + east) / 2
    target = coordinate_system(target, middle[1], middle[0])
    area = AreaOfInterest(west - 0.01, max(south - 0.01, -90), east + 0.01, min(north + 0.01, 90))
    (x, y), accuracy = _transform(source.crs, target.crs, area, stations.x, stations.y)
    if CRS.from_user_input(source.crs.geodetic_crs) == CRS.from_user_input(
            target.crs.geodetic_crs):
        accuracy = 0.0
    names = ("longitude", "latitude") if target.geographic else ("easting", "northing")
    system = GEOGRAPHIC if target.geographic else target.name
    outside = 0
    if target.zone is not None:
        meridian = 6 * target.zone - 183
        away = np.abs((longitude - meridian + 180) % 360 - 180)
        outside = int((away > _HALF_ZONE).sum())
    moved = Stations(stations.data, **dict(zip(names, (x, y))), system=system,
                     datum=target.name if target.geographic else None)
    return Conversion(moved, source, target, accuracy, middle, outside)


def _transform(source, target, area, x, y):
    """The new x and y, and the accuracy in metres."""
    with warnings.catch_warnings():
        # A better method can need a file that is not installed. The accuracy is that of
        # the method that is used.
        warnings.simplefilter("ignore", UserWarning)
        found = TransformerGroup(source, target, always_xy=True, allow_ballpark=False,
                                 area_of_interest=area).transformers
    if not found:
        raise ValueError(
            f"there is no reliable conversion from {source.geodetic_crs.name} to "
            f"{target.geodetic_crs.name} for the place of these data. Check the system, the "
            "zone, and N or S")
    result = np.array(found[0].transform(x, y))
    if not np.isfinite(result).all():
        raise ValueError("some coordinates do not belong to this system: check the zone")
    return result, found[0].accuracy if found[0].accuracy >= 0 else None
