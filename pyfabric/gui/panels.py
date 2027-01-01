"""Panels with the options of each plot, on the right side of the window."""

from PySide6 import QtCore, QtWidgets

from ..notation import parse_line, parse_number
from ..orientation import Line
from . import fold_plots, map_plots, strain_plots
from .fault_plots import ON_NET, FaultOptions
from .fold_plots import (
    DIAGRAMS, FoldOptions, choose_layer, choose_section, diagram_with_data, find_layers,
    find_sections, usable_folds,
)
from .plots import FabricOptions, RoseOptions, StereonetOptions
from .strain_plots import (
    WITH_ELLIPSE, Ellipse, StrainOptions, choose_set, follow_sets, has_radii,
)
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

    def offer(self, field, values):
        """Enable only some of the choices of a list."""
        box = self.controls[field]
        for i in range(box.count()):
            box.model().item(i).setEnabled(box.itemData(i) in values)

    def number(self, field, text, low, high, decimals=1, step=1):
        box = DecimalBox(
            minimum=low, maximum=high, decimals=decimals, singleStep=step)
        box.setValue(getattr(self.options, field))
        box.setKeyboardTracking(False)  # waits for the end of the typing
        box.valueChanged.connect(lambda value: self._set(field, value))
        self.form.addRow(tr(text), box)
        self.controls[field] = box

    def state(self):
        """Options chosen in the controls, as texts and numbers, for a project."""
        return {field: float(getattr(self.options, field)) if isinstance(box, DecimalBox)
                else getattr(self.options, field) for field, box in self.controls.items()}

    def restore(self, state):
        """Show the options of a project. Those that are missing or not valid are the usual."""
        usual = type(self.options)()
        for field, box in self.controls.items():
            if field not in self.state():
                continue
            box.blockSignals(True)
            for value in (getattr(usual, field), state.get(field, getattr(usual, field))):
                if isinstance(box, QtWidgets.QCheckBox):
                    box.setChecked(value is True)
                    value = box.isChecked()
                elif isinstance(box, QtWidgets.QComboBox):
                    choices = [box.itemData(i) for i in range(box.count())]
                    if value not in choices:
                        continue
                    box.setCurrentIndex(choices.index(value))
                elif isinstance(value, (int, float)):
                    box.setValue(value)
                    value = box.value()
                else:
                    continue
                setattr(self.options, field, value)
            box.blockSignals(False)
        self._enable()

    def _enable(self):
        """Enable the controls that the options use."""

    def button(self, text, function, tip=""):
        button = QtWidgets.QPushButton(tr(text))
        button.setToolTip(tr(tip))
        button.clicked.connect(lambda _=False: function())
        self.form.addRow(button)
        return button

    def title(self, text):
        self.form.addRow(QtWidgets.QLabel(f"<b>{tr(text)}</b>"))


