"""Main window: data on the left, plots in the middle, options and results on the right."""

import json
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from PySide6 import QtCore, QtGui, QtWidgets

from .. import __version__
from ..clusters import find_clusters
from ..coordinates import DATUMS
from ..gis import is_gis
from ..maps import GEOGRAPHIC
from ..orientation import Line, Plane
from ..projection import project, unproject
from ..stereonet import _COLOURS
from .calculate import converted_set, group_sets, rotated_set
from .convert_tool import ConvertTool
from .data import (
    FOLD_KINDS, NUMBERS, STRAIN_KINDS, WITH_EXTRA, DataSet, declination_report,
    filter_report, natural_order, save_section,
)
from .fault_plots import draw_faults, fault_at, solve_stress
from .figure import new_figure
from .filter_box import FilterBox
from .fold_plots import draw_folds
from .map_picture import MapPicture
from .map_plots import Background, MapDiagram, draw_map, margin_texts, place_text
from .open_dialog import OpenDialog
from .panels import (
    FabricPanel, FaultPanel, FoldPanel, MapPanel, RosePanel, StereonetPanel, StrainPanel,
)
from .ellipsoid_plots import ConeHandles
from .orientation_picture import LineamentPicture, StereonetPicture
from .picture_tool import PICTURES, PictureTool
from .plots import ELSEWHERE, draw_fabric, draw_rose, draw_stereonet
from .project import SUFFIX, read_project, set_to_dict, write_project
from .recent import RecentFiles, in_last_folder, keep_folder
from .settings import SettingsWindow, use_appearance, use_file_window
from .shear_tool import ShearTool
from .strain_picture import StrainPicture
from .strain_plots import describe_ellipse, draw_strain, ellipse_key
from .texts import tr
from .tools import (
    Calculator, DeclinationTool, MohrTool, Rotation, StrainMohrTool, StriationTool, Toolbar,
)
from .zoom import Zooms

Qt = QtCore.Qt
DATA_FILES = ("CSV, Excel, GeoJSON, GeoPackage, Shapefile, PyFabric (*.csv *.txt *.tsv *.dat *.xlsx "
              f"*.xlsm *.geojson *.json *.gpkg *.shp *{SUFFIX})")
#: Usual error of a click on a picture, in pixels.
CLICK_ERROR = 2.0
MARKERS = [("Circle", "o"), ("Triangle", "^"), ("Square", "s"), ("Diamond", "D")]
_EXAMPLES = {"planes": "120/30 or N30E/30SE", "lines": "210/25 or S30W/25",
             "faults": "120/60 110/58 normal", "veins": "210/25 extension", **NUMBERS}


