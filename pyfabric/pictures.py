"""Measurements from pictures: stereonets, rose diagrams, maps and photos.

Points on a picture are in pixels, as in most image programs: x to the right and y down,
from the upper left corner. click_points opens a window to click on them.
"""

import warnings

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes

from .maps import GEOGRAPHIC, Stations, _limits
from .orientation import Line, Plane
from .projection import unproject
from .strain import _finite, _wrap

_KINDS = ("points", "lines", "outlines")
_HELP = {
    "points": "Left click: point.  Right click: undo.  Enter: finish.",
    "lines": "Two left clicks: line.  Right click: undo.  Enter: finish.",
    "outlines": "Left click: corner.  Space: next outline.  Right click: undo.  Enter: finish.",
}


class _Clicks:
    """Collect the clicks on the axes until Enter is pressed or the window is closed."""

    def __init__(self, ax, kind, count):
        self.ax, self.canvas, self.kind, self.count = ax, ax.figure.canvas, kind, count
        self.groups = [[]]  # the last one is not finished yet
        self.artists = []
        self.size = {"points": 1, "lines": 2}.get(kind)
        self._ids = [
            self.canvas.mpl_connect("button_press_event", self._press),
            self.canvas.mpl_connect("key_press_event", self._key),
            self.canvas.mpl_connect("close_event", lambda event: self._stop()),
        ]

    def run(self):
        try:
            self.canvas.start_event_loop(0)
        finally:
            for number in self._ids:
                self.canvas.mpl_disconnect(number)
        return self._result()

    def _stop(self):
        self.canvas.stop_event_loop()

    def _press(self, event):
        toolbar = getattr(self.canvas.manager, "toolbar", None)
        if event.inaxes is not self.ax or (toolbar is not None and toolbar.mode):
            return  # a click to zoom or to move the picture is not a point
        if event.button == 3:
            self._undo()
        elif event.button == 1:
            self.groups[-1].append((event.xdata, event.ydata))
            if len(self.groups[-1]) == self.size:
                self._next()
        self._draw()
        if self.count is not None and len(self.groups) > self.count:
            self._stop()

    def _key(self, event):
        if event.key in ("enter", "return"):
            self._stop()
        elif event.key == " " and self.kind == "outlines" and len(self.groups[-1]) >= 3:
            self._next()
            self._draw()
            if self.count is not None and len(self.groups) > self.count:
                self._stop()

    def _next(self):
        self.groups.append([])

    def _undo(self):
        if not self.groups[-1] and len(self.groups) > 1:
            self.groups.pop()
        if self.groups[-1]:
            self.groups[-1].pop()

    def _draw(self):
        self.clear()
        for number, group in enumerate(self.groups, start=1):
            if group:
                closed = self.kind == "outlines" and number < len(self.groups)
                x, y = np.array(group + group[:1] if closed else group).T
                self.artists += self.ax.plot(
                    x, y, "o-", color="#D55E00", markersize=4, markeredgecolor="white",
                    linewidth=1, scalex=False, scaley=False,
                )
                self.artists.append(self.ax.annotate(
                    number, group[0], xytext=(4, 4), textcoords="offset points", fontsize=8,
                    color="#D55E00", bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5},
                ))
        self.canvas.draw_idle()

    def clear(self):
        for artist in self.artists:
            artist.remove()
        self.artists = []

    def _result(self):
        minimum = self.size or 3
        if 0 < len(self.groups[-1]) < minimum:
            warnings.warn(f"the last of the {self.kind} was not finished and was left out",
                          stacklevel=4)
        groups = [group for group in self.groups if len(group) >= minimum]
        if self.kind == "outlines":
            return [np.array(group) for group in groups]
        shape = (-1, 2) if self.kind == "points" else (-1, 2, 2)
        return np.array(groups, dtype=float).reshape(shape)


