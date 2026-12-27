"""Panels with the options of each plot, on the right side of the window."""

from PySide6 import QtCore, QtWidgets

from ..notation import parse_line, parse_number
from .fault_plots import ON_NET, FaultOptions
from .plots import FabricOptions, RoseOptions, StereonetOptions
from .texts import tr
from .tools import DecimalBox, typed_text

PROJECTIONS = [
    ("Equal area (Schmidt)", "equal_area"), ("Equal angle (Wulff)", "equal_angle"),
    ("Orthographic", "orthographic"), ("Kavraiskii", "kavraiskii")]
HEMISPHERES = [("Lower", "lower"), ("Upper", "upper")]


class Options(QtWidgets.QWidget):
    """Controls connected to the fields of an options object."""

    changed = QtCore.Signal()

    def __init__(self, options):
        super().__init__()
        self.options, self.controls = options, {}
        self.form = QtWidgets.QFormLayout(self)

    def _set(self, field, value):
        setattr(self.options, field, value)
        self.changed.emit()

    def check(self, field, text):
        box = QtWidgets.QCheckBox(tr(text))
        box.setChecked(getattr(self.options, field))
        box.toggled.connect(lambda value: self._set(field, value))
        self.form.addRow(box)
        self.controls[field] = box

    def choice(self, field, text, choices):
        box = QtWidgets.QComboBox()
        for name, value in choices:
            box.addItem(tr(name), value)
        box.setCurrentIndex([value for _, value in choices].index(getattr(self.options, field)))
        box.currentIndexChanged.connect(lambda _: self._set(field, box.currentData()))
        self.form.addRow(tr(text), box)
        self.controls[field] = box

    def number(self, field, text, low, high, decimals=1, step=1):
        box = DecimalBox(
            minimum=low, maximum=high, decimals=decimals, singleStep=step)
        box.setValue(getattr(self.options, field))
        box.setKeyboardTracking(False)  # waits for the end of the typing
        box.valueChanged.connect(lambda value: self._set(field, value))
        self.form.addRow(tr(text), box)
        self.controls[field] = box

    def title(self, text):
        self.form.addRow(QtWidgets.QLabel(f"<b>{tr(text)}</b>"))


class StereonetPanel(Options):
    groups_wanted = QtCore.Signal()

    def __init__(self):
        super().__init__(StereonetOptions())
        self.title("All checked data")
        self.check("poles", "Poles of planes")
        self.check("great_circles", "Great circles")
        self.check("legend", "Legend")
        self.title("Selected data")
        self.check("statistics", "Mean, axes and cones")
        self.choice("confidence", "Confidence", [("90%", 90), ("95%", 95), ("99%", 99)])
        self.check("contours", "Density contours")
        self.choice("method", "Method", [("Counting", "count"),
                                         ("Scalar product", "scalar_product")])
        self.choice("cell", "Counting cell", [("Automatic", None), *(
            (f"{cell}%", cell) for cell in (1, 2, 3, 5, 10))])
        self.choice("smoothing", "Smoothing", [(str(i), i) for i in range(1, 11)])
        self.choice("style", "Style", [("Lines", "lines"), ("Steps", "steps"),
                                       ("Floating", "floating")])
        self.levels = QtWidgets.QLineEdit(placeholderText=tr("automatic, or such as 2 4 8"))
        self.levels.editingFinished.connect(self._read_levels)
        self.form.addRow(tr("Levels"), self.levels)
        self.check("clusters", "Separate clusters")
        self.number("cluster_density", "Cluster density (×)", 1, 50)
        self.groups = QtWidgets.QPushButton(tr("Groups as new data sets"))
        self.groups.clicked.connect(lambda _=False: self.groups_wanted.emit())
        self.form.addRow(self.groups)
        self.title("Net")
        self.choice("projection", "Projection", PROJECTIONS)
        self.choice("hemisphere", "Hemisphere", HEMISPHERES)
        self.choice("grid", "Grid", [("None", None), *(
            (f"{step}°", step) for step in (2, 5, 10, 15, 30))])
        self.choice("degrees", "Degrees around it", [
            ("None", None), ("Clockwise", "clockwise"), ("Counterclockwise", "counterclockwise")])
        self.changed.connect(self._enable)
        self._enable()

    def _read_levels(self):
        try:
            levels = [parse_number(t) for t in self.levels.text().replace(";", " ").split()]
        except ValueError as error:
            self.levels.setToolTip(str(error))
            self.levels.setStyleSheet("border: 1px solid #D55E00")
            return
        self.levels.setToolTip("")
        self.levels.setStyleSheet("")
        if (levels or None) != self.options.levels:
            self._set("levels", levels or None)

    def _enable(self):
        options, controls = self.options, self.controls
        possible = options.can_contour
        controls["contours"].setEnabled(possible)
        controls["contours"].setToolTip("" if possible else tr(
            "Only for the equal-area projection and the lower hemisphere"))
        controls["cluster_density"].setEnabled(options.clusters)
        self.groups.setEnabled(options.clusters)
        active = possible and options.contours
        for field in ("method", "style"):
            controls[field].setEnabled(active)
        self.levels.setEnabled(active)
        controls["cell"].setEnabled(active and options.method == "count")
        controls["smoothing"].setEnabled(active and options.method == "scalar_product")


