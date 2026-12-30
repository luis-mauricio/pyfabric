"""Read orientations and coordinates written as text, such as "120/30" or "22°57.5'S"."""

import re
import unicodedata
from decimal import Decimal

from .orientation import Line, Plane, gon_to_degrees

_COMPASS = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}
_NUMBER = r"\d+(?:[.,]\d+)?"
_BEARING = rf"[NS]\s*{_NUMBER}\s*[EW]|N-?S|E-?W|{_NUMBER}"
_PATTERN = re.compile(
    rf"\s*({_BEARING})\s*[/;\s]\s*({_NUMBER})\s*(?:[/;]\s*)?(NE|NW|SE|SW|N|S|E|W)?\s*"
)


def _simplify(name):
    """A name without accents, case, spaces or underscores, to compare it with others."""
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return "".join(c for c in text.lower() if c.isalnum())


def parse_number(text):
    """Number with a decimal point or a decimal comma."""
    text = str(text).strip().replace("°", "")
    if not re.fullmatch(rf"-?{_NUMBER}", text):
        raise ValueError(f"not a number: {text!r}")
    return float(text.replace(",", "."))


_DEGREES = re.compile(
    rf"([+-])?\s*({_NUMBER})\s*(?:°\s*(?:({_NUMBER})\s*(?:'\s*(?:({_NUMBER})\s*(?:'')?)?)?)?)?"
)
_LIMITS = {"latitude": ("NS", 90), "longitude": ("EW", 180)}


def parse_coordinate(text, axis, sector=None):
    """Latitude or longitude in decimal degrees, from text or a number. S and W are negative.

    Accepted: "22°57.125'S", "S 22°57.125'", "22°57'07.5\"S", "-22.95208" and "22,95208 S".

    axis: "latitude" or "longitude".
    sector: "NE", "NW", "SE" or "SW", for coordinates without a letter or a sign.
        Without it, they are north and east.
    """
    if axis not in _LIMITS:
        raise ValueError(f'axis must be "latitude" or "longitude", got {axis!r}')
    if sector not in (None, "NE", "NW", "SE", "SW"):
        raise ValueError(f'sector must be "NE", "NW", "SE", "SW" or None, got {sector!r}')
    letters, limit = _LIMITS[axis]
    clean = str(text).strip().upper()
    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?E[+-]?\d+", clean):  # 4e-06, as Python writes 0.000004
        clean = f"{Decimal(clean):f}"
    for written, mark in (("º", "°"), ("″", "''"), ("”", "''"), ('"', "''")):
        clean = clean.replace(written, mark)
    clean = re.sub("[′´’‘`]", "'", clean).replace("−", "-")
    letter = None
    if clean and clean[0].isalpha():
        letter, clean = clean[0], clean[1:].strip()
    elif clean and clean[-1].isalpha():
        letter, clean = clean[-1], clean[:-1].strip()
    if letter is not None and letter not in letters:
        raise ValueError(f"a {axis} needs the letter {letters[0]} or {letters[1]}: {text!r}")
    match = _DEGREES.fullmatch(clean)
    if not match:
        raise ValueError(f"{axis} not understood: {text!r}")
    sign, *parts = match.groups()
    if sign and letter:
        raise ValueError(f"use a sign or a letter, not both: {text!r}")
    degrees, minutes, seconds = (parse_number(part or "0") for part in parts)
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"minutes and seconds must be below 60: {text!r}")
    for larger, smaller in ((parts[0], parts[1]), (parts[1], parts[2])):
        if smaller and not larger.isdigit():
            raise ValueError(f"only the last part can have decimals: {text!r}")
    value = degrees + minutes / 60 + seconds / 3600
    if value > limit:
        raise ValueError(f"{axis} must be at most {limit}, got {text!r}")
    if letter is None and sign is None and sector is not None:
        letter = sector[0 if axis == "latitude" else 1]
    return -value if sign == "-" or letter == letters[1] else value


def parse_metres(text, decimal=None):
    """Easting or northing in metres, from text or a number.

    Thousands separators are accepted: "7.465.200,5" and "7,465,200.5" are the same. If
    there is a point and a comma, the last one is the decimal separator. Text such as
    "345.120" can be 345 or 345120, so it needs decimal="." or decimal=",".
    """
    if decimal not in (None, ".", ","):
        raise ValueError(f'decimal must be ".", "," or None, got {decimal!r}')
    if not isinstance(text, str):
        return float(text)
    clean = re.sub(r"\s", "", text).removesuffix("m")
    if decimal is None:
        points, commas = clean.count("."), clean.count(",")
        if points and commas:
            decimal = max(".,", key=clean.rfind)
        elif points + commas > 1:
            decimal = "," if points else "."  # the separator that repeats is for thousands
        elif re.fullmatch(r"-?[1-9]\d{0,2}[.,]\d{3}", clean):
            raise ValueError(
                f'{text!r} can have decimals or thousands: use decimal="." or decimal=","'
            )
        else:
            decimal = "," if commas else "."
    thousands = re.escape("," if decimal == "." else ".")
    whole = rf"-?(?:\d+|\d{{1,3}}(?:{thousands}\d{{3}})+)"
    if not re.fullmatch(rf"{whole}(?:{re.escape(decimal)}\d+)?", clean):
        raise ValueError(f"coordinate not understood: {text!r}")
    return float(re.sub(thousands, "", clean).replace(",", "."))