class StereonetPanel(Options):
    groups_wanted = QtCore.Signal()
    picture_wanted = QtCore.Signal()

    def __init__(self):
        super().__init__(StereonetOptions())
        self.button("Read a stereonet on a picture...", self.picture_wanted.emit,
                    "Get the measurements from the points of a published stereonet")
        self.title("All checked data")
        self.check("poles", "Poles of planes")
        self.check("great_circles", "Great circles")
        self.check("legend", "Legend")
        self.title("Selected data")
        self.check("statistics", "Mean, axes and cones")
        self.choice("confidence", "Confidence", [("90%", 90), ("95%", 95), ("99%", 99)])
        self.check("margin", "Error margin of axis 1 (95%)")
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

    def state(self):
        return {**super().state(), "levels": self.options.levels}

    def restore(self, state):
        super().restore(state)
        levels = state.get("levels")
        self.options.levels = [float(level) for level in levels] if levels else None
        self.levels.setText(" ".join(f"{level:g}" for level in levels or ()))
        self.levels.setToolTip("")
        self.levels.setStyleSheet("")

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
        controls["margin"].setEnabled(options.statistics)
        controls["margin"].setToolTip(tr(
            "For the axis of a fold or of another girdle") if options.statistics else tr(
            "First check Mean, axes and cones"))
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
    picture_wanted = QtCore.Signal()

    def __init__(self):
        super().__init__(RoseOptions())
        self.button("Click lineaments on a picture...", self.picture_wanted.emit,
                    "Get the azimuths and lengths from a satellite image or an aerial photo")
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
            ("Right dihedra", "dihedra"), ("Shortening and extension (P, T)", "kinematic"),
            ("Stress ratio R", "ratio"), ("Mohr", "mohr")])
        self.title("Stress axes")
        self.choice("axes_from", "σ1 and σ3", [
            ("From the dihedra", "dihedra"), ("From the inversion", "inversion"),
            ("Given", "given")])
        self.check("margins", "Error margins (95%)")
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

    def state(self):
        """Without the axes and the ratio that are calculated from the data."""
        state, options = super().state(), self.options
        if options.method != "typed":
            del state["ratio"]
        if options.axes_from == "given":
            state.update({field: None if line is None else [
                float(line.trend), float(line.plunge)] for field, line in (
                    ("sigma1", options.sigma1), ("sigma3", options.sigma3))})
        return state

    def restore(self, state):
        self._start_placing(None, False)
        if "given" in state:  # projects saved before the inversion existed
            state = {"axes_from": "given" if state["given"] else "dihedra", **state}
        super().restore({"ratio": self.options.ratio, **state})
        for field in self.axes:
            line = state.get(field) if self.options.axes_from == "given" else None
            setattr(self.options, field, None if line is None else Line(*line))
            self.axes[field].setModified(False)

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
        box = self.controls["axes_from"]
        if self.options.axes_from == "given":
            self.changed.emit()
        else:
            box.setCurrentIndex(box.findData("given"))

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
        if stress is not None and stress.axes is not None \
                and options.axes_from != "given":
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
        inversion = options.axes_from == "inversion"
        controls["margins"].setEnabled(inversion)
        controls["margins"].setToolTip("" if inversion else tr("Only for the inversion"))
        controls["ratio"].setEnabled(options.method == "typed")
        controls["lines"].setEnabled(lines)
        controls["second"].setEnabled(lines and options.lines)
        controls["second_ratio"].setEnabled(lines and options.lines and options.second)
        for field in ("style", "smooth"):
            controls[field].setEnabled(dihedra)
        for field in ("projection", "hemisphere"):
            controls[field].setEnabled(net and not dihedra)
        for button in self.place_buttons.values():
            button.setEnabled(net and options.diagram != "kinematic")
            if not button.isEnabled():
                button.setChecked(False)