def click_points(image, kind="points", count=None, title=None):
    """Open a window to click on a picture, and return the places of the clicks.

    points = click_points("stereonet.png")

    image: name of the file, or an array of pixels, or the Matplotlib axes of a diagram,
        such as fry.ax. On axes, the results are in the units of the diagram.
    kind: "points"; "lines", with two clicks for each one; or "outlines", with a click on
        each corner and the space bar at the end of each outline.
    count: the window closes after this number of points, lines or outlines.
    title: instruction to show above the picture.

    Right click removes the last click. Enter or closing the window finishes. While the
    zoom or the hand of the toolbar is on, the clicks are not used as points.

    Returns an array with one row (x, y) for each point; for lines, an array with the two
    ends of each one; for outlines, a list of arrays. It needs a window, so it works in a
    script but not inside a notebook.
    """
    if kind not in _KINDS:
        raise ValueError(f"kind must be one of {_KINDS}, got {kind!r}")
    if count is not None and not count >= 1:
        raise ValueError(f"count must be at least 1, got {count}")
    own = not isinstance(image, Axes)
    if own:
        pixels = image if isinstance(image, np.ndarray) else plt.imread(image)
        ax = plt.subplots(figsize=(10, 8), layout="constrained")[1]
        ax.imshow(pixels, cmap="gray")
        ax.set_axis_off()
    else:
        ax = image
    try:
        if not _has_window(ax.figure.canvas):
            raise RuntimeError(
                "click_points needs a window. Run it in a script, and not in a notebook, or "
                "give the places of the points directly"
            )
        old_title = ax.get_title()
        ax.set_title(f"{title}\n{_HELP[kind]}" if title else _HELP[kind], fontsize=10)
        clicks = _Clicks(ax, kind, count)
        plt.show(block=False)
        result = clicks.run()
        if not own:
            clicks.clear()
            ax.set_title(old_title)
        return result
    finally:
        if own:
            plt.close(ax.figure)


def _has_window(canvas):
    return canvas.required_interactive_framework is not None


def _pixels(points, name="points"):
    points = _finite(points, name)
    if points.ndim == 0 or points.shape[-1] != 2:
        raise ValueError(f"{name} must have x and y")
    return points


def _axes(first, second, names):
    """Unit vector from the first point to the second one."""
    first, second = _pixels(first, names[0]), _pixels(second, names[1])
    if first.shape != (2,) or second.shape != (2,):
        raise ValueError(f"{names[0]} and {names[1]} must be one point (x, y) each")
    length = np.hypot(*(second - first))
    if length == 0:
        raise ValueError(f"{names[0]} and {names[1]} are the same point")
    return (second - first) / length, length


def picture_points(points, right=None, up=None, scale=1):
    """Turn points of a picture (y down) into the points of a drawing (x right, y up).

    fold = picture_points(points, right=(first_inflection, second_inflection))

    points: one point, a list of points, a list of lines or a list of outlines, in pixels.
    right: two points of the picture. The direction from the first to the second one
        becomes the x axis. Use it for a photo that is not level or for a reference line.
    up: the same for the y axis, such as two hinges or the south and north ends of an arrow.
    scale: size of one pixel, such as 0.5 for 0.5 mm.

    By default the photo is not turned. Lists of outlines return a list of arrays.
    """
    if right is not None and up is not None:
        raise ValueError("give right or up, not both")
    if not scale > 0:
        raise ValueError(f"scale must be greater than 0, got {scale}")
    x_axis = np.array([1.0, 0.0])
    if right is not None:
        x_axis = _axes(*right, ("the first point of right", "the second one"))[0]
    elif up is not None:
        towards = _axes(*up, ("the first point of up", "the second one"))[0]
        x_axis = np.array([-towards[1], towards[0]])
    y_axis = np.array([x_axis[1], -x_axis[0]])  # y grows downwards on the picture
    turn = scale * np.stack([x_axis, y_axis], axis=1)
    if isinstance(points, (list, tuple)) and np.ndim(points[0] if len(points) else 0) == 2:
        return [_pixels(outline, "outlines") @ turn for outline in points]
    return _pixels(points) @ turn


def _lines(lines, name="lines"):
    lines = _pixels(lines, name)
    lines = lines[None] if lines.ndim == 2 else lines
    if lines.ndim != 3 or lines.shape[1:] != (2, 2):
        raise ValueError(f"{name} must have two ends (x, y) for each line")
    offsets = lines[:, 1] - lines[:, 0]
    if not offsets.any(axis=1).all():
        number = int(np.argmin(offsets.any(axis=1))) + 1
        raise ValueError(f"{name}: the two ends of line {number} are the same point")
    return offsets


def line_angles(lines):
    """Angle of each line with the x axis, in degrees, counterclockwise, from -90 to 90.

    lines: the two ends (x, y) of each line, with y up. For a picture, use picture_points
        first.
    """
    x, y = _lines(lines).T
    return _wrap(np.degrees(np.arctan2(y, x)))


