"""Dialog that shows a file and asks which columns to read."""

import warnings
from pathlib import Path

import pandas as pd
from PySide6 import QtCore, QtWidgets

from ..gis import is_gis, layer_names, read_layer
from ..maps import GEOGRAPHIC
from ..orientation import Line, Plane
from ..notation import parse_number
from ..tables import _find_columns, _letters, _locate, _read, _simplify
from .data import (
    DECLINATION, FOLD_KINDS, STRAIN_KINDS, declination_text, read_data, read_located,
    read_section,
)
from .texts import tr
from .tools import DeclinationBox

#: Ways of writing each kind of measurement: text and columns.
FORMS = {
    "planes": [
        ("Dip direction and dip", ("dip_direction", "dip")),
        ("Strike, dip and side", ("strike", "dip", "side")),
        ("One column, such as 120/30 or N30E/30SE", ("orientation",)),
    ],
    "lines": [
        ("Trend and plunge", ("trend", "plunge")),
        ("Strike, plunge and side", ("strike", "plunge", "side")),
        ("One column, such as 210/25 or S30W/25", ("orientation",)),
    ],
    "stations": [
        ("Type, azimuth and inclination", ("type", "bearing", "inclination")),
        ("Type, and one column such as 120/30", ("type", "orientation")),
    ],
    "directions": [
        ("Azimuth", ("azimuth",)),
        ("Azimuth and length", ("azimuth", "length")),
    ],
    "faults": [
        ("Plane as dip direction and dip; striation",
         ("dip_direction", "dip", "trend", "plunge", "sense")),
        ("Plane as strike, dip and side; striation",
         ("strike", "dip", "side", "trend", "plunge", "sense")),
    ],
    "folds": [("Three points: the inflection point is 0, 0 and the hinge is point 3",
               ("x_1", "y_1", "x_2", "y_2", "x_3", "y_3", "vergence"))],
    "boundary": [("Points along one side of a folded layer", ("x", "y")),
                 ("Several boundaries, with the name of each one", ("boundary", "x", "y"))],
    "thicknesses": [("Thickness at each dip, from the hinge (0)", ("dip", "thickness"))],
    "ellipses": [("Axial ratio, and angle of the long axis", ("ratio", "phi"))],
    "centres": [
        ("Centres of the objects", ("x", "y")),
        ("Centres, and shortest radius of each object", ("x", "y", "radius")),
    ],
    "outlines": [("One corner in each row, with the number of the object", ("object", "x", "y"))],
    "line pairs": [("Angles of two lines that were perpendicular", ("phi_1", "phi_2"))],
    "ellipsoids": [
        ("Long, middle and short axes", ("long", "middle", "short")),
        ("Elongations e1, e2 and e3, in %", ("e1", "e2", "e3")),
    ],
    "veins": [
        ("Trend, plunge and strain", ("trend", "plunge", "strain")),
        ("Strike, plunge, side and strain", ("strike", "plunge", "side", "strain")),
        ("One column, such as 210/25 or S30W/25, and strain", ("orientation", "strain")),
    ],
}
_NAMES = {
    "dip_direction": "Dip direction", "dip": "Dip", "strike": "Strike", "side": "Side of the dip",
    "orientation": "Orientation", "trend": "Trend", "plunge": "Plunge", "azimuth": "Azimuth",
    "length": "Length", "sense": "Movement (normal or reverse)",
    **{f"{axis}_{i}": f"{axis} {i}" for i in "123" for axis in "xy"}, "vergence": "Vergence",
    "boundary": "Name of the boundary", "x": "x", "y": "y", "thickness": "Thickness",
    "object": "Object", "radius": "Radius", "ratio": "Axial ratio", "phi": "Angle of the long axis",
    "phi_1": "Angle of line 1", "phi_2": "Angle of line 2",
    "long": "Long axis", "middle": "Middle axis", "short": "Short axis",
    "e1": "e1 (%)", "e2": "e2 (%)", "e3": "e3 (%)", "strain": "Strain (extension or shortening)",
    "type": "Type (plane or line)", "bearing": "Azimuth (dip direction or trend)",
    "inclination": "Dip or plunge",
    "latitude": "Latitude", "longitude": "Longitude", "easting": "Easting",
    "northing": "Northing",
}
#: Kinds with a name that is not enough in the list.
_TITLES = {"stations": "Planes and lines, with coordinates"}
#: Kinds that can have coordinates, and the columns of each type of them.
_LOCATED = ("planes", "lines", "stations")
_PLACES = {None: (), "geographic": ("latitude", "longitude"), "metres": ("easting", "northing")}
_SECTORS = (("North and east", None), ("North and west", "NW"), ("South and east", "SE"),
            ("South and west", "SW"))