class RosePanel(Options):
    def __init__(self):
        super().__init__(RoseOptions())
        self.title("All checked data")
        self.choice("style", "Style", [("Blocks", "block"), ("Star", "star"),
                                       ("Floating", "floating")])
        self.choice("interval", "Interval", [
            (f"{i}°", i) for i in (5, 10, 15, 20, 30, 45, 60, 90)])
        self.choice("increment", "Step of the floating rose", [(f"{i}°", i) for i in (1, 2, 4, 5)])
        self.check("polar", "Directions with a sense (polar)")
        self.check("use_lengths", "Add lengths instead of counting")
        self.check("fill", "Fill")
        self.check("degrees", "Degrees around it")
        self.changed.connect(self._enable)
        self.show_sets([])

    def show_sets(self, sets):
        self._kinds = {item.kind for item in sets}
        self._has_lengths = any(item.lengths is not None for item in sets)
        self._enable()

    def _enable(self):
        self.controls["increment"].setEnabled(self.options.style == "floating")
        self.controls["polar"].setEnabled(bool(self._kinds & {"lines", "directions"}))
        self.controls["polar"].setToolTip(
            tr("Strikes of planes have no sense") if "planes" in self._kinds else "")
        self.controls["use_lengths"].setEnabled(self._has_lengths)


class FabricPanel(Options):
    def __init__(self):
        super().__init__(FabricOptions())
        self.title("All checked data")
        self.choice("diagram", "Diagram", [
            ("Woodcock", "woodcock"), ("Vollmer", "vollmer"),
            ("R%-G%", "orientation_cylindricity"), ("Significance", "significance")])


class FaultPanel(Options):
    """Options of the faults. `place` is the axis that the next click on the net gives."""

    def __init__(self):
        super().__init__(FaultOptions())
        self.title("Selected faults")
        self.choice("diagram", "Diagram", [
            ("Planes and striations", "striations"), ("Hoeppener", "hoeppener"),
            ("Right dihedra", "dihedra"), ("Stress ratio R", "ratio"), ("Mohr", "mohr")])
        self.title("Stress axes")
        self.choice("given", "σ1 and σ3", [("From the dihedra", False), ("Given", True)])
        self.axes, self.place_buttons = {}, {}
        for field, name in (("sigma1", "σ1"), ("sigma3", "σ3")):
            text = QtWidgets.QLineEdit(placeholderText="210/25")
            text.editingFinished.connect(lambda field=field: self._read_axis(field))
            button = QtWidgets.QPushButton(tr("Click on net"), checkable=True)
            button.setToolTip(tr(
                "Press this button, and then click on the net to place {}").format(name))
            button.clicked.connect(lambda on, field=field: self._start_placing(field, on))
            row = QtWidgets.QHBoxLayout()
            row.addWidget(text)
            row.addWidget(button)
            self.form.addRow(name, row)
            self.axes[field], self.place_buttons[field] = text, button
        self.title("Stress ratio")
        self.choice("method", "R from", [
            ("Iteration", "iteration"), ("Eigenvalues", "eigenvalues"), ("Direct", "direct"),
            ("Typed value", "typed")])
        self.number("ratio", "R", 0, 1, 2, 0.05)
        self.title("Drawing")
        self.check("lines", "Theoretical lines")
        self.check("second", "Lines for a second R")
        self.number("second_ratio", "Second R", 0, 1, 2, 0.05)
        self.choice("style", "Dihedra", [("Steps", "steps"), ("Lines", "lines")])
        self.check("smooth", "Smooth the dihedra")
        self.choice("projection", "Projection", PROJECTIONS)
        self.choice("hemisphere", "Hemisphere", HEMISPHERES)
        self.check("legend", "Legend")
        self.changed.connect(self._enable)
        self._enable()

    @property
    def place(self):
        return next((f for f, button in self.place_buttons.items() if button.isChecked()), None)

    def _start_placing(self, field, on):
        for other, button in self.place_buttons.items():
            button.setChecked(on and other == field)

    def _use_axes(self, **axes):
        """Use given axes. The one that is missing is the one in use."""
        for field, line in axes.items():
            setattr(self.options, field, line)
        box = self.controls["given"]
        if self.options.given:
            self.changed.emit()
        else:
            box.setCurrentIndex(box.findData(True))

    def set_axis(self, field, line):
        """Place an axis clicked on the net."""
        self._start_placing(field, False)
        self._use_axes(**{field: line})

    def _read_axis(self, field):
        text = self.axes[field]
        try:
            line = parse_line(text.text())
        except ValueError as error:
            text.setToolTip(str(error))
            text.setStyleSheet("border: 1px solid #D55E00")
            return
        text.setToolTip("")
        text.setStyleSheet("")
        current = getattr(self.options, field)
        if current is None or typed_text(line) != typed_text(current):
            self._use_axes(**{field: line})

    def show_stress(self, stress):
        """Show the axes and the ratio in use, where they were not given."""
        options = self.options
        if stress is not None and stress.axes is not None and not options.given:
            options.sigma1, options.sigma3 = stress.axes[0], stress.axes[2]
        for field, text in self.axes.items():
            line = getattr(options, field)
            if not text.hasFocus() or not text.isModified():
                text.setText("" if line is None else typed_text(line))
                text.setStyleSheet("")
        if options.method != "typed" and stress is not None and stress.ratio is not None:
            options.ratio = round(stress.ratio, 2)
            box = self.controls["ratio"]
            box.blockSignals(True)
            box.setValue(options.ratio)
            box.blockSignals(False)

    def _enable(self):
        options, controls = self.options, self.controls
        net, lines = options.diagram in ON_NET, options.diagram == "hoeppener"
        dihedra = options.diagram == "dihedra"
        controls["ratio"].setEnabled(options.method == "typed")
        controls["lines"].setEnabled(lines)
        controls["second"].setEnabled(lines and options.lines)
        controls["second_ratio"].setEnabled(lines and options.lines and options.second)
        for field in ("style", "smooth"):
            controls[field].setEnabled(dihedra)
        for field in ("projection", "hemisphere"):
            controls[field].setEnabled(net and not dihedra)
        for button in self.place_buttons.values():
            button.setEnabled(net)
            if not net:
                button.setChecked(False)
