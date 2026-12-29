"""Small window to click the stations on the picture of a map."""

import numpy as np
from PySide6 import QtCore, QtWidgets

from ..maps import GEOGRAPHIC, _limits
from ..notation import parse_line, parse_plane
from .fold_plots import level_angle
from .map_plots import clicked_stations, picture_background, place_text
from .panels import Margins
from .picture_tool import Picture
from .texts import tr

_HELP = {
    "level": ("Horizontal line, 1 of 2: click a point on a line that should be horizontal",
              "Horizontal line, 2 of 2: click another point of this line"),
    "corners": ("Corners of the map, 1 of 2: click the northwest corner of its frame",
                "Corners of the map, 2 of 2: click the southeast corner of its frame"),
}
_PARSE = {"planes": parse_plane, "lines": parse_line}


class MapPicture(Picture):
    """Clicks on the picture of a map become measurements with coordinates."""

    TITLE = "Stations on the picture of a map"
    TARGETS = {
        "level": ("Horizontal line (optional)", 2, "#009E73"),
        "corners": ("Corners of the map", 2, "#0072B2"),
        "station": ("Stations", None, "#D55E00"),
    }
    LINES = ("level", "corners")
    MODES = {
        "planes": ("Planes: type each one after its click", ("station",)),
        "lines": ("Lines: type each one after its click", ("station",)),
        "set": ("Places for data already open, row by row", ("station",)),
    }

    #: Where the stations come from (name first), kind of data, rows and coordinate system.
    stations_wanted = QtCore.Signal(object, str, object, str, object)
    background_wanted = QtCore.Signal(object)

    def __init__(self, window):
        self.values, self._start = [], 0  # typed measurements, one for each station
        self.margins = Margins()
        self.metres = QtWidgets.QComboBox()
        self.metres.addItem(tr("Latitude and longitude"), False)
        self.metres.addItem(tr("Metres"), True)
        self.system = QtWidgets.QLineEdit(placeholderText="UTM 23K", maximumWidth=110)
        self.system.setToolTip(tr("Name of the coordinate system and its zone"))
        self.back = QtWidgets.QCheckBox(tr("Back side of the map"))
        self.back.setToolTip(tr("On the back side, the northwest corner is on the right"))
        self.entry = QtWidgets.QLineEdit(minimumWidth=190)
        self.entry_label = QtWidgets.QLabel()
        self.data = QtWidgets.QComboBox()
        self.background = QtWidgets.QPushButton(tr("Put the picture under the map"))
        super().__init__(window)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.margins, 1)
        side = QtWidgets.QGridLayout()
        side.addWidget(self.metres, 0, 0)
        side.addWidget(self.system, 0, 1)
        side.addWidget(self.back, 1, 0, 1, 2)
        row.addLayout(side)
        self.layout().insertLayout(1, row)
        row = QtWidgets.QHBoxLayout()
        for widget in (self.entry_label, self.entry, self.data):
            row.addWidget(widget)
        row.addStretch(1)
        self.layout().insertLayout(4, row)
        self.buttons.insertWidget(2, self.background)
        self.background.setAutoDefault(False)
        self.background.clicked.connect(lambda _=False: self._use_as_background())
        for field in self.margins.fields:
            field.textChanged.connect(lambda _: self._show())
        self.system.textChanged.connect(lambda _: self._show())
        self.metres.currentIndexChanged.connect(lambda _: self._change_system())
        self.back.toggled.connect(lambda _: self._show())
        self.entry.returnPressed.connect(self.type_measurement)
        self.data.currentIndexChanged.connect(lambda _: self._change_data())
        self._change_system()

    # State

    @property
    def kind(self):
        """Kind of the measurements, or None without data."""
        mode = self.mode.currentData()
        if mode != "set":
            return mode
        item = self.data.currentData()
        return None if item is None else item.kind

    @property
    def coordinate_system(self):
        return self.system.text().strip() if self.metres.currentData() else GEOGRAPHIC

    @property
    def missing(self):
        """Whether the last station waits for its measurement."""
        return self.mode.currentData() != "set" and len(self.values) < len(self.points["station"])

    def _source(self):
        """Stations of the same map and kind go to the same data set."""
        item = self.data.currentData() if self.mode.currentData() == "set" else None
        name = self.name if item is None else f"{item.name}, map"
        return (name, self.mode.currentData(), id(item), self.margins.value(),
                self.coordinate_system, tuple(self.points["corners"]), self._start)

    def _first_row(self):
        """Stations already added to the data, with the same source."""
        return sum(source == self._source() for source, _ in self._done)

    def _rows_left(self):
        """Rows of the open data set without a place, or None if the values are typed."""
        if self.mode.currentData() != "set":
            return None
        item = self.data.currentData()
        size = 0 if item is None else item.total  # a filter does not change the rows
        return size - self._first_row() - len(self.points["station"])

    def _frame(self):
        """Corners as they are shown, and the margins as numbers, or a ValueError."""
        corners = self.points["corners"]
        if len(corners) < 2:
            raise ValueError(tr("Click the two corners of the map"))
        (west, north), (east, south) = shown = self.view.transform(corners)
        if (west > east) != self.back.isChecked() or north >= south:
            raise ValueError(tr(
                "These corners are not the northwest and the southeast one. On the back side of "
                "a map, the northwest corner is on the right: check Back side of the map"))
        if self.metres.currentData() and self.coordinate_system.lower() in ("", GEOGRAPHIC):
            raise ValueError(tr("Write the coordinate system and its zone, such as UTM 23K"))
        if self.margins.value() is None:
            raise ValueError(tr("Write the four margins of the map"))
        return (*shown, _limits(self.margins.value(), self.coordinate_system),
                self.coordinate_system)

    # Inputs

    def show_sets(self, sets, _selected):
        """List the planes and lines that have no coordinates."""
        chosen = self.data.currentData()
        self.data.blockSignals(True)
        self.data.clear()
        for item in sets:
            if item.kind in _PARSE and item.system is None and item.total:
                self.data.addItem(f"{item.name} ({item.kind}, {item.total})", item)
                if item is chosen:
                    self.data.setCurrentIndex(self.data.count() - 1)
        self.data.blockSignals(False)
        if self.data.currentData() is not chosen:
            self._change_data()
        elif self.isVisible():
            self._show()

    def _change_system(self):
        metres = self.metres.currentData()
        self.system.setVisible(metres)
        examples = ("683000", "687000", "7461000", "7464000") if metres else (
            "43°10'W", "43°05'W", "22°58'S", "22°55'S")
        for field, text in zip(self.margins.fields, examples):
            field.setPlaceholderText(tr("e.g. {}").format(text))
        self._show()

    def _forget_stations(self):
        self.points["station"], self.values = [], []
        self._order = [target for target in self._order if target != "station"]

    def _change_data(self):
        if self.mode.currentData() == "set":
            self._forget_stations()  # they were for the rows of another data set
        self._show()

    def _change_mode(self):
        self._forget_stations()
        self.entry.clear()
        super()._change_mode()
        self._choose_target()

    def _choose_target(self):
        if len(self.points["corners"]) < 2:
            self.targets["corners"].setChecked(True)

    def clear(self):
        self._start += 1
        super().clear()

    def _clicked(self, event):
        if event.dblclick:  # one click
            return
        before = len(self.points["level"])
        super()._clicked(event)
        if len(self.points["level"]) == 2 != before:
            self._choose_target()

    def _add_click(self, target, place):
        if target == "station":
            if self.missing:  # moves the station that waits for its measurement
                self.points[target][-1] = place
                return
            if self._rows_left() == 0:
                return
        super()._add_click(target, place)
        if self.missing:
            self.entry.setFocus()

    def type_measurement(self):
        """Measurement of the last station."""
        if not self.missing:
            return
        try:
            item = _PARSE[self.kind](self.entry.text())
        except ValueError as error:
            self.message.setText(str(error))
            return
        self.values.append([float(item._azimuth), float(item._inclination)])
        self.entry.clear()
        self._show()

    def undo(self):
        super().undo()
        if len(self.values) > len(self.points["station"]):
            self.values.pop()
            self._show()

    # Results

    def _rows(self):
        """Rows for the data set, without a station that waits for its measurement."""
        northwest, southeast, margins, system = self._frame()
        if self.mode.currentData() == "set":
            first = self._first_row()
            values = self.data.currentData().whole.values[
                first:first + len(self.points["station"])] if self.kind else []
        else:
            values = self.values[:len(self.points["station"])]
        if not len(values):
            return None
        points = self.view.transform(self.points["station"][:len(values)])
        return clicked_stations(self.kind, np.asarray(values), points, northwest, southeast,
                                margins, system)

    def add_points(self):
        rows, source, origin = self._rows(), self._source(), None
        if self.mode.currentData() == "set":  # its other columns and declination are kept
            first = self._first_row()
            origin = self.data.currentData().whole.derive("", rows=slice(first, first + len(rows)))
        kind, system = self.kind, self.coordinate_system
        points = self.points["station"]
        self._done += [(source, point) for point in points[:len(rows)]]
        rest = points[len(rows):]
        self._forget_stations()
        self.points["station"] = rest
        self._order += ["station"] * len(rest)
        self.stations_wanted.emit(source, kind, rows, system, origin)
        self._show()

    def _use_as_background(self):
        northwest, southeast, margins, system = self._frame()
        self.background_wanted.emit(picture_background(
            self.name, np.asarray(self.image.get_array()), northwest, southeast, margins, system))

    def _show(self):
        """Draw the points, and tell what comes next."""
        if not hasattr(self, "buttons") or self.layout() is None:
            return
        level, texts, angle = self._line("level"), [], 0
        if level is not None:
            if level[0] == level[1]:
                texts.append(tr("The two points of the line are the same: undo"))
            else:
                angle = level_angle(level)
                texts.append(tr("Picture turned {:.1f}°").format(angle))
        if self.ax is not None and angle != self.turned:
            self._turn(angle)
        rows, framed, problem = None, False, ""
        try:
            if self.ax is not None:
                self._frame()
                framed = True
                rows = self._rows()
        except ValueError as error:
            problem = str(error)
            if self.target != "station" and len(self.points["corners"]) == 2:
                texts.append(problem)  # otherwise the instruction tells it
        if rows is not None:
            system, last = self.coordinate_system, rows[-1]
            x, y = (last[3], last[2]) if system == GEOGRAPHIC else (last[2], last[3])
            texts.append(tr("Station {}: {:g}/{:g}, {}").format(
                self._first_row() + len(rows), round(last[0], 1), round(last[1], 1),
                place_text(x, y, system)))
        self.add.setEnabled(rows is not None)
        self.background.setEnabled(framed and not angle)
        self.background.setToolTip(tr(
            "Show this picture in the tab Map, under the symbols") if not angle else tr(
            "Only without the horizontal line: the picture has to be level in the file"))
        typed = self.mode.currentData() != "set"
        self.data.setVisible(not typed)
        self.entry.setVisible(typed)
        self.entry.setEnabled(self.missing)
        self.entry_label.setText(
            tr("Measurement of station {}:").format(
                self._first_row() + len(self.values) + 1) if typed else tr("Data:"))
        self.entry.setPlaceholderText(tr(
            "210/25 or S30W/25" if self.kind == "lines" else "120/30 or N30E/30SE"))
        self.message.setText("    ".join(texts))
        self.help.setText(self._instruction(problem))
        self._draw()

    def _instruction(self, problem):
        if self.ax is None:
            return tr("Open the picture of a map")
        target = self.target
        if target != "station":
            done = len(self.points[target])
            return tr(_HELP[target][done] if done < 2 else "Click again to replace these points")
        if problem:  # nothing can be added before it is solved
            return problem
        number = self._first_row() + len(self.points["station"]) + 1
        if self.missing:
            return tr("Station {}: type its measurement and press Enter, or click again to move "
                      "it").format(number - 1)
        left = self._rows_left()
        if left is None:
            return tr("Station {}: click its place. Add to the data at the end").format(number)
        if self.kind is None:
            return tr("Open planes or lines without coordinates first, in the main window")
        if left <= 0 and not self.points["station"]:
            return tr("All the rows are in the data already. Clear all to start again")
        if left <= 0:
            return tr("All the rows have a place. Add to the data")
        item = self.data.currentData().whole
        return tr("Row {} of {}, {}/{}: click its place").format(
            number, len(item), item.text(number - 1, 0), item.text(number - 1, 1))

    def _draw(self):
        for artist in self._artists:
            artist.remove()
        self._artists = []
        if self.ax is not None:
            if self.points["level"]:
                self._plot(self.points["level"], self.TARGETS["level"][2], "-")
            self._draw_frame()
            source = self._source()
            done = [point for other, point in self._done if other == source]
            for number, point in enumerate(done, start=1):
                self._draw_station(point, number, "0.45")
            for number, point in enumerate(self.points["station"], start=len(done) + 1):
                self._draw_station(point, number, self.TARGETS["station"][2])
        self._refresh()

    def _draw_frame(self):
        corners, color = self.points["corners"], self.TARGETS["corners"][2]
        if corners:
            self._plot(corners, color, "none")
        if len(corners) == 2:
            (x1, y1), (x2, y2) = self.view.transform(corners)
            frame = self.view.inverted().transform(
                [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)])
            self._plot(frame, color, "--", marker="")

    def _draw_station(self, point, number, color):
        self._plot([point], color, "none")
        self._artists.append(self.ax.annotate(
            str(number), self.view.transform(point), (6, 4), textcoords="offset points",
            color=color, fontsize=9, fontweight="bold", clip_on=True,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.7, "pad": 0.5}))
