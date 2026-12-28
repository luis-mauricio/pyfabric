"""Dialog that shows a file and asks which columns to read."""

import warnings
from pathlib import Path

import pandas as pd
from PySide6 import QtCore, QtWidgets

from ..orientation import Line, Plane
from ..tables import _find_columns, _letters, _locate, _read
from .data import FOLD_KINDS, STRAIN_KINDS, read_data
from .texts import tr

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
    "boundary": [("Points along one side of a folded layer", ("x", "y"))],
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
    "x": "x", "y": "y", "thickness": "Thickness",
    "object": "Object", "radius": "Radius", "ratio": "Axial ratio", "phi": "Angle of the long axis",
    "phi_1": "Angle of line 1", "phi_2": "Angle of line 2",
    "long": "Long axis", "middle": "Middle axis", "short": "Short axis",
    "e1": "e1 (%)", "e2": "e2 (%)", "e3": "e3 (%)", "strain": "Strain (extension or shortening)",
}
#: Kinds without a choice of the unit of the angles.
_PLAIN = tuple(kind for kind in (*FOLD_KINDS, *STRAIN_KINDS) if kind != "veins")
_OPTIONAL = ("side", "sense", "vergence")
_KEYS = {"planes": (Plane,), "lines": (Line,), "directions": ("azimuth", "length"),
         "faults": (Plane, "striation"), "boundary": ("x", "y"), "thicknesses": ("layer",),
         "folds": (*((axis, i) for i in "123" for axis in "xy"), "vergence"),
         "ellipses": ("ratio", "phi"), "centres": ("x", "y", "radius"),
         "outlines": ("object", "x", "y"), "line pairs": (("phi", "1"), ("phi", "2")),
         "ellipsoids": ("ellipsoid",), "veins": (Line, "strain")}
#: These have columns of other kinds too, and are tried first.
_FIRST = (("faults", 0), ("outlines", 0), ("centres", 1), ("ellipsoids", 0), ("veins", 0))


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
    """After it is accepted, `result_set` has the data and `notes` the warnings."""

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.path, self.result_set, self.notes = Path(path), None, []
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
        self.header = QtWidgets.QSpinBox(minimum=0 if self._excel else 1, maximum=9999, value=1)
        if self._excel:
            self.header.setSpecialValueText(tr("no names"))
        form.addRow(tr("Row with the column names"), self.header)

        self.preview = QtWidgets.QTableWidget()
        self.preview.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.preview, 1)

        self.form = QtWidgets.QFormLayout()
        layout.addLayout(self.form)
        self.kind = QtWidgets.QComboBox()
        for kind in FORMS:
            self.kind.addItem(tr(kind.capitalize()), kind)
        self.form.addRow(tr("The file has"), self.kind)
        self.written = QtWidgets.QComboBox()
        self.form.addRow(tr("Written as"), self.written)
        self.columns = {}
        for key, name in _NAMES.items():
            self.columns[key] = QtWidgets.QComboBox()
            self.form.addRow(tr(name), self.columns[key])
        self.right_hand = QtWidgets.QCheckBox(tr("Right-hand rule: the plane dips to the right"))
        self.form.addRow("", self.right_hand)
        self.unit = QtWidgets.QComboBox()
        self.unit.addItem(tr("Degrees"), "deg")
        self.unit.addItem(tr("Gon (400 in a full circle)"), "gon")
        self.form.addRow(tr("Angles"), self.unit)
        self.skip = QtWidgets.QCheckBox(tr("Leave out rows with invalid values"))
        self.form.addRow("", self.skip)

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
        self._read_names()

    def _source(self):
        return {"sheet": self.sheet.currentIndex() if self._excel else 0,
                "header": self.header.value() or None}

    def _read_names(self):
        """Read the file again, after another sheet or row of names."""
        self.message.clear()
        self.preview.clear()
        try:
            names, body, _ = _read(self.path, rows=None, **self._source())
        except (ValueError, OSError) as error:
            names, body = [], {}
            self.message.setText(str(error))
        self.names = names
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

    def _show_forms(self):
        self.written.blockSignals(True)
        self.written.clear()
        for text, keys in FORMS[self.kind.currentData()]:
            self.written.addItem(tr(text), keys)
        self.written.blockSignals(False)
        found = _known_columns(self.names, self.kind.currentData())
        for key, box in self.columns.items():
            box.setCurrentIndex(box.findData(found[key]) if key in found else 0)
        self._show_columns()

    def _show_columns(self):
        keys = self.written.currentData() or ()
        for key, box in self.columns.items():
            self.form.setRowVisible(box, key in keys)
        self.form.setRowVisible(self.unit, self.kind.currentData() not in _PLAIN)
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

    def load(self):
        """The data set, read with the choices of the dialog."""
        columns = {}
        for key in self.written.currentData():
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
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = read_data(self.path, self.kind.currentData(), **options)
        self.notes = [str(warning.message) for warning in caught]
        if result.kind == "faults" and "sense" not in columns and (result.values[:, 4] > 0).all():
            self.notes.append(tr(
                "No column for the movement was chosen, and no plunge is negative: all the "
                "faults were read as reverse. In Fabric8, a negative plunge is a normal fault."))
        return result

    def accept(self):
        try:
            self.result_set = self.load()
        except (ValueError, OSError) as error:
            self.message.setText(str(error))
        else:
            super().accept()
