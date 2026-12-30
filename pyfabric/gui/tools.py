"""Small windows for calculations. They stay open beside the main window."""

import warnings

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from PySide6 import QtCore, QtGui, QtWidgets

from ..faults import resolved_stress, stress_axes, theoretical_striations
from ..mohr import MohrDiagram, StrainMohrDiagram
from ..notation import parse_line, parse_number
from ..orientation import Plane
from .calculate import OPERATIONS, PARSERS, calculate, fault_set
from .data import AZIMUTHS, DataSet, declination_text
from .figure import new_figure
from .texts import tr

_EXAMPLES = {"planes": "120/30 or N30E/30SE", "lines": "210/25 or S30W/25", "pitch": "35"}


def typed_text(line):
    """A line or plane as text, with one decimal place."""
    return f"{round(float(line._azimuth), 1) % 360:.1f}/{float(line._inclination):.1f}"


class Toolbar(NavigationToolbar2QT):
    """Zoom and pan only: the menu has the rest."""

    toolitems = [item for item in NavigationToolbar2QT.toolitems if item[0] in (
        "Home", "Pan", "Zoom")]

    def changeEvent(self, event):
        """Draw the icons again, dark or light, when the colours of the window change."""
        super().changeEvent(event)
        if event.type() == QtCore.QEvent.Type.PaletteChange:
            for _, _, image, name in self.toolitems:
                if name in getattr(self, "_actions", {}):
                    self._actions[name].setIcon(self._icon(f"{image}.png"))


class DecimalBox(QtWidgets.QDoubleSpinBox):
    """Number with arrows. It shows a decimal point in any system, and also accepts a comma."""

    def __init__(self, **options):
        super().__init__(**options)
        self.setLocale(QtCore.QLocale.c())

    def validate(self, text, position):
        return super().validate(text.replace(",", "."), position)

    def valueFromText(self, text):
        return super().valueFromText(text.replace(",", "."))


class DeclinationBox(QtWidgets.QWidget):
    """Magnetic declination: a number of degrees and its side, which has to be chosen."""

    def __init__(self):
        super().__init__()
        self.degrees = DecimalBox(maximum=180, decimals=2, singleStep=0.5)
        self.degrees.setSuffix("°")
        self.side = QtWidgets.QComboBox()
        for name, sign in (("(E or W)", None), ("E", 1), ("W", -1)):
            self.side.addItem(tr(name), sign)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.degrees, 1)
        layout.addWidget(self.side)
        self.setToolTip(tr("E if the magnetic north is east of the true north, and W if it is "
                           "west"))

    def value(self):
        """Positive to the east."""
        degrees, sign = self.degrees.value(), self.side.currentData()
        if degrees and sign is None:
            raise ValueError(tr("choose the side of the declination, E or W"))
        return degrees * sign if degrees else 0.0

    def show_value(self, value):
        self.degrees.setValue(abs(value))
        self.side.setCurrentIndex(self.side.findData(int(np.sign(value))) if value else 0)


def _click_button():
    button = QtWidgets.QPushButton(tr("Use clicked point"))
    button.setToolTip(tr(
        "Fills the field with the last point clicked on the stereonet:\n"
        "the line there or, for a plane, the plane with its pole there"))
    return button