class FoldPanel(Options):
    picture_wanted = QtCore.Signal()

    def __init__(self):
        super().__init__(FoldOptions())
        button = QtWidgets.QPushButton(tr("Click on a picture..."))
        button.setToolTip(tr("Get the points of folds from a photo or a drawing"))
        button.clicked.connect(lambda _=False: self.picture_wanted.emit())
        self.form.addRow(button)
        self.title("Folds")
        self.choice("diagram", "Diagram", [
            ("Fourier (Hudleston)", "fourier"), ("Dip isogons", "isogons"),
            ("Thickness (Ramsay)", "thickness")])
        self.check("numbers", "Row numbers")
        self.title("Folded layer")
        self._sets, self._layers, self._manual, self.recent = [], [], False, None
        #: Show all the layers of a section, when there is more than one.
        self.all_layers = False
        self.layer = QtWidgets.QComboBox()
        self.layer.setToolTip(tr(
            "Layers with the upper and the lower boundary checked.\n"
            "Those of the same section can be shown together"))
        self.layer.currentIndexChanged.connect(self._choose_layer)
        self.form.addRow(tr("Layer"), self.layer)
        for field, name in (("upper", "Upper boundary"), ("lower", "Lower boundary")):
            box = QtWidgets.QComboBox()
            box.currentIndexChanged.connect(
                lambda _, field=field, box=box: self._choose_boundary(field, box.currentData()))
            self.form.addRow(tr(name), box)
            self.controls[field] = box
        self.number("step", "Isogons every (°)", 1, 45, 0, 5)
        self.number("tilt", "Axial plane (°)", -89, 89)
        self.controls["tilt"].setToolTip(tr(
            "Angle between the axial plane and the vertical: positive if it leans to the right.\n"
            "With all the layers, it changes all of them"))
        self.number("tolerance", "Error of the points", 0, 100, 1, 0.5)
        self.controls["tolerance"].setSpecialValueText(tr("Automatic"))  # shown for 0
        self.controls["tolerance"].setToolTip(tr(
            "The boundaries are smoothed up to this distance from the points,\n"
            "in the unit of x and y. About 2 for clicks on a picture. Automatic (0):\n"
            "no smoothing or, if there is more than one hinge, the least that leaves one.\n"
            "With all the layers, it changes all of them"))
        for field in ("tilt", "tolerance"):  # each layer has its own
            self.controls[field].valueChanged.connect(
                lambda value, field=field: self._keep(field, value))
        self.check("limbs", "Thickness from the isogons")
        self._following = False
        self.controls["diagram"].currentIndexChanged.connect(lambda _: self._remember())
        self.changed.connect(self._enable)
        self._enable()

    def state(self):
        """Without the options that belong to each layer."""
        state = super().state()
        for field in ("upper", "lower", "tilt", "tolerance"):
            del state[field]
        return state

    @property
    def layer_state(self):
        """The two boundaries in use, and if they were chosen one by one."""
        return self.options.upper, self.options.lower, self._manual

    def restore_layer(self, upper, lower, manual, all_layers=False):
        self.recent, self.options.upper, self.options.lower = None, None, None
        self._manual, self.all_layers, self.options.layers = manual, all_layers, ()
        self._use(upper, lower)

    def show_kind(self, kind):
        """Choose the diagram for a kind of data."""
        self._show_diagram(DIAGRAMS[kind])

    def follow(self, sets, checked=None):
        """Show the data set just checked, or leave a diagram that lost all its data."""
        self._show_diagram(diagram_with_data(sets, self.options.diagram, checked))

    def _show_diagram(self, diagram):
        box, self._following = self.controls["diagram"], True
        box.setCurrentIndex(box.findData(diagram))
        self._following = False

    def _remember(self):
        """Keep the diagram that the user chose, for the data that it shows."""
        if not self._following:
            for item in usable_folds(self._sets, self.options.diagram):
                item.diagram = self.options.diagram

    def show_sets(self, sets, selected=None):
        """List the layers and the boundaries, and choose a layer if there is none."""
        self.offer("diagram", fold_plots.diagrams_for(sets, selected))
        options, recent, self._sets = self.options, self.recent, sets
        self.recent, self._layers = None, find_layers(sets)
        known = [item for item in sets if item.kind == "boundary" and item.visible]
        pair = (options.upper, options.lower)
        in_layer = any(recent is item for _, *layer in self._layers for item in layer)
        if in_layer and not any(recent is item for item in pair):
            self._manual = False
        if self._manual:  # chosen one by one
            pair = tuple(item if any(item is one for one in known) else None for item in pair)
            self._manual = pair != (None, None)
        if not self._manual:
            options.layers = (choose_section(self._layers, pair[0], recent)
                              if self.all_layers else ())
            pair = (options.layers[0][1:] if options.layers
                    else choose_layer(self._layers, *pair, recent))
        else:
            options.layers = ()
        self._use(*pair)
        sections = find_sections(self._layers)
        together = [(tr("All the layers") if len(sections) == 1 else
                     tr("All the layers of {}").format(name), name) for name in sections]
        self._fill(self.layer, together + [
            (name, i) for i, (name, _, _) in enumerate(self._layers)],
            pair[0].section if options.layers else
            next((i for i, (_, *layer) in enumerate(self._layers)
                  if layer[0] is pair[0] and layer[1] is pair[1]), None),
            "(chosen below)" if self._manual else "(none)")
        for field in ("upper", "lower"):
            self._fill(self.controls[field], [(item.name, item) for item in known],
                       None if options.layers else getattr(options, field),
                       "(all)" if options.layers else "(choose)")
        self._enable()

    @staticmethod
    def _fill(box, choices, chosen, empty):
        box.blockSignals(True)
        box.clear()
        if chosen is None or empty == "(choose)":
            box.addItem(tr(empty), None)
        for name, value in choices:
            box.addItem(name, value)
            if value is chosen:
                box.setCurrentIndex(box.count() - 1)
        box.blockSignals(False)

    def _use(self, upper, lower):
        """Use two boundaries, with the angle and the error kept with the upper one."""
        options = self.options
        if upper is not options.upper and upper is not None:
            for field in ("tilt", "tolerance"):
                setattr(options, field, getattr(upper, field))
                box = self.controls[field]
                box.blockSignals(True)
                box.setValue(getattr(upper, field))
                box.blockSignals(False)
        options.upper, options.lower = upper, lower

    def _keep(self, field, value):
        layers = self.options.layers or ((None, self.options.upper, self.options.lower),)
        for _, upper, _ in layers:
            if upper is not None:
                setattr(upper, field, value)

    def _choose_layer(self, _):
        chosen = self.layer.currentData()
        if chosen is not None:
            self._manual, self.all_layers = False, isinstance(chosen, str)
            self.options.layers = (find_sections(self._layers)[chosen] if self.all_layers
                                   else ())
            self._use(*(self.options.layers[0] if self.all_layers
                        else self._layers[chosen])[1:])
            self.changed.emit()

    def _choose_boundary(self, field, item):
        self._manual, self.all_layers, self.options.layers = True, False, ()
        pair = {"upper": self.options.upper, "lower": self.options.lower, field: item}
        self._use(pair["upper"], pair["lower"])
        self.changed.emit()

    def _enable(self):
        diagram = self.options.diagram
        self.controls["numbers"].setEnabled(diagram == "fourier")
        self.controls["limbs"].setEnabled(diagram == "thickness")
        for control in (self.layer, *(self.controls[field] for field in (
                "upper", "lower", "step", "tilt", "tolerance"))):
            control.setEnabled(diagram != "fourier")
        if self.options.layers:
            for field in ("upper", "lower"):
                self.controls[field].setEnabled(False)


