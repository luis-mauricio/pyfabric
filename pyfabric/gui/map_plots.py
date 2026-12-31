"""Structural map of the window, with a picture and diagrams. It does not depend on the window."""

from dataclasses import dataclass, field

import numpy as np

from ..maps import GEOGRAPHIC, StructuralMap, _limits, is_flat, is_upright
from ..notation import format_coordinate
from ..orientation import Line, Plane
from ..pictures import picture_stations
from ..rose import RoseDiagram
from ..stereonet import Stereonet
from ..tables import _simplify
from .data import place_names
from .plots import ELSEWHERE
from .zoom import name_axes

NO_STATIONS = ("The map needs planes or lines with coordinates: open a file that has them, or "
               "click the stations on the picture of a map.")
_UNCHECKED = "Check the data with coordinates in the list to show them."
#: Values that mean an overturned bed, without accents and in lower case.
_OVERTURNED = ("overturned", "inverted", "invertida", "invertido", "uberkippt")
#: Distance between the mouse and a station, in pixels of the screen.
_NEAR = 10


@dataclass
class MapDiagram:
    """A stereonet or a rose diagram of a data set, with its middle at a place of the map."""

    kind: str
    item: object
    x: float
    y: float
    system: str
    diameter: float = 25  #: in millimetres


@dataclass
class Background:
    """Picture under the map. margins: west, east, south and north, as in StructuralMap."""

    name: str
    pixels: np.ndarray
    margins: tuple | None = None


@dataclass
class MapOptions:
    show: str = "symbols"  #: or "numbers" of the stations
    values: bool = True  #: dips and plunges beside the symbols
    size: float = 16
    symbols: str = "standard"  #: or "fabric8", with one symbol for all the planes
    #: Column of the overturned beds and its value; None finds them, and ("", None) is none.
    overturned: tuple | None = None
    station: str = "tail"  #: end of the arrow of a line at its station
    legend: bool = True
    scale: bool = True  #: bar with a length on the ground
    north: bool = True  #: arrow to the true north
    margins: tuple | None = None  #: west, east, south and north; None for automatic
    picture: Background | None = None
    strength: float = 100  #: of the picture, in percent
    diagram: str = "stereonet"  #: next one to be placed
    diameter: float = 25
    diagrams: list = field(default_factory=list)


def is_plane(item):
    """Whether a data set has planes with coordinates."""
    return item is not None and item.kind == "planes" and item.system is not None


def polarity_columns(sets):
    """The other columns of the beds on the map, and the values of each one."""
    found = {}
    for item in sets:
        if is_plane(item) and item.surface == "bedding":
            for name in item.extra_names:
                values = found.setdefault(name, [])
                values.extend(text for text in item.choices(name) if text and text not in values)
    return found


def overturned_beds(sets, options):
    """Column and value that show which beds are overturned, or ("", None)."""
    columns, chosen = polarity_columns(sets), options.overturned
    if chosen is not None and (not chosen[0] or chosen[0] in columns):
        name, value = chosen
        return name, value if value in columns.get(name, ()) else None
    for name, values in columns.items():
        value = likely_value(values)
        if value is not None:
            return name, value
    return "", None


def likely_value(values):
    """The value that means overturned, or None."""
    return next((text for text in values if _simplify(text) in _OVERTURNED), None)


def _plane_symbols(item, options, column, value):
    """The overturned beds of a data set, and how many planes have each special symbol."""
    if options.symbols != "standard":
        return None, ""
    dip = np.ravel(item.data.dip)
    flat, upright, overturned = is_flat(dip), is_upright(dip), None
    counts = [("horizontal", flat.sum()), ("vertical", upright.sum())]
    if value is not None and column in item.extra_names and item.surface == "bedding":
        overturned = item.extra[:, item.extra_names.index(column)] == value
        counts.append(("overturned", (overturned & ~flat & ~upright).sum()))
    return overturned, ", ".join(f"{count} {name}" for name, count in counts if count)


def can_draw(kind, item):
    """Whether a diagram on the map can show a data set."""
    if kind == "stereonet":
        return item.kind not in ELSEWHERE
    return item.kind in ("planes", "lines", "directions", "faults")


def place_text(x, y, system):
    """Coordinates as text, in the order of the data."""
    if system == GEOGRAPHIC:
        return f"{format_coordinate(y, 'latitude')}  {format_coordinate(x, 'longitude')}"
    return f"E {x:.0f}  N {y:.0f}"


def margin_texts(limits, system):
    """West, east, south and north limits as text that can be typed again."""
    if system != GEOGRAPHIC:
        return tuple(f"{value:.0f}" for value in limits)
    return tuple(format_coordinate(value, name) for value, name in zip(
        limits, ("longitude", "longitude", "latitude", "latitude")))


