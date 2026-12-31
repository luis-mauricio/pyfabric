"""Structural maps: measurements at the places where they were taken."""

from itertools import cycle

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.legend_handler import HandlerLine2D
from matplotlib.lines import Line2D
from matplotlib.markers import MarkerStyle
from matplotlib.path import Path as Shape
from matplotlib.ticker import FuncFormatter, MaxNLocator
from matplotlib.transforms import Affine2D
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

from .notation import format_coordinate, parse_coordinate, parse_metres
from .orientation import Line, Plane
from .stereonet import _COLOURS, _require, _with_count

GEOGRAPHIC = "geographic"
_HEAD = np.radians(15)
_STRIKE = Shape(
    [(-1, 0), (1, 0), (0, 0), (0, 0.4)], [Shape.MOVETO, Shape.LINETO, Shape.MOVETO, Shape.LINETO]
)


# Symbols of the American standard (FGDC-STD-013-2006), sections 6, 8 and 9. The unit is half
# of the strike line for planes, and the arrow for lines.
_CROSS = Shape([(-1, 0), (1, 0), (0, -1), (0, 1)],
               [Shape.MOVETO, Shape.LINETO, Shape.MOVETO, Shape.LINETO])


def _scaled(shape, factor):
    return shape.transformed(Affine2D().scale(factor))


_HORIZONTAL_PLANE = _scaled(Shape.make_compound_path(Shape.unit_circle(), _CROSS), 0.5)
_VERTICAL_PLANE = Shape([(-1, 0), (1, 0), (0, -0.4), (0, 0.4)], _CROSS.codes)
_OVERTURNED = Shape.make_compound_path(_STRIKE, _scaled(Shape.arc(180, 360), 0.25))
_DIAMOND = Shape([(0, 1), (1, 0), (0, -1), (-1, 0), (0, 1)], closed=True)
_FOLIATION = Shape.make_compound_path(
    _STRIKE, Shape([(-0.4, 0), (0, 0.4), (0.4, 0)]))
_HORIZONTAL_FOLIATION = Shape.make_compound_path(
    _scaled(Shape.unit_circle(), 0.5),
    _scaled(Shape.make_compound_path(_DIAMOND, _CROSS), 0.3 * np.sqrt(2)))
_VERTICAL_FOLIATION = Shape.make_compound_path(_VERTICAL_PLANE, _scaled(_DIAMOND, 0.4))
_VERTICAL_LINE = Shape.make_compound_path(
    _scaled(_CROSS, 0.375),
    _scaled(_DIAMOND, 0.115),
)


def _arrow(tip):
    """Arrow of length 1 that points north, with its tip at the given height."""
    x, y = 0.2 * np.sin(_HEAD), tip - 0.2 * np.cos(_HEAD)
    return Shape(
        [(0, tip - 1), (0, tip), (0, tip), (-x, y), (x, y), (0, tip)],
        [Shape.MOVETO, Shape.LINETO, Shape.MOVETO, Shape.LINETO, Shape.LINETO, Shape.CLOSEPOLY],
    )


_ARROWS = {"tail": _arrow(1), "tip": _arrow(0)}
_HORIZONTAL_LINE = Shape.make_compound_path(
    _arrow(0.5), _arrow(0.5).transformed(Affine2D().rotate_deg(180)))
_LABEL = 8  # size of the coordinates, in points
SYMBOLS = ("standard", "fabric8")
#: Symbols of the inclined, horizontal and vertical planes of each kind.
_PLANES = {"bedding": (_STRIKE, _HORIZONTAL_PLANE, _VERTICAL_PLANE),
           "foliation": (_FOLIATION, _HORIZONTAL_FOLIATION, _VERTICAL_FOLIATION)}


def is_flat(inclination):
    """Whether the inclination is 0 when written on the map, without decimals."""
    return np.round(inclination) == 0


def is_upright(inclination):
    """Whether the inclination is 90 when written on the map, without decimals."""
    return np.round(inclination) == 90


def _coordinates(latitude, longitude, easting, northing, system):
    """x, y and the name of the coordinate system."""
    geographic = latitude is not None and longitude is not None
    grid = easting is not None and northing is not None
    given = sum(value is not None for value in (latitude, longitude, easting, northing))
    if given != 2 or not (geographic or grid):
        raise TypeError("give latitude and longitude, or easting and northing")
    if geographic:
        if system not in (None, GEOGRAPHIC):
            raise ValueError(f"latitude and longitude do not belong to {system!r}")
        x = [parse_coordinate(value, "longitude") for value in np.ravel(longitude).tolist()]
        y = [parse_coordinate(value, "latitude") for value in np.ravel(latitude).tolist()]
        return np.array(x), np.array(y), GEOGRAPHIC
    if system is None or system == GEOGRAPHIC:
        raise ValueError('easting and northing need a system, such as system="UTM 23K"')
    x, y = ([parse_metres(v) for v in np.ravel(values).tolist()] for values in (easting, northing))
    return np.array(x), np.array(y), system