class Source(QtWidgets.QWidget):
    """One input: a typed value, the clicked point or a data set."""

    changed = QtCore.Signal()

    def __init__(self, window):
        super().__init__()
        self.window_, self.kind = window, None
        self.box = QtWidgets.QComboBox()
        self.text = QtWidgets.QLineEdit()
        self.click = _click_button()
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.box, self.text, self.click):
            layout.addWidget(widget)
        self.box.currentIndexChanged.connect(self._choose)
        self.text.textChanged.connect(lambda _: self.changed.emit())
        self.click.clicked.connect(lambda _=False: self.use_click())

    def show_kind(self, kind, sets):
        """List the data sets of a kind, and keep the choice if it is still there."""
        chosen = self.box.currentData() if kind == self.kind else None
        if kind != self.kind:
            self.kind = kind
            self.text.clear()
            self.text.setPlaceholderText(tr(_EXAMPLES[kind]))
        self.box.blockSignals(True)
        self.box.clear()
        self.box.addItem(tr("Typed value"), None)
        for item in sets:
            if item.kind == kind:
                self.box.addItem(f"{item.name} ({len(item)})", item)
        for i in range(1, self.box.count()):
            if self.box.itemData(i) is chosen:
                self.box.setCurrentIndex(i)
        self.box.blockSignals(False)
        self._choose()

    def _choose(self, _=None):
        typed = self.box.currentData() is None
        self.text.setEnabled(typed)
        self.click.setEnabled(typed and self.kind != "pitch")
        self.changed.emit()

    def use_click(self):
        line = self.window_.clicked
        if line is None:
            self.window_.show_message(tr("Click on the stereonet first"))
            return
        self.text.setText(typed_text(
            Plane.from_vector(line.vector) if self.kind == "planes" else line))

    def value(self):
        """The data set or the typed value, or None if nothing was typed."""
        item = self.box.currentData()
        if item is not None:
            return item
        text = self.text.text().strip()
        return PARSERS[self.kind](text) if text else None


class Tool(QtWidgets.QDialog):
    def __init__(self, window, title):
        super().__init__(window)
        self.setWindowTitle(tr(title))
        self.message = QtWidgets.QLabel(wordWrap=True)
        self.close_button = QtWidgets.QPushButton(tr("Close"))
        self.close_button.clicked.connect(lambda _=False: self.close())

    def _choose_default(self, default=None):
        """Enter presses only this button. Qt would choose one, such as "Use clicked point"."""
        for button in self.findChildren(QtWidgets.QPushButton):
            button.setAutoDefault(False)
        if default is not None:
            default.setDefault(True)

    def event(self, event):
        """Keep room for the whole message. Qt would cut the text and press the buttons."""
        done = super().event(event)
        kinds = QtCore.QEvent.Type
        if event.type() in (kinds.LayoutRequest, kinds.Resize, kinds.Show) and self.isVisible():
            layout = self.layout()  # before it is shown, the width is not the final one
            if layout is not None and layout.hasHeightForWidth():
                self.setMinimumHeight(layout.totalMinimumHeightForWidth(self.width()))
        return done

    def open_beside(self):
        self.show()
        self.raise_()
        self.activateWindow()