class MapView:
    """The map that is shown: what is under the mouse, in pixels of the figure."""

    def __init__(self, area, sets):
        self.map, self.ax, self.sets = area, area.ax, sets
        self.system = area.system
        self.diagrams = []  # (diagram, axes)
        self.margins = None  #: chosen in the panel

    @property
    def limits(self):
        return (*self.ax.get_xlim(), *self.ax.get_ylim())

    def loses(self, zoom, before):
        """Whether the zoom of the view before cannot be kept.

        This is so if other margins were chosen, or if a data set that was not shown before
        is completely outside, where it would seem that it was not opened.
        """
        west, east, south, north = zoom
        known = [] if before is None else before.sets
        new = [item.stations for item in self.sets if not any(item is one for one in known)]
        return (before is not None and before.margins != self.margins) or any(
            not ((one.x >= west) & (one.x <= east) & (one.y >= south) & (one.y <= north)).any()
            for one in new)

    def place(self, x, y):
        """Coordinates of a point of the figure, or None outside the map."""
        x, y = map(float, self.ax.transData.inverted().transform((x, y)))
        west, east, south, north = self.limits
        return (x, y) if west <= x <= east and south <= y <= north else None

    def diagram_at(self, x, y):
        for diagram, ax in reversed(self.diagrams):
            box = ax.get_window_extent()
            middle = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
            if np.hypot(x - middle[0], y - middle[1]) <= box.width / 2:
                return diagram
        return None

    def move_diagram(self, diagram, x, y):
        """Move a diagram that is already drawn, but not out of the map."""
        west, east, south, north = self.limits
        diagram.x, diagram.y = min(max(x, west), east), min(max(y, south), north)
        ax = next(ax for one, ax in self.diagrams if one is diagram)
        ax.get_axes_locator().set_bbox_to_anchor(
            (diagram.x, diagram.y, 0, 0), self.ax.transData)

    def station_at(self, x, y):
        """Data set and row of the nearest station, or None."""
        found, best = None, _NEAR * self.ax.figure.canvas.device_pixel_ratio
        for item in self.sets:
            stations = item.stations
            places = self.ax.transData.transform(np.column_stack([stations.x, stations.y]))
            away = np.hypot(*(places - (x, y)).T)
            if away.min() <= best:
                best, found = away.min(), (item, int(away.argmin()))
        return found


def draw_map(figure, sets, selected, options, net_options, rose_options):
    """Draw the checked data that have coordinates. Returns a MapView, or None, and the results.

    Data in another coordinate system than the selected data are not drawn.
    """
    figure.clear()
    located = [item for item in sets if item.system is not None and len(item)]
    shown = [item for item in located if item.visible]
    if not shown:
        return None, _UNCHECKED if located else NO_STATIONS
    system = next((item for item in shown if item is selected), shown[0]).system
    others = [item for item in shown if item.system != system]
    shown = [item for item in shown if item.system == system]
    notes, margins, picture, options_picture = [], None, None, options.picture
    if options_picture is not None:
        if options_picture.margins is None:
            notes.append("Picture: write its four margins in the panel to show it.")
        else:
            try:
                picture = _limits(options_picture.margins, system)
            except ValueError as error:
                notes.append(f"Picture: {error}")
    if options.margins is not None:
        try:
            margins = _limits(options.margins, system)
        except ValueError as error:
            notes.append(f"Margins of the map: {error}")
    area = StructuralMap(margins or picture, system,
                         ax=name_axes(figure.add_subplot(), "map", system))
    if picture is not None:
        area.background(options_picture.pixels, picture, alpha=options.strength / 100,
                        cmap="gray")
    view, report = MapView(area, shown), []
    column, value = overturned_beds(sets, options)
    for item in shown:
        special = ""
        stations, style = item.stations, {"color": item.color}
        if options.show == "numbers":
            area.numbers(stations, marker=item.marker, label=f"{item.name} (n = {len(item)})",
                         numbers=item.numbers, **style)
        elif item.kind == "planes":
            overturned, special = _plane_symbols(item, options, column, value)
            area.planes(stations, item.name, options.size, options.values, overturned,
                        options.symbols,
                        item.surface if options.symbols == "standard" else "bedding", **style)
        else:
            area.lines(stations, item.name, 1.125 * options.size, options.values,
                       options.station, options.symbols, **style)
        report.append(f"{item.name} ({item.kind}, n = {len(item)})"
                      + (f": {special}" if special else ""))
    west, east, south, north = view.limits
    for i, item in enumerate(shown):
        x, y = item.stations.x, item.stations.y
        hidden = int((~((x >= west) & (x <= east) & (y >= south) & (y <= north))).sum())
        if hidden:
            report[i] += (f"{';' if ':' in report[i] else ':'} {hidden} outside the margins, "
                          "not shown")
    for item in others:
        report.append(f"{item.name}: not shown, because it uses {item.system} and the map uses "
                      f"{system} coordinates. See Calculate > Convert coordinates")
    datums = sorted({item.datum for item in shown if item.datum and system == GEOGRAPHIC})
    if len(datums) > 1:
        notes.append(f"The data use different datums: {', '.join(datums)}. Convert them to one")
    for diagram in options.diagrams:
        if diagram.system == system and west <= diagram.x <= east and south <= diagram.y <= north:
            ax, text = _draw_diagram(area, diagram, net_options, rose_options)
            view.diagrams.append((diagram, ax))
            if text:
                notes.append(text)
    area.scale_and_north(options.scale, options.north)
    if options.legend:
        for columns in (2, 1):  # one column if two are wider than the figure
            area.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=columns,
                        fontsize=8, borderpad=1.6)  # the symbols are higher than the text
            if area.ax.get_legend().get_window_extent().width < figure.bbox.width - 8:
                break
    view.margins = options.margins
    corners = margin_texts(view.limits, system)
    report.append(f"Margins: west {corners[0]}, east {corners[1]}, south {corners[2]}, "
                  f"north {corners[3]}")
    if system != GEOGRAPHIC:
        report.append(north_text(area.north_angle))
    return view, "\n".join(report + notes)


