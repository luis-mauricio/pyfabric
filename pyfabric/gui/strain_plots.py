"""Plots of strain, ellipses moved with the mouse and objects clicked on pictures.

This file does not depend on the window.
"""

from dataclasses import dataclass, replace

import numpy as np

from ..pictures import ellipse_axes, line_angles, picture_points
from ..strain import (
    FryDiagram, WellmanDiagram, _ellipse, _wrap, matrix_strain, outline_centres, projection_strain,
    rf_phi,
)
from .ellipsoid_plots import draw_ellipsoids, draw_veins
from .fold_plots import _right
from .plots import NOTHING_CHECKED, _try
from .zoom import name_axes

#: Diagram for each kind of data.
DIAGRAMS = {"ellipses": "rf_phi", "centres": "fry", "outlines": "projection",
            "line pairs": "wellman", "ellipsoids": "flinn", "veins": "talbot"}
#: Kinds of data that each diagram uses.
_USES = {"rf_phi": ("ellipses",), "fry": ("centres", "outlines"), "projection": ("outlines",),
         "wellman": ("line pairs",), "flinn": ("ellipsoids",), "hsu": ("ellipsoids",),
         "talbot": ("veins",)}
_NEEDS = {
    "rf_phi": "The Rf/φ diagram needs ellipses: open a file, or click their axes on a picture.",
    "fry": "The Fry diagram needs centres or outlines: open a file, or click them on a picture.",
    "projection": "The projection method needs outlines: open a file, or click them on a picture.",
    "wellman": "The Wellman diagram needs line pairs: open a file, or click them on a picture.",
    "flinn": "The Flinn diagram needs ellipsoids: open a file, or use File > New.",
    "hsu": "The Hsü diagram needs ellipsoids: open a file, or use File > New.",
    "talbot": "The Talbot method needs veins: open a file, or use File > New.",
}
#: Diagrams with an ellipse adjusted by hand.
WITH_ELLIPSE = ("fry", "wellman")
_RED = "#D55E00"


@dataclass
class StrainOptions:
    diagram: str = "rf_phi"
    level: int = 5  #: of the symmetry test, in percent
    strain_from: str = "chi2"  #: or "matrices"
    margins: bool = False  #: error margins, only with the matrices
    normalised: bool = False
    limit: float = 0  #: half of the width of the Fry diagram, or 0 for the default
    point_size: float = 2
    ellipse: bool = True
    logarithmic: bool = False  #: axes of the Flinn diagram
    inside: str = "extension"  #: veins inside the cone of the Talbot method


# Ellipse adjusted by hand


@dataclass(frozen=True)
class Ellipse:
    """Lengths of two perpendicular axes, and the direction of the first one."""

    first: float
    second: float
    angle: float = 0.0
    adjusted: bool = False  #: False for the circle shown at the start

    @classmethod
    def of(cls, ratio, angle, long_axis):
        return cls(long_axis, long_axis / ratio, angle, True)

    @property
    def long_axis(self):
        return max(self.first, self.second)

    @property
    def ratio(self):
        return self.long_axis / min(self.first, self.second)

    @property
    def direction(self):
        """Direction of the long axis, from -90 to 90."""
        return float(_wrap(self.angle + (90 if self.second > self.first else 0)))

    def ends(self):
        """Ends of the axes: two of the first one and two of the second one."""
        a = np.radians(self.angle)
        first = self.first / 2 * np.array([np.cos(a), np.sin(a)])
        second = self.second / 2 * np.array([-np.sin(a), np.cos(a)])
        return np.array([first, -first, second, -second])

    def moved(self, handle, x, y):
        """The ellipse after one of its parts was moved to a point.

        handle: "first" or "second", for the end of an axis, which also turns the ellipse,
            or "size", for the line, which keeps the ratio and the direction.
        """
        distance = float(np.hypot(x, y))
        if handle == "size":
            along, across = self._own_axes(x, y)
            factor = max(np.hypot(2 * along / self.first, 2 * across / self.second), 1e-3)
            return replace(self, first=self.first * factor, second=self.second * factor,
                           adjusted=True)
        other = self.second if handle == "first" else self.first
        length = max(2 * distance, other / 100)  # never a line
        if distance == 0:
            return self
        angle = float(np.degrees(np.arctan2(y, x)))
        if handle == "first":
            return replace(self, first=length, angle=angle, adjusted=True)
        return replace(self, second=length, angle=angle - 90, adjusted=True)

    def _own_axes(self, x, y):
        a = np.radians(self.angle)
        return x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a)

    def __str__(self):
        direction = f", φ = {self.direction:.0f}°" if self.ratio >= 1.005 else ""
        return f"R = {self.ratio:.2f}{direction}"