def line_directions(lines):
    """Azimuth and length of each line, for RoseDiagram.

    lines: the two ends (x, y) of each line, with north up: the start and then the tip, if
        the lines have a sense. For a picture, use picture_points first.

    Returns the azimuths, from 0 to 360, and the lengths.
    """
    x, y = _lines(lines).T
    return np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y)


def ellipse_axes(first, second):
    """Shape and orientation of ellipses, from the two ends of each of their axes.

    first, second: the two axes of each object, as lines with two ends (x, y), with y up.
        The longer one is the long axis. For a picture, use picture_points first.

    Returns the ratios and the angles, for rf_phi, and the lengths of the long axes.
    """
    a, b = _lines(first, "first"), _lines(second, "second")
    if len(a) != len(b):
        raise ValueError(f"{len(a)} first and {len(b)} second axes: give two for each object")
    long, short = np.hypot(*a.T), np.hypot(*b.T)
    swap = short > long
    a = np.where(swap[:, None], b, a)
    long, short = np.maximum(long, short), np.minimum(long, short)
    return long / short, _wrap(np.degrees(np.arctan2(a[:, 1], a[:, 0]))), long


def stereonet_points(
    points, west, east, data="lines", projection="equal_area", hemisphere="lower"
):
    """Read the orientation of points on the picture of a stereonet.

    lines = stereonet_points(points, west=(120, 381), east=(779, 381))

    points: places of the points, in pixels.
    west, east: the two ends of the east-west diameter, in pixels. They also correct a
        picture that is not level.
    data: "lines", or "poles" to get the planes of the poles.
    projection, hemisphere: those of the picture, as in Stereonet.

    Points up to 2% outside the circle are moved to its edge. The precision is that of the
    clicks: on a circle with a radius of 330 pixels, one pixel is about 0.2° near the centre.
    """
    if data not in ("lines", "poles"):
        raise ValueError(f'data must be "lines" or "poles", got {data!r}')
    points = np.atleast_2d(_pixels(points))
    x_axis, diameter = _axes(west, east, ("west", "east"))
    centre = (np.asarray(west, dtype=float) + np.asarray(east, dtype=float)) / 2
    y_axis = np.array([x_axis[1], -x_axis[0]])
    x, y = ((points - centre) @ np.stack([x_axis, y_axis], axis=1)).T * 2 / diameter
    radius = np.hypot(x, y)
    if (radius > 1.02).any():
        raise ValueError(f"point {int(np.argmax(radius > 1.02)) + 1} is outside the stereonet")
    x, y = x / np.maximum(radius, 1), y / np.maximum(radius, 1)
    lines = unproject(x, y, projection, hemisphere)
    return lines if data == "lines" else Plane.from_vector(lines.vector)


def picture_stations(data, points, northwest, southeast, margins, system=GEOGRAPHIC):
    """Measurements with the coordinates of points on the picture of a map.

    stations = picture_stations(planes, points, northwest=(0, 0), southeast=(1200, 900),
                                margins=("43°10'W", "43°05'W", "22°58'S", "22°55'S"))

    data: Plane or Line, with one measurement for each point.
    points: places of the points, in pixels.
    northwest, southeast: two opposite corners of the map, in pixels. The frame of the map
        must be parallel to the sides of the picture. On the back side of a map, which is
        mirrored, the northwest corner is on the right.
    margins: west, east, south and north limits of the map, between these corners.
    system: name of the coordinate system, such as "UTM 23K", if they are not latitudes and
        longitudes.
    """
    if not isinstance(data, (Plane, Line)):
        raise TypeError(f"data must be a Plane or Line, got {type(data).__name__}")
    northwest, southeast = _pixels(northwest, "northwest"), _pixels(southeast, "southeast")
    if northwest.shape != (2,) or southeast.shape != (2,):
        raise ValueError("northwest and southeast must be one point (x, y) each")
    if (northwest == southeast).any():
        raise ValueError("northwest and southeast must be opposite corners of the map")
    west, east, south, north = _limits(margins, system)
    x, y = ((np.atleast_2d(_pixels(points)) - northwest) / (southeast - northwest)).T
    x, y = west + x * (east - west), north - y * (north - south)
    if system == GEOGRAPHIC:
        return Stations(data, latitude=y, longitude=x)
    return Stations(data, easting=x, northing=y, system=system)
