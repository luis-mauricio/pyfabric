"""Scale bar and north arrow of a map, which follow the zoom."""

from functools import lru_cache

import numpy as np
from matplotlib.artist import Artist
from matplotlib.patches import Polygon, Rectangle
from matplotlib.patheffects import withStroke
from matplotlib.text import Text
from pyproj import Geod, Transformer
from pyproj.exceptions import ProjError

from .coordinates import coordinate_system, utm_parts
from .maps import GEOGRAPHIC

PLACES = ("lower right", "lower left", "upper right", "upper left")
_ARROW = np.array([(0, 24), (-6, 0), (0, 5), (6, 0)])  # in points, turned around (0, 12)
_HEIGHT = 38  # of the arrow with its letter, in points
_BAR = 18  # height of the bar with its length, in points
_AWAY = 8  # from the border of the map, in points


@lru_cache(maxsize=16)
def _ground(system):
    """Conversion to longitude and latitude (None if it already is) and ellipsoid, or None.

    A UTM zone without a datum is enough: another datum changes the north by less than 0.01°.
    """
    if system == GEOGRAPHIC:
        return None, Geod(ellps="WGS84")
    try:
        datum, zone, side = utm_parts(system) or (None, None, None)
        known = coordinate_system(
            f"WGS 84 / UTM {zone}{side}" if datum is None and zone and side else system)
    except ValueError:
        return None
    if known.geographic:
        return None
    return (Transformer.from_crs(known.crs, known.crs.geodetic_crs, always_xy=True),
            known.crs.get_geod())


def _places(system, x, y):
    """Longitudes and latitudes, and the ellipsoid, or None if the system is not known."""
    found = _ground(system)
    if found is None:
        return None
    change, ellipsoid = found
    if change is not None:
        try:
            x, y = change.transform(x, y, errcheck=True)
        except ProjError:
            return None
    longitude, latitude = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if not (np.isfinite(longitude).all() and (np.abs(latitude) <= 90).all()):
        return None
    return longitude, latitude, ellipsoid


def true_north(system, x, y):
    """Direction of the true north at a place of a map, clockwise from its top, in degrees.

    None if the system is not known, or outside it.
    """
    if system == GEOGRAPHIC:
        return 0.0
    # The azimuth on the ground of a short line that goes up on the map.
    found = _places(system, [x, x], [y - 5, y + 5])
    if found is None:
        return None
    (west, east), (south, north), ellipsoid = found
    return -float(ellipsoid.inv(west, south, east, north)[0])


def ground_length(system, x, y, width):
    """Length on the ground, in metres, of one unit of x in the middle of a map.

    In a system that is not known, the units are taken as metres.
    """
    step = 1e-3 * width
    found = _places(system, [x - step / 2, x + step / 2], [y, y])
    if found is None:
        return None if system == GEOGRAPHIC else 1.0
    (west, east), (south, north), ellipsoid = found
    return float(ellipsoid.inv(west, south, east, north)[2]) / step


def round_length(most):
    """The largest of 1, 2, 5, 10, 20, 50... that is not above a length."""
    power = 10.0 ** np.floor(np.log10(most) + 1e-9)
    return float(power * max(n for n in (1, 2, 5) if n * power <= most * (1 + 1e-9)))


def length_text(metres):
    return f"{metres / 1000:,.10g} km" if metres >= 1000 else f"{metres:.10g} m"


class ScaleAndNorth(Artist):
    """Drawn again with the limits of each moment, in the corner with fewer stations."""

    def __init__(self, area, scale, north, length, place):
        super().__init__()
        self.area, self.scale, self.north = area, scale, north
        self.length, self.place = length, place
        self.set_zorder(5)

    def get_window_extent(self, renderer=None):
        return self.axes.get_window_extent(renderer)

    def get_tightbbox(self, renderer=None):
        return None  # always inside the map

    def middle(self):
        (west, east), (south, north) = self.axes.get_xlim(), self.axes.get_ylim()
        return (west + east) / 2, (south + north) / 2, east - west

    def bar(self):
        """Length of the bar in metres and as a part of the width of the map, or None."""
        x, y, width = self.middle()
        metres = ground_length(self.area.system, x, y, width)
        if not metres:
            return None
        length = self.length or round_length(0.3 * width * metres)
        return length, length / metres / width

    def corner(self, width, height, point):
        """Left and bottom of the block, in pixels."""
        box = self.axes.bbox
        away = _AWAY * point
        found = {f"{v} {h}": (x, y) for v, y in (
            ("lower", box.y0 + away), ("upper", box.y1 - away - height)) for h, x in (
            ("left", box.x0 + away), ("right", box.x1 - away - width))}
        if self.place != "best":
            return found[self.place]
        stations = self.axes.transData.transform(np.column_stack([self.area._x, self.area._y]))
        diagrams = [one.get_window_extent() for one in self.area._diagrams]

        def covered(name):
            x, y = found[name]
            low, high = np.array([x, y]) - 2 * away, np.array([x + width, y + height]) + 2 * away
            nets = sum(one.x0 < high[0] and one.x1 > low[0] and one.y0 < high[1]
                       and one.y1 > low[1] for one in diagrams)
            return nets, int(((stations > low) & (stations < high)).all(axis=1).sum())

        return found[min(PLACES, key=covered)]

    def draw(self, renderer):
        if not self.get_visible():
            return
        point, box = self.axes.figure.dpi / 72, self.axes.bbox
        bar = self.bar() if self.scale else None
        long = 0 if bar is None else bar[1] * box.width
        width = max(long, 24 * point)
        height = ((_HEIGHT if self.north else 0) + (_BAR if bar else 0)) * point
        left, bottom = self.corner(width, height, point)
        middle, halo = left + width / 2, [withStroke(linewidth=2.5, foreground="white")]
        parts = []
        if bar is not None:
            for start, colour in ((-long / 2, "black"), (0, "white")):
                parts.append(Rectangle((middle + start, bottom), long / 2, 4 * point,
                                       facecolor=colour, edgecolor="black", linewidth=0.8))
            parts.append(Text(middle, bottom + 6 * point, length_text(bar[0]), fontsize=8,
                              ha="center", va="bottom", path_effects=halo))
            bottom += _BAR * point
        if self.north:
            x, y, _ = self.middle()
            angle = true_north(self.area.system, x, y)
            turn = np.radians(angle or 0)
            turn = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
            centre = np.array([middle, bottom + 13 * point])
            shape = ((_ARROW - (0, 12)) @ turn) * point + centre
            parts.append(Polygon(shape, facecolor="black", edgecolor="white", linewidth=0.8))
            parts.append(Text(*(np.array([0, 18]) @ turn * point + centre),
                              "Grid N" if angle is None else "N", fontsize=9, ha="center",
                              va="center", fontweight="bold", path_effects=halo))
        for part in parts:
            part.set_figure(self.axes.figure)
            part.draw(renderer)
        self.stale = False