class EllipseHandles:
    """Ellipse on a diagram, with squares at the ends of its axes to move with the mouse."""

    def __init__(self, ax, ellipse, title=""):
        self.ax, self.ellipse, self.title, self.held = ax, ellipse, title, None
        self.line, = ax.plot([], [], color=_RED, linewidth=1.8, zorder=5, scalex=False,
                             scaley=False)
        self.axes, = ax.plot([], [], color=_RED, linewidth=0.8, linestyle=":", zorder=5,
                             scalex=False, scaley=False)
        self.squares, = ax.plot([], [], color=_RED, marker="s", markersize=8, linestyle="none",
                                markeredgecolor="white", zorder=6, scalex=False, scaley=False)
        self.show(ellipse)

    def show(self, ellipse):
        self.ellipse = ellipse
        ends = ellipse.ends()
        self.line.set_data(*_ellipse(ellipse.first, ellipse.second, ellipse.angle))
        self.axes.set_data(*np.insert(ends, 2, np.nan, axis=0).T)
        self.squares.set_data(*ends.T)
        self.ax.set_title(f"{self.title}\n{ellipse}" if self.title else str(ellipse),
                          fontsize=10)

    def part_at(self, x, y):
        """Part of the ellipse near a place on the screen, in pixels, or None."""
        place, pixel = np.array([x, y]), self.ax.figure.canvas.device_pixel_ratio
        ends = self.ax.transData.transform(self.ellipse.ends())
        distances = np.hypot(*(ends - place).T)
        nearest = int(np.argmin(distances))
        if distances[nearest] <= 12 * pixel:
            return "first" if nearest < 2 else "second"
        line = self.ax.transData.transform(np.column_stack(self.line.get_data()))
        return "size" if np.hypot(*(line - place).T).min() <= 8 * pixel else None

    def move(self, x, y):
        """Move the held part to a point of the diagram."""
        self.show(self.ellipse.moved(self.held, x, y))

    def set_editable(self, on):
        """Hide what is only for the mouse, before the figure is saved."""
        self.squares.set_visible(on)
        self.axes.set_visible(on)


# Data to show


def usable(sets, diagram):
    return [item for item in sets if item.visible and len(item) and item.kind in _USES[diagram]]


def diagrams_for(item):
    """Diagrams that can show a data set."""
    return [] if item is None else [name for name, kinds in _USES.items() if item.kind in kinds]


def choose_set(sets, diagram, current=None, recent=None):
    """Data set for a diagram: the last one checked or selected, the same one or the last."""
    every = usable(sets, diagram)
    for wanted in (recent, current):
        if any(wanted is item for item in every):
            return wanted
    return every[-1] if every else None


def follow_sets(sets, diagram, current=None, checked=None):
    """Diagram and data set after a change in the check marks or in the selection.

    Each data set has the last diagram that the user chose for it, or that of its kind.
    """
    own = {id(item): item.diagram or DIAGRAMS[item.kind] for item in sets
           if item.visible and len(item) and item.kind in DIAGRAMS}
    if checked is not None and id(checked) in own:
        return own[id(checked)], checked
    if current is not None and id(current) in own:
        return diagram, current
    shown = [item for item in sets if id(item) in own]
    if not shown:
        return diagram, None
    item = next((item for item in reversed(shown) if own[id(item)] == diagram), shown[-1])
    return own[id(item)], item


# Diagrams


