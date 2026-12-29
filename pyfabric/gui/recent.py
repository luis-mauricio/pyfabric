"""Menu with the last files opened or saved."""

import json
from pathlib import Path

from PySide6 import QtCore

from . import settings
from .texts import tr

#: Number of files in the menu.
MOST = 10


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