def format_coordinate(value, axis, decimals=3):
    """Write a latitude or longitude in degrees and minutes, such as "22°57.125'S"."""
    letters, _ = _LIMITS[axis]
    minutes = round(abs(float(value)) * 60, decimals)
    width = decimals + 3 if decimals else 2
    letter = letters[1] if value < 0 and minutes else letters[0]
    return f"{int(minutes // 60):02d}°{minutes % 60:0{width}.{decimals}f}'{letter}"


def to_degrees(value, unit):
    if unit not in ("deg", "gon"):
        raise ValueError(f'unit must be "deg" or "gon", got {unit!r}')
    return float(gon_to_degrees(value)) if unit == "gon" else value


def _bearing(text, unit):
    """Azimuth of a bearing, and whether it was written with compass letters."""
    text = re.sub(r"[\s-]", "", text)
    if text in ("NS", "EW"):
        return (0.0 if text == "NS" else 90.0), True
    if text[0] not in "NS":
        return to_degrees(parse_number(text), unit), False
    angle = to_degrees(parse_number(text[1:-1]), unit)
    if angle > 90:
        raise ValueError(f"the angle in a bearing must be between 0 and 90, got {angle:g}")
    if text[0] == "N":
        return (angle if text[-1] == "E" else -angle) % 360, True
    return (180 - angle if text[-1] == "E" else 180 + angle), True


def _split(text, unit):
    match = _PATTERN.fullmatch(str(text).upper().replace("°", ""))
    if not match:
        raise ValueError(f"orientation not understood: {text!r}")
    azimuth, compass = _bearing(match[1], unit)
    if azimuth > 360:
        raise ValueError(f"azimuth must be between 0 and 360, got {azimuth:g}")
    return azimuth, compass, to_degrees(parse_number(match[2]), unit), match[3]


def _towards(directions, side):
    """The direction that points to the given side, or None.

    A side such as SE must be within 45 degrees of the direction. A single
    letter is less specific: anything less than 90 degrees is accepted.
    """
    limit = 45 + 1e-9 if len(side) == 2 else 90 - 1e-9
    for direction in directions:
        if abs((direction - _COMPASS[side] + 180) % 360 - 180) <= limit:
            return direction
    return None


def parse_plane(text, unit="deg"):
    """Plane from text.

    "120/30"     dip direction / dip
    "N30E/30SE"  strike / dip and the side it dips to (also "030/30SE" or "030/30S")

    unit: "deg" or "gon" (400 in a full circle).
    """
    azimuth, compass, dip, side = _split(text, unit)
    if side is None:
        if not compass:
            return Plane(azimuth, dip)
        if dip not in (0, 90):
            raise ValueError(f"missing the side of the dip, as in N30E/30SE: {text!r}")
        return Plane((azimuth + 90) % 360, dip)
    direction = _towards(((azimuth + 90) % 360, (azimuth - 90) % 360), side)
    if direction is None:
        raise ValueError(f"a plane with this strike cannot dip to {side}: {text!r}")
    return Plane(direction, dip)


def parse_line(text, unit="deg"):
    """Line from text.

    "210/25"    trend / plunge (also "S30W/25")
    "030/25S"   strike / plunge and the side it plunges to

    unit: "deg" or "gon" (400 in a full circle).
    """
    azimuth, _, plunge, side = _split(text, unit)
    if side is not None:
        trend = _towards((azimuth, (azimuth + 180) % 360), side)
        if trend is None:
            raise ValueError(f"a line with this strike cannot plunge to {side}: {text!r}")
        return Line(trend, plunge)
    if re.match(r"\s*(N-?S|E-?W)", str(text).upper()):
        raise ValueError(f"the trend needs one direction, such as 000 or 180: {text!r}")
    return Line(azimuth, plunge)


def _number(value):
    value = round(float(value), 1)
    return f"{value:.0f}" if value == int(value) else f"{value:.1f}"


def _compass_plane(plane):
    direction, dip = round(float(plane.dip_direction), 1) % 360, float(plane.dip)
    strike = round((direction - 90) % 180, 1)
    if strike == 0:
        bearing = "N-S"
    elif strike == 90:
        bearing = "E-W"
    else:
        bearing = f"N{_number(strike)}E" if strike < 90 else f"N{_number(180 - strike)}W"
    if _number(dip) in ("0", "90"):
        return f"{bearing}/{_number(dip)}"
    if direction % 90 == 0:
        side = "NESW"[int(direction // 90)]
    else:
        side = ("NE", "SE", "SW", "NW")[int(direction // 90)]
    return f"{bearing}/{_number(dip)}{side}"


def _compass_line(line):
    trend = round(float(line.trend), 1) % 360
    if trend <= 90:
        bearing = f"N{_number(trend)}E"
    elif trend <= 180:
        bearing = f"S{_number(180 - trend)}E"
    elif trend < 270:
        bearing = f"S{_number(trend - 180)}W"
    else:
        bearing = f"N{_number(360 - trend)}W"
    return f"{bearing}/{_number(line.plunge)}"


def to_compass(data):
    """Write planes as "N30E/30SE" and lines as "S30W/25".

    Returns text for a single measurement and a list for a data set.
    """
    if not isinstance(data, (Plane, Line)):
        raise TypeError(f"data must be a Plane or Line, got {type(data).__name__}")
    write = _compass_plane if isinstance(data, Plane) else _compass_line
    return write(data) if data._azimuth.ndim == 0 else [write(item) for item in data]
