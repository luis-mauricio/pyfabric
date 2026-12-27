"""Small windows for calculations. They stay open beside the main window."""

from PySide6 import QtCore, QtGui, QtWidgets

from ..notation import parse_line, parse_number
from ..orientation import Plane
from .calculate import OPERATIONS, PARSERS, calculate
from .texts import tr

_EXAMPLES = {"planes": "120/30 or N30E/30SE", "lines": "210/25 or S30W/25", "pitch": "35"}


def _typed(line):
    """A line or plane as text, with one decimal place."""
    return f"{round(float(line._azimuth), 1) % 360:.1f}/{float(line._inclination):.1f}"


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
        self.text.setText(_typed(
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
        items = [item for item in sets if item.kind != "directions"]
        if selected in items and not self.isVisible():
            chosen = selected
        self.data.clear()
        for item in items:
            self.data.addItem(f"{item.name} ({len(item)})", item)
            if item is chosen:
                self.data.setCurrentIndex(self.data.count() - 1)
        self.button.setEnabled(bool(items))

    def use_click(self):
        if self.window_.clicked is None:
            self.message.setText(tr("Click on the stereonet first"))
        else:
            self.axis.setText(_typed(self.window_.clicked))

    def rotate(self):
        try:
            axis, angle = parse_line(self.axis.text()), parse_number(self.angle.text())
        except ValueError as error:
            self.message.setText(str(error))
            return
        self.message.clear()
        self.wanted.emit(self.data.currentData(), axis, angle)