class StrainPanel(Options):
    """Options of the tab Strain. `set` is the data set in the diagram, or None."""

    picture_wanted = QtCore.Signal()
    ellipse_typed = QtCore.Signal(object)  #: an ellipse, or None to start again
    shear_wanted = QtCore.Signal()
    cone_typed = QtCore.Signal(str, object)  #: "long" or "short" and an angle, or None
    ellipsoid_wanted = QtCore.Signal()

    def __init__(self):
        super().__init__(StrainOptions())
        self.set, self.recent = None, None
        button = QtWidgets.QPushButton(tr("Click on a picture..."))
        button.setToolTip(tr("Get the objects from a photo or a drawing"))
        button.clicked.connect(lambda _=False: self.picture_wanted.emit())
        self.form.addRow(button)
        button = QtWidgets.QPushButton(tr("Shear box..."))
        button.setToolTip(tr("Deform objects drawn with the mouse, or a picture"))
        button.clicked.connect(lambda _=False: self.shear_wanted.emit())
        self.form.addRow(button)
        self.choice("diagram", "Diagram", [
            ("Rf/φ (ellipses)", "rf_phi"), ("Fry (centres)", "fry"),
            ("Projection (outlines)", "projection"), ("Wellman (line pairs)", "wellman"),
            ("Flinn (ellipsoids)", "flinn"), ("Hsü (ellipsoids)", "hsu"),
            ("Talbot (veins)", "talbot")])
        first = self.form.rowCount()
        self._groups = []  # rows of each group and the diagrams that use them

        def group(*diagrams):
            nonlocal first
            self._groups.append((range(first, self.form.rowCount()), diagrams))
            first = self.form.rowCount()

        self.title("Rf/φ")
        self.choice("level", "Symmetry test", [("5% level", 5), ("10% level", 10)])
        self.choice("strain_from", "Strain ratio from", [
            ("Smallest χ² (Fabric8)", "chi2"), ("Mean of the matrices", "matrices")])
        self.check("margins", "Error margins (95%)")
        group("rf_phi")
        self.title("Fry")
        self.check("normalised", "Normalised by the radii")
        self.number("limit", "Half width (0: automatic)", 0, 1e6, 2, 1)
        self.number("point_size", "Size of the points", 0.5, 20, 1, 0.5)
        group("fry")
        self.title("Ellipse adjusted by hand")
        self.check("ellipse", "Show the ellipse")
        self.values = {}
        for name, text, low, high, step in (
                ("ratio", "Strain ratio R", 1, 100, 0.05),
                ("angle", "Long axis φ (°)", -90, 90, 1),
                ("long_axis", "Length of the long axis", 0.01, 1e6, 0.1)):
            box = self.values[name] = DecimalBox(
                minimum=low, maximum=high, decimals=1 if name == "angle" else 2, singleStep=step)
            box.setKeyboardTracking(False)
            box.valueChanged.connect(lambda _, name=name: self._type_ellipse(name))
            self.form.addRow(tr(text), box)
        self.again = QtWidgets.QPushButton(tr("Start again with a circle"))
        self.again.clicked.connect(lambda _=False: self.ellipse_typed.emit(None))
        self.form.addRow(self.again)
        group(*WITH_ELLIPSE)
        self.title("Flinn")
        self.check("logarithmic", "Logarithmic axes")
        group("flinn")
        self.title("Talbot")
        self.choice("inside", "Veins inside the cone", [
            ("Extension (orange)", "extension"), ("Shortening (blue)", "shortening")])
        self.cone = {}
        for name, text in (("long", "Long end of the cone (°)"),
                           ("short", "Short end of the cone (°)")):
            box = self.cone[name] = DecimalBox(minimum=0, maximum=89, decimals=1, singleStep=1)
            box.setSpecialValueText("–")  # not placed yet
            box.setToolTip(tr("Angle from the axis of the cone, in the middle of the group"))
            box.setKeyboardTracking(False)
            box.valueChanged.connect(lambda value, name=name: self._type_cone(name, value))
            self.form.addRow(tr(text), box)
        self.cone_again = QtWidgets.QPushButton(tr("Start again without the cone"))
        self.cone_again.clicked.connect(lambda _=False: self.cone_typed.emit("", None))
        self.form.addRow(self.cone_again)
        self.ellipsoid = QtWidgets.QPushButton(tr("Add the ellipsoid to the data"))
        self.ellipsoid.setToolTip(tr("For the Flinn and Hsü diagrams"))
        self.ellipsoid.clicked.connect(lambda _=False: self.ellipsoid_wanted.emit())
        self.form.addRow(self.ellipsoid)
        group("talbot")
        self.setMinimumWidth(self.minimumSizeHint().width())  # also of the hidden rows
        self._ellipse, self._following = None, False
        self.controls["diagram"].currentIndexChanged.connect(lambda _: self._remember())
        self.changed.connect(self._enable)
        self._enable()

    def follow(self, sets, checked=None):
        """Show the data set just checked, or leave a diagram that lost all its data."""
        diagram, self.recent = follow_sets(sets, self.options.diagram, self.set, checked)
        box, self._following = self.controls["diagram"], True
        box.setCurrentIndex(box.findData(diagram))
        self._following = False

    def _remember(self):
        """Keep the diagram that the user chose, for the data set that it shows."""
        if not self._following and self.set is not None:
            self.set.diagram = self.options.diagram

    def show_sets(self, sets):
        self.set, self.recent = choose_set(
            sets, self.options.diagram, self.set, self.recent), None
        self.offer("diagram", strain_plots.diagrams_for(self.set))
        self._enable()

    def show_ellipse(self, ellipse):
        """Write the values of the ellipse, or disable them if there is none."""
        self._ellipse = ellipse
        for name, box in self.values.items():
            box.setEnabled(ellipse is not None)
            if ellipse is not None:
                box.blockSignals(True)
                box.setValue(ellipse.direction if name == "angle" else getattr(ellipse, name))
                box.blockSignals(False)
        self.again.setEnabled(ellipse is not None and ellipse.adjusted)

    def show_cone(self, cone):
        """Write the ends of the cone of the Talbot method, or disable them if it is None."""
        for box, angle in zip(self.cone.values(), (None, None) if cone is None else cone.ends()):
            box.setEnabled(cone is not None)
            box.blockSignals(True)
            box.setValue(angle or 0)
            box.blockSignals(False)
        self.cone_again.setEnabled(cone is not None and cone.angles != [None, None])
        self.ellipsoid.setEnabled(cone is not None and cone.result is not None)

    def _type_cone(self, name, value):
        if value >= 1:
            self.cone_typed.emit(name, value)

    def _type_ellipse(self, name):
        """Change only the typed value: the others may have more decimal places."""
        old = self._ellipse
        values = {"ratio": old.ratio, "angle": old.direction, "long_axis": old.long_axis,
                  name: self.values[name].value()}
        self.ellipse_typed.emit(Ellipse.of(**values))

    def _enable(self):
        diagram, controls = self.options.diagram, self.controls
        for rows, diagrams in self._groups:
            for row in rows:
                self.form.setRowVisible(row, diagram in diagrams)
        controls["level"].setEnabled(diagram == "rf_phi")
        matrices = self.options.strain_from == "matrices"
        controls["margins"].setEnabled(matrices)
        controls["margins"].setToolTip("" if matrices else tr(
            "Only for the mean of the matrices"))
        radii = diagram == "fry" and has_radii(self.set)
        controls["normalised"].setEnabled(radii or (diagram == "fry" and self.options.normalised))
        controls["normalised"].setToolTip("" if radii else tr(
            "Needs the radius of each object, or outlines"))
        controls["limit"].setEnabled(diagram == "fry")
        controls["point_size"].setEnabled(diagram == "fry")
        controls["ellipse"].setEnabled(diagram in WITH_ELLIPSE)