class Table(QtCore.QAbstractTableModel):
    """Measurements of a data set. Changes that are not valid are refused."""

    changed = QtCore.Signal()
    refused = QtCore.Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.set, self.stress = None, None

    def show(self, item):
        self.beginResetModel()
        self.set, self.stress = item, None
        self.endResetModel()

    def show_stress(self, stress):
        """Show the deviation of each fault in the last column."""
        self.stress = stress
        if self.rowCount():
            last = len(self.set.columns)
            self.dataChanged.emit(self.index(0, last), self.index(self.rowCount() - 1, last))

    @property
    def _faults(self):
        return self.set is not None and self.set.kind == "faults"

    def _deviation(self, row):
        """Text and explanation of the last column."""
        stress = self.stress
        if stress is None or stress.deviations is None or row >= len(stress.deviations):
            return "", ""
        opposite = not stress.sense_agrees[row]
        return (f"{stress.deviations[row]:.0f}°" + (tr(" opposite") if opposite else ""),
                tr("Angle between the measured and the theoretical striation")
                + (tr(".\nThe hanging wall moved against the expected sense") if opposite else ""))

    def rowCount(self, parent=QtCore.QModelIndex()):
        return 0 if self.set is None or parent.isValid() else len(self.set)

    def columnCount(self, parent=QtCore.QModelIndex()):
        if self.set is None or parent.isValid():
            return 0
        return len(self.set.columns) + self._faults + len(self.set.extra_names)

    def _extra(self, column):
        """Position in the other columns, or a negative number."""
        return column - len(self.set.columns) - self._faults

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Vertical:
            return int(self.set.numbers[section])
        if self._extra(section) >= 0:
            return self.set.extra_titles[self._extra(section)]
        if section == len(self.set.columns):
            return tr("Deviation")
        return tr(self.set.columns[section].capitalize())

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        row, column = index.row(), index.column()
        if self._faults:
            used = bool(self.set.used[row])
            if role == Qt.ItemDataRole.CheckStateRole and column == 0:
                return Qt.CheckState.Checked if used else Qt.CheckState.Unchecked
            if role == Qt.ItemDataRole.ForegroundRole and not used:
                return QtGui.QBrush(QtGui.QColor("#999999"))
            if column == len(self.set.columns):
                text, explanation = self._deviation(row)
                return {Qt.ItemDataRole.DisplayRole: text,
                        Qt.ItemDataRole.ToolTipRole: explanation}.get(role)
        if self._extra(column) >= 0:
            text = self.set.extra[row, self._extra(column)]
            return text if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole,
                                    Qt.ItemDataRole.ToolTipRole) else None
        if self.set.columns[column] in ("sense", "strain") and role in (
                Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            return self.set.text(row, column)
        value = self.set.values[row, column]
        if role == Qt.ItemDataRole.DisplayRole and self.set.columns[column] in (
                "latitude", "longitude"):
            return self.set.text(row, column)
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{round(value, 2):g}" if value < 1e5 else f"{value:.0f}"
        if role == Qt.ItemDataRole.EditRole:
            return self.set.text(row, column)
        return None

    def flags(self, index):
        flags = super().flags(index)
        if self._faults and index.column() == 0:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
        if index.column() < len(self.set.columns) or self._extra(index.column()) >= 0:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if role == Qt.ItemDataRole.CheckStateRole:
            self.set.set_used(index.row(), Qt.CheckState(value) == Qt.CheckState.Checked)
            self.dataChanged.emit(self.index(index.row(), 0),
                                  self.index(index.row(), self.columnCount() - 1))
            self.changed.emit()
            return True
        extra = self._extra(index.column())
        try:
            if extra >= 0:
                self.set.set_extra(index.row(), extra, value)
            else:
                self.set.set_value(index.row(), index.column(), str(value))
        except ValueError as error:
            self.refused.emit(str(error))
            return False
        self.dataChanged.emit(index, index)
        self.changed.emit()
        return True


class Plot(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.figure = new_figure()
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = Toolbar(self.canvas, self, coordinates=False)
        self.zooms = Zooms()
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)


class Window(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"PyFabric {__version__}")
        self.resize(1280, 800)
        self.sets, self.net, self.clicked = [], None, None
        #: File of the project, and what was in it when it was opened or saved.
        self.project, self._saved_project, self._loading = None, None, False
        self._clicked_artists = []
        self.split = split = QtWidgets.QSplitter()
        self.setCentralWidget(split)
        split.addWidget(self._data_panel())
        self.tabs = QtWidgets.QTabWidget()
        self.fault_net = None
        self.stereonet, self.rose, self.fabric = Plot(), Plot(), Plot()
        self.faults, self.folds, self.strain = Plot(), Plot(), Plot()
        self.map = Plot()
        self.handles = None  # ellipse of the tab Strain
        self.map_view, self._held_diagram = None, None
        self.tabs.addTab(self.stereonet, tr("Stereonet"))
        self.tabs.addTab(self.rose, tr("Rose diagram"))
        self.tabs.addTab(self.fabric, tr("Fabric shape"))
        self.tabs.addTab(self.faults, tr("Faults"))
        self.tabs.addTab(self.folds, tr("Folds"))
        self.tabs.addTab(self.strain, tr("Strain"))
        self.tabs.addTab(self.map, tr("Map"))
        split.addWidget(self.tabs)
        split.addWidget(self._right_panel())
        split.setSizes([270, 680, 330])
        split.setStretchFactor(1, 1)
        self.calculator, self.rotation = Calculator(self), Rotation(self)
        self.striation, self.mohr = StriationTool(self), MohrTool(self)
        self.strain_mohr, self.shear = StrainMohrTool(self), ShearTool(self)
        self.rotation.wanted.connect(self.rotate)
        self.declination = DeclinationTool(self)
        self.declination.wanted.connect(self.set_declination)
        self.convert_tool = ConvertTool(self)
        self.convert_tool.wanted.connect(self.convert)
        for tool in (self.calculator, self.striation):
            tool.wanted.connect(self.add_result)
        self.picture = PictureTool(self)
        self.picture.fold_wanted.connect(self.add_fold)
        self.picture.layer_wanted.connect(self.add_layer)
        self.folds_panel.picture_wanted.connect(self.picture.open_beside)
        self.strain_picture = StrainPicture(self)
        self.strain_picture.objects_wanted.connect(self.add_objects)
        self.strain_panel.picture_wanted.connect(self.strain_picture.open_beside)
        self.strain_panel.ellipse_typed.connect(self._show_ellipse)
        self.strain_panel.shear_wanted.connect(self.shear.open_beside)
        self.strain_panel.cone_typed.connect(self._type_cone)
        self.strain_panel.ellipsoid_wanted.connect(self.add_ellipsoid)
        self.lineament_picture = LineamentPicture(self)
        self.lineament_picture.objects_wanted.connect(self.add_lineaments)
        self.rose_panel.picture_wanted.connect(self.lineament_picture.open_beside)
        self.stereonet_picture = StereonetPicture(self)
        self.stereonet_picture.objects_wanted.connect(self.add_objects)
        self.stereonet_panel.picture_wanted.connect(self.stereonet_picture.open_beside)
        self.map_picture = MapPicture(self)
        self.map_picture.stations_wanted.connect(self.add_objects)
        self.map_picture.background_wanted.connect(self._use_background)
        self.map_panel.stations_wanted.connect(self.map_picture.open_beside)
        self.map_panel.picture_wanted.connect(self.choose_background)
        self.map_panel.view_wanted.connect(self._use_zoom)
        self.settings = SettingsWindow(self)
        self._menus()
        self.tabs.currentChanged.connect(self._change_tab)
        canvas = self.stereonet.canvas
        canvas.mpl_connect("motion_notify_event", self._mouse_moved)
        canvas.mpl_connect("button_press_event", self._mouse_clicked)
        self.faults.canvas.mpl_connect("motion_notify_event", self._mouse_moved)
        self.faults.canvas.mpl_connect("button_press_event", self._faults_clicked)
        for name, function in (("button_press_event", self._hold_ellipse),
                               ("motion_notify_event", self._move_ellipse),
                               ("button_release_event", self._leave_ellipse)):
            self.strain.canvas.mpl_connect(name, function)
        for name, function in (("button_press_event", self._map_clicked),
                               ("motion_notify_event", self._map_moved),
                               ("button_release_event", self._map_released)):
            self.map.canvas.mpl_connect(name, function)
        for plot in (self.stereonet, self.faults, self.map):
            plot.canvas.mpl_connect("axes_leave_event", lambda _: self.position.clear())
        self.position = QtWidgets.QLabel()
        # A label, because the menus of the system can erase the messages of a status bar.
        self.message = QtWidgets.QLabel()
        self.message.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,
                                   QtWidgets.QSizePolicy.Policy.Preferred)
        self.message.setStyleSheet("font-weight: bold")
        self.statusBar().addWidget(self.message, 1)
        self.message_timer = QtCore.QTimer(self, singleShot=True, interval=20000)
        self.message_timer.timeout.connect(self.message.clear)
        self.statusBar().addPermanentWidget(self.position)
        self._select()

    # Construction

    def _data_panel(self):
        panel = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(panel)
        self.data_title = QtWidgets.QLabel(f"<b>{tr('Data')}</b>")
        layout.addWidget(self.data_title)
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
        self.filter = FilterBox()
        self.filter.changed.connect(self.set_filter)
        self.filter.separate_wanted.connect(self.separate_values)
        layout.addWidget(self.filter)
        self.table = Table(self)
        self.table.changed.connect(self._data_changed)
        self.table.refused.connect(self.show_message)
        self.view = QtWidgets.QTableView()
        self.view.setModel(self.table)
        # The colour of the Mac does not follow the light and the dark modes.
        self.view.setStyleSheet("QTableView { gridline-color: rgba(128, 128, 128, 90) }")
        self.view.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.view.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.view, 1)
        self.entry = QtWidgets.QLineEdit()
        self.entry.returnPressed.connect(self.add_measurement)
        layout.addWidget(self.entry)
        return panel

    def _right_panel(self):
        self.stereonet_panel, self.rose_panel = StereonetPanel(), RosePanel()
        self.fabric_panel, self.faults_panel = FabricPanel(), FaultPanel()
        self.folds_panel, self.strain_panel = FoldPanel(), StrainPanel()
        self.map_panel = MapPanel()
        self.stereonet_panel.groups_wanted.connect(self.separate_groups)
        self.panels = QtWidgets.QStackedWidget()
        for panel in (self.stereonet_panel, self.rose_panel, self.fabric_panel,
                      self.faults_panel, self.folds_panel, self.strain_panel, self.map_panel):
            panel.changed.connect(self.redraw)
            area = QtWidgets.QScrollArea(widgetResizable=True)
            area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
            area.setWidget(panel)
            width = max(panel.minimumSizeHint().width(), panel.minimumWidth())
            area.setMinimumWidth(  # without a horizontal scroll bar
                width + area.verticalScrollBar().sizeHint().width())
            self.panels.addWidget(area)
        self.results = QtWidgets.QPlainTextEdit(readOnly=True)
        self.results.setTabStopDistance(44)  # for the table of ellipsoids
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
        self.recent = RecentFiles(file.addMenu(tr("Open recent")))
        self.recent.wanted.connect(self.open_recent)
        new = file.addMenu(tr("New"))
        for kind in ("planes", "lines", "directions", "faults", *FOLD_KINDS, *STRAIN_KINDS):
            action(new, kind.capitalize(), lambda kind=kind: self.new_set(kind))
        new.addSeparator()
        for kind in ("planes", "lines"):
            for text, metres in (("latitude and longitude", False),
                                 ("coordinates in metres", True)):
                action(new, f"{kind.capitalize()} with {text}",
                       lambda kind=kind, metres=metres: self.new_located_set(kind, metres))
        file.addSeparator()
        self.project_actions = [
            action(file, "Save project", self.save_project, keys.Save),
            action(file, "Save project as...", self.choose_project_file)]
        file.addSeparator()
        self.save_action = action(file, "Save data as...", self.choose_data_file, keys.SaveAs)
        self.part_actions = [
            action(file, text, lambda used=used: self.choose_data_file(used))
            for text, used in (("Save checked faults as...", True),
                               ("Save unchecked faults as...", False))]
        self.section_action = action(
            file, "Save checked boundaries in one file...", self.choose_section_file)
        action(file, "Save figure...", self.choose_figure_file, "Ctrl+E")
        self.close_action = action(file, "Close data", self.close_set, "Ctrl+W")
        self.close_all_action = action(file, "Close all", self.close_all)
        file.addSeparator()
        self.settings_action = action(
            file, "Settings...", self.settings.open_beside, keys.Preferences)
        file.addSeparator()
        self.exit_action = action(file, "Exit", self.close, "Ctrl+Q")
        for item in (self.settings_action, self.exit_action):
            # Without this, the Mac moves them to the menu with the name of the program.
            item.setMenuRole(QtGui.QAction.MenuRole.NoRole)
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
        action(calculate, "Magnetic declination...", self.declination.open_beside)
        action(calculate, "Convert coordinates...", self.convert_tool.open_beside)
        calculate.addSeparator()
        action(calculate, "Theoretical striation...", self.striation.open_beside)
        action(calculate, "Stress on a plane...", self.mohr.open_beside)
        action(calculate, "Strain along a line...", self.strain_mohr.open_beside)
        action(calculate, "Shear box...", self.shear.open_beside)
        calculate.addSeparator()
        action(calculate, "Folds on a picture...", self.picture.open_beside)
        action(calculate, "Strain on a picture...", self.strain_picture.open_beside)
        action(calculate, "Lineaments on a picture...", self.lineament_picture.open_beside)
        action(calculate, "Stereonet on a picture...", self.stereonet_picture.open_beside)
        action(calculate, "Stations on the picture of a map...", self.map_picture.open_beside)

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
        if item.kind == "faults":
            self.tabs.setCurrentWidget(self.faults)
        if item.kind in FOLD_KINDS:
            self.folds_panel.show_kind(item.kind)
            self.tabs.setCurrentWidget(self.folds)
        if item.kind in STRAIN_KINDS:
            self.tabs.setCurrentWidget(self.strain)
        if item.system is not None:
            self.tabs.setCurrentWidget(self.map)
        self.list.setCurrentRow(len(self.sets) - 1)

    def add_result(self, item):
        """Add calculated data, and show them."""
        self.tabs.setCurrentWidget(self.stereonet)
        self.add_set(item)
        self.show_message(tr("Added: {}").format(item.name))

    def add_fold(self, name, row):
        """Add a quarter fold clicked on a picture, to those of the same picture."""
        for i, item in enumerate(self.sets):
            if item.kind == "folds" and item.name == name:
                self.folds_panel.show_kind("folds")
                self.tabs.setCurrentWidget(self.folds)
                self.list.setCurrentRow(i)
                self._change(lambda item: item.append(row))
                return
        item = DataSet(name, "folds", [row])
        item.changed = True
        self.add_set(item)

    def add_layer(self, name, upper, lower, tilt):
        """Add the two boundaries of a layer clicked on a picture, and use them."""
        names, number = {item.name for item in self.sets}, 1
        while names & {f"{name} {number}, upper", f"{name} {number}, lower"}:
            number += 1
        for side, points in (("upper", upper), ("lower", lower)):
            item = DataSet(f"{name} {number}, {side}", "boundary", points)
            item.changed, item.tilt, item.tolerance = True, tilt, CLICK_ERROR
            self.add_set(item)

    def add_objects(self, source, kind, rows, system=None, origin=None):
        """Add objects clicked on a picture, to those of the same picture and settings.

        origin: data set that the rows come from, with other columns and a declination.
        """
        declination = 0 if origin is None else origin.declination
        self.tabs.setCurrentWidget(
            self.map if system is not None else self.strain if kind in STRAIN_KINDS
            else self.rose if kind == "directions" else self.stereonet)
        for i, item in enumerate(self.sets):
            if item.source == source and item.declination == declination:
                if kind == "outlines" and len(item):
                    rows[:, 0] += item.values[:, 0].max()
                self.list.setCurrentRow(i)
                self._change(lambda item: item.append(
                    rows, None if origin is None else origin.extra))
                return
        name, number = source[0], 1
        while any(item.name == name and item.kind == kind for item in self.sets):
            number += 1
            name = f"{source[0]} {number}"
        item = DataSet(name, kind, rows, system=system, extra=None if origin is None else (
            origin.extra_names, origin.extra))
        item.changed, item.source, item.declination = True, source, declination
        self.add_set(item)

    def add_lineaments(self, source, kind, rows):
        """Lines clicked with a sense are shown with it."""
        if source[2] == "senses":
            self.rose_panel.controls["polar"].setChecked(True)
        self.add_objects(source, kind, rows)

    def rotate(self, item, axis, angle):
        try:
            self.add_result(rotated_set(item, axis, angle))
        except ValueError as error:
            self.show_error(str(error))

    def convert(self, item, source, target):
        """Add the data with their coordinates in another system."""
        try:
            result, report = converted_set(item, source, target)
        except ValueError as error:
            self.convert_tool.message.setText(str(error))
            return
        self.add_result(result)
        self.tabs.setCurrentWidget(self.map)
        self.convert_tool.message.setText(report)

    def set_declination(self, item, declination):
        """Correct the azimuths of a data set, which can be undone."""
        self._select_set(item)
        if self._change(lambda item: item.set_declination(declination)):
            given = item.kind == "faults" and \
                self.faults_panel.options.axes_from == "given"
            self.show_message(tr("σ1 and σ3 were given by hand and did not change") if given
                              else tr("Azimuths corrected: {}").format(item.name))

    def separate_groups(self):
        """Make a data set of each cluster of the selected data, which is then unchecked."""
        item, options = self.selected, self.stereonet_panel.options
        if item is None or item.kind in ELSEWHERE:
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

    def set_filter(self, name, values):
        """Use only some rows of the selected data. Without values, all of them."""
        item = self.selected
        item.set_filter(name, item.choices(name) if name is not None and values is None
                        else values or ())
        self.table.show(item)
        self._fit_table(item.kind, item.system is not None)
        self._data_changed()

    def separate_values(self, name):
        """Make a data set for each text of a column. The selected data are then unchecked."""
        item, row = self.selected, self.list.currentRow()
        parts = item.separate(name)
        if len(parts) > 12 and not self._confirm(
                tr("This makes {} data sets. Continue?").format(len(parts))):
            return
        item.visible = False
        self._describe(row)
        tab = self.tabs.currentWidget()
        for part in parts:
            self.add_set(part)
        self.tabs.setCurrentWidget(tab)

    def new_set(self, kind):
        self.add_set(DataSet(tr("New {}").format(tr(kind)), kind))
        self.entry.setFocus()

    def new_located_set(self, kind, metres):
        """Planes or lines typed with their places."""
        system = GEOGRAPHIC
        if metres:
            system, ready = QtWidgets.QInputDialog.getText(
                self, "PyFabric", tr("Coordinate system and zone, such as UTM 23K:"))
            system = system.strip()
            if not ready or system.lower() in ("", GEOGRAPHIC):
                return
        self.add_set(DataSet(tr("New {}").format(tr(kind)), kind, system=system))
        self.entry.setFocus()

    def open(self, path, others=()):
        """Open a project, or ask how to read a file and add its data.

        others: files chosen with it, which can be read in the same way. Returns the files
        that were opened, or left out by the user.
        """
        if Path(path).suffix.lower() == SUFFIX:
            self.open_project(path)
            return [path]
        try:
            dialog = OpenDialog(path, self, others)
        except Exception as error:  # damaged files give many kinds of errors
            self.show_error(f"{Path(path).name}: {error}")
            return [path]
        if dialog.exec():
            self.add_opened(dialog.result_sets)
            self.recent.add(path)
            if dialog.notes:
                self.show_error("\n".join(dialog.notes))
        return dialog.paths

    def add_opened(self, sets):
        """Add the data sets of a file. In a section, all the layers are shown."""
        used, name, number = {item.section for item in self.sets}, sets[0].section, 1
        if name is not None:
            while sets[0].section in used:
                number += 1
                for item in sets:
                    item.section = f"{name} {number}"
            self.folds_panel.all_layers = True
        for item in sets:
            self.add_set(item)
        if name is not None:
            self._select_set(sets[0])

    def open_recent(self, path):
        if Path(path).exists():
            self.open(path)
        else:
            self.recent.forget(path)
            self.show_error(tr("{} is not there any more").format(path))

    # Projects

    def _project_state(self):
        """The work, and what only tells the part of it that is shown."""
        def position(item):
            return next((i for i, one in enumerate(self.sets) if one is item), None)

        options = {name: panel.state() for name, panel in self._panels().items()}
        folds, strain = options["folds"], options["strain"]
        picture = self.map_panel.options.picture
        work = {"options": options, "map": {
            "picture": None if picture is None else {
                "name": picture.name,
                "margins": None if picture.margins is None else list(map(str, picture.margins))},
            "diagrams": [[one.kind, position(one.item), float(one.x), float(one.y), one.system,
                          float(one.diameter)] for one in self.map_panel.options.diagrams]}}
        upper, lower, manual = self.folds_panel.layer_state
        view = {"view": {
            "selected": position(self.selected), "tab": self._tab_names()[self.tabs.currentIndex()],
            "folds": folds.pop("diagram"), "strain": strain.pop("diagram"),
            "layer": [position(upper), position(lower), manual],
            "all_layers": self.folds_panel.all_layers,
            "strain_set": position(self.strain_panel.set)}}
        return work, view

    def _panels(self):
        return {"stereonet": self.stereonet_panel, "rose": self.rose_panel,
                "fabric": self.fabric_panel, "faults": self.faults_panel,
                "folds": self.folds_panel, "strain": self.strain_panel, "map": self.map_panel}

    def _tab_names(self):
        return list(self._panels())  # in the order of the tabs

    def _snapshot(self):
        """Everything that is lost without saving the project."""
        picture = self.map_panel.options.picture
        work, _ = self._project_state()
        return (json.dumps([work, [set_to_dict(item) for item in self.sets]]),
                None if picture is None else id(picture.pixels))

    def _may_leave(self, question):
        """Ask before losing changes. question: what is going to happen, such as Quit."""
        if self.project is not None:
            return self._snapshot() == self._saved_project or self._confirm(
                tr("{} without saving the changes in the project {}?").format(
                    tr(question), self.project.name))
        changed = [item.name for item in self.sets if item.changed]
        return not changed or self._confirm(tr("{} without saving the changes in {}?").format(
            tr(question), ", ".join(changed)))

    def _use_project(self, path):
        """Remember the file of the project, which is as the window is now."""
        self.project = None if path is None else Path(path)
        self._saved_project = None if path is None else self._snapshot()
        name = "" if path is None else f" – {self.project.name}"
        self.setWindowTitle(f"PyFabric {__version__}{name}")

    def choose_project_file(self):
        start = self.project or in_last_folder(f"project{SUFFIX}")
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("Save project as"), str(start), f"PyFabric (*{SUFFIX})")
        if path:
            if Path(path).suffix.lower() != SUFFIX:
                path += SUFFIX
                if Path(path).exists() and not self._confirm(
                        tr("Replace {}?").format(Path(path).name)):
                    return
            self.save_project(path)

    def save_project(self, path=None):
        """Save all the work of the window in one file."""
        path = path or self.project
        if path is None:
            self.choose_project_file()
            return
        work, view = self._project_state()
        picture = self.map_panel.options.picture
        try:
            write_project(path, {**work, **view}, self.sets,
                          None if picture is None else picture.pixels)
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return
        for row, item in enumerate(self.sets):
            item.keep_as_saved()
            self._describe(row)
        self._use_project(path)
        self.recent.add(path)
        keep_folder(path)
        self.show_message(tr("Project saved: {}").format(self.project.name))

    def open_project(self, path):
        """Replace everything that is open with the work of a project."""
        try:
            state, sets, pixels = read_project(path)
            found = self._read_state(state, sets, pixels)
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return
        if self.project is None and self.sets and not any(item.changed for item in self.sets):
            if not self._confirm(tr(
                    "Opening a project closes the data that are open. Continue?")):
                return
        elif not self._may_leave("Open another project"):
            return
        self._restore(sets, *found)
        self._use_project(path)
        self.recent.add(path)
        self.show_message(tr("Project opened: {}").format(self.project.name))

    def close_all(self):
        """Close all the data and the project, and go back to the usual options."""
        if self._may_leave("Close all"):
            self._restore([], {}, {}, None, [])
            self._use_project(None)

    @staticmethod
    def _read_state(state, sets, pixels):
        """Options, view, picture and diagrams of a project, before anything is changed."""
        try:
            options, picture = state["options"], state["map"]["picture"]
            if pixels is None:
                picture = None
            if picture is not None:
                margins = picture["margins"]
                picture = Background(str(picture["name"]), pixels,
                                     None if margins is None else tuple(map(str, margins)))
            diagrams = [MapDiagram(kind, sets[i], float(x), float(y), system, float(diameter))
                        for kind, i, x, y, system, diameter in state["map"]["diagrams"]
                        if kind in ("stereonet", "rose")]
            for axis in ("sigma1", "sigma3"):
                Line(*(options["faults"].get(axis) or (0, 0)))
            [float(level) for level in options["stereonet"].get("levels") or ()]
            view = dict(state["view"])
            for i in (view["selected"], *view["layer"][:2], view["strain_set"]):
                if i is not None:
                    sets[i]
        except Exception as error:  # damaged files give many kinds of errors
            raise ValueError(f"The project is damaged ({type(error).__name__}: {error})") \
                from error
        return options, view, picture, diagrams

    def _restore(self, sets, options, view, picture, diagrams):
        def item(i):
            return None if i is None else sets[i]

        self._loading = True
        self.list.blockSignals(True)
        try:
            self.clicked = None
            for i in range(self.tabs.count()):  # without the zoom of the other project
                self.tabs.widget(i).zooms.forget()
                self.tabs.widget(i).figure.clear()
            self.list.clear()
            self.sets[:] = sets
            for row in range(len(sets)):
                entry = QtWidgets.QListWidgetItem()
                entry.setFlags(entry.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                self.list.addItem(entry)
                self._describe(row)
                self.list.blockSignals(True)  # _describe ends with the signals on
            for name, panel in self._panels().items():
                state = dict(options.get(name, {}))
                if name in ("folds", "strain") and name in view:
                    state["diagram"] = view[name]
                if panel is self.map_panel:
                    panel.restore(state, picture, diagrams)
                else:
                    panel.restore(state)
            upper, lower, manual = view.get("layer", (None, None, False))
            self.folds_panel.restore_layer(
                item(upper), item(lower), bool(manual), bool(view.get("all_layers")))
            self.strain_panel.set, self.strain_panel.recent = item(view.get("strain_set")), None
            names = self._tab_names()
            tab = view.get("tab")
            self.tabs.setCurrentIndex(names.index(tab) if tab in names else 0)
            selected = view.get("selected")
            self.list.setCurrentRow(-1 if selected is None else selected)
        finally:
            self.list.blockSignals(False)
            self._loading = False
        self._select(follow=False)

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
        self.folds_panel.follow(self.sets)
        self.strain_panel.follow(self.sets)
        self._select()

    def _describe(self, row):
        """Write the name, colour and check mark of a data set in the list."""
        item, entry = self.sets[row], self.list.item(row)
        self.list.blockSignals(True)
        mark = " *" if item.changed else ""
        whole = item.used.all() and len(item) == item.total
        count = item.count if whole else f"{item.used.sum()}/{item.total}"
        entry.setText(f"{item.name} ({tr(item.kind)}, {count}){mark}")
        state = Qt.CheckState
        entry.setCheckState(state.Checked if item.visible else state.Unchecked)
        square = QtGui.QPixmap(12, 12)
        square.fill(QtGui.QColor(item.color))
        entry.setIcon(square)
        self.list.blockSignals(False)

    def _item_changed(self, entry):
        item = self.sets[self.list.row(entry)]
        item.visible = entry.checkState() == Qt.CheckState.Checked
        if item.visible:  # the table and the diagram show the same data
            self._select_set(item)
            return
        self.folds_panel.recent = None
        self.folds_panel.follow(self.sets)
        self.strain_panel.follow(self.sets)
        self.redraw()
        shown = self.strain_panel.set
        if (self.tabs.currentWidget() is self.strain and item is self.selected
                and shown is not None):
            self._select_set(shown)

    def _select_set(self, item):
        row = next(i for i, one in enumerate(self.sets) if one is item)
        if row == self.list.currentRow():
            self._select()
        else:
            self.list.setCurrentRow(row)

    def _select(self, follow=True):
        """Show the selected data set in the table and in the plots.

        follow: False keeps the diagrams of folds and strain that are chosen.
        """
        item = self.selected
        if follow and item is not None and item.visible:
            self.folds_panel.recent = item
            self.folds_panel.follow(self.sets, item)
            self.strain_panel.follow(self.sets, item)
        self.table.show(item)
        self._fit_table(None if item is None else item.kind,
                        item is not None and item.system is not None)
        self.view.setEnabled(item is not None)
        self.filter.show_set(item)
        for widget in (self.entry, self.color, self.marker):
            widget.setEnabled(item is not None)
        self._show_example()
        if item is not None:
            self.marker.blockSignals(True)
            self.marker.setCurrentIndex(self.marker.findData(item.marker))
            self.marker.blockSignals(False)
        self._update_actions()
        self.redraw()

    def _show_example(self):
        """Show how to type a measurement of the selected data."""
        item = self.selected
        example = "" if item is None else _EXAMPLES[item.kind]
        if item is not None and item.lengths is not None:
            example = "45 120"
        if item is not None and item.system is not None:
            example = item.example
        if item is not None and item.kind == "centres" and len(item.columns) == 3:
            example = "10 20 5"
        if item is not None and item.declination:
            example += tr(" (true north)")
        self.entry.setPlaceholderText(
            tr("Add: {}").format(example) if example else "")

    def _update_actions(self):
        item = self.selected
        self.undo_action.setEnabled(item is not None and item.can_undo)
        for action in (self.save_action, self.close_action, self.remove_action):
            action.setEnabled(item is not None)
        for action in (*self.project_actions, self.close_all_action):
            action.setEnabled(bool(self.sets) or self.project is not None)
        self.section_action.setEnabled(any(one.kind == "boundary" for one in self.sets))
        for action in self.part_actions:
            action.setEnabled(item is not None and item.kind == "faults")

    def _fit_table(self, kind, located=False):
        """Faults and folds have more columns: narrower, and with more space if there is any."""
        self._fit_measurements(kind, located)
        header, item = self.view.horizontalHeader(), self.selected
        if item is not None:
            for column in range(header.count() - len(item.extra_names), header.count()):
                header.resizeSection(column, 84)
            if item.extra_names and kind != "faults" and not located:
                for column in range(len(item.columns)):
                    header.resizeSection(column, 84 if column == 0 else 58)
                self._widen_data(360)

    def _fit_measurements(self, kind, located):
        header = self.view.horizontalHeader()
        if kind not in ("faults", "folds") and not located:
            narrow = kind in ("centres", "outlines", "ellipsoids", "veins")
            width = 58 if narrow else header.defaultSectionSize()
            for column in range(header.count()):
                header.resizeSection(column, width)
            return
        for column in range(header.count()):
            width = {0: 88, 5: 66}.get(column, 54) if kind == "faults" else 54
            if located:
                width = 84 if column != 1 else 54
            header.resizeSection(column, width)
        self._widen_data(360 if located else 430)

    def _widen_data(self, width):
        """Give more space to the table, if the plot has it."""
        left, middle, right = self.split.sizes()
        names = self.tabs.tabBar().sizeHint().width()  # of all the tabs
        extra = min(width - left, middle - max(480, names + 8))
        if extra > 0:
            self.split.setSizes([left + extra, middle - extra, right])

    def _data_changed(self):
        self._describe(self.list.currentRow())
        self._update_actions()
        self._show_example()
        self.filter.show_set(self.selected)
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
        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(
            self, tr("Open"), self.recent.folder(), DATA_FILES)
        left = sorted(paths, key=natural_order)
        while left:
            others = [path for path in left[1:] if Path(path).suffix.lower() != SUFFIX]
            done = set(map(Path, self.open(left[0], others)))
            left = [path for path in left if Path(path) not in done]

    def choose_data_file(self, used=None):
        """Ask where to save all the data, or only the checked or unchecked faults."""
        item = self.selected
        ending = {None: "", True: ", checked", False: ", unchecked"}[used]
        comma = tr("CSV with decimal comma") + " (*.csv)"
        filters = f"CSV (*.csv);;{comma};;Excel (*.xlsx)"
        if item.system is not None:
            filters += ";;GeoPackage (*.gpkg);;GeoJSON (*.geojson)"
        self._ask_file(f"{item.name}{ending}", filters,
                       lambda path, decimal: self.save_data(path, decimal, used))

    def choose_section_file(self):
        """Ask where to save all the checked boundaries, in one file."""
        items = [item for item in self.sets
                 if item.kind == "boundary" and item.visible and len(item)]
        if not items:
            self.show_message(tr("Check the boundaries to be saved"))
            return
        comma = tr("CSV with decimal comma") + " (*.csv)"
        self._ask_file(items[0].section or tr("boundaries"),
                       f"CSV (*.csv);;{comma};;Excel (*.xlsx)",
                       lambda path, decimal: self.save_section(path, items, decimal))

    def _ask_file(self, name, filters, save):
        """Ask for a file and save the data in it, with a decimal point or comma."""
        comma = tr("CSV with decimal comma") + " (*.csv)"
        # The name can have "SIRGAS 2000 / UTM 23S", and "/" would be a folder.
        name = re.sub(r'\s*[\\/:*?"<>|]\s*', "-", name)
        path, chosen = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("Save data as"), in_last_folder(f"{name}.csv"), filters)
        if path:
            ending = re.search(r"\*(\.\w+)", chosen or "*.csv").group(1)
            # The suggested name ends in .csv, and some systems keep it with another type.
            kept = Path(path).suffix.lower() == ".csv" and ending != ".csv"
            if kept or not Path(path).suffix:
                path = (path[:-4] if kept else path) + ending
                if Path(path).exists() and not self._confirm(
                        tr("Replace {}?").format(Path(path).name)):
                    return
            save(path, "," if chosen == comma else ".")

    def _ask_datum(self, item):
        """Datum of the coordinates, or an EPSG code, or "" to give up."""
        text, accepted = QtWidgets.QInputDialog.getItem(
            self, tr("Datum of the coordinates"), tr(
                "{}: choose the datum of the coordinates. It is written on the map or in the "
                "settings of the GPS.\nFor another system, write its EPSG code.").format(
                    item.name), ["", *DATUMS], 0, True)
        return text.strip() if accepted else ""

    def _can_replace(self, path, items):
        """Ask first if the file has these data, or others that are open and would be lost."""
        there = [item for item in self.sets if item.path is not None and Path(path).exists()
                 and Path(item.path).exists() and Path(path).samefile(item.path)]
        lost = [item.name for item in there if not any(item is one for one in items)]
        if lost:
            names = ", ".join(lost[:5]) + (", ..." if len(lost) > 5 else "")
            return self._confirm(tr(
                "This file also has other data that are open: {}. They will be lost from the "
                "file. Replace it?").format(names))
        return not there or self._confirm(tr(
            "This is the file that the data came from. {} Replace it?").format(tr(
                "The names of its columns can change, and its other sheets will be lost."
                if items[0].kind in WITH_EXTRA else "It will have only the measurements: its "
                "other columns and sheets will be lost.")))

    def save_section(self, path, items, decimal="."):
        """Save several boundaries in one file."""
        if not self._can_replace(path, items):
            return
        try:
            save_section(path, items, decimal)
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return
        for row, item in enumerate(self.sets):
            if any(item is one for one in items):
                self._describe(row)
        keep_folder(path)
        self.show_message(tr("Saved: {} ({} boundaries)").format(Path(path).name, len(items)))

    def save_data(self, path, decimal=".", used=None):
        """Save the selected data set, or only its checked or unchecked faults.

        Asks first if its original file would be replaced.
        """
        item = self.selected
        if not self._can_replace(path, [item]):
            return
        try:
            system = None
            if is_gis(path) and item.system is not None and item.full_system() is None:
                answer = self._ask_datum(item)
                if not answer:
                    return
                system = item.full_system(answer)
            done = (item if used is None else item.part(used)).save(path, decimal, system)
            if item.system == GEOGRAPHIC and system is not None:
                item.datum = system
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return
        self._describe(self.list.currentRow())
        keep_folder(path)
        text = tr("Saved: {}").format(Path(path).name)
        if len(item) < item.total:
            text += tr(" (all the rows, without the filter)")
        if done is not None:
            accuracy = tr("not known") if done.accuracy is None else f"{done.accuracy:g} m"
            text += tr(". Converted from {} to WGS 84, accuracy {}").format(
                done.source, accuracy)
        self.show_message(text)

    def choose_figure_file(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("Save figure"), in_last_folder("figure.png"),
            "PNG (*.png);;SVG (*.svg);;PDF (*.pdf)")
        if path:
            self.save_figure(path)

    def save_figure(self, path):
        figure = self.tabs.currentWidget().figure
        if self.handles is not None:
            self.handles.set_editable(False)
        try:
            figure.savefig(path, dpi=300, bbox_inches="tight")
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return
        finally:
            if self.handles is not None:
                self.handles.set_editable(True)
        self.tabs.currentWidget().canvas.draw_idle()
        keep_folder(path)
        self.show_message(tr("Saved: {}").format(Path(path).name))

    # Plots

    def _change_tab(self, index):
        self.panels.setCurrentIndex(index)
        self.redraw()

    def redraw(self):
        """Draw the visible plot again."""
        if self._loading:
            return
        self.rose_panel.show_sets([item for item in self.sets if item.visible])
        self.folds_panel.show_sets(self.sets, self.selected)
        self.strain_panel.show_sets(self.sets)
        self.map_panel.show_sets(self.sets, self.selected)
        plot = self.tabs.currentWidget()
        plot.zooms.read(plot.figure)
        stress = None
        if self.selected is not None and self.selected.kind == "faults":
            stress = solve_stress(self.selected, self.faults_panel.options)
            self.faults_panel.show_stress(stress)
            self.table.show_stress(stress)
        if plot is self.stereonet:
            self.net, report = draw_stereonet(
                plot.figure, self.sets, self.selected, self.stereonet_panel.options)
            self._clicked_artists = []
            self._draw_click()
        elif plot is self.rose:
            _, report = draw_rose(plot.figure, self.sets, self.rose_panel.options)
        elif plot is self.faults:
            self.fault_net, report = draw_faults(
                plot.figure, self.selected, self.faults_panel.options, stress)
        elif plot is self.folds:
            _, report = draw_folds(plot.figure, self.sets, self.folds_panel.options)
        elif plot is self.strain:
            _, self.handles, report = draw_strain(
                plot.figure, self.sets, self.strain_panel.set, self.strain_panel.options)
            cone = self.handles if isinstance(self.handles, ConeHandles) else None
            self.strain_panel.show_cone(cone)
            self.strain_panel.show_ellipse(
                None if self.handles is None or cone else self.handles.ellipse)
        elif plot is self.map:
            before = self.map_view
            self.map_view, report = draw_map(
                plot.figure, self.sets, self.selected, self.map_panel.options,
                self.stereonet_panel.options, self.rose_panel.options)
            if self.map_view is not None:
                zoom = plot.zooms.get("map", self.map_view.system)
                if zoom is not None and self.map_view.loses(zoom, before):
                    plot.zooms.forget()
        else:
            _, report = draw_fabric(plot.figure, self.sets, self.fabric_panel.options)
        plot.zooms.show(plot.figure, plot.toolbar)
        self._show_report(plot, report)
        if report and not plot.figure.axes:  # tells why there is no plot
            plot.figure.text(0.5, 0.5, report, ha="center", va="center", wrap=True, color="0.4")
        for tool in (self.calculator, self.rotation, self.declination, self.convert_tool,
                     self.striation, self.map_picture):
            tool.show_sets(self.sets, self.selected)
        plot.canvas.draw_idle()

    def _show_report(self, plot, report):
        """Write the results and, below, the filters and the declination of the data."""
        sets = [item for item in self.sets if item.visible]
        if plot is self.faults:
            sets = [self.selected] if self.selected is not None else []
            sets = [item for item in sets if item.kind == "faults"]
        elif plot is self.strain:
            sets = [self.strain_panel.set] if self.strain_panel.set is not None else []
        elif plot is self.folds:
            sets = []
        elif plot is self.map:
            sets = [item for item in sets if item.system is not None]
        elif plot is not self.rose:
            sets = [item for item in sets if item.kind in ("planes", "lines")]
        self._write_results(report, sets)

    def _write_results(self, report, sets):
        parts = report, filter_report(sets), declination_report(sets)
        self.results.setPlainText("\n\n".join(part for part in parts if part))

    def _line_at(self, event, margin=0):
        """Line under the mouse, or None outside the net."""
        net = self.net if event.canvas is self.stereonet.canvas else self.fault_net
        if net is None or event.inaxes is not net.ax:
            return None
        x, y = event.xdata, event.ydata
        distance = np.hypot(x, y)
        if distance > 1 + margin:
            return None
        if distance > 1:  # moved to the edge, where the horizontal lines are
            x, y = x / distance, y / distance
        return unproject(x, y, net.projection, net.hemisphere)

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

    def _faults_clicked(self, event):
        """Place σ1 or σ3, or check and uncheck the fault with its pole there."""
        if event.button != 1 or self.faults.toolbar.mode:
            return
        line, panel = self._line_at(event, margin=0.03), self.faults_panel
        if line is None:
            return
        if panel.place is not None:
            panel.set_axis(panel.place, line)
        elif panel.options.diagram == "hoeppener":
            row = fault_at(self.selected, line) if self.selected.visible else None
            if row is not None:
                index = self.table.index(row, 0)
                used = self.selected.used[row]
                state = Qt.CheckState.Unchecked if used else Qt.CheckState.Checked
                self.table.setData(index, state, Qt.ItemDataRole.CheckStateRole)
                self.view.selectRow(row)
                self.show_message(tr("Row {} unchecked" if used else "Row {} checked").format(
                    self.selected.numbers[row]))

    # Ellipse and cone of the tab Strain

    def _ellipse_part(self, event):
        """Part of the ellipse under the mouse, or None."""
        if self.handles is None or event.inaxes is not self.handles.ax \
                or self.strain.toolbar.mode:
            return None
        return self.handles.part_at(event.x, event.y)

    def _hold_ellipse(self, event):
        if event.button == 1:
            part = self._ellipse_part(event)
            if part is not None:
                self.handles.held = part
            elif isinstance(self.handles, ConeHandles) and not self.strain.toolbar.mode \
                    and event.inaxes is self.handles.ax:
                self.handles.place(event.xdata, event.ydata)
                self._show_cone()

    def _move_ellipse(self, event):
        if self.handles is None:
            return
        if self.handles.held is None:
            part = self._ellipse_part(event)
            if not self.strain.toolbar.mode:
                self.strain.canvas.setCursor(
                    Qt.CursorShape.ArrowCursor if part is None else
                    Qt.CursorShape.SizeAllCursor if part == "size" else
                    Qt.CursorShape.OpenHandCursor)
        elif event.inaxes is self.handles.ax:
            self.handles.move(event.xdata, event.ydata)
            if isinstance(self.handles, ConeHandles):
                self._show_cone()
            else:
                self._show_ellipse(self.handles.ellipse)

    def _leave_ellipse(self, event):
        if self.handles is not None and event.button == 1:
            self.handles.held = None

    def _show_ellipse(self, ellipse):
        """Keep an ellipse dragged or typed, and show it without drawing the points again."""
        item, options = self.strain_panel.set, self.strain_panel.options
        if self.handles is None or item is None:
            return
        if ellipse is None:  # start again
            del item.ellipses[ellipse_key(options)]
            self.redraw()
            return
        item.ellipses[ellipse_key(options)] = ellipse
        self.handles.show(ellipse)
        self.strain_panel.show_ellipse(ellipse)
        head = self.results.toPlainText().split("\n")[0]
        self.results.setPlainText(f"{head}\n{describe_ellipse(ellipse, options)}")
        self.strain.canvas.draw_idle()

    def _show_cone(self):
        """Values and results of the cone, after one of its ends was placed."""
        self.strain_panel.show_cone(self.handles)
        head = self.results.toPlainText().split("\n")[0]
        self._write_results(f"{head}\n{self.handles.describe()}", [self.strain_panel.set])
        self.strain.canvas.draw_idle()

    def _type_cone(self, name, angle):
        if angle is None:  # start again
            self.handles.angles[:] = [None, None]
            self.redraw()
            return
        self.handles.type_angle(name, angle)
        self._show_cone()

    def add_ellipsoid(self):
        """Add the result of the Talbot method, for the Flinn and Hsü diagrams."""
        item, strain = self.strain_panel.set, self.handles.result
        result = DataSet(f"{item.name}, Talbot", "ellipsoids",
                         [[round(100 * length, 2) for length in strain.lengths]])
        result.changed = True
        self.add_set(result)

    # Map

    def choose_background(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("Open picture"), "", f"{tr('Pictures')} {PICTURES}")
        if path:
            self.open_background(path)

    def open_background(self, path):
        try:
            pixels = plt.imread(path)
        except Exception as error:  # damaged files give many kinds of errors
            self.show_error(f"{Path(path).name}: {error}")
            return
        self.map_panel.set_picture(Background(Path(path).stem, pixels))

    def _use_background(self, picture):
        """Picture of the window with the clicks, whose margins are known."""
        picture.margins = margin_texts(picture.margins, self.map_picture.coordinate_system)
        self.map_panel.set_picture(picture)
        self.tabs.setCurrentWidget(self.map)

    def _use_zoom(self):
        if self.map_view is not None:
            self.map_panel.set_margins(margin_texts(self.map_view.limits, self.map_view.system))

    def _map_place(self, event):
        """Coordinates under the mouse, or None."""
        if self.map_view is None or self.map.toolbar.mode:
            return None
        return self.map_view.place(event.x, event.y)

    def _map_clicked(self, event):
        """Place, hold or remove a diagram, or select the row of a station."""
        place = self._map_place(event)
        if place is None:
            return
        panel, diagram = self.map_panel, self.map_view.diagram_at(event.x, event.y)
        if event.button == 3 and diagram is not None:
            panel.remove_diagram(diagram)
        elif event.button == 1 and panel.place.isChecked():
            panel.new_diagram(*place, self.map_view.system)
        elif event.button == 1 and diagram is not None:
            self._held_diagram = (diagram, diagram.x - place[0], diagram.y - place[1])
        elif event.button == 1:
            found = self.map_view.station_at(event.x, event.y)
            if found is not None:
                item, row = found
                if item is not self.selected:
                    self._select_set(item)
                self.view.selectRow(row)
                self.show_message(tr("Row {} of {}").format(item.numbers[row], item.name))

    def _map_moved(self, event):
        place = self._map_place(event)
        self.position.setText(
            "" if place is None else place_text(*place, self.map_view.system))
        if self._held_diagram is not None:
            if place is not None:
                diagram, x, y = self._held_diagram
                self.map_view.move_diagram(diagram, place[0] + x, place[1] + y)
                self.map.canvas.setCursor(Qt.CursorShape.ClosedHandCursor)
                self.map.canvas.draw_idle()
        elif not self.map.toolbar.mode:
            over = place is not None and self.map_view.diagram_at(event.x, event.y) is not None
            shape = Qt.CursorShape.CrossCursor if self.map_panel.place.isChecked() \
                else Qt.CursorShape.OpenHandCursor if over else Qt.CursorShape.ArrowCursor
            self.map.canvas.setCursor(shape)

    def _map_released(self, _event):
        """Leave a diagram where it is."""
        self._held_diagram = None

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
        """Tell something at the bottom of the window, for 20 seconds."""
        self.message.setText(text)
        self.message_timer.start()

    def show_error(self, text):
        QtWidgets.QMessageBox.warning(self, "PyFabric", text)

    def _confirm(self, question):
        answer = QtWidgets.QMessageBox.question(self, "PyFabric", question)
        return answer == QtWidgets.QMessageBox.StandardButton.Yes

    def showEvent(self, event):
        super().showEvent(event)
        self._align_message()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._align_message()

    def _align_message(self):
        """Put the message below the data. The corners of the windows of the Mac are round."""
        left, now = (widget.mapTo(self, QtCore.QPoint()).x()
                     for widget in (self.data_title, self.message))
        self.message.setContentsMargins(max(left - now, 0), 0, 0, 0)

    def closeEvent(self, event):
        event.setAccepted(self._may_leave("Quit"))


def run(paths=()):
    """Open the window, with the files given."""
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    app.setApplicationName("PyFabric")
    use_appearance(app)
    use_file_window()
    window = Window()
    window.show()
    for path in paths:
        window.open(path)
    return app.exec()