def _limits(margins, system):
    """West, east, south and north limits as numbers."""
    west, east, south, north = margins
    if system == GEOGRAPHIC:
        limits = [parse_coordinate(v, "longitude") for v in (west, east)]
        limits += [parse_coordinate(v, "latitude") for v in (south, north)]
    else:
        limits = [parse_metres(v) for v in margins]
    if limits[0] >= limits[1] or limits[2] >= limits[3]:
        raise ValueError("the margins must be in the order west, east, south, north")
    return limits


_WITHOUT_DIRECTION = (_HORIZONTAL_PLANE, _HORIZONTAL_FOLIATION, _VERTICAL_LINE)
_WITHOUT_NUMBER = (
    *_WITHOUT_DIRECTION, _VERTICAL_PLANE, _VERTICAL_FOLIATION, _HORIZONTAL_LINE)


class _CentredSymbol(HandlerLine2D):
    """Symbol of the legend with its middle beside the text, and not its station."""

    def create_artists(self, legend, line, *args):
        artists = super().create_artists(legend, line, *args)
        if hasattr(line, "_symbol"):
            shape, turn, unit = line._symbol
            low, high = shape.vertices.min(axis=0), shape.vertices.max(axis=0)
            shape = shape.transformed(Affine2D().translate(*-(low + high) / 2))
            for artist in artists:
                artist.set_marker(MarkerStyle(shape, transform=Affine2D().rotate_deg(turn)))
                artist.set_markersize(unit * np.abs(shape.vertices).max())
        return artists


def _check_symbols(symbols):
    if symbols not in SYMBOLS:
        raise ValueError(f"symbols must be one of {SYMBOLS}, got {symbols!r}")


class Stations:
    """Planes or lines with the coordinates of the places where they were measured.

    Stations(Plane([120, 135], [30, 40]), latitude=[-22.95, -22.96], longitude=[-43.1, -43.2])
    Stations(Line(210, 25), easting=683000, northing=7461000, system="UTM 23K")

    Latitudes and longitudes are in decimal degrees, negative in the south and in the west,
    or text such as "22°57.125'S". Eastings and northings are in metres, and need the name
    of the system and its zone. See convert_coordinates to use another
    system.

    datum: name of the reference system of latitudes and longitudes, such as "SIRGAS 2000",
        if it is known. It is only used to save them for a GIS program.
    """

    def __init__(
        self, data, *, latitude=None, longitude=None, easting=None, northing=None, system=None,
        datum=None,
    ):
        if not isinstance(data, (Plane, Line)):
            raise TypeError(f"data must be a Plane or Line, got {type(data).__name__}")
        x, y, self.system = _coordinates(latitude, longitude, easting, northing, system)
        size = np.size(data._azimuth)
        if not len(x) == len(y) == size:
            raise ValueError(f"{size} measurements, {len(x)} and {len(y)} coordinates")
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            raise ValueError("the coordinates must be finite numbers")
        self.x, self.y, self.datum = x, y, datum
        self.data = type(data)(np.ravel(data._azimuth), np.ravel(data._inclination))

    @property
    def geographic(self):
        return self.system == GEOGRAPHIC

    def __len__(self):
        return len(self.x)

    def __str__(self):
        lines = []
        for x, y, item in zip(self.x, self.y, self.data):
            if self.geographic:
                place = f"{format_coordinate(y, 'latitude')}  {format_coordinate(x, 'longitude')}"
            else:
                place = f"E {x:.0f}  N {y:.0f}"
            lines.append(f"{place}  {item}")
        return "\n".join(lines)

    def __repr__(self):
        return f"<{len(self)} {type(self.data).__name__} stations, {self.system}>"


