"""Small windows to read lineaments, or the points of a stereonet, on a picture."""

import numpy as np
from matplotlib.patheffects import withStroke
from PySide6 import QtCore, QtWidgets

from ..pictures import line_directions, picture_points, stereonet_points
from .panels import HEMISPHERES, PROJECTIONS
from .picture_tool import Picture
from .texts import tr

_COLOR, _DONE = "#D55E00", "0.45"


class Reading(Picture):
    """Clicks that become rows of a data set of orientations.

    A class of this kind has the parts of Picture, one target for each mode, which is the
    same in all the modes, and CLICKS, the number of clicks of each measurement.
    """

    CLICKS = 1

    #: Where the measurements come from (name first), kind of data and rows.
    objects_wanted = QtCore.Signal(object, str, object)

    def __init__(self, window):
        self._start = 0  # changes when the marks are cleared
        self._note = ""  # why the last click was refused
        super().__init__(window)

    def clear(self):
        self._start += 1
        super().clear()

    def _clicked(self, event):
        if not event.dblclick:  # a double click is one click
            super()._clicked(event)

    @property
    def clicks(self):
        """Clicks of the measurements that are complete, and those of the next one."""
        points = self.points[self.wanted[0]]
        size = len(points) // self.CLICKS * self.CLICKS
        return points[:size], points[size:]

    @property
    def kind(self):
        """Kind of the data."""
        raise NotImplementedError

    def _settings(self):
        """What changes the values: with other settings, the data set is another one."""
        raise NotImplementedError

    def _reference(self):
        """How much to turn the picture, clockwise, and what is wrong or missing, or ""."""
        raise NotImplementedError

    def _read(self, points):
        """Rows of the data set."""
        raise NotImplementedError

    def _source(self):
        return (self.name, self.kind, self.mode.currentData(), *self._settings(), self._start)

    def _mine(self):
        """Clicks already added to the data, with the same settings."""
        source = self._source()
        return [point for other, point in self._done if other == source]

    def add_points(self):
        target, (points, rest) = self.wanted[0], self.clicks
        rows, source = self._read(points), self._source()
        self._done += [(source, point) for point in points]
        self.points[target] = rest  # a measurement that is not complete goes on
        self._order = [other for other in self._order if other != target] + [target] * len(rest)
        self.targets[target].setChecked(True)
        self.objects_wanted.emit(source, self.kind, rows)
        self._show()

    def _show(self):
        """Draw the points, and tell what comes next."""
        angle, problem = self._reference()
        if self.ax is not None and angle != self.turned:
            self._turn(angle)
        texts = [tr("Picture turned {:.1f}°").format(angle)] if angle else []
        points, rest = self.clicks
        number, rows = len(self._mine()) // self.CLICKS, None
        if points and not problem:
            try:
                rows = self._read(points)
            except ValueError as error:
                problem = str(error)
        if rows is not None:
            texts.append(self._describe(number + len(rows), rows[-1]))
        if self._note:
            texts.append(self._note)
            self._note = ""
        self.add.setEnabled(rows is not None)
        self.message.setText("    ".join(texts))
        if self.ax is None:
            text = tr("Open a picture")
        elif self.target != self.wanted[0]:
            text = self._reference_help()
            if problem and len(self.points[self.target]) == 2:
                text = problem
        elif problem:  # nothing can be added before it is solved
            text = problem
        else:
            text = self._help(number + len(points) // self.CLICKS + 1, len(rest))
            if points and not rest:
                text += ". " + tr("Add to the data at the end")
        self.help.setText(text)
        self._draw()

    # Drawing

    def _draw(self):
        for artist in self._artists:
            artist.remove()
        self._artists = []
        if self.ax is not None:
            self._draw_reference()
            done = self._mine()
            self._draw_points(done, 1, _DONE)
            self._draw_points(self.points[self.wanted[0]], len(done) // self.CLICKS + 1, _COLOR)
        self._refresh()

    def _draw_points(self, points, first, color):
        """All the points in one curve, with gaps, and the number of each measurement."""
        if not points:
            return
        gap = [(np.nan, np.nan)]
        starts = range(0, len(points), self.CLICKS)
        curve = [place for i in starts for place in points[i:i + self.CLICKS] + gap]
        self._plot(curve, color, "-", markersize=4)
        for number, i in enumerate(starts, start=first):
            self._artists.append(self.ax.annotate(
                str(number), self.view.transform(points[i:i + self.CLICKS]).mean(axis=0),
                (4, 2), textcoords="offset points", color=color, fontsize=8,
                fontweight="bold", clip_on=True, zorder=1.5,  # under the other points
                path_effects=[withStroke(linewidth=2, foreground="white")]))


class LineamentPicture(Reading):
    """Two clicks for each lineament of a satellite image, for a rose diagram."""

    TITLE = "Lineaments on a picture"
    TARGETS = {"north": ("North (optional)", 2, "#009E73"),
               "lineament": ("Lineaments", None, _COLOR)}
    LINES = ("north",)
    MODES = {"axes": ("Lineaments without a sense, 0 to 180°", ("lineament",)),
             "senses": ("Lines with a sense, 0 to 360°: start and tip", ("lineament",))}
    CLICKS = 2
    kind = "directions"

    def _settings(self):
        north = self._line("north")
        return (None if north is None else tuple(north),)

    def _reference(self):
        north = self._line("north")
        if north is None:
            return 0, ""
        if north[0] == north[1]:
            return 0, tr("The two points of the north are the same: undo")
        return -float(line_directions(picture_points([north]))[0][0] + 180) % 360 - 180, ""

    def _read(self, points):
        lines = np.reshape(points, (-1, 2, 2))
        azimuths, lengths = line_directions(picture_points(lines, up=self._line("north")))
        full = 180 if self.mode.currentData() == "axes" else 360
        return np.column_stack([np.round(azimuths, 2) % full, np.round(lengths, 2)])

    def _add_click(self, target, place):
        if target == "lineament" and self.clicks[1] == [place]:
            return  # a line needs two different points
        super()._add_click(target, place)

    @staticmethod
    def _describe(number, row):
        return tr("Lineament {}: azimuth {:.0f}°, {:.0f} pixels").format(number, *row)

    def _reference_help(self):
        done = len(self.points["north"])
        return tr(("North, 1 of 2: click the start of the north arrow, or the south end of a "
                   "meridian",
                   "North, 2 of 2: click the tip of the arrow, or the north end of the meridian",
                   "Click again to replace the north")[done])

    def _help(self, number, clicks):
        ends = ("one end", "the other end")
        if self.mode.currentData() == "senses":
            ends = ("its start", "its tip")
        text = tr("Lineament {}, {} of 2: click {}").format(number, clicks + 1, tr(ends[clicks]))
        if number == 1 and not clicks and self._line("north") is None:
            text += ". " + tr("Without the north, the top of the picture is the north")
        return text

    def _draw_reference(self):
        points = self.points["north"]
        if points:
            self._plot(points, self.TARGETS["north"][2], "-")
            if len(points) == 2:
                self._artists.append(self.ax.annotate(
                    "N", self.view.transform(points[1]), (0, 5), textcoords="offset points",
                    ha="center", color=self.TARGETS["north"][2], fontweight="bold"))


class StereonetPicture(Reading):
    """One click for each point of a published stereonet."""

    TITLE = "Stereonet on a picture"
    TARGETS = {"diameter": ("East-west diameter", 2, "#0072B2"),
               "point": ("Points", None, _COLOR)}
    LINES = ("diameter",)
    MODES = {"lines": ("Lines: the points are lineations or axes", ("point",)),
             "poles": ("Planes: the points are poles", ("point",))}

    def __init__(self, window):
        self.projection, self.hemisphere = QtWidgets.QComboBox(), QtWidgets.QComboBox()
        super().__init__(window)
        row = QtWidgets.QHBoxLayout()
        for label, box, choices in (("Projection", self.projection, PROJECTIONS),
                                    ("Hemisphere", self.hemisphere, HEMISPHERES)):
            for text, value in choices:
                box.addItem(tr(text), value)
            box.currentIndexChanged.connect(lambda _: self._show())
            row.addWidget(QtWidgets.QLabel(tr(label)))
            row.addWidget(box)
        row.addStretch(1)
        self.layout().insertLayout(1, row)

    @property
    def kind(self):
        return "lines" if self.mode.currentData() == "lines" else "planes"

    def _settings(self):
        return (self.projection.currentData(), self.hemisphere.currentData(),
                tuple(self.points["diameter"]))

    def _change_mode(self):
        super()._change_mode()
        if len(self.points["diameter"]) < 2:
            self.targets["diameter"].setChecked(True)

    def _reference(self):
        if self._line("diameter") is None:
            return 0, tr("Click the two ends of the east-west diameter first")
        west, east = self.points["diameter"]
        if west == east:
            return 0, tr("The two ends of the diameter are the same: undo")
        angle = 90 - float(line_directions(picture_points([(west, east)]))[0][0])
        if abs(angle) > 90:
            return 0, tr("The first click is the west end, on the left. Click the two ends again")
        return angle, ""

    def _read(self, points):
        west, east = self.points["diameter"]
        data = "lines" if self.kind == "lines" else "poles"
        found = stereonet_points(points, west, east, data, self.projection.currentData(),
                                 self.hemisphere.currentData())
        return np.column_stack([np.round(found._azimuth, 2) % 360,
                                np.round(found._inclination, 2)])

    def _add_click(self, target, place):
        if target == "point":
            if self._reference()[1]:
                return
            try:
                self._read([place])
            except ValueError:
                self._note = tr("This click is outside the circle")
                return
        super()._add_click(target, place)

    @staticmethod
    def _describe(number, row):
        return tr("Point {}: {:.0f}/{:.0f}").format(number, *row)

    def _reference_help(self):
        return tr(("East-west diameter, 1 of 2: click its west end, on the left",
                   "East-west diameter, 2 of 2: click its east end, on the right",
                   "Click again to replace the diameter")[len(self.points["diameter"])])

    def _help(self, number, _clicks):
        text = tr("Point {}: click its centre").format(number)
        if number == 1:
            text += ". " + tr("The dashed circle must follow that of the picture")
        return text

    def _draw_reference(self):
        """The circle that is used, to compare it with that of the picture."""
        points, color = self.points["diameter"], self.TARGETS["diameter"][2]
        if not points:
            return
        self._plot(points, color, "none")
        if len(points) == 2 and not self._reference()[1]:
            west, east = np.array(points)
            centre, half = (west + east) / 2, (east - west) / 2
            t = np.linspace(0, 2 * np.pi, 181)
            north = np.array([half[1], -half[0]])
            circle = centre + np.outer(np.cos(t), half) + np.outer(np.sin(t), north)
            self._plot(circle, color, "--", marker="")
            self._plot([centre], color, "none", marker="+", markersize=9)
            self._artists.append(self.ax.annotate(
                "N", self.view.transform(centre + north), (0, 4), textcoords="offset points",
                ha="center", color=color, fontweight="bold"))
