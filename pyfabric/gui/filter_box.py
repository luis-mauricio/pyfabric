"""Choice of the rows of a data set by the texts of another column, such as the lithology."""

from PySide6 import QtCore, QtWidgets

from .data import BLANK
from .texts import tr


class FilterBox(QtWidgets.QWidget):
    """A list of columns and, below, the texts of the chosen one with check marks."""

    changed = QtCore.Signal(object, object)  #: name of the column, or None, and its texts
    separate_wanted = QtCore.Signal(str)

    def __init__(self):
        super().__init__()
        self.column = QtWidgets.QComboBox()
        self.values = QtWidgets.QListWidget(maximumHeight=110)
        self.all, self.none = (QtWidgets.QPushButton(tr(text)) for text in ("All", "None"))
        self.separate = QtWidgets.QPushButton(tr("Separate"))
        self.separate.setToolTip(tr("Make a data set for each checked value"))
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel(tr("Filter")))
        row.addWidget(self.column, 1)
        buttons = QtWidgets.QHBoxLayout()
        for button in (self.all, self.none, self.separate):
            buttons.addWidget(button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        layout.addWidget(self.values)
        layout.addLayout(buttons)
        self.column.currentIndexChanged.connect(lambda _: self._choose_column())
        self.values.itemChanged.connect(lambda _: self._emit())
        self.all.clicked.connect(lambda _=False: self._check(True))
        self.none.clicked.connect(lambda _=False: self._check(False))
        self.separate.clicked.connect(
            lambda _=False: self.separate_wanted.emit(self.column.currentData()))
        self._shown = self._listed = None
        self.show_set(None)

    def show_set(self, item):
        """Show the columns and the filter of a data set."""
        self.setVisible(item is not None and bool(item.extra_names))
        name, chosen = (None, ()) if item is None or item.filter is None else item.filter
        columns = [] if item is None else list(zip(item.extra_names, item.extra_titles))
        choices = {} if name is None else item.choices(name)
        for widget in (self.column, self.values):
            widget.blockSignals(True)
        # The lists are made again only if they changed: this can be called by one of them.
        if self._shown != columns:
            self._shown = columns
            self.column.clear()
            self.column.addItem(tr("All the rows"), None)
            for one, title in columns:
                self.column.addItem(title, one)
        self.column.setCurrentIndex(self.column.findData(name) if name is not None else 0)
        if self._listed != list(choices.items()):
            self._listed = list(choices.items())
            self.values.clear()
            for text, count in choices.items():
                entry = QtWidgets.QListWidgetItem(f"{text or tr(BLANK)} ({count})")
                entry.setData(QtCore.Qt.ItemDataRole.UserRole, text)
                self.values.addItem(entry)
        state = QtCore.Qt.CheckState
        for entry in self._entries():
            on = entry.data(QtCore.Qt.ItemDataRole.UserRole) in chosen
            entry.setCheckState(state.Checked if on else state.Unchecked)
        for widget in (self.column, self.values):
            widget.blockSignals(False)
        for widget in (self.values, self.all, self.none, self.separate):
            widget.setVisible(name is not None)
        self.separate.setEnabled(bool(chosen))

    def _choose_column(self):
        self.changed.emit(self.column.currentData(), None)  # all the texts

    def _entries(self):
        return [self.values.item(i) for i in range(self.values.count())]

    def _emit(self):
        self.changed.emit(self.column.currentData(), [
            entry.data(QtCore.Qt.ItemDataRole.UserRole) for entry in self._entries()
            if entry.checkState() == QtCore.Qt.CheckState.Checked])

    def _check(self, on):
        self.values.blockSignals(True)
        for entry in self._entries():
            entry.setCheckState(
                QtCore.Qt.CheckState.Checked if on else QtCore.Qt.CheckState.Unchecked)
        self.values.blockSignals(False)
        self._emit()