def ellipse_key(options):
    """The normal and the normalised Fry diagram have different units."""
    normalised = options.diagram == "fry" and options.normalised
    return (options.diagram, normalised)


def draw_strain(figure, sets, item, options):
    """Draw the diagram of a data set, from choose_set.

    Returns what was drawn, or None, the handles of the ellipse, or None, and the results.
    """
    figure.clear()
    if item is None:
        waiting = any(len(one) and one.kind in _USES[options.diagram] for one in sets)
        return None, None, NOTHING_CHECKED if waiting else _NEEDS[options.diagram]
    if options.diagram in ("flinn", "hsu"):  # all the checked sets together
        plot, text = draw_ellipsoids(figure, usable(sets, options.diagram), options)
        return plot, None, text
    head = f"{item.name} ({item.kind}, n = {item.count})"
    if options.diagram == "talbot":
        try:
            plot, handles = draw_veins(figure, item, options)
        except ValueError as error:
            figure.clear()
            return None, None, f"{head}\nNo result: {error}"
        return plot, handles, f"{head}\n{handles.describe()}"
    draw = {"rf_phi": _draw_rf_phi, "projection": _draw_projection}.get(options.diagram)
    if draw is not None:
        result, text = _try("No result", lambda: draw(figure, item, options))
        if result is None:
            figure.clear()
        return result, None, f"{head}\n{text}"
    plot, text = _try("No result", lambda: _DIAGRAMS[options.diagram](item, options, figure))
    if plot is None:
        figure.clear()
        return None, None, f"{head}\n{text}"
    handles = None
    if options.ellipse:
        key = ellipse_key(options)
        if key not in item.ellipses:
            item.ellipses[key] = _start(plot, options)
        handles = EllipseHandles(plot.ax, item.ellipses[key], item.name)
        text = describe_ellipse(item.ellipses[key], options)
    else:
        plot.ax.set_title(item.name, fontsize=10)
        text = ""
    return plot, handles, f"{head}\n{text}".strip()


def describe_ellipse(ellipse, options):
    where = ("the empty area in the middle" if options.diagram == "fry"
             else "the points")
    if not ellipse.adjusted:
        return (f"The circle is not a result. Drag the red squares until the ellipse fits {where}."
                "\nDrag the red line to change only the size.")
    return (f"Ellipse adjusted by hand:\nstrain ratio R = {ellipse.ratio:.2f}\n"
            f"long axis at φ = {ellipse.direction:.0f}°, length {ellipse.long_axis:.4g}")


def _start(plot, options):
    """A circle: it does not suggest a result."""
    if options.diagram == "wellman":  # through the two points of the reference line
        return Ellipse(2.0, 2.0)
    size = plot.ax.get_xlim()[1] / 2  # twice the typical distance to the nearest object
    return Ellipse(size, size)


def has_radii(item):
    return item is not None and (item.kind == "outlines" or item.values.shape[1] == 3)


def _draw_fry(item, options, figure):
    points, radii = (outline_centres(item.data) if item.kind == "outlines"
                     else (item.values[:, :2], item.values[:, 2] if has_radii(item) else None))
    if options.normalised and radii is None:
        raise ValueError("the normalised diagram needs the radius of each object")
    return FryDiagram(points, radii if options.normalised else None, options.limit or None,
                      ax=name_axes(figure.add_subplot(), "fry", item, options.normalised),
                      color=item.color, markersize=options.point_size)


def _draw_wellman(item, options, figure):
    plot = WellmanDiagram(*item.values.T, ax=name_axes(figure.add_subplot(), "wellman", item),
                          color=item.color, marker=item.marker)
    limit = 1.25 * max(1, np.hypot(*plot.points.T).max())  # space to move the ellipse
    plot.ax.set(xlim=(-limit, limit), ylim=(-limit, limit))
    return plot


_DIAGRAMS = {"fry": _draw_fry, "wellman": _draw_wellman}


