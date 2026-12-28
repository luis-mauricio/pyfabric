"""Pointer and magnifier to click with precision on a picture."""

import numpy as np
from matplotlib.backend_tools import Cursors
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.colors import to_hex
from PySide6 import QtCore, QtGui, QtWidgets

_ARM, _GAP = 14, 4  # of the cross, in pixels of the screen


def _draw_cross(painter, x, y, arm=_ARM, gap=_GAP):
    """A thin black cross with white edges and nothing in the middle."""
    lines = [QtCore.QLineF(x + a * gap, y + b * gap, x + a * arm, y + b * arm)
             for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for color, width in (("white", 3), ("black", 1)):
        pen = QtGui.QPen(QtGui.QColor(color), width)
        pen.setCapStyle(QtCore.Qt.PenCapStyle.FlatCap)
        painter.setPen(pen)
        painter.drawLines(lines)


def cross_cursor(ratio=1.0):
    """The pointer. `ratio` is the number of pixels of the screen for each logical pixel."""
    size = 2 * _ARM + 1
    pixmap = QtGui.QPixmap(round(size * ratio), round(size * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    _draw_cross(painter, size / 2, size / 2)
    painter.end()
    return QtGui.QCursor(pixmap, _ARM, _ARM)


class PictureCanvas(FigureCanvasQTAgg):
    """Canvas with a cross as the pointer over the picture."""

    aiming = False

    def mouseEventCoords(self, pos=None):
        """Middle of the pixel under the pointer. Matplotlib gives its upper left corner."""
        x, y = super().mouseEventCoords(pos)
        return x + 0.5 * self.device_pixel_ratio, y - 0.5 * self.device_pixel_ratio

    def set_cursor(self, cursor):
        if cursor == Cursors.WAIT:  # it would blink after each click
            return
        if cursor == Cursors.POINTER and self.aiming:
            self.setCursor(cross_cursor(self.device_pixel_ratio))
        else:
            super().set_cursor(cursor)

    def aim(self, on, busy=False):
        """busy: the zoom or the pan is on, and has its own pointer."""
        if on != self.aiming:
            self.aiming = on
            if not busy:
                self.set_cursor(Cursors.POINTER)


class Magnifier(QtWidgets.QWidget):
    """The picture and the marks around the pointer, in a corner of the canvas."""

    SIZE, TIMES = 168, 4

    def __init__(self, canvas):
        super().__init__(canvas)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.canvas = canvas
        self.ax, self.view, self.picture, self.place = None, None, None, (0, 0)
        self.hide()

    def set_picture(self, ax, image):
        """image: what imshow returned."""
        pixels = np.ascontiguousarray(image.to_rgba(image.get_array(), bytes=True))
        rows, columns = pixels.shape[:2]
        self.picture = QtGui.QImage(  # a copy, because the array is not kept
            pixels.data, columns, rows, 4 * columns, QtGui.QImage.Format.Format_RGBA8888).copy()
        self.ax = ax

    def follow(self, x, y, view):
        """Show the place of the pointer, in pixels of the figure.

        view: from the pixels of the picture to the axes.
        """
        self.place, self.view = (x, y), view
        ratio, margin = self.canvas.device_pixel_ratio, 6
        pointer = QtCore.QPointF(x / ratio, self.canvas.height() - y / ratio)
        left = QtCore.QRect(margin, margin, self.SIZE, self.SIZE)
        right = left.translated(self.canvas.width() - self.SIZE - 2 * margin, 0)
        here = right if self.isVisible() and self.x() > margin else left
        other = left if here is right else right
        near = here.adjusted(-30, -30, 30, 30)
        if near.contains(pointer.toPoint()):  # never over the place to be clicked
            here = other
        self.move(here.topLeft())
        self.show()
        self.update()

    def _to_here(self, points):
        """From pixels of the figure to this widget."""
        scale = self.TIMES / self.canvas.device_pixel_ratio
        return (np.asarray(points) - self.place) * (scale, -scale) + self.SIZE / 2

    def paintEvent(self, _):
        if self.ax is None:
            return
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor("white"))
        painter.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        # The middle of the first pixel of the picture is at 0, 0.
        origin, right, down = self._to_here((self.view + self.ax.transData).transform(
            [(-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5)]))
        painter.setTransform(QtGui.QTransform(*(right - origin), *(down - origin), *origin))
        painter.drawImage(0, 0, self.picture)
        painter.resetTransform()
        for line in self.ax.lines:
            self._draw_line(painter, line)
        _draw_cross(painter, self.SIZE / 2, self.SIZE / 2, arm=self.SIZE / 2, gap=6)
        painter.setPen(QtGui.QPen(QtGui.QColor("#666666"), 2))
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawRect(self.rect().adjusted(1, 1, -1, -1))
        painter.end()

    def _draw_line(self, painter, line):
        points = self._to_here(self.ax.transData.transform(line.get_xydata()))
        points = [QtCore.QPointF(x, y) for x, y in points]
        pen = QtGui.QPen(QtGui.QColor(to_hex(line.get_color())), 1.5)
        if line.get_linestyle() == "--":
            pen.setStyle(QtCore.Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        if line.get_linestyle() != "None":
            painter.drawPolyline(points)
        if line.get_marker() not in ("", "None", None):
            for point in points:
                painter.drawEllipse(point, 5, 5)