class Calculator(Tool):
    """Angles, intersections and planes from pairs of measurements."""

    wanted = QtCore.Signal(object)

    def __init__(self, window):
        super().__init__(window, "Angles and intersections")
        self.resize(560, 420)
        self.sets, self.result = [], None
        self.operation = QtWidgets.QComboBox()
        for key, operation in OPERATIONS.items():
            self.operation.addItem(tr(operation.title), key)
        self.first, self.second = Source(window), Source(window)
        self.labels = QtWidgets.QLabel(), QtWidgets.QLabel()
        form = QtWidgets.QFormLayout()
        form.addRow(tr("Calculate"), self.operation)
        form.addRow(self.labels[0], self.first)
        form.addRow(self.labels[1], self.second)
        self.table = QtWidgets.QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([tr("First"), tr("Second"), tr("Result")])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.copy = QtWidgets.QPushButton(tr("Copy table"))
        self.add = QtWidgets.QPushButton(tr("Add results to the data"))
        self.copy.clicked.connect(lambda _=False: QtGui.QGuiApplication.clipboard().setText(
            str(self.result)))
        self.add.clicked.connect(lambda _=False: self._add())
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.copy)
        buttons.addWidget(self.add)
        buttons.addWidget(self.close_button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(QtWidgets.QLabel(tr(
            "Two data sets are combined row by row. A typed value is combined with every row."),
            wordWrap=True))
        layout.addWidget(self.table, 1)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        self.operation.currentIndexChanged.connect(lambda _: self._show_inputs())
        for source in (self.first, self.second):
            source.changed.connect(self.calculate)
        self._choose_default()
        self._show_inputs()

    def show_sets(self, sets, _selected):
        self.sets = list(sets)
        self._show_inputs()

    def _show_inputs(self):
        operation = OPERATIONS[self.operation.currentData()]
        names = {"planes": "Plane", "lines": "Line", "pitch": "Pitch (°)"}
        for source, label, kind in zip(
                (self.first, self.second), self.labels, (operation.first, operation.second)):
            label.setText(tr(names[kind]))
            source.blockSignals(True)
            source.show_kind(kind, self.sets)
            source.blockSignals(False)
        self.calculate()

    def calculate(self):
        """Show the results. They follow every change of the inputs."""
        self.result, message = None, ""
        try:
            values = self.first.value(), self.second.value()
            if None not in values:
                self.result = calculate(self.operation.currentData(), *values)
                message = self.result.note
        except ValueError as error:
            message = str(error)
        self.message.setText(message)
        rows = self.result.rows if self.result else []
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, text in enumerate(row):
                self.table.setItem(i, j, QtWidgets.QTableWidgetItem(text))
        self.copy.setEnabled(bool(rows))
        self.add.setEnabled(bool(
            self.result and self.result.values and self.result.operation.result != "angle"))

    def _add(self):
        self.wanted.emit(self.result.data_set(tr(self.result.operation.title)))


class Rotation(Tool):
    """Rotation of a data set around an axis."""

    wanted = QtCore.Signal(object, object, float)

    def __init__(self, window):
        super().__init__(window, "Rotate data")
        self.window_ = window
        self.data = QtWidgets.QComboBox()
        self.axis = QtWidgets.QLineEdit(placeholderText=_EXAMPLES["lines"])
        self.click = _click_button()
        self.click.clicked.connect(lambda _=False: self.use_click())
        self.angle = QtWidgets.QLineEdit(placeholderText="30")
        self.button = QtWidgets.QPushButton(tr("Rotate"))
        self.button.clicked.connect(lambda _=False: self.rotate())
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.axis)
        row.addWidget(self.click)
        form = QtWidgets.QFormLayout(self)
        form.addRow(tr("Data"), self.data)
        form.addRow(tr("Axis (trend/plunge)"), row)
        form.addRow(tr("Angle (°)"), self.angle)
        form.addRow(QtWidgets.QLabel(tr(
            "A positive angle is clockwise, looking down the plunge of the axis. For a "
            "horizontal axis, look towards its trend. The original data are kept."),
            wordWrap=True))
        form.addRow(self.message)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.button)
        buttons.addWidget(self.close_button)
        form.addRow(buttons)
        self._choose_default(self.button)

    def show_sets(self, sets, selected):
        chosen = self.data.currentData()
        items = [item for item in sets if item.kind in ("planes", "lines")]
        if selected in items and not self.isVisible():
            chosen = selected
        self.data.clear()
        for item in items:
            self.data.addItem(f"{item.name} ({len(item)})", item)
            if item is chosen:
                self.data.setCurrentIndex(self.data.count() - 1)
        self.button.setEnabled(bool(items))

    def open_beside(self):
        if not self.isVisible():
            self.message.clear()  # it was about the last time
        super().open_beside()

    def use_click(self):
        if self.window_.clicked is None:
            self.message.setText(tr("Click on the stereonet first"))
        else:
            self.axis.setText(typed_text(self.window_.clicked))

    def rotate(self):
        try:
            axis, angle = parse_line(self.axis.text()), parse_number(self.angle.text())
        except ValueError as error:
            self.message.setText(str(error))
            return
        self.message.clear()
        self.wanted.emit(self.data.currentData(), axis, angle)


