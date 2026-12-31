"""Small windows to click on a picture. This file has the common part and the folds."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patheffects import withStroke
from matplotlib.transforms import Affine2D
from PySide6 import QtCore, QtWidgets

from ..folds import fold_shape
from .aim import Magnifier, PictureCanvas
from .figure import new_figure
from .fold_plots import axial_angle, fold_guides, layer_boundaries, level_angle, quarter_fold
from .texts import tr
from .tools import Tool, Toolbar
from .zoom import centred, limits_of, middle_of, show_zoom

PICTURES = "(*.png *.jpg *.jpeg *.tif *.tiff *.bmp *.gif)"
#: What can be clicked: name, number of points (None for any number) and colour.
TARGETS = {
    "level": ("Horizontal line (optional)", 2, "#009E73"),
    "axial": ("Axial plane (optional)", 2, "#CC79A7"),
    "fold": ("Quarter fold", 4, "#D55E00"),
    "upper": ("Upper boundary", None, "#D55E00"),
    "lower": ("Lower boundary", None, "#0072B2"),
}
_MODES = {"folds": ("Quarter folds, for the Fourier diagram", ("fold",)),
          "layer": ("Folded layer, for isogons and thickness", ("upper", "lower"))}
_HELP = {
    "level": ("Horizontal line, 1 of 2: click an inflection point",
              "Horizontal line, 2 of 2: click the other inflection point"),
    "axial": ("Axial plane, 1 of 2: click a point on it",
              "Axial plane, 2 of 2: click another point on it"),
    "fold": ("Fold, 1 of 4: click the inflection point, also if it was used for the horizontal "
             "line",
             "Fold, 2 of 4: click the hinge. Two dashed lines will appear",
             "Fold, 3 of 4: click where the fold crosses the dashed line 3",
             "Fold, 4 of 4: click where the fold crosses the dashed line 4"),
}


class Picture(Tool):
    """Picture with clicks of several kinds, called targets.

    A class of this kind has TITLE; TARGETS, as above; LINES, the targets that are optional
    and available in every mode; and MODES, with the text and the targets of each mode.
    """

    def __init__(self, window):
        super().__init__(window, self.TITLE)
        self.resize(900, 700)
        self.setWindowFlag(QtCore.Qt.WindowType.WindowMaximizeButtonHint)
        self.name, self.ax, self._artists, self._done = "", None, [], []
        self.image, self.view, self.turned = None, Affine2D(), 0
        self._whole = None  # limits without the zoom
        self._order = []  # target of each click, for undo
        self.points = {target: [] for target in self.TARGETS}

        self.open_button = QtWidgets.QPushButton(tr("Open picture..."))
        self.open_button.clicked.connect(lambda _=False: self.choose_picture())
        self.mode = QtWidgets.QComboBox()
        for mode, (text, _) in self.MODES.items():
            self.mode.addItem(tr(text), mode)
        self.mode.currentIndexChanged.connect(lambda _: self._change_mode())
        top = QtWidgets.QHBoxLayout()
        top.addWidget(self.open_button)
        top.addWidget(self.mode, 1)

        self.targets = {}
        group, row = QtWidgets.QButtonGroup(self), QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel(tr("Click now:")))
        for target, (text, _, _) in self.TARGETS.items():
            button = self.targets[target] = QtWidgets.QRadioButton(tr(text))
            button.toggled.connect(lambda on: self._show() if on else None)
            group.addButton(button)
            row.addWidget(button)
        row.addStretch(1)

        self.help = QtWidgets.QLabel(wordWrap=True)
        self.help.setStyleSheet("font-weight: bold")
        self.figure = new_figure()
        self.canvas = PictureCanvas(self.figure)
        self.toolbar = Toolbar(self.canvas, self, coordinates=False)
        self.canvas.mpl_connect("button_press_event", self._clicked)
        self.canvas.mpl_connect("motion_notify_event", self._aim)
        self.canvas.mpl_connect("figure_leave_event", lambda _: self.magnifier.hide())
        self.magnifier = Magnifier(self.canvas)
        self.magnify = QtWidgets.QCheckBox(tr("Magnifier"), checked=True)
        self.magnify.setToolTip(tr("Shows the place of the pointer, 4 times larger"))
        top.addWidget(self.magnify)

        self.undo_button = QtWidgets.QPushButton(tr("Undo last click"))
        self.undo_button.setToolTip(tr("The right button of the mouse does the same"))
        self.undo_button.clicked.connect(lambda _=False: self.undo())
        self.clear_button = QtWidgets.QPushButton(tr("Clear all"))
        self.clear_button.setToolTip(tr(
            "Remove all the marks from the picture. The data already added are kept"))
        self.clear_button.clicked.connect(lambda _=False: self.clear())
        self.add = QtWidgets.QPushButton(tr("Add to the data"))
        self.add.clicked.connect(lambda _=False: self.add_points())
        self.buttons = buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.undo_button)
        buttons.addWidget(self.clear_button)
        buttons.addStretch(1)
        buttons.addWidget(self.add)
        buttons.addWidget(self.close_button)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(top)
        layout.addLayout(row)
        layout.addWidget(self.help)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        self._choose_default()
        self._change_mode()

    @property
    def target(self):
        return next(name for name, button in self.targets.items() if button.isChecked())

    @property
    def wanted(self):
        """Targets of the mode, without the optional lines."""
        return self.MODES[self.mode.currentData()][1]

    def _change_mode(self):
        wanted = self.wanted
        for target, button in self.targets.items():
            button.setVisible(target in (*self.LINES, *wanted))
        self.targets[wanted[0]].setChecked(True)
        self._show()

    # Picture

    def choose_picture(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("Open picture"), "", f"{tr('Pictures')} {PICTURES}")
        if path:
            self.open_picture(path)

    def open_picture(self, path):
        try:
            pixels = plt.imread(path)
        except Exception as error:  # damaged files give many kinds of errors
            self.message.setText(f"{Path(path).name}: {error}")
            return
        self.name = Path(path).stem
        self.figure.clear()
        self._artists = []
        self.ax = self.figure.add_subplot()
        self.image = self.ax.imshow(pixels, cmap="gray")
        self.ax.set_axis_off()
        self._whole = None  # a new picture is shown whole
        self._turn(0)
        self.magnifier.set_picture(self.ax, self.image)
        self.clear()

    def _turn(self, angle):
        """Show the picture turned clockwise. The points are kept in pixels of the picture."""
        rows, columns = self.image.get_array().shape[:2]
        before = limits_of(self.ax)
        zoomed = self._whole is not None and before != self._whole
        middle = self.view.inverted().transform(middle_of(before))
        self.turned = angle
        self.view = Affine2D().rotate_deg_around(columns / 2, rows / 2, angle)
        self.image.set_transform(self.view + self.ax.transData)
        corners = self.view.transform(
            [(-0.5, -0.5), (columns, -0.5), (columns, rows), (-0.5, rows)])
        (left, top), (right, bottom) = corners.min(axis=0), corners.max(axis=0)
        self.ax.set(xlim=(left, right), ylim=(bottom, top))
        self._whole, zooms = limits_of(self.ax), []
        if zoomed:  # the same place in the middle, and the same size
            zooms = [(self.ax, centred(self.view.transform(middle), before))]
        show_zoom(self.toolbar, zooms)

    # Clicks

    def _aim(self, event):
        """A cross as the pointer, and the magnifier, where a click marks a point."""
        ready = self.ax is not None and event.inaxes is self.ax and not self.toolbar.mode
        self.canvas.aim(ready, bool(self.toolbar.mode))
        if ready and self.magnify.isChecked():
            # event.x and event.y have no decimal places.
            place = self.ax.transData.transform((event.xdata, event.ydata))
            self.magnifier.follow(*place, self.view)
        else:
            self.magnifier.hide()

    def _clicked(self, event):
        if self.ax is None or event.inaxes is not self.ax or self.toolbar.mode:
            return
        if event.button == 3:
            self.undo()
        elif event.button == 1:
            target = self.target
            points, count = self.points[target], self.TARGETS[target][1]
            if len(points) == count:
                if target not in self.LINES:  # it has to be added or cleared first
                    return
                points.clear()  # a new line
                self._order = [other for other in self._order if other != target]
            place = self.view.inverted().transform((event.xdata, event.ydata))
            self._add_click(target, tuple(map(float, place)))
            if target in self.LINES and len(points) == 2:
                self.targets[self.wanted[0]].setChecked(True)
            self._show()

    def _add_click(self, target, place):
        self.points[target].append(place)
        self._order.append(target)

    def undo(self):
        """Remove the last click, also if it was of another line."""
        wanted = (*self.LINES, *self.wanted)
        for i in reversed(range(len(self._order))):
            if self._order[i] in wanted:
                target = self._order.pop(i)
                self.points[target].pop()
                self.targets[target].setChecked(True)
                self._show()
                return

    def clear(self):
        """Remove all the marks, and show the picture as it is in the file."""
        self.points = {target: [] for target in self.TARGETS}
        self._order, self._done = [], []
        self._change_mode()

    def open_beside(self):
        """Start without marks, but with the last picture, if the window was closed."""
        if not self.isVisible():
            self.clear()
        super().open_beside()

    def _refresh(self):
        self.magnifier.view = self.view
        self.magnifier.update()
        self.canvas.draw_idle()

    def _line(self, target):
        return self.points[target] if len(self.points[target]) == 2 else None

    def _plot(self, points, color, line, **options):
        """Marks are empty circles, so that the clicked place can be seen."""
        points = self.view.transform(points)
        self._artists += self.ax.plot(*points.T, **{
            "color": color, "marker": "o", "markersize": 5, "markerfacecolor": "none",
            "markeredgewidth": 1, "linewidth": 1, "linestyle": line,
            "path_effects": [withStroke(linewidth=2.2, foreground="white")], **options})


class PictureTool(Picture):
    """Clicks on a picture become quarter folds, or the two boundaries of a layer."""

    TITLE, TARGETS, MODES, LINES = "Folds on a picture", TARGETS, _MODES, ("level", "axial")

    fold_wanted = QtCore.Signal(str, object)  #: name of the picture and values of the fold
    layer_wanted = QtCore.Signal(str, object, object, float)

    def _angle(self):
        axial = self._line("axial")
        return 0.0 if axial is None else axial_angle(axial, self._line("level"))

    def _result(self):
        """What the button adds, or None while there are not enough points."""
        level = self._line("level")
        if self.mode.currentData() == "folds":
            if len(self.points["fold"]) < 4:
                return None
            return (quarter_fold(self.points["fold"], level, self._angle()),)
        if min(len(self.points["upper"]), len(self.points["lower"])) < 3:
            return None
        return (*layer_boundaries(self.points["upper"], self.points["lower"], level),
                round(self._angle(), 1))

    def add_points(self):
        result = self._result()
        if self.mode.currentData() == "folds":
            self._done.append(self.points["fold"])
            self.points["fold"] = []
            self._order = [target for target in self._order if target != "fold"]
            self.targets["fold"].setChecked(True)
            self.fold_wanted.emit(self.name, *result)
        else:
            self.layer_wanted.emit(self.name, *result)
            for target in ("upper", "lower"):  # ready for another layer
                self.points[target] = []
            self._order = [target for target in self._order if target in ("level", "axial")]
            self.targets["upper"].setChecked(True)
        self._show()

    def _show(self):
        """Draw the points, and tell what comes next."""
        ready, texts, angle = False, [], 0
        try:
            if self._line("level") is not None:
                angle = level_angle(self._line("level"))
                texts.append(tr("Picture turned {:.1f}°").format(angle))
            if self._line("axial") is not None:
                texts.append(
                    tr("Axial plane {:.1f}° from the vertical").format(self._angle()))
            result = self._result()
            ready = result is not None
            if ready and self.mode.currentData() == "folds":
                row = result[0]
                texts.append(str(fold_shape(np.reshape(row[:6], (3, 2)), vergence=row[6])))
        except ValueError as error:
            ready = False
            texts.append(str(error))
        if self.ax is not None and angle != self.turned:
            self._turn(angle)
        self.message.setText("    ".join(texts))
        self.add.setEnabled(ready)
        self.help.setText(tr(self._instruction(ready)))
        self._draw()

    def _instruction(self, ready):
        target = self.target
        if self.ax is None:
            return "Open a picture"
        points = self.points[target]
        if target in ("upper", "lower"):
            text = "Click along the {} boundary, from one inflection point to the other".format(
                target)
            if ready:
                text += ". Add to the data at the end"
            return text
        if len(points) < TARGETS[target][1]:
            return _HELP[target][len(points)]
        if target != "fold":
            return "Click again to replace the line"
        return "Add to the data, or undo" if ready else "These points are not a fold: undo"

    def _draw(self):
        for artist in self._artists:
            artist.remove()
        self._artists = []
        if self.ax is None:
            self._refresh()
            return
        shown = (*self.LINES, *self.wanted)
        for target in shown:
            if self.points[target]:
                color, line = TARGETS[target][2], "none" if target == "fold" else "-"
                self._plot(self.points[target], color, line)
        if "fold" in shown:
            for number, points in enumerate(self._done, start=1):
                self._plot(points, "0.5", "none")
                self._artists.append(self.ax.annotate(
                    str(number), self.view.transform(points[1]), (6, 6),
                    textcoords="offset points", color="0.3"))
            self._draw_guides()
        self._refresh()

    def _draw_guides(self):
        """Number the points of the fold, and show where the next ones are."""
        points = self.points["fold"]
        for number, point in enumerate(points, start=1):
            self._artists.append(self.ax.annotate(
                str(number), self.view.transform(point), (-12, 6), textcoords="offset points",
                color="#D55E00", fontweight="bold"))
        if len(points) < 2:
            return
        try:
            guides = fold_guides(*points[:2], self._line("level"), self._angle())
        except ValueError:  # the message tells it
            return
        for number, guide in enumerate(guides, start=3):
            ends = self.view.transform(guide)
            self._artists += self.ax.plot(*ends.T, color="#D55E00", linestyle="--", linewidth=2)
            if len(points) < number:
                self._artists.append(self.ax.annotate(
                    str(number), ends[1], (0, 4), textcoords="offset points", ha="center",
                    color="#D55E00", fontweight="bold", fontsize=13))
