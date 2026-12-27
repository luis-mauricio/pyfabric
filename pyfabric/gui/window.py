"""Main window: data on the left, plots in the middle, options and results on the right."""

import sys
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6 import QtCore, QtGui, QtWidgets

from ..clusters import find_clusters
from ..notation import parse_number
from ..orientation import Plane
from ..projection import project, unproject
from ..stereonet import _COLOURS
from .calculate import group_sets, rotated_set
from .data import DataSet
from .open_dialog import OpenDialog
from .plots import (
    FabricOptions, RoseOptions, StereonetOptions, draw_fabric, draw_rose, draw_stereonet,
)
from .texts import tr
from .tools import Calculator, Rotation

Qt = QtCore.Qt
DATA_FILES = "CSV, Excel (*.csv *.txt *.tsv *.xlsx *.xlsm)"
MARKERS = [("Circle", "o"), ("Triangle", "^"), ("Square", "s"), ("Diamond", "D")]
_EXAMPLES = {"planes": "120/30 or N30E/30SE", "lines": "210/25 or S30W/25", "directions": "45"}


class Table(QtCore.QAbstractTableModel):
    """Measurements of a data set. Changes that are not valid are refused."""

    changed = QtCore.Signal()
    refused = QtCore.Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.set = None

    def show(self, item):
        self.beginResetModel()
        self.set = item
        self.endResetModel()

    def rowCount(self, parent=QtCore.QModelIndex()):
        return 0 if self.set is None or parent.isValid() else len(self.set)

    def columnCount(self, parent=QtCore.QModelIndex()):
        return 0 if self.set is None or parent.isValid() else len(self.set.columns)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Vertical:
            return section + 1
        return tr(self.set.columns[section].capitalize())

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        value = self.set.values[index.row(), index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{round(value, 2):g}" if value < 1e5 else f"{value:.0f}"
        if role == Qt.ItemDataRole.EditRole:
            return f"{value:.10g}"
        return None

    def flags(self, index):
        return super().flags(index) | Qt.ItemFlag.ItemIsEditable

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        try:
            self.set.set_value(index.row(), index.column(), str(value))
        except ValueError as error:
            self.refused.emit(str(error))
            return False
        self.dataChanged.emit(index, index)
        self.changed.emit()
        return True


class Toolbar(NavigationToolbar2QT):
    """Zoom and pan only: the menu has the rest."""

    toolitems = [item for item in NavigationToolbar2QT.toolitems if item[0] in (
        "Home", "Pan", "Zoom")]


class Plot(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.figure = Figure(layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = Toolbar(self.canvas, self, coordinates=False)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)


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

    def number(self, field, text, low, high):
        box = QtWidgets.QDoubleSpinBox(minimum=low, maximum=high, decimals=1)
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
        self.choice("projection", "Projection", [
            ("Equal area (Schmidt)", "equal_area"), ("Equal angle (Wulff)", "equal_angle"),
            ("Orthographic", "orthographic"), ("Kavraiskii", "kavraiskii")])
        self.choice("hemisphere", "Hemisphere", [("Lower", "lower"), ("Upper", "upper")])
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


class Window(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("pyfabric")
        self.resize(1280, 800)
        self.sets, self.net, self.clicked = [], None, None
        self._clicked_artists = []
        split = QtWidgets.QSplitter()
        self.setCentralWidget(split)
        split.addWidget(self._data_panel())
        self.tabs = QtWidgets.QTabWidget()
        self.stereonet, self.rose, self.fabric = Plot(), Plot(), Plot()
        self.tabs.addTab(self.stereonet, tr("Stereonet"))
        self.tabs.addTab(self.rose, tr("Rose diagram"))
        self.tabs.addTab(self.fabric, tr("Fabric shape"))
        split.addWidget(self.tabs)
        split.addWidget(self._right_panel())
        split.setSizes([270, 680, 330])
        split.setStretchFactor(1, 1)
        self.calculator, self.rotation = Calculator(self), Rotation(self)
        self.rotation.wanted.connect(self.rotate)
        self.calculator.wanted.connect(self.add_result)
        self._menus()
        self.tabs.currentChanged.connect(self._change_tab)
        canvas = self.stereonet.canvas
        canvas.mpl_connect("motion_notify_event", self._mouse_moved)
        canvas.mpl_connect("button_press_event", self._mouse_clicked)
        canvas.mpl_connect("axes_leave_event", lambda _: self.position.clear())
        self.position = QtWidgets.QLabel()
        self.statusBar().addPermanentWidget(self.position)
        self._select()

    # Construction

    def _data_panel(self):
        panel = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(panel)
        layout.addWidget(QtWidgets.QLabel(f"<b>{tr('Data')}</b>"))
        self.list = QtWidgets.QListWidget(maximumHeight=150)
        self.list.currentRowChanged.connect(lambda _: self._select())
        self.list.itemChanged.connect(self._item_changed)
        layout.addWidget(self.list)
        row = QtWidgets.QHBoxLayout()
        self.color = QtWidgets.QPushButton(tr("Colour..."))
        self.color.clicked.connect(self.choose_color)
        self.marker = QtWidgets.QComboBox()
        for name, marker in MARKERS:
            self.marker.addItem(tr(name), marker)
        self.marker.currentIndexChanged.connect(self._marker_changed)
        row.addWidget(self.color)
        row.addWidget(self.marker, 1)
        layout.addLayout(row)
        self.table = Table(self)
        self.table.changed.connect(self._data_changed)
        self.table.refused.connect(self.show_message)
        self.view = QtWidgets.QTableView()
        self.view.setModel(self.table)
        self.view.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.view.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.view, 1)
        self.entry = QtWidgets.QLineEdit()
        self.entry.returnPressed.connect(self.add_measurement)
        layout.addWidget(self.entry)
        return panel

    def _right_panel(self):
        self.stereonet_panel, self.rose_panel = StereonetPanel(), RosePanel()
        self.fabric_panel = FabricPanel()
        self.stereonet_panel.groups_wanted.connect(self.separate_groups)
        self.panels = QtWidgets.QStackedWidget()
        for panel in (self.stereonet_panel, self.rose_panel, self.fabric_panel):
            panel.changed.connect(self.redraw)
            area = QtWidgets.QScrollArea(widgetResizable=True)
            area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
            area.setWidget(panel)
            self.panels.addWidget(area)
        self.results = QtWidgets.QPlainTextEdit(readOnly=True)
        below = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(below)
        layout.addWidget(QtWidgets.QLabel(f"<b>{tr('Results')}</b>"))
        layout.addWidget(self.results)
        split = QtWidgets.QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.panels)
        split.addWidget(below)
        split.setSizes([500, 300])
        return split

    def _menus(self):
        keys = QtGui.QKeySequence.StandardKey

        def action(menu, text, function, shortcut=None):
            item = menu.addAction(tr(text))
            item.triggered.connect(lambda _=False: function())
            if shortcut is not None:
                item.setShortcut(shortcut)
            return item

        file = self.menuBar().addMenu(tr("File"))
        action(file, "Open...", self.choose_files, keys.Open)
        new = file.addMenu(tr("New"))
        for kind in ("planes", "lines", "directions"):
            action(new, kind.capitalize(), lambda kind=kind: self.new_set(kind))
        file.addSeparator()
        self.save_action = action(file, "Save data as...", self.choose_data_file, keys.SaveAs)
        action(file, "Save figure...", self.choose_figure_file, "Ctrl+E")
        self.close_action = action(file, "Close data", self.close_set, "Ctrl+W")
        file.addSeparator()
        action(file, "Quit", self.close, keys.Quit)
        edit = self.menuBar().addMenu(tr("Edit"))
        self.undo_action = action(edit, "Undo", self.undo, keys.Undo)
        self.remove_action = action(
            edit, "Remove selected rows", self.remove_rows, "Ctrl+Backspace")
        edit.addSeparator()
        action(edit, "Clear the clicked point", self.clear_click, "Esc")
        action(edit, "Copy results", lambda: QtWidgets.QApplication.clipboard().setText(
            self.results.toPlainText()))
        calculate = self.menuBar().addMenu(tr("Calculate"))
        action(calculate, "Angles and intersections...", self.calculator.open_beside, "Ctrl+I")
        action(calculate, "Rotate data...", self.rotation.open_beside, "Ctrl+R")

    # Data sets

    @property
    def selected(self):
        row = self.list.currentRow()
        return self.sets[row] if 0 <= row < len(self.sets) else None

    def add_set(self, item):
        """Add a data set, with a colour that is not used yet, and select it."""
        used = {other.color for other in self.sets}
        item.color = next((c for c in _COLOURS if c not in used),
                          _COLOURS[len(self.sets) % len(_COLOURS)])
        if item.kind == "lines":
            item.marker = "^"
        self.sets.append(item)
        entry = QtWidgets.QListWidgetItem()
        entry.setFlags(entry.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        self.list.blockSignals(True)
        self.list.addItem(entry)
        self.list.blockSignals(False)
        self._describe(len(self.sets) - 1)
        if item.kind == "directions":
            self.tabs.setCurrentWidget(self.rose)
        self.list.setCurrentRow(len(self.sets) - 1)

    def add_result(self, item):
        """Add calculated planes or lines, and show them on the stereonet."""
        self.tabs.setCurrentWidget(self.stereonet)
        self.add_set(item)
        self.show_message(tr("Added: {}").format(item.name))

    def rotate(self, item, axis, angle):
        try:
            self.add_result(rotated_set(item, axis, angle))
        except ValueError as error:
            self.show_error(str(error))

    def separate_groups(self):
        """Make a data set of each cluster of the selected data, which is then unchecked."""
        item, options = self.selected, self.stereonet_panel.options
        if item is None or item.kind == "directions":
            self.show_message(tr("Select planes or lines"))
            return
        try:
            parts = group_sets(item, find_clusters(
                item.data, options.cluster_density, options.confidence))
        except ValueError as error:
            self.show_error(str(error))
            return
        self.stereonet_panel.controls["clusters"].setChecked(False)
        item.visible = False
        self._describe(self.list.currentRow())
        for part in parts:
            self.add_set(part)

    def new_set(self, kind):
        self.add_set(DataSet(tr("New {}").format(tr(kind)), kind))
        self.entry.setFocus()

    def open(self, path):
        """Ask how to read a file, and add its data."""
        try:
            dialog = OpenDialog(path, self)
        except Exception as error:  # damaged files give many kinds of errors
            self.show_error(f"{Path(path).name}: {error}")
            return
        if dialog.exec():
            self.add_set(dialog.result_set)
            if dialog.notes:
                self.show_error("\n".join(dialog.notes))

    def close_set(self):
        item = self.selected
        if item is None or (item.changed and not self._confirm(
                tr("Close {} without saving the changes?").format(item.name))):
            return
        row = self.list.currentRow()
        self.list.blockSignals(True)
        del self.sets[row]
        self.list.takeItem(row)
        self.list.setCurrentRow(min(row, len(self.sets) - 1))
        self.list.blockSignals(False)
        self._select()

    def _describe(self, row):
        """Write the name, colour and check mark of a data set in the list."""
        item, entry = self.sets[row], self.list.item(row)
        self.list.blockSignals(True)
        mark = " *" if item.changed else ""
        entry.setText(f"{item.name} ({tr(item.kind)}, {len(item)}){mark}")
        state = Qt.CheckState
        entry.setCheckState(state.Checked if item.visible else state.Unchecked)
        square = QtGui.QPixmap(12, 12)
        square.fill(QtGui.QColor(item.color))
        entry.setIcon(square)
        self.list.blockSignals(False)

    def _item_changed(self, entry):
        self.sets[self.list.row(entry)].visible = entry.checkState() == Qt.CheckState.Checked
        self.redraw()

    def _select(self):
        """Show the selected data set in the table and in the plots."""
        item = self.selected
        self.table.show(item)
        self.view.setEnabled(item is not None)
        for widget in (self.entry, self.color, self.marker):
            widget.setEnabled(item is not None)
        example = "" if item is None else _EXAMPLES[item.kind]
        if item is not None and item.lengths is not None:
            example = "45 120"
        self.entry.setPlaceholderText(
            tr("Add: {}").format(example) if example else "")
        if item is not None:
            self.marker.blockSignals(True)
            self.marker.setCurrentIndex(self.marker.findData(item.marker))
            self.marker.blockSignals(False)
        self._update_actions()
        self.redraw()

    def _update_actions(self):
        item = self.selected
        self.undo_action.setEnabled(item is not None and item.can_undo)
        for action in (self.save_action, self.close_action, self.remove_action):
            action.setEnabled(item is not None)

    def _data_changed(self):
        self._describe(self.list.currentRow())
        self._update_actions()
        self.redraw()

    def _change(self, function):
        """Change the selected data set and show it again."""
        try:
            function(self.selected)
        except ValueError as error:
            self.show_message(str(error))
            return False
        self.table.show(self.selected)
        self._data_changed()
        return True

    def add_measurement(self):
        if self.selected is not None and self._change(lambda item: item.add(self.entry.text())):
            self.entry.clear()
            self.view.scrollToBottom()

    def remove_rows(self):
        rows = {index.row() for index in self.view.selectionModel().selectedIndexes()}
        if self.selected is not None and rows:
            self._change(lambda item: item.remove(sorted(rows)))

    def undo(self):
        if self.selected is not None:
            self._change(lambda item: item.undo())

    def choose_color(self):
        color = QtWidgets.QColorDialog.getColor(QtGui.QColor(self.selected.color), self)
        if color.isValid():
            self.selected.color = color.name()
            self._describe(self.list.currentRow())
            self.redraw()

    def _marker_changed(self):
        self.selected.marker = self.marker.currentData()
        self.redraw()

    # Files

    def choose_files(self):
        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(self, tr("Open"), "", DATA_FILES)
        for path in paths:
            self.open(path)

    def choose_data_file(self):
        item = self.selected
        comma = tr("CSV with decimal comma") + " (*.csv)"
        path, chosen = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("Save data as"), f"{item.name}.csv",
            f"CSV (*.csv);;{comma};;Excel (*.xlsx)")
        if path:
            if not Path(path).suffix:
                path += ".xlsx" if "xlsx" in chosen else ".csv"
                if Path(path).exists() and not self._confirm(
                        tr("Replace {}?").format(Path(path).name)):
                    return
            self.save_data(path, "," if chosen == comma else ".")

    def save_data(self, path, decimal="."):
        """Save the selected data set. Asks first if its original file would be replaced."""
        item = self.selected
        original = item.path is not None and Path(path).exists() and item.path.exists() \
            and Path(path).samefile(item.path)
        if original and not self._confirm(tr(
                "This is the file that the data came from. It will have only the measurements: "
                "its other columns and sheets will be lost. Replace it?")):
            return
        try:
            item.save(path, decimal)
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return
        self._describe(self.list.currentRow())
        self.show_message(tr("Saved: {}").format(path))

    def choose_figure_file(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("Save figure"), "figure.png", "PNG (*.png);;SVG (*.svg);;PDF (*.pdf)")
        if path:
            self.save_figure(path)

    def save_figure(self, path):
        figure = self.tabs.currentWidget().figure
        try:
            figure.savefig(path, dpi=300, bbox_inches="tight")
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return
        self.tabs.currentWidget().canvas.draw_idle()
        self.show_message(tr("Saved: {}").format(path))

    # Plots

    def _change_tab(self, index):
        self.panels.setCurrentIndex(index)
        self.redraw()

    def redraw(self):
        """Draw the visible plot again."""
        self.rose_panel.show_sets([item for item in self.sets if item.visible])
        plot = self.tabs.currentWidget()
        plot.toolbar.update()  # forgets the zoom of the previous drawing
        if plot is self.stereonet:
            self.net, report = draw_stereonet(
                plot.figure, self.sets, self.selected, self.stereonet_panel.options)
            self._clicked_artists = []
            self._draw_click()
        elif plot is self.rose:
            _, report = draw_rose(plot.figure, self.sets, self.rose_panel.options)
        else:
            _, report = draw_fabric(plot.figure, self.sets, self.fabric_panel.options)
        self.results.setPlainText(report)
        for tool in (self.calculator, self.rotation):
            tool.show_sets(self.sets, self.selected)
        plot.canvas.draw_idle()

    def _line_at(self, event):
        """Line under the mouse, or None outside the net."""
        if self.net is None or event.inaxes is not self.net.ax:
            return None
        if np.hypot(event.xdata, event.ydata) > 1:
            return None
        return unproject(event.xdata, event.ydata, self.net.projection, self.net.hemisphere)

    @staticmethod
    def _describe_line(line):
        return tr("Line {}    Plane with this pole {}").format(
            line, Plane.from_vector(line.vector))

    def _mouse_moved(self, event):
        line = self._line_at(event)
        self.position.setText("" if line is None else self._describe_line(line))

    def _mouse_clicked(self, event):
        if event.button != 1 or self.stereonet.toolbar.mode:  # zooming or panning
            return
        line = self._line_at(event)
        if line is not None:
            self.clicked = line
            self._draw_click()
            self.stereonet.canvas.draw_idle()

    def _draw_click(self):
        """Clicked point, its values and its great circle, without redrawing the rest."""
        for artist in self._clicked_artists:
            artist.remove()
        self._clicked_artists = []
        if self.clicked is None:
            return
        ax, plane = self.net.ax, Plane.from_vector(self.clicked.vector)
        before = set(ax.get_children())
        self.net.lines(self.clicked, color="#CC0000", zorder=8)
        self.net.planes(plane, color="#CC0000", zorder=7)
        x, y = project(self.clicked, self.net.projection, self.net.hemisphere)
        ax.annotate(
            f"{tr('line')} {self.clicked}\n{tr('plane')} {plane}", (x, y), (6, 6),
            textcoords="offset points", color="#CC0000", fontsize=9, zorder=9)
        self._clicked_artists = [a for a in ax.get_children() if a not in before]
        for artist in self._clicked_artists:
            artist.set_in_layout(False)  # the net keeps its place

    def clear_click(self):
        self.clicked = None
        if self.net is not None:
            self._draw_click()
            self.stereonet.canvas.draw_idle()

    # Messages

    def show_message(self, text):
        self.statusBar().showMessage(text, 8000)

    def show_error(self, text):
        QtWidgets.QMessageBox.warning(self, "pyfabric", text)

    def _confirm(self, question):
        answer = QtWidgets.QMessageBox.question(self, "pyfabric", question)
        return answer == QtWidgets.QMessageBox.StandardButton.Yes

    def closeEvent(self, event):
        changed = [item.name for item in self.sets if item.changed]
        if changed and not self._confirm(tr("Quit without saving the changes in {}?").format(
                ", ".join(changed))):
            event.ignore()
        else:
            event.accept()


def run(paths=()):
    """Open the window, with the files given."""
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    app.setApplicationName("pyfabric")
    window = Window()
    window.show()
    for path in paths:
        window.open(path)
    return app.exec()
