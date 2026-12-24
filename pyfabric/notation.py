"""Read orientations written as text, such as "120/30" or "N30E/30SE"."""

import re

from .orientation import Line, Plane, gon_to_degrees

_COMPASS = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}
_NUMBER = r"\d+(?:[.,]\d+)?"
_BEARING = rf"[NS]\s*{_NUMBER}\s*[EW]|N-?S|E-?W|{_NUMBER}"
_PATTERN = re.compile(
    rf"\s*({_BEARING})\s*[/;\s]\s*({_NUMBER})\s*(NE|NW|SE|SW|N|S|E|W)?\s*"
)


def parse_number(text):
    """Number with a decimal point or a decimal comma."""
    text = str(text).strip().replace("°", "")
    if not re.fullmatch(rf"-?{_NUMBER}", text):
        raise ValueError(f"not a number: {text!r}")
    return float(text.replace(",", "."))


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


def parse_plane(text, unit="deg"):
    """Plane from text.

    "120/30"     dip direction / dip
    "N30E/30SE"  strike / dip and the side it dips to (also "030/30SE")

    unit: "deg" or "gon" (400 in a full circle).
    """
    azimuth, compass, dip, side = _split(text, unit)
    if side is None:
        if not compass:
            return Plane(azimuth, dip)
        if dip not in (0, 90):
            raise ValueError(f"missing the side of the dip, as in N30E/30SE: {text!r}")
        return Plane((azimuth + 90) % 360, dip)
    # A side such as SE must be within 45 degrees of the dip direction. A single
    # letter is less specific: anything less than 90 degrees is accepted.
    limit = 45 + 1e-9 if len(side) == 2 else 90 - 1e-9
    for direction in ((azimuth + 90) % 360, (azimuth - 90) % 360):
        if abs((direction - _COMPASS[side] + 180) % 360 - 180) <= limit:
            return Plane(direction, dip)
    raise ValueError(f"a plane with this strike cannot dip to {side}: {text!r}")


def parse_line(text, unit="deg"):
    """Line from text: "210/25" or "S30W/25", trend / plunge."""
    azimuth, _, plunge, side = _split(text, unit)
    if side is not None:
        raise ValueError(f"a line has no dip side: {text!r}")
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