#: Kinds without a choice of the unit of the angles.
_PLAIN = tuple(kind for kind in (*FOLD_KINDS, *STRAIN_KINDS) if kind != "veins")
_OPTIONAL = ("side", "sense", "vergence")
_KEYS = {"planes": (Plane,), "lines": (Line,), "directions": ("azimuth", "length"),
         "faults": (Plane, "striation"), "boundary": ("boundary", "x", "y"), "thicknesses": ("layer",),
         "folds": (*((axis, i) for i in "123" for axis in "xy"), "vergence"),
         "ellipses": ("ratio", "phi"), "centres": ("x", "y", "radius"),
         "outlines": ("object", "x", "y"), "line pairs": (("phi", "1"), ("phi", "2")),
         "ellipsoids": ("ellipsoid",), "veins": (Line, "strain"), "stations": ("typed",)}
#: These have columns of other kinds too, and are tried first.
_FIRST = (("stations", 0), ("faults", 0), ("outlines", 0), ("centres", 1), ("boundary", 1), ("ellipsoids", 0),
          ("veins", 0))


def _known_columns(names, kind):
    found = {}
    for key in _KEYS[kind]:
        try:
            kind_, suffix = key if isinstance(key, tuple) else (key, "")
            columns = _find_columns(names, kind_, suffix, None)
            found.update({f"{name}_{suffix}" if suffix else name: i
                          for name, i in columns.items()})
        except ValueError:  # two columns with similar names: the user chooses
            pass
    return found


def _known_places(names):
    """Type of the coordinates in the file, or None, and their columns."""
    for places, keys in _PLACES.items():
        found = {}
        for key in keys:
            try:
                found.update(_find_columns(names, key, "", None))
            except ValueError:  # two columns with similar names: the user chooses
                pass
        if found and len(found) == len(keys):
            return places, found
    return None, {}


def guess(names):
    """Kind, form and columns that fit the names of the columns."""
    first = [(kind, list(enumerate(FORMS[kind]))[lowest:]) for kind, lowest in _FIRST]
    for kind, forms in (*first, *((kind, list(enumerate(FORMS[kind]))) for kind in FORMS)):
        found = _known_columns(names, kind)
        for index, (_, keys) in reversed(forms):
            if all(key in found for key in keys if key not in _OPTIONAL):
                return kind, index
    return "planes", 0


