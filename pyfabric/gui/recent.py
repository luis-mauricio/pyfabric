"""Menu with the last files opened or saved, and the folder of the last one saved."""

import json
from pathlib import Path

from PySide6 import QtCore

from . import settings
from .texts import tr

#: Number of files in the menu.
MOST = 10


def in_last_folder(name):
    """The name in the folder of the last saved file, to suggest it when saving."""
    folder = settings.store().value("save_folder")
    return str(Path(folder) / name) if folder and Path(folder).is_dir() else name


def keep_folder(path):
    """Remember the folder of a file that was just saved."""
    settings.store().setValue("save_folder", str(Path(path).resolve().parent))


class RecentFiles(QtCore.QObject):
    wanted = QtCore.Signal(str)

    def __init__(self, menu):
        super().__init__(menu)
        self.menu = menu
        self._show()

    def paths(self):
        try:
            found = json.loads(settings.store().value("recent_files", "[]"))
            return [path for path in found if isinstance(path, str)][:MOST]
        except (TypeError, ValueError):
            return []

    def folder(self):
        """Folder of the last file, or nothing if it is not there any more."""
        last = next(iter(self.paths()), None)
        return str(Path(last).parent) if last and Path(last).parent.is_dir() else ""

    def _keep(self, paths):
        settings.store().setValue("recent_files", json.dumps(paths[:MOST]))
        self._show()

    def add(self, path):
        path = str(Path(path).resolve())
        self._keep([path, *(one for one in self.paths() if one != path)])

    def forget(self, path):
        self._keep([one for one in self.paths() if one != str(path)])

    def _show(self):
        self.menu.clear()
        paths = self.paths()
        for path in paths:
            text = f"{Path(path).name}  ({Path(path).parent.name})".replace("&", "&&")
            action = self.menu.addAction(text)
            action.setToolTip(path)
            action.triggered.connect(lambda _=False, path=path: self.wanted.emit(path))
        self.menu.setToolTipsVisible(True)
        self.menu.setEnabled(bool(paths))
        if paths:
            self.menu.addSeparator()
            self.menu.addAction(tr("Clear the list")).triggered.connect(
                lambda _=False: self._keep([]))