class Margins(QtWidgets.QWidget):
    """Four limits: west, east, south and north."""

    changed = QtCore.Signal(object)  #: four texts, or None if one of them is missing

    def __init__(self, examples=("43°10'W", "43°05'W", "22°58'S", "22°55'S")):
        super().__init__()
        grid = QtWidgets.QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        self.fields = []
        for i, name in enumerate(("West", "East", "South", "North")):
            field = QtWidgets.QLineEdit(placeholderText=examples[i])
            field.setMinimumWidth(84)
            field.editingFinished.connect(self._typed)
            grid.addWidget(QtWidgets.QLabel(tr(name)), i // 2, 2 * (i % 2))
            grid.addWidget(field, i // 2, 2 * (i % 2) + 1)
            self.fields.append(field)
        self._last = self.value()

    def value(self):
        texts = tuple(field.text().strip() for field in self.fields)
        return texts if all(texts) else None

    def write(self, texts):
        """Show other limits, without the signal. None clears them."""
        for field, text in zip(self.fields, texts or ("",) * 4):
            field.setText(str(text))
        self._last = self.value()

    def _typed(self):
        if self.value() != self._last:
            self._last = self.value()
            self.changed.emit(self._last)


class MapPanel(Options):
    """Options of the tab Map."""

    stations_wanted = QtCore.Signal()
    picture_wanted = QtCore.Signal()
    view_wanted = QtCore.Signal()  #: margins from the zoom

    def __init__(self):
        super().__init__(map_plots.MapOptions())
        self.button("Click stations on a map...", self.stations_wanted.emit,
                    "Get the places of the measurements from the picture of a map")
        self.title("Stations")
        self.choice("show", "Show", [("Symbols", "symbols"), ("Numbers of the rows", "numbers")])
        self.check("values", "Dips and plunges")
        self.number("size", "Size of the symbols", 4, 60, 0, 2)
        self.choice("symbols", "Symbols", [
            ("American standard (FGDC)", "standard"), ("Only one (Fabric8)", "fabric8")])
        self.controls["symbols"].setToolTip(tr(
            "The standard has its own symbols for horizontal, vertical and overturned beds"))
        self.surface = QtWidgets.QComboBox()
        for name, kind in (("Bedding", "bedding"), ("Foliation", "foliation")):
            self.surface.addItem(tr(name), kind)
        self.surface.setToolTip(tr("Kind of plane of the data selected in the list"))
        self.form.addRow(tr("Selected planes"), self.surface)
        self.surface.currentIndexChanged.connect(lambda _: self._choose_surface())
        self._selected = None
        self.column, self.value = QtWidgets.QComboBox(), QtWidgets.QComboBox()
        self.form.addRow(tr("Overturned beds"), self.column)
        self.form.addRow(tr("Value"), self.value)
        self.column.setToolTip(tr("Column of the data that tells which beds are overturned"))
        self.value.setToolTip(tr("Value of the overturned beds in this column"))
        self.column.currentIndexChanged.connect(lambda _: self._choose_column())
        self.value.currentIndexChanged.connect(lambda _: self._set(
            "overturned", (self.column.currentData(), self.value.currentData())))
        self.choice("station", "Arrow of a line", [
            ("Starts at the station", "tail"), ("Ends at the station (Fabric8)", "tip")])
        self.check("legend", "Legend")
        self.check("scale", "Scale bar")
        self.check("north", "North arrow")
        self.controls["north"].setToolTip(tr(
            "True north. In UTM it is not exactly at the top: see Results"))
        self.title("Margins of the map")
        self.margins = Margins()
        self.margins.setToolTip(tr("Stations outside are hidden, not deleted"))
        self.margins.changed.connect(self.set_margins)
        self.form.addRow(self.margins)
        self.button("Use the zoom as margins", self.view_wanted.emit)
        self.automatic = self.button("Automatic margins", lambda: self.set_margins(None))
        self.title("Picture under the map")
        self.button("Open picture...", self.picture_wanted.emit)
        self.picture = QtWidgets.QLabel(wordWrap=True)
        self.form.addRow(self.picture)
        self.picture_margins = Margins()
        self.picture_margins.setToolTip(tr("Limits of the whole picture. Its top is the north"))
        self.picture_margins.changed.connect(self._set_picture_margins)
        self.form.addRow(self.picture_margins)
        self.number("strength", "Strength (%)", 10, 100, 0, 10)
        self.remove_picture = self.button("Remove the picture", lambda: self.set_picture(None))
        self.title("Diagrams on the map")
        self.choice("diagram", "Diagram", [("Stereonet", "stereonet"), ("Rose diagram", "rose")])
        self.controls["diagram"].setToolTip(tr(
            "With the options of the tabs Stereonet and Rose diagram"))
        self.data = QtWidgets.QComboBox()
        self.form.addRow(tr("Data"), self.data)
        self.number("diameter", "Diameter (mm)", 5, 100, 0, 5)
        self.place = self.button("Place it on the map", lambda: None,
                                 "Press, and click on the map. Drag a diagram to move it, and "
                                 "click on it with the right button to remove it")
        self.place.setCheckable(True)
        self.none = self.button("Remove all the diagrams", self._remove_diagrams)
        self._sets = []
        self.changed.connect(self._enable)
        self.controls["diagram"].currentIndexChanged.connect(lambda _: self._fill())
        self._enable()

    def state(self):
        margins = self.options.margins
        beds = self.options.overturned
        return {**super().state(), "margins": None if margins is None else list(margins),
                "overturned": None if beds is None else list(beds)}

    def restore(self, state, picture=None, diagrams=()):
        """picture: a Background, or None. diagrams: a list of MapDiagram."""
        self.place.setChecked(False)
        options, margins = self.options, state.get("margins")
        options.margins = None if margins is None else tuple(map(str, margins))
        beds = state.get("overturned")
        options.overturned = (str(beds[0]), None if beds[1] is None else str(beds[1])) \
            if isinstance(beds, list) and len(beds) == 2 else None
        options.picture, options.diagrams = picture, list(diagrams)
        self.margins.write(options.margins)
        self.picture_margins.write(None if picture is None else picture.margins)
        super().restore(state)

    def show_sets(self, sets, selected=None):
        """List the data for the diagrams, and forget those of closed data."""
        self._sets, self._selected = sets, selected
        self.surface.blockSignals(True)
        self.surface.setCurrentIndex(self.surface.findData(
            selected.surface if map_plots.is_plane(selected) else "bedding"))
        self.surface.blockSignals(False)
        self.options.diagrams = [one for one in self.options.diagrams
                                 if any(one.item is item for item in sets)]
        self._fill()
        self._fill_overturned()
        self._enable()

    def _fill_overturned(self):
        """List the columns of the planes, and the values of the one that is used."""
        columns = map_plots.polarity_columns(self._sets)
        name, value = map_plots.overturned_beds(self._sets, self.options)
        for box, choices, chosen in (
                (self.column, [(tr("Not indicated"), ""), *((one, one) for one in columns)], name),
                (self.value, [(tr("Choose a value"), None),
                              *((one, one) for one in columns.get(name, ()))], value)):
            box.blockSignals(True)
            box.clear()
            for text, data in choices:
                box.addItem(text, data)
            box.setCurrentIndex([data for _, data in choices].index(chosen))
            box.blockSignals(False)

    def _choose_surface(self):
        self._selected.surface = self.surface.currentData()
        self.changed.emit()

    def _choose_column(self):
        name = self.column.currentData()
        values = map_plots.polarity_columns(self._sets).get(name, ())
        self._set("overturned", (name, map_plots.likely_value(values)))

    def _fill(self):
        chosen = self.data.currentData()
        items = [item for item in self._sets
                 if len(item) and map_plots.can_draw(self.options.diagram, item)]
        self.data.clear()
        for item in items:
            self.data.addItem(item.name, item)
            if item is chosen:
                self.data.setCurrentIndex(self.data.count() - 1)
        self.place.setEnabled(bool(items))
        if not items:
            self.place.setChecked(False)

    def set_margins(self, texts):
        self.margins.write(texts)
        self._set("margins", texts)

    def set_picture(self, picture):
        """Show another Background, or None."""
        self.picture_margins.write(None if picture is None else picture.margins)
        self._set("picture", picture)

    def _set_picture_margins(self, texts):
        if self.options.picture is not None:
            self.options.picture.margins = texts
            self.changed.emit()

    def new_diagram(self, x, y, system):
        """Add the chosen diagram at a place of the map."""
        self.place.setChecked(False)
        self.options.diagrams.append(map_plots.MapDiagram(
            self.options.diagram, self.data.currentData(), x, y, system, self.options.diameter))
        self.changed.emit()

    def remove_diagram(self, diagram):
        self.options.diagrams = [one for one in self.options.diagrams if one is not diagram]
        self.changed.emit()

    def _remove_diagrams(self):
        self._set("diagrams", [])

    def _enable(self):
        options = self.options
        symbols = options.show == "symbols"
        for field in ("values", "size", "symbols", "station"):
            self.controls[field].setEnabled(symbols)
        standard = symbols and options.symbols == "standard"
        self.surface.setEnabled(standard and map_plots.is_plane(self._selected))
        self.column.setEnabled(standard and self.column.count() > 1)
        self.value.setEnabled(standard and bool(self.column.currentData()))
        self.automatic.setEnabled(options.margins is not None)
        picture = options.picture
        self.picture.setText(tr("No picture") if picture is None else picture.name)
        for widget in (self.picture_margins, self.controls["strength"], self.remove_picture):
            widget.setEnabled(picture is not None)
        self.none.setEnabled(bool(options.diagrams))
