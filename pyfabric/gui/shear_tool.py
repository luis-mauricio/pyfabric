"""Small window of the shear box: draw objects, or open a picture, and deform them."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PySide6 import QtCore, QtWidgets

from .aim import PictureCanvas
from .figure import new_figure
from .picture_tool import PICTURES
from .recent import in_last_folder, keep_folder
from .shear_box import SHAPES, ShearBox, Step, describe, shape
from .texts import tr
from .tools import DecimalBox, Tool

_COLOR = "#0072B2"


class ShearTool(Tool):
    """Simple shear and flattening, one after the other. `start` is what is deformed."""

    def __init__(self, window):
        super().__init__(window, "Shear box")
        self.resize(1000, 640)
        self.setWindowFlag(QtCore.Qt.WindowType.WindowMaximizeButtonHint)
        self.start, self._past = ShearBox(), []  # boxes and steps before this one
        self.result, self._from, self._preview = self.start, None, None

        self.open_button = self._button("Open picture...", self.choose_picture)
        self.shape = QtWidgets.QComboBox()
        for kind, name in SHAPES.items():
            self.shape.addItem(tr(name), kind)
        self.undo_button = self._button("Undo last object", self.undo)
        self.clear_button = self._button("Clear all", self.clear)
        self.clear_button.setToolTip(tr("Remove the objects, the picture and the deformation"))
        top = QtWidgets.QHBoxLayout()
        top.addWidget(self.open_button)
        top.addWidget(QtWidgets.QLabel(tr("Draw")))
        top.addWidget(self.shape)
        top.addWidget(self.undo_button)
        top.addWidget(self.clear_button)
        top.addStretch(1)

        self.help = QtWidgets.QLabel(wordWrap=True)
        self.help.setStyleSheet("font-weight: bold")
        self.help.setText(tr(
            "Drag the mouse in the box on the left to draw. The right side shows the result"))
        self.figure = new_figure()
        self.canvas = PictureCanvas(self.figure)
        self.grid = self.figure.add_gridspec(1, 2)
        self.axes = [self.figure.add_subplot(part) for part in self.grid]
        for name, function in (("button_press_event", self._pressed),
                               ("motion_notify_event", self._moved),
                               ("button_release_event", self._released)):
            self.canvas.mpl_connect(name, function)

        form = QtWidgets.QFormLayout()
        self.angle = self._control(form, "Shear angle (°)", -75, 75, 0, tr(
            "Positive moves the top to the right"))
        self.factor = self._control(form, "Growth of the shear to the top", 1, 50, 1, tr(
            "1: the same shear at every height. Above 1, straight lines become curves"))
        self.percent = self._control(form, "Height after flattening (%)", 10, 100, 100, tr(
            "100: no flattening. The area does not change"))
        self.order = QtWidgets.QComboBox()
        self.order.addItem(tr("Shear, then flattening"), True)
        self.order.addItem(tr("Flattening, then shear"), False)
        self.order.currentIndexChanged.connect(lambda _: self.deform())
        form.addRow(tr("Order"), self.order)

        self.next_button = self._button("Continue from the result", self.advance)
        self.next_button.setToolTip(tr("The result goes to the left, for another deformation"))
        self.back_button = self._button("Back to the previous step", self.go_back)
        self.save_button = self._button("Save figure...", self.choose_figure_file)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.next_button)
        buttons.addWidget(self.back_button)
        buttons.addStretch(1)
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.close_button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.help)
        layout.addWidget(self.canvas, 1)
        layout.addLayout(form)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        self._choose_default()
        self.deform()

    def _button(self, text, function):
        button = QtWidgets.QPushButton(tr(text))
        button.clicked.connect(lambda _=False: function())
        return button

    def _control(self, form, text, low, high, value, explanation):
        """A number and a slider that follow each other."""
        box = DecimalBox(minimum=low, maximum=high, decimals=1, singleStep=1, value=value)
        box.setKeyboardTracking(False)
        slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal, minimum=low, maximum=high,
                                   value=value)

        def follow(number):
            slider.blockSignals(True)
            slider.setValue(round(number))
            slider.blockSignals(False)
            self.deform()

        slider.valueChanged.connect(box.setValue)
        box.valueChanged.connect(follow)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(box)
        row.addWidget(slider, 1)
        for widget in (box, slider):
            widget.setToolTip(explanation)
        form.addRow(tr(text), row)
        return box

    @property
    def step(self):
        return Step(self.angle.value(), self.factor.value(), self.percent.value(),
                    self.order.currentData())

    def _set_step(self, step):
        for box, value in ((self.angle, step.angle), (self.factor, step.factor),
                           (self.percent, step.percent)):
            box.setValue(value)
        self.order.setCurrentIndex(0 if step.shear_first else 1)

    # Picture and objects

    def choose_picture(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("Open picture"), "", f"{tr('Pictures')} {PICTURES}")
        if path:
            self.open_picture(path)

    def open_picture(self, path):
        """Start again with a picture in the box."""
        try:
            box = ShearBox.of_picture(plt.imread(path))
        except Exception as error:  # damaged files give many kinds of errors
            self.message.setText(f"{Path(path).name}: {error}")
            return
        self.start, self._past = box, []
        self._set_step(Step())
        self.deform()

    def _place(self, event):
        """Point of the box, also when the mouse is already outside it."""
        if event.inaxes is self.axes[0]:
            return self.start.inside(event.xdata, event.ydata)
        x, y = self.axes[0].transData.inverted().transform((event.x, event.y))
        return self.start.inside(x, y)

    def _pressed(self, event):
        if event.button == 1 and event.inaxes is self.axes[0]:
            self._from = self._place(event)

    def _moved(self, event):
        self.canvas.aim(event.inaxes is self.axes[0] or self._from is not None)
        if self._from is None:
            return
        points = shape(self.shape.currentData(), self._from, self._place(event))
        if self._preview is None:
            self._preview, = self.axes[0].plot([], [], color=_COLOR, scalex=False, scaley=False)
        self._preview.set_data(*points.T)
        self.canvas.draw_idle()

    def _released(self, event):
        if event.button != 1 or self._from is None:
            return
        points = shape(self.shape.currentData(), self._from, self._place(event))
        self._from = None
        if np.ptp(points, axis=0).max() >= self.start.height / 100:  # more than a click
            self.start.objects.append(points)
        self.deform()

    def undo(self):
        if self.start.objects:
            self.start.objects.pop()
            self.deform()

    def clear(self):
        self.start, self._past = ShearBox(), []
        self._set_step(Step())
        self.deform()

    # Deformation

    def deform(self):
        """Show the result. It follows every change of the controls."""
        if not hasattr(self, "back_button"):  # still building the window
            return
        try:
            self.result = self.start.deformed(self.step)
            text = describe([step.matrix for _, step in self._past] + [self.step.matrix])
            gamma = np.tan(np.radians(self.step.angle))
            shear = tr("Shear strain γ = {:.2f}" if self.step.factor == 1
                       else "Shear strain γ = {:.2f} at the bottom").format(gamma)
            self.message.setText(f"{shear}. {text}")
        except ValueError as error:
            self.result = None
            self.message.setText(str(error))
        for ax, box, title in zip(self.axes, (self.start, self.result), (
                tr("Before") if self._past else tr("Original"), tr("Deformed"))):
            self._draw(ax, box, title)
        self._same_scale()
        self._preview = None
        self.undo_button.setEnabled(bool(self.start.objects))
        self.next_button.setEnabled(self.result is not None and self.result is not self.start)
        self.back_button.setEnabled(bool(self._past))
        self.canvas.draw_idle()

    @staticmethod
    def _draw(ax, box, title):
        ax.clear()
        ax.set_title(title, fontsize=10)
        ax.set_axis_off()
        if box is None:
            return
        if box.picture is not None:
            ax.imshow(box.picture, extent=box.extent, cmap="gray", interpolation="antialiased")
        ax.plot(*box.frame.T, color="0.4", linewidth=1)
        for points in box.objects:
            closed = np.allclose(points[0], points[-1])
            if closed and box.picture is None:
                ax.fill(*points.T, color=_COLOR, alpha=0.2, linewidth=0)
            ax.plot(*points.T, color=_COLOR, linewidth=1.5)

    def _same_scale(self):
        """The same scale on both sides, so that the sizes can be compared."""
        boxes = [box for box in (self.start, self.result) if box is not None]
        top = 1.04 * max(box.height for box in boxes)
        widths = []
        for ax, box in zip(self.axes, boxes):
            left, right = box.frame[:, 0].min(), box.frame[:, 0].max()
            edge = 0.02 * (right - left)
            widths.append(right - left + 2 * edge)
            ax.set(xlim=(left - edge, right + edge), ylim=(top - 1.02 * top, top),
                   aspect="equal", anchor="S")
        self.grid.set_width_ratios((widths * 2)[:2])

    def advance(self):
        """Use the result as the start of another deformation."""
        self._past.append((self.start, self.step))
        self.start = self.result
        self._set_step(Step())
        self.deform()

    def go_back(self):
        self.start, step = self._past.pop()
        self._set_step(step)
        self.deform()

    def choose_figure_file(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("Save figure"), in_last_folder("shear_box.png"),
            "PNG (*.png);;SVG (*.svg);;PDF (*.pdf)")
        if path:
            self.save_figure(path)

    def save_figure(self, path):
        try:
            self.figure.savefig(path, dpi=300, bbox_inches="tight")
        except (ValueError, OSError) as error:
            self.message.setText(str(error))
        else:
            keep_folder(path)
            self.message.setText(tr("Saved: {}").format(path))
        self.canvas.draw_idle()