def _draw_rf_phi(figure, item, options):
    result = rf_phi(*item.values.T, level=options.level)
    matrices = options.strain_from == "matrices"
    strain = matrix_strain(*item.values.T, margins=options.margins) if matrices else None
    top, base = figure.subplots(2, 1, height_ratios=[3, 2])
    name_axes(top, "rf_phi")
    name_axes(base, "rf_phi", options.strain_from)
    result.plot(top, color=item.color, marker=item.marker)
    top.set_title(item.name, fontsize=10)
    if not matrices:
        result.plot_chi2(base, color=item.color)
        return result
    strain.plot(top)
    strain.plot_ellipse(base)
    base.set_title("Strain ellipse" + (", and those of 100 draws" if options.margins else ""),
                   fontsize=10)
    return _MatrixResult(result, strain)


@dataclass(frozen=True)
class _MatrixResult:
    """The strain of the matrices, and the symmetry test of the same objects."""

    symmetry: object
    strain: object

    def __str__(self):  # the last line of the symmetry has the strain of the smallest χ²
        return "\n".join([*str(self.symmetry).splitlines()[:2], str(self.strain)])


def _draw_projection(figure, item, options):
    result = projection_strain(item.data)
    axes = figure.subplot_mosaic([["curve", "curve"], ["outlines", "ellipse"]])
    for name, ax in axes.items():
        name_axes(ax, "projection", name, item)
    result.plot(axes["curve"], color=item.color)
    axes["curve"].set_title(item.name, fontsize=10)
    for outline in item.data:
        axes["outlines"].fill(*outline.T, facecolor=item.color, alpha=0.4, edgecolor=item.color)
    axes["outlines"].set_aspect("equal")
    axes["outlines"].set_axis_off()
    result.plot_ellipse(axes["ellipse"])
    axes["ellipse"].legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False,
                           fontsize=8)
    axes["ellipse"].tick_params(labelsize=8)
    return result


# Objects clicked on a picture

#: Kind of data and number of clicks for each object. An outline has any number.
CLICKS = {"ellipse": ("ellipses", 4), "centre": ("centres", 1), "circle": ("centres", 2),
          "outline": ("outlines", None), "pair": ("line pairs", 4)}


def picture_rows(target, objects, level=None, height=0):
    """Rows of a data set, from the clicks on each object, in pixels.

    level: two points of a line that should be horizontal, or the reference line.
    height: rows of the picture, so that y starts at its lower edge.
    """
    right, base = _right(level), np.array([0, height])
    objects = [picture_points(np.asarray(one, dtype=float) - base, right=right)
               for one in objects]
    if target == "outline":
        return np.round(np.vstack([np.insert(one, 0, number, axis=1)
                                   for number, one in enumerate(objects, start=1)]), 2)
    points = np.array(objects)
    if target == "centre":
        rows = points[:, 0]
    elif target == "circle":
        rows = np.column_stack([points[:, 0], np.hypot(*(points[:, 1] - points[:, 0]).T)])
    elif target == "ellipse":
        rows = np.column_stack(ellipse_axes(points[:, :2], points[:, 2:])[:2])
    else:
        rows = np.column_stack([line_angles(points[:, :2]), line_angles(points[:, 2:])])
    return np.round(rows, 3)


def crossing_axis(first, second):
    """Line through the middle of an axis and perpendicular to it, to click the other one."""
    first, second = np.asarray(first, dtype=float), np.asarray(second, dtype=float)
    middle, half = (first + second) / 2, (second - first) / 2
    across = np.array([-half[1], half[0]])
    return np.array([middle - across, middle + across])


def clicked_ellipse(points):
    """The ellipse with these two axes, in pixels, to be drawn on the picture."""
    points = np.asarray(points, dtype=float)
    first, second = points[1] - points[0], points[3] - points[2]
    centre = (points[:2].mean(axis=0) + points[2:].mean(axis=0)) / 2
    long, short = first, second
    if np.hypot(*short) > np.hypot(*long):
        long, short = short, long
    angle = np.degrees(np.arctan2(long[1], long[0]))
    return np.column_stack(_ellipse(np.hypot(*long), np.hypot(*short), angle)) + centre