class StructuralMap:
    """Map with symbols for planes and lines. North is at the top.

    map = StructuralMap()
    map.planes(stations, label="Bedding")
    map.legend()
    map.save("map.png")

    margins: west, east, south and north limits, as numbers or as text such as
        "43°10'W". By default, the data with a margin of 20% on each side.
    system: name of the coordinate system, such as "UTM 23K". It is only needed to draw
        something else before the data, because Stations have their own.
    ax: existing Matplotlib axes.

    With latitude and longitude, the map is drawn with the right proportion at its middle
    latitude, so that the symbols have the same angles as on the ground. This is meant for
    local and regional maps, not for continents.

    For other changes, use map.ax and map.figure.
    """

    def __init__(self, margins=None, system=None, ax=None):
        self.ax = plt.subplots(figsize=(7, 7))[1] if ax is None else ax
        self.figure = self.ax.figure
        self.system = system
        self._margins = margins
        self._x, self._y = [], []
        self._diagrams, self._scale = [], None
        self._colours = cycle(_COLOURS)
        if system is not None:
            self._draw_frame()

    def _add(self, x, y, system):
        """Check the coordinate system and update the limits."""
        if self.system not in (None, system):
            raise ValueError(f"this map uses {self.system!r} coordinates, not {system!r}")
        first, self.system = self.system is None, system
        if first:
            self._draw_frame()
        self._x.extend(x)
        self._y.extend(y)
        self._set_limits()

    def _draw_frame(self):
        ax = self.ax
        ax.tick_params(labelsize=_LABEL)
        ax.tick_params(axis="y", labelrotation=90)
        if self.system == GEOGRAPHIC:
            for axis, name in ((ax.xaxis, "longitude"), (ax.yaxis, "latitude")):
                # Steps of whole minutes or parts of a minute, not of decimal degrees.
                axis.set_major_locator(_MapLocator(4 if name == "longitude" else 5, 60))
                axis.set_major_formatter(FuncFormatter(
                    lambda value, _, name=name: _short(value, name)
                ))
        else:
            for axis, bins in ((ax.xaxis, 4), (ax.yaxis, 5)):
                axis.set_major_locator(_MapLocator(bins))
                axis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}"))
            ax.set_xlabel(f"Easting (m), {self.system}", fontsize=8)
            ax.set_ylabel("Northing (m)", fontsize=8)

    def _set_limits(self):
        if self._margins is not None:
            west, east, south, north = _limits(self._margins, self.system)
        else:
            west, east = min(self._x), max(self._x)
            south, north = min(self._y), max(self._y)
        shrink = np.cos(np.radians((south + north) / 2)) if self.system == GEOGRAPHIC else 1
        shrink = max(shrink, 0.01)
        if self._margins is None:
            width, height = (east - west) * shrink, north - south
            smallest = max(width, height) / 4 or (0.01 if self.system == GEOGRAPHIC else 1000)
            extra_x = max(0.2 * width, (smallest - width) / 2) / shrink
            extra_y = max(0.2 * height, (smallest - height) / 2)
            west, east = west - extra_x, east + extra_x
            south, north = south - extra_y, north + extra_y
        self.ax.set_xlim(west, east)
        self.ax.set_ylim(south, north)
        self.ax.set_aspect(1 / shrink)

    def _symbols(self, stations, shapes, size, distance, label, numbers, options):
        """One symbol for each station, turned to its azimuth, and its inclination.

        shapes: the symbol of each station, or None for the usual one, which is the first.
            The others have no number if they are horizontal or vertical.
        """
        self._add(stations.x, stations.y, stations.system)
        options.setdefault("color", next(self._colours))
        style = {"linestyle": "none", "markeredgewidth": 1.2, "zorder": 3, **options}
        label = _with_count(label, len(stations))
        usual, shapes = shapes
        # The legend shows the usual symbol, if there is one.
        named = next((i for i, shape in enumerate(shapes) if shape is usual), 0)
        data = stations.data
        for i, (x, y, azimuth, inclination, shape) in enumerate(zip(
            stations.x, stations.y, data._azimuth, data._inclination, shapes
        )):
            turn = 0 if shape in _WITHOUT_DIRECTION else -azimuth
            marker = MarkerStyle(shape, transform=Affine2D().rotate_deg(turn))
            # Matplotlib makes all the markers equally large.
            extent = np.abs(shape.vertices).max()
            line, = self.ax.plot(x, y, marker=marker, markersize=size * extent,
                                 label=label if i == named else None, **style)
            line._symbol = shape, turn, size
            if numbers and shape not in _WITHOUT_NUMBER:
                angle = np.radians(azimuth)
                self.ax.annotate(
                    f"{inclination:.0f}", (x, y), ha="center", va="center", fontsize=7,
                    xytext=(distance * np.sin(angle), distance * np.cos(angle)),
                    textcoords="offset points", color=style["color"], zorder=4,
                    annotation_clip=True,
                )

    def planes(self, stations, label=None, size=16, numbers=True, overturned=None,
               symbols="standard", kind="bedding", **options):
        """Strike line with a short line on the side of the dip, and the dip.

        size: length of the strike line, in points.
        numbers: False leaves out the dips.
        overturned: True for each overturned bed and False for the others. It only changes
            the symbol: a half circle on the side opposite to the dip.
        symbols: "standard" also has the symbols of the American standard (FGDC) for
            horizontal planes (a circle with a cross) and vertical ones (a short line on both
            sides), without the dip. They are used for dips that round to 0 and 90. In
            "fabric8", all the planes have the same symbol.
        kind: "bedding" or "foliation", which has a triangle on the side of the dip.
        """
        _require(stations, Stations)
        _require(stations.data, Plane)
        _check_symbols(symbols)
        if kind not in _PLANES:
            raise ValueError(f"kind must be one of {tuple(_PLANES)}, got {kind!r}")
        if kind == "foliation" and symbols == "fabric8":
            raise ValueError('symbols="fabric8" has no symbol for the foliation')
        usual, flat, upright = _PLANES[kind]
        shapes = np.full(len(stations), usual, dtype=object)
        if overturned is not None:
            if symbols == "fabric8":
                raise ValueError('symbols="fabric8" has no symbol for overturned beds')
            if kind == "foliation":
                raise ValueError("only the bedding can be overturned")
            overturned = np.asarray(overturned)
            if overturned.dtype != bool or overturned.shape != (len(stations),):
                raise ValueError(
                    f"overturned must have {len(stations)} values, True or False")
            shapes[overturned] = _OVERTURNED
        if symbols == "standard":
            dip = np.ravel(stations.data._inclination)
            shapes[is_flat(dip)] = flat
            shapes[is_upright(dip)] = upright
        options = {"markerfacecolor": "none", **options}
        self._symbols(stations, (usual, shapes), size, 0.2 * size + 6, label, numbers, options)

    def lines(self, stations, label=None, size=18, numbers=True, station="tail",
              symbols="standard", **options):
        """Arrow that points to the trend, and the plunge.

        size: length of the arrow, in points.
        numbers: False leaves out the plunges.
        station: end of the arrow at the station: "tail" or, as in Fabric8, "tip".
        symbols: "standard" also has the symbols of the American standard (FGDC) for
            horizontal lines (an arrow on both ends, with the station in the middle) and
            vertical ones (a cross with a diamond), without the plunge. In "fabric8", all
            the lines have the same symbol.
        """
        _require(stations, Stations)
        _require(stations.data, Line)
        if station not in _ARROWS:
            raise ValueError(f'station must be "tail" or "tip", got {station!r}')
        _check_symbols(symbols)
        distance = size + 6 if station == "tail" else 8
        shapes = np.full(len(stations), _ARROWS[station], dtype=object)
        if symbols == "standard":
            plunge = np.ravel(stations.data._inclination)
            shapes[is_flat(plunge)] = _HORIZONTAL_LINE
            shapes[is_upright(plunge)] = _VERTICAL_LINE
        self._symbols(stations, (_ARROWS[station], shapes), 2 * size, distance, label, numbers,
                      options)

    def numbers(self, stations, first=1, numbers=None, **options):
        """Points with the number of each station, in the order of the data.

        numbers: the number of each one, if they do not follow the order from first.
        """
        _require(stations, Stations)
        self._add(stations.x, stations.y, stations.system)
        style = {"color": "black", "marker": "o", "markersize": 4, "linestyle": "none",
                 "zorder": 3, **options}
        self.ax.plot(stations.x, stations.y, **style)
        if numbers is None:
            numbers = range(first, first + len(stations.x))
        for number, x, y in zip(numbers, stations.x, stations.y):
            self.ax.annotate(
                number, (x, y), xytext=(4, 4), textcoords="offset points", fontsize=7,
                color=style["color"], zorder=4, annotation_clip=True,
            )

    def diagram(
        self, *, latitude=None, longitude=None, easting=None, northing=None, diameter=25
    ):
        """Axes to draw a stereonet or a rose diagram at one place of the map.

        net = Stereonet(ax=map.diagram(latitude=-22.95, longitude=-43.1), caption=False)

        diameter: size in millimetres.
        """
        if not diameter > 0:
            raise ValueError(f"diameter must be greater than 0, got {diameter}")
        system = self.system if latitude is None else None
        x, y, system = _coordinates(latitude, longitude, easting, northing, system)
        if len(x) != 1 or len(y) != 1:
            raise ValueError("give the coordinates of one place")
        self._add(x, y, system)
        self._diagrams.append(inset_axes(
            self.ax, diameter / 25.4, diameter / 25.4, loc="center", borderpad=0,
            bbox_to_anchor=(x[0], y[0], 0, 0), bbox_transform=self.ax.transData,
        ))
        return self._diagrams[-1]

    def background(self, image, margins=None, **options):
        """Draw an image, such as a geological map or a satellite image, under the symbols.

        image: name of the file, or an array of pixels. The top must be the north.
        margins: west, east, south and north limits of the image. By default, the margins
            of the map. Draw the data first or use StructuralMap(system=...) if they are
            not latitudes and longitudes.
        """
        margins = self._margins if margins is None else margins
        if margins is None:
            raise ValueError("give the margins of the image: (west, east, south, north)")
        pixels = image if isinstance(image, np.ndarray) else plt.imread(image)
        system = self.system or GEOGRAPHIC
        west, east, south, north = limits = _limits(margins, system)
        self._add([west, east], [south, north], system)
        self.ax.imshow(pixels, extent=limits, aspect="auto", **{"zorder": 0, **options})
        self._set_limits()

    def scale_and_north(self, scale=True, north=True, length=None, place="best"):
        """Draw a scale bar and an arrow to the true north, in a corner of the map.

        scale, north: False leaves one of them out.
        length: of the bar, in metres. By default, a round number up to 30% of the width.
        place: "lower right", "lower left", "upper right", "upper left" or "best", which is
            the one with fewer stations and diagrams.

        The true north is that of the middle of the map. In UTM and other systems in metres
        it is not exactly at the top: see north_angle. If the system is not known, the arrow
        points to the top and has the name "Grid N".
        """
        from .map_scale import PLACES, ScaleAndNorth

        if self.system is None:
            raise ValueError("draw the data first, or use StructuralMap(system=...)")
        if place not in ("best", *PLACES):
            raise ValueError(f'place must be "best" or one of {PLACES}, got {place!r}')
        if length is not None and not 0 < length < np.inf:
            raise ValueError(f"length must be greater than 0, got {length}")
        if self._scale is not None:
            self._scale.remove()
        self._scale = None
        if scale or north:
            self._scale = ScaleAndNorth(self, scale, north, length, place)
            self.ax.add_artist(self._scale)
            bar = self._scale.bar() if length and scale else None
            if bar is not None and bar[1] > 0.9:
                self._scale.remove()
                self._scale = None
                raise ValueError(f"a bar of {length:g} m is too long for this map")

    @property
    def north_angle(self):
        """Angle from the top of the map to the true north, clockwise, in degrees.

        It is that of the middle of the map: 0 with latitude and longitude, and None if the
        coordinate system is not known.
        """
        from .map_scale import true_north

        return true_north(
            self.system, np.mean(self.ax.get_xlim()), np.mean(self.ax.get_ylim()))

    def legend(self, **options):
        """Show the legend, to the right of the map by default."""
        self.ax.legend(
            **{"loc": "upper left", "bbox_to_anchor": (1.0, 1.0), "frameon": False,
               "labelspacing": 1.2, "handletextpad": 1,
               "handler_map": {Line2D: _CentredSymbol()}, **options}
        )

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


