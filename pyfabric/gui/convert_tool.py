"""Window to convert the coordinates of stations to another system."""

from PySide6 import QtCore, QtWidgets

from ..coordinates import DATUMS, utm_parts
from ..maps import GEOGRAPHIC
from .texts import tr
from .tools import Tool

_OTHER = "other"


class SystemFields:
    """Rows of a form to choose a coordinate system.

    target: also ask for the kind of coordinates, and offer the zone of the data.
    """

    def __init__(self, form, title, target):
        self.form, self.target, self.metres = form, target, False
        self.datum = QtWidgets.QComboBox()
        self.datum.addItem(tr("Choose the datum"), None)
        for name in DATUMS:
            self.datum.addItem(name, name)
        self.datum.addItem(tr("Another, by its EPSG code"), _OTHER)
        self.kind = QtWidgets.QComboBox()
        self.kind.addItem(tr("Latitude and longitude"), False)
        self.kind.addItem("UTM", True)
        self.zone, self.side = QtWidgets.QComboBox(), QtWidgets.QComboBox()
        self.zone.addItem(tr("Of the data") if target else tr("Zone"), None)
        for zone in range(1, 61):
            self.zone.addItem(str(zone), zone)
        for name, side in (("(N or S)", None), ("N", "N"), ("S", "S")):
            self.side.addItem(tr(name), side)
        self.zones = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(self.zones)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.zone, 1)
        row.addWidget(self.side)
        self.code = QtWidgets.QLineEdit(placeholderText="31983")
        self.code.setToolTip(tr("The codes are in epsg.org and in the GIS programs"))
        form.addRow(QtWidgets.QLabel(f"<b>{tr(title)}</b>"))
        form.addRow(tr("Datum"), self.datum)
        form.addRow(tr("Coordinates"), self.kind)
        form.addRow(tr("UTM zone"), self.zones)
        form.addRow(tr("EPSG code"), self.code)
        for box in (self.datum, self.kind, self.zone):
            box.currentIndexChanged.connect(lambda _: self._show_rows())
        self._show_rows()

    def _show_rows(self):
        other = self.datum.currentData() == _OTHER
        utm = self.kind.currentData() if self.target else self.metres
        self.form.setRowVisible(self.kind, self.target and not other)
        self.form.setRowVisible(self.zones, utm and not other)
        self.form.setRowVisible(self.code, other)
        self.side.setEnabled(not self.target or self.zone.currentData() is not None)

    def show_data(self, item):
        """Fill in what the data tell about their system."""
        self.metres = item is not None and item.system != GEOGRAPHIC
        datum, zone, side, code = None, None, None, ""
        if item is not None and not self.metres:
            datum = item.datum
        elif item is not None:
            try:
                datum, zone, side = utm_parts(item.system) or (None, None, None)
            except ValueError:
                pass
        name = "" if item is None else (item.system if self.metres else item.datum or "")
        if name.upper().startswith("EPSG:"):
            datum, code = _OTHER, name[5:]
        if datum is not None and self.datum.findData(datum) < 0:
            datum = None
        for box, value in ((self.datum, datum), (self.zone, zone), (self.side, side)):
            box.setCurrentIndex(box.findData(value))
        self.code.setText(code)
        self._show_rows()

    def text(self):
        """Name of the system, for convert_coordinates."""
        datum = self.datum.currentData()
        if datum is None:
            raise ValueError(tr("Choose the datum of the new coordinates") if self.target else
                             tr("Choose the datum of the data. It is written on the map or in "
                                "the settings of the GPS"))
        if datum == _OTHER:
            if not self.code.text().strip().upper().removeprefix("EPSG:").strip().isdecimal():
                raise ValueError(tr("Write the EPSG code, such as 31983"))
            return self.code.text().strip()
        if not (self.kind.currentData() if self.target else self.metres):
            return datum
        zone, side = self.zone.currentData(), self.side.currentData()
        if zone is None and self.target:
            return f"{datum} / UTM"
        if zone is None or side is None:
            raise ValueError(tr("Choose the UTM zone, and N or S"))
        return f"{datum} / UTM {zone}{side}"


class ConvertTool(Tool):
    """Coordinates of a data set in another system, as a new data set."""

    wanted = QtCore.Signal(object, str, str)

    def __init__(self, window):
        super().__init__(window, "Convert coordinates")
        self.data = QtWidgets.QComboBox()
        self.button = QtWidgets.QPushButton(tr("Convert"))
        self.button.clicked.connect(lambda _=False: self.convert())
        form = QtWidgets.QFormLayout(self)
        form.addRow(tr("Data"), self.data)
        self.source = SystemFields(form, "From", False)
        self.target = SystemFields(form, "To", True)
        form.addRow(QtWidgets.QLabel(tr(
            "The result is a new data set. The azimuths do not change."), wordWrap=True))
        self.message.setMinimumWidth(360)
        form.addRow(self.message)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.button)
        buttons.addWidget(self.close_button)
        form.addRow(buttons)
        self._shown = None
        self.data.currentIndexChanged.connect(lambda _: self._show_data())
        self._choose_default(self.button)
        self.show_sets([], None)

    def open_beside(self):
        if not self.isVisible() and self.data.count():
            self.message.clear()  # it was about the last time; the choices are kept
        super().open_beside()

    def show_sets(self, sets, selected):
        chosen = self.data.currentData()
        items = [item for item in sets if item.system is not None and len(item)]
        if any(item is selected for item in items) and not self.isVisible():
            chosen = selected
        self.data.blockSignals(True)
        self.data.clear()
        for item in items:
            self.data.addItem(f"{item.name} ({len(item)})", item)
            if item is chosen:
                self.data.setCurrentIndex(self.data.count() - 1)
        self.data.blockSignals(False)
        self.button.setEnabled(bool(items))
        if not items:
            self.message.setText(tr("Open planes or lines with coordinates"))
            self._shown = None
        self._show_data()

    def _show_data(self):
        """Fill in the system of the data. What was chosen for the same data is kept."""
        item = self.data.currentData()
        if item is not self._shown or item is None:
            self._shown = item
            self.source.show_data(item)
            if item is not None:
                self.message.clear()

    def convert(self):
        try:
            source, target = self.source.text(), self.target.text()
        except ValueError as error:
            self.message.setText(str(error))
        else:
            self.wanted.emit(self.data.currentData(), source, target)