class OpenDialog(QtWidgets.QDialog):
    """After it is accepted, `result_sets` has the data and `notes` the warnings.

    others: files chosen together with this one. They can be read in the same way, if they
        have boundaries of the same section.
    """

    def __init__(self, path, parent=None, others=()):
        super().__init__(parent)
        self.path, self.result_sets, self.notes = Path(path), [], []
        self.others = [Path(other) for other in others]
        self.setWindowTitle(f"{tr('Open')} {self.path.name}")
        self.resize(640, 560)
        self._excel = self.path.suffix.lower() in (".xlsx", ".xlsm")
        layout = QtWidgets.QVBoxLayout(self)
        form = QtWidgets.QFormLayout()
        layout.addLayout(form)

        self.sheet = QtWidgets.QComboBox()
        if self._excel:
            with pd.ExcelFile(self.path) as book:
                self.sheet.addItems([str(name) for name in book.sheet_names])
            form.addRow(tr("Sheet"), self.sheet)
        self._gis = is_gis(self.path)
        if self._gis:
            self.sheet.addItems(layer_names(self.path))
            if self.sheet.count() > 1:
                form.addRow(tr("Layer"), self.sheet)
        self.header = QtWidgets.QSpinBox(minimum=0 if self._excel else 1, maximum=9999, value=1)
        if self._excel:
            self.header.setSpecialValueText(tr("no names"))
        if not self._gis:
            form.addRow(tr("Row with the column names"), self.header)

        self.preview = QtWidgets.QTableWidget()
        self.preview.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.preview, 1)

        self.form = QtWidgets.QFormLayout()
        layout.addLayout(self.form)
        self.kind = QtWidgets.QComboBox()
        for kind in FORMS:
            self.kind.addItem(tr(_TITLES.get(kind, kind.capitalize())), kind)
        self.form.addRow(tr("The file has"), self.kind)
        self.written = QtWidgets.QComboBox()
        self.form.addRow(tr("Written as"), self.written)
        self.columns = {}
        self.places = QtWidgets.QComboBox()
        for text, places in (("None", None), ("Latitude and longitude", "geographic"),
                             ("Easting and northing, in metres", "metres")):
            self.places.addItem(tr(text), places)
        for key, name in _NAMES.items():
            if key == "latitude":
                self.form.addRow(tr("Coordinates"), self.places)
            self.columns[key] = QtWidgets.QComboBox()
            self.form.addRow(tr(name), self.columns[key])
        self.sector = QtWidgets.QComboBox()
        self.sector.setToolTip(tr("Letters (N, S, E, W) and signs in the file come first"))
        for text, sector in _SECTORS:
            self.sector.addItem(tr(text), sector)
        self.form.addRow(tr("Without a letter or a sign"), self.sector)
        self.system = QtWidgets.QLineEdit(placeholderText="UTM 23K")
        self.form.addRow(tr("System and zone"), self.system)
        self.decimal = QtWidgets.QComboBox()
        for text, decimal in (("Automatic", None), ("Point (345.5)", "."),
                              ("Comma (345,5)", ",")):
            self.decimal.addItem(tr(text), decimal)
        self.form.addRow(tr("Decimal mark of the metres"), self.decimal)
        self.right_hand = QtWidgets.QCheckBox(tr("Right-hand rule: the plane dips to the right"))
        self.form.addRow("", self.right_hand)
        self.unit = QtWidgets.QComboBox()
        self.unit.addItem(tr("Degrees"), "deg")
        self.unit.addItem(tr("Gon (400 in a full circle)"), "gon")
        self.form.addRow(tr("Angles"), self.unit)
        self.declination = DeclinationBox()
        self.form.addRow(tr("Magnetic declination"), self.declination)
        self.skip = QtWidgets.QCheckBox(tr("Leave out rows with invalid values"))
        self.form.addRow("", self.skip)
        self.together = QtWidgets.QCheckBox(tr(
            "Open the other {} files in the same way").format(len(self.others)), checked=True)
        self.together.setToolTip(tr(
            "Boundaries of the same section, with the same origin and scale"))
        self.form.addRow("", self.together)

        self.message = QtWidgets.QLabel(wordWrap=True)
        self.message.setTextInteractionFlags(
            QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.message)
        kinds = QtWidgets.QDialogButtonBox.StandardButton
        buttons = QtWidgets.QDialogButtonBox(kinds.Open | kinds.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.names = []
        self.sheet.currentIndexChanged.connect(self._read_names)
        self.header.valueChanged.connect(self._read_names)
        self.kind.currentIndexChanged.connect(self._show_forms)
        self.written.currentIndexChanged.connect(self._show_columns)
        self.columns["side"].currentIndexChanged.connect(self._show_right_hand)
        self.places.currentIndexChanged.connect(self._show_columns)
        self._read_names()

    def _source(self):
        return {"sheet": self.sheet.currentIndex() if self._excel or self._gis else 0,
                "header": self.header.value() or None}

    def _read_names(self):
        """Read the file again, after another sheet or row of names."""
        self.message.clear()
        self.preview.clear()
        try:
            names, body, _ = _read(self.path, rows=None, **self._source())
            if self._gis:
                layer = read_layer(self.path, self.sheet.currentIndex())
                self.system.setText(layer.datum or (
                    "" if layer.system in (None, GEOGRAPHIC) else layer.system))
                self.system.setReadOnly(layer.system is not None)
        except (ValueError, OSError) as error:
            names, body = [], {}
            self.message.setText(str(error))
        self.names = names
        self._read_declination(body)
        shown = list(body.items())[:50]
        self.preview.setColumnCount(len(names))
        self.preview.setRowCount(len(shown))
        titles = [f"{_letters(i)}: {name}" if name else _letters(i)
                  for i, name in enumerate(names)]
        self.preview.setHorizontalHeaderLabels(titles)
        self.preview.setVerticalHeaderLabels([str(row) for row, _ in shown])
        for i, (_, cells) in enumerate(shown):
            for j, cell in enumerate(cells):
                self.preview.setItem(i, j, QtWidgets.QTableWidgetItem(cell or ""))
        for key, box in self.columns.items():
            box.blockSignals(True)
            box.clear()
            box.addItem(tr("(none)") if key in _OPTIONAL else tr("(choose)"), None)
            for i, title in enumerate(titles):
                box.addItem(title, i)
            box.blockSignals(False)
        kind, form = guess(names)
        self.kind.setCurrentIndex(self.kind.findData(kind))
        self._show_forms()
        self.written.setCurrentIndex(form)

    def _read_declination(self, body):
        """Correction that the file already has, from the column written by the window."""
        was_applied, self.applied = getattr(self, "applied", None), None
        column = next((i for i, name in enumerate(self.names)
                       if name and _simplify(name) == _simplify(DECLINATION)), None)
        if column is not None:
            try:
                values = {parse_number(row[column]) if row[column] else 0.0
                          for row in body.values()}
                if len(values) > 1:
                    raise ValueError
                self.applied = values.pop() if values else 0.0
            except ValueError:
                self.message.setText(tr(
                    "The column {} should have the same number in every row. It was not used: "
                    "check if the azimuths were already corrected.").format(self.names[column]))
        self.declination.setEnabled(self.applied is None)
        if self.applied is not None or was_applied is not None:
            self.declination.show_value(self.applied or 0.0)
        if self.applied:
            self.message.setText(tr(
                "The azimuths in this file were already corrected for {}, and will not be "
                "corrected again.").format(declination_text(self.applied)))

    def _show_forms(self):
        self.written.blockSignals(True)
        self.written.clear()
        for text, keys in FORMS[self.kind.currentData()]:
            self.written.addItem(tr(text), keys)
        self.written.blockSignals(False)
        places, columns = _known_places(self.names)
        self.places.setCurrentIndex(self.places.findData(places))
        found = {**_known_columns(self.names, self.kind.currentData()), **columns}
        for key, box in self.columns.items():
            box.setCurrentIndex(box.findData(found[key]) if key in found else 0)
        self._show_columns()

    def _show_columns(self):
        located = self.kind.currentData() in _LOCATED
        places = self.places.currentData() if located else None
        keys = (*(self.written.currentData() or ()), *_PLACES[places])
        self.form.setRowVisible(self.places, located)
        self.form.setRowVisible(self.sector, places == "geographic" and not self._gis)
        self.form.setRowVisible(self.system, places == "metres" or bool(
            places and self._gis and self.system.text()))
        self.form.setRowVisible(self.decimal, places == "metres" and not self._gis)
        for key, box in self.columns.items():
            self.form.setRowVisible(box, key in keys)
        self.form.setRowVisible(
            self.together, bool(self.others) and self.kind.currentData() == "boundary")
        for widget in (self.unit, self.declination):  # only with azimuths
            self.form.setRowVisible(widget, self.kind.currentData() not in _PLAIN)
        self._show_right_hand()

    def _show_right_hand(self):
        self.form.setRowVisible(
            self.right_hand, self.kind.currentData() in ("planes", "faults")
            and "strike" in (self.written.currentData() or ())
            and self.columns["side"].currentData() is None)

    def _column(self, index):
        """Name or letter that read_planes understands as this column."""
        for name in (self.names[index], _letters(index)):
            try:
                if name and _locate(self.names, name) == index:
                    return name
            except ValueError:
                pass
        raise ValueError(f"column {_letters(index)} cannot be identified: give it another name")

    @property
    def paths(self):
        """The files that this dialog opens."""
        together = self.kind.currentData() == "boundary" and self.together.isChecked()
        return [self.path, *(self.others if together else ())]

    def load(self):
        """The data sets, read with the choices of the dialog."""
        kind, columns = self.kind.currentData(), {}
        places = self.places.currentData() if kind in _LOCATED else None
        if kind == "stations" and places is None:
            raise ValueError("choose the type of the coordinates")
        for key in (*self.written.currentData(), *_PLACES[places]):
            index = self.columns[key].currentData()
            if index is not None:
                columns[key] = self._column(index)
            elif key not in _OPTIONAL:
                raise ValueError(f"choose the column for {_NAMES[key].lower()}")
        options = {"columns": columns, **self._source(),
                   "on_error": "skip" if self.skip.isChecked() else "raise"}
        if self.kind.currentData() not in _PLAIN:
            options["unit"] = self.unit.currentData()
        if self.right_hand.isVisibleTo(self):
            options["right_hand_rule"] = self.right_hand.isChecked()
        if places and self._gis:
            if places == "metres" and not self.system.text().strip():
                raise ValueError("write the system and its zone, such as UTM 23K")
            if places == "metres":
                options.update(system=self.system.text().strip())
        elif places == "geographic":
            options.update(system=GEOGRAPHIC, sector=self.sector.currentData())
        elif places == "metres":
            options.update(system=self.system.text().strip(), decimal=self.decimal.currentData())
            if options["system"].lower() in ("", GEOGRAPHIC):
                raise ValueError("write the system and its zone, such as UTM 23K")
        declination = 0.0 if kind in _PLAIN else self.declination.value()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            if kind == "boundary" and (len(self.paths) > 1 or "boundary" in columns):
                sets = read_section(self.paths, **options)
            elif places is None:
                sets = [read_data(self.path, kind, **options)]
            else:
                sets = read_located(self.path, kind, **options)
        for item in sets:
            if self._gis and self.sheet.count() > 1:
                item.name = item.name.replace(self.path.stem, self.sheet.currentText(), 1)
            if self.applied is not None and kind not in _PLAIN:
                item.declination = self.applied
            elif declination:
                item.set_declination(declination)
        result = sets[0]
        self.notes = [str(warning.message) for warning in caught]
        if result.kind == "faults" and "sense" not in columns and (result.values[:, 4] > 0).all():
            self.notes.append(tr(
                "No column for the movement was chosen, and no plunge is negative: all the "
                "faults were read as reverse. In Fabric8, a negative plunge is a normal fault."))
        return sets

    def accept(self):
        try:
            self.result_sets = self.load()
        except (ValueError, OSError) as error:
            self.message.setText(str(error))
        else:
            super().accept()