class DeclinationTool(Tool):
    """Magnetic declination of a data set that is already open."""

    wanted = QtCore.Signal(object, float)

    def __init__(self, window):
        super().__init__(window, "Magnetic declination")
        self.data, self.box = QtWidgets.QComboBox(), DeclinationBox()
        self.button = QtWidgets.QPushButton(tr("Apply"))
        self.button.clicked.connect(lambda _=False: self.apply())
        form = QtWidgets.QFormLayout(self)
        form.addRow(tr("Data"), self.data)
        form.addRow(tr("Declination"), self.box)
        form.addRow(QtWidgets.QLabel(tr(
            "E is added to the azimuths and W is subtracted. The value is the total for these "
            "data: a new one replaces the previous one, and 0 brings back the measured azimuths. "
            "For a map in UTM, use the angle between the grid north and the magnetic north."),
            wordWrap=True))
        form.addRow(self.message)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.button)
        buttons.addWidget(self.close_button)
        form.addRow(buttons)
        self._shown = None
        self.data.currentIndexChanged.connect(lambda _: self._show_applied())
        self._choose_default(self.button)
        self.show_sets([], None)

    def show_sets(self, sets, selected):
        chosen = self.data.currentData()
        items = [item for item in sets if item.kind in AZIMUTHS]
        if selected in items and not self.isVisible():
            chosen = selected
        self.data.blockSignals(True)
        self.data.clear()
        for item in items:
            self.data.addItem(f"{item.name} ({len(item)})", item)
            if item is chosen:
                self.data.setCurrentIndex(self.data.count() - 1)
        self.data.blockSignals(False)
        self.button.setEnabled(bool(items))
        self._show_applied()

    def _show_applied(self):
        """Show the value that the data have. A value being typed is kept."""
        item = self.data.currentData()
        applied = 0.0 if item is None else item.declination
        if self._shown != (id(item), applied):
            self._shown = id(item), applied
            self.box.show_value(applied)
        self.message.setText("" if item is None else tr("Applied now: {}").format(
            declination_text(applied) if applied else tr("none")))

    def apply(self):
        try:
            value = self.box.value()
        except ValueError as error:
            self.message.setText(str(error))
        else:
            self.wanted.emit(self.data.currentData(), value)


class StriationTool(Tool):
    """Striation that a stress would cause on planes (Bott, 1959)."""

    wanted = QtCore.Signal(object)

    def __init__(self, window):
        super().__init__(window, "Theoretical striation")
        self.resize(560, 420)
        self.result, self.declination = None, 0.0
        self.sigma1, self.sigma3 = Source(window), Source(window)
        self.ratio = DecimalBox(maximum=1, decimals=2, singleStep=0.05, value=0.5)
        self.planes = Source(window)
        form = QtWidgets.QFormLayout()
        form.addRow("σ1", self.sigma1)
        form.addRow("σ3", self.sigma3)
        form.addRow("R", self.ratio)
        form.addRow(tr("Plane"), self.planes)
        self.table = QtWidgets.QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            [tr("Plane"), tr("Striation"), tr("Movement"), tr("Shear stress")])
        self.table.setToolTip(tr("The shear stress is for σ1 = 1 and σ3 = 0"))
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.add = QtWidgets.QPushButton(tr("Add results to the data"))
        self.add.clicked.connect(lambda _=False: self.wanted.emit(
            fault_set(tr("Theoretical striations"), self.result, self.declination)))
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.add)
        buttons.addWidget(self.close_button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        self._choose_default()
        self.show_sets([], None)
        for source in (self.sigma1, self.sigma3, self.planes):
            source.changed.connect(self.calculate)
        self.ratio.valueChanged.connect(lambda _: self.calculate())
        self.calculate()

    def show_sets(self, sets, _selected):
        for source, kind, items in ((self.sigma1, "lines", []), (self.sigma3, "lines", []),
                                    (self.planes, "planes", sets)):
            source.blockSignals(True)
            source.show_kind(kind, items)
            source.box.setVisible(kind == "planes")
            source.blockSignals(False)
        self.calculate()

    def calculate(self):
        self.result, rows, message = None, [], ""
        try:
            sigma1, sigma3, planes = (
                source.value() for source in (self.sigma1, self.sigma3, self.planes))
            if None not in (sigma1, sigma3, planes):
                with warnings.catch_warnings():  # the message tells it
                    warnings.simplefilter("ignore")
                    axes = stress_axes(sigma1, sigma3)
                self.declination = planes.declination if isinstance(planes, DataSet) else 0.0
                planes = planes if isinstance(planes, Plane) else planes.data
                planes = Plane(*np.atleast_1d(planes._azimuth, planes._inclination))
                if not len(planes):
                    raise ValueError("the data set has no measurements")
                self.result = theoretical_striations(planes, axes[0], axes[2], self.ratio.value())
                _, shear = resolved_stress(planes, axes[0], axes[2], self.ratio.value())
                rows = [(str(f.plane), str(f.striation), "reverse" if f.sense > 0 else "normal",
                         f"{t:.2f}")
                        for f, t in zip((self.result[i] for i in range(len(planes))), shear)]
                message = f"σ1 {axes[0]}, σ2 {axes[1]}, σ3 {axes[2]}"
        except ValueError as error:
            message = str(error)
        self.message.setText(message)
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, text in enumerate(row):
                self.table.setItem(i, j, QtWidgets.QTableWidgetItem(text))
        self.add.setEnabled(self.result is not None)


def _fit(ax):
    """Fill the figure with a Mohr diagram, and put its legend above."""
    ax.set_aspect("equal", adjustable="datalim")
    ax.margins(0.15)
    ax.autoscale()
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1))


