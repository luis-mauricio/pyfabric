"""Preferences of the user in this computer, and the window to change them."""

from PySide6 import QtCore, QtWidgets

from .texts import tr
from .tools import Tool

_Scheme = QtCore.Qt.ColorScheme
#: Name, value that is saved and colours of Qt. The first one is the usual.
APPEARANCES = [("Follow the system", "system", _Scheme.Unknown),
               ("Light mode", "light", _Scheme.Light), ("Dark mode", "dark", _Scheme.Dark)]

#: Name and value that is saved of the windows to choose files. The first one is the usual.
FILE_WINDOWS = [("Of the system", "system"), ("Of PyFabric", "own")]


def store():
    return QtCore.QSettings("PyFabric", "PyFabric")


def appearance():
    """"system", "light" or "dark"."""
    value = store().value("appearance")
    return value if value in [one for _, one, _ in APPEARANCES] else "system"


def use_appearance(app):
    """Show the windows with the chosen colours, also those that are already open."""
    scheme = next(scheme for _, value, scheme in APPEARANCES if value == appearance())
    hints = app.styleHints()
    hints.setColorScheme(scheme)
    # The usual style of Windows 10 has no dark colours.
    if app.style().name().lower() == "windowsvista" and _Scheme.Dark in (
            scheme, hints.colorScheme()):
        app.setStyle("Fusion")


def file_window():
    """"system" or "own"."""
    return "own" if store().value("file_window") == "own" else "system"


def use_file_window():
    """Use the chosen window to open and save files. The one of macOS froze in a folder."""
    QtCore.QCoreApplication.setAttribute(
        QtCore.Qt.ApplicationAttribute.AA_DontUseNativeDialogs, file_window() == "own")


class SettingsWindow(Tool):
    def __init__(self, window):
        super().__init__(window, "Settings")
        self.appearance = QtWidgets.QComboBox()
        for name, value, _ in APPEARANCES:
            self.appearance.addItem(tr(name), value)
        self.appearance.setCurrentIndex(self.appearance.findData(appearance()))
        self.appearance.currentIndexChanged.connect(lambda _: self._change_appearance())
        self.file_window = QtWidgets.QComboBox()
        for name, value in FILE_WINDOWS:
            self.file_window.addItem(tr(name), value)
        self.file_window.setCurrentIndex(self.file_window.findData(file_window()))
        self.file_window.setToolTip(tr(
            "Window to open and save files. Choose the one of PyFabric\n"
            "if the one of the system stops answering"))
        self.file_window.currentIndexChanged.connect(lambda _: self._change_file_window())
        self.message.setText(tr("The diagrams are always white, as in the saved figures."))
        form = QtWidgets.QFormLayout(self)
        form.addRow(tr("Appearance"), self.appearance)
        form.addRow(tr("Window for files"), self.file_window)
        form.addRow(self.message)
        form.addRow(self.close_button)
        self._choose_default(self.close_button)

    def _change_appearance(self):
        store().setValue("appearance", self.appearance.currentData())
        use_appearance(QtWidgets.QApplication.instance())

    def _change_file_window(self):
        store().setValue("file_window", self.file_window.currentData())
        use_file_window()