class _MapLocator(MaxNLocator):
    """Ticks at round numbers, with room for their labels, which are along the axis.

    parts: 60 for ticks at round numbers of minutes, in degrees.
    """

    def __init__(self, bins, parts=1):
        steps = {"steps": [1, 2, 3, 5, 10]} if parts > 1 else {}
        super().__init__(bins, prune="both", **steps)
        self._bins, self._parts = bins, parts

    def tick_values(self, vmin, vmax):
        parts = 1 if vmax - vmin > 5 else self._parts
        for bins in range(self._bins, 0, -1):
            self.set_params(nbins=bins)
            ticks = super().tick_values(parts * vmin, parts * vmax) / parts
            shown = ticks[(ticks >= vmin) & (ticks <= vmax)]
            if self._fit(shown, vmin, vmax):
                return ticks
        return shown[len(shown) // 2:][:1]  # only one has room

    def _fit(self, shown, vmin, vmax):
        if self.axis is None or len(shown) < 2:
            return True
        box, axis = self.axis.axes.get_window_extent(), self.axis
        length = box.width if axis.axis_name == "x" else box.height
        between = (shown[1] - shown[0]) / (vmax - vmin) * length / axis.axes.figure.dpi * 72
        letters = max(len(axis.get_major_formatter()(tick)) for tick in shown)
        return between > 0.6 * _LABEL * letters + 4  # in points


def _short(value, axis):
    """Coordinate with only the decimals that it needs."""
    minutes = abs(value) * 60
    decimals = next((n for n in range(3) if abs(minutes - round(minutes, n)) < 1e-6), 3)
    return format_coordinate(value, axis, decimals)