class MohrTool(Tool):
    """Normal and shear stress on a plane, in two dimensions."""

    def __init__(self, window):
        super().__init__(window, "Stress on a plane")
        self.resize(560, 520)
        self.fields = [QtWidgets.QLineEdit(placeholderText=text) for text in ("100", "20", "30")]
        form = QtWidgets.QFormLayout()
        for name, field in zip((
                tr("Largest stress σ1"), tr("Smallest stress σ2"),
                tr("Angle from σ1 to the normal of the plane (°)")), self.fields):
            form.addRow(name, field)
            field.textChanged.connect(lambda _: self.calculate())
        self.figure = new_figure()
        self.canvas = FigureCanvasQTAgg(self.figure)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        self._choose_default()

    def calculate(self):
        self.figure.clear()
        self.message.clear()
        texts = [field.text().strip() for field in self.fields]
        if all(texts):
            try:
                sigma1, sigma2, angle = map(parse_number, texts)
                mohr = MohrDiagram(sigma1, sigma2, ax=self.figure.add_subplot())
                normal, shear = mohr.angle(angle)
                _fit(mohr.ax)
                self.message.setText(tr("Normal stress: {:.1f}    Shear stress: {:.1f}").format(
                    normal, shear))
            except ValueError as error:
                self.figure.clear()
                self.message.setText(str(error))
        self.canvas.draw_idle()


class StrainMohrTool(Tool):
    """Elongation and shear strain of a line, in two dimensions."""

    _INPUTS = {
        "elongations": ("Elongations, in %", "Long axis e1 (%)", "Short axis e2 (%)",
                        ("20", "-30")),
        "axes": ("Axes of an ellipse that was a circle, with the same area", "Long axis",
                 "Short axis", ("12", "5")),
    }

    def __init__(self, window):
        super().__init__(window, "Strain along a line")
        self.resize(560, 560)
        self.input = QtWidgets.QComboBox()
        for key, (text, *_) in self._INPUTS.items():
            self.input.addItem(tr(text), key)
        self.labels = QtWidgets.QLabel(), QtWidgets.QLabel()
        self.fields = [QtWidgets.QLineEdit() for _ in range(3)]
        self.fields[2].setPlaceholderText("-23")
        form = QtWidgets.QFormLayout()
        form.addRow(tr("Known values"), self.input)
        for label, field in zip(self.labels, self.fields):
            form.addRow(label, field)
        form.addRow(tr("Angle from the long axis to the line (°)"), self.fields[2])
        self.figure = new_figure()
        self.canvas = FigureCanvasQTAgg(self.figure)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        self._choose_default()
        self.input.currentIndexChanged.connect(lambda _: self._change_input())
        for field in self.fields:
            field.textChanged.connect(lambda _: self.calculate())
        self._change_input()

    def _change_input(self):
        _, *names, examples = self._INPUTS[self.input.currentData()]
        for label, field, name, example in zip(self.labels, self.fields, names, examples):
            label.setText(tr(name))
            field.setPlaceholderText(example)
        self.calculate()

    def calculate(self):
        self.figure.clear()
        self.message.clear()
        texts = [field.text().strip() for field in self.fields]
        if all(texts):
            try:
                first, second, angle = map(parse_number, texts)
                ax = self.figure.add_subplot()
                if self.input.currentData() == "axes":
                    mohr = StrainMohrDiagram.from_axes(first, second, ax=ax)
                else:
                    mohr = StrainMohrDiagram(first / 100, second / 100, ax=ax)
                result = str(mohr.angle(angle))
                _fit(ax)
                self.message.setText(result[0].upper() + result[1:])
            except ValueError as error:
                self.figure.clear()
                self.message.setText(str(error))
        self.canvas.draw_idle()