def north_text(angle):
    """Difference between the top of a map in metres, which is the grid north, and the true."""
    if angle is None:
        return ("True north: not known, because the system has no UTM zone with N or S, or "
                "EPSG code. The top of the map is the grid north")
    side = "" if abs(angle) < 0.005 else " to the " + ("east" if angle > 0 else "west")
    return (f"True north: {abs(angle):.2f}°{side} of the top of the map, which is the grid "
            "north, in the middle of the map")


def _draw_diagram(area, diagram, net_options, rose_options):
    """The diagram on its own axes, and the reason if it is empty."""
    item, names = diagram.item, place_names(area.system)
    x_y = (diagram.y, diagram.x) if area.system == GEOGRAPHIC else (diagram.x, diagram.y)
    kept = area._x[:], area._y[:]
    ax = area.diagram(**dict(zip(names, x_y)), diameter=diagram.diameter)
    area._x, area._y = kept  # a diagram does not change the automatic margins
    area._set_limits()
    ax.set_in_layout(False)
    ax.set_navigate(False)  # the zoom is of the map, also over a diagram
    ax.set_zorder(6)
    small, text = float(np.clip(diagram.diameter / 50, 0.5, 1)), ""
    if diagram.kind == "stereonet":
        net = Stereonet(net_options.projection, net_options.hemisphere, caption=False, ax=ax)
        if len(item):
            if net_options.contours and net_options.can_contour:
                try:
                    net.contours(
                        item.data, net_options.method, net_options.levels,
                        net_options.cell if net_options.method == "count" else None,
                        net_options.smoothing, "steps" if net_options.style == "floating"
                        else net_options.style)
                except ValueError as error:
                    text = f"Contours of {item.name}: {error}"
            marks = {"color": item.color, "marker": item.marker, "markersize": 5 * small}
            if item.kind == "lines":
                net.lines(item.data, **marks)
            else:
                if net_options.great_circles:
                    net.planes(item.data, color=item.color, linewidth=0.8 * small)
                if net_options.poles or not net_options.great_circles:
                    net.poles(item.data, **marks)
    else:
        try:
            RoseDiagram(
                item.azimuths, item.lengths if rose_options.use_lengths else None,
                rose_options.polar and item.kind in ("lines", "directions"), rose_options.style,
                rose_options.interval, rose_options.increment, fill=rose_options.fill, ax=ax,
                color=item.color, linewidth=1)
        except ValueError as error:
            text = f"Rose diagram of {item.name}: {error}"
            ax.set_axis_off()
    for label in ax.texts:
        label.set_fontsize(max(5, small * label.get_fontsize()))
    return ax, text


# Stations clicked on the picture of a map


def clicked_stations(kind, values, points, northwest, southeast, margins, system):
    """Rows of a data set with coordinates: angles, and the places of the clicks."""
    data = (Plane if kind == "planes" else Line)(*np.asarray(values, dtype=float).T)
    found = picture_stations(data, points, northwest, southeast, margins, system)
    places = (found.y, found.x) if system == GEOGRAPHIC else (found.x, found.y)
    return np.column_stack([values, *places])


def picture_background(name, pixels, northwest, southeast, margins, system):
    """The whole picture as the background of a map, also if it is of its back side."""
    rows, columns = pixels.shape[:2]
    corners = picture_stations(
        Line([0, 0], [0, 0]), [(-0.5, -0.5), (columns - 0.5, rows - 0.5)], northwest, southeast,
        margins, system)
    (west, east), (north, south) = corners.x, corners.y
    if west > east:
        west, east, pixels = east, west, pixels[:, ::-1]
    if south > north:
        south, north, pixels = north, south, pixels[::-1]
    return Background(name, pixels, margin_numbers((west, east, south, north)))


def margin_numbers(limits):
    return tuple(float(value) for value in limits)
