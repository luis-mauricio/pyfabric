"""Small window to click strained objects on a picture."""

import numpy as np
from PySide6 import QtCore, QtWidgets

from .fold_plots import level_angle
from .picture_tool import Picture
from .strain_plots import CLICKS, clicked_ellipse, crossing_axis, picture_rows
from .texts import tr

_COLOR, _SECOND = "#D55E00", "#0072B2"
_HELP = {
    "level": ("Horizontal line, 1 of 2: click its first point",
              "Horizontal line, 2 of 2: click its second point"),
    "ellipse": ("click one end of an axis", "click the other end of this axis",
                "click one end of the other axis, near the dashed line",
                "click the other end of this axis"),
    "centre": ("click its centre",),
    "circle": ("click its centre", "click the point of its edge nearest to the centre"),
    "pair": ("click one end of the first line", "click the other end of the first line",
             "click one end of the second line, which was perpendicular to the first",
             "click the other end of the second line"),
}
#: Distance to the first corner that closes an outline, in pixels of the screen.
_CLOSE = 6


class StrainPicture(Picture):
    """Clicks on a picture become ellipses, centres, outlines or pairs of lines."""

    TITLE = "Strain on a picture"
    TARGETS = {
        "level": ("Horizontal or reference line (optional)", 2, "#009E73"),
        "ellipse": ("Ellipses", None, _COLOR), "centre": ("Centres", None, _COLOR),
        "circle": ("Centres and radii", None, _COLOR), "outline": ("Outlines", None, _COLOR),
        "pair": ("Line pairs", None, _COLOR),
    }
    LINES = ("level",)
    MODES = {
        "ellipses": ("Ellipses, by their two axes: Rf/φ", ("ellipse",)),
        "centres": ("Centres: Fry", ("centre",)),
        "circles": ("Centres and radii: normalised Fry", ("circle",)),
        "outlines": ("Outlines: projection method and Fry", ("outline",)),
        "pairs": ("Two lines that were perpendicular: Wellman", ("pair",)),
    }

    #: Where the objects come from (name first), kind of data and rows.
    objects_wanted = QtCore.Signal(object, str, object)

    def __init__(self, window):
        self._ends = []  # number of corners at the end of each closed outline
        self._start = 0  # changes when the marks are cleared
        self.close_outline = QtWidgets.QPushButton(tr("Close outline"))
        super().__init__(window)
        self.close_outline.setAutoDefault(False)
        self.close_outline.setToolTip(tr("A click on the first corner does the same"))
        self.close_outline.clicked.connect(lambda _=False: self._close_outline())
        self.buttons.insertWidget(0, self.close_outline)

    def clear(self):
        self._ends, self._start = [], self._start + 1
        super().clear()

    # Clicks

    @property
    def objects(self):
        """Clicks of each object of the mode. The last one may not be complete."""
        target = self.wanted[0]
        points, size = self.points[target], CLICKS[target][1]
        cuts = self._ends if size is None else range(size, len(points) + 1, size)
        groups, start = [], 0
        for end in cuts:
            groups.append(points[start:end])
            start = end
        return groups + [points[start:]]

    def _clicked(self, event):
        # A double click is one click: it does not start the next object. Two separate clicks
        # on the same place are accepted, because two lines may have a common end.
        if not event.dblclick:
            super()._clicked(event)

    def _add_click(self, target, place):
        if target != "level":
            current = self.objects[-1]
            if target == "outline" and len(current) >= 3:
                first, here = (self.ax.transData.transform(self.view.transform(point))
                               for point in (current[0], place))
                if np.hypot(*(here - first)) <= _CLOSE * self.canvas.device_pixel_ratio:
                    self._close_outline()
                    return
            size = CLICKS[target][1]
            if size and len(current) % 2 and current[-1] == place:
                return  # an axis, a radius or a line needs two different points
        super()._add_click(target, place)

    def _close_outline(self):
        if len(self.objects[-1]) >= 3:
            self._ends.append(len(self.points["outline"]))
            self._show()

    def undo(self):
        last = next((target for target in reversed(self._order)
                     if target in ("level", *self.wanted)), None)
        if last == "outline" and self._ends and self._ends[-1] == len(self.points["outline"]):
            self._ends.pop()  # opens the outline again
            self._show()
        else:
            super().undo()

    # Results

    def _source(self):
        """Objects of the same picture, mode and level go to the same data set."""
        level = self._line("level")
        return (self.name, self.wanted[0], None if level is None else tuple(sorted(level)),
                self._start)

    def add_points(self):
        target, objects, rest = self.wanted[0], self.objects[:-1], self.objects[-1]
        rows = picture_rows(target, objects, self._line("level"),
                            self.image.get_array().shape[0])
        self._done += [(self._source(), one) for one in objects]
        self.points[target] = rest  # an object that is not complete goes on
        self._order = [other for other in self._order if other != target] + [target] * len(rest)
        if target == "outline":
            self._ends = []
        self.targets[target].setChecked(True)
        self.objects_wanted.emit(self._source(), CLICKS[target][0], rows)
        self._show()

    def _show(self):
        """Draw the points, and tell what comes next."""
        target, objects = self.wanted[0], self.objects
        level, text = self._line("level"), ""
        angle = 0
        if level is not None:
            if level[0] == level[1]:
                text = tr("The two points of the line are the same: undo")
                level = None
            else:
                angle = level_angle(level)
                text = tr("Picture turned {:.1f}°").format(angle)
        if self.ax is not None and angle != self.turned:
            self._turn(angle)
        complete = len(objects) - 1
        self.message.setText("    ".join(part for part in (
            text, tr("{} complete").format(complete) if complete else "") if part))
        self.add.setEnabled(complete > 0 and not (text and level is None))
        self.close_outline.setVisible(target == "outline")
        self.close_outline.setEnabled(target == "outline" and len(objects[-1]) >= 3)
        self.help.setText(self._instruction(target, objects))
        self._draw(objects)

    def _instruction(self, target, objects):
        if self.ax is None:
            return tr("Open a picture")
        if self.target == "level":
            done = len(self.points["level"])
            return tr(_HELP["level"][done] if done < 2 else "Click again to replace the line")
        number, clicks = self._first_number() + len(objects) - 1, len(objects[-1])
        if target == "outline":
            text = tr("Outline {}: click corners around the object (6 to 8 are enough)")
            text = text.format(number)
            if clicks >= 3:
                text += ". " + tr("Click the first corner again to close it")
        else:
            steps = _HELP[target]
            count = f", {clicks + 1} {tr('of')} {len(steps)}" if len(steps) > 1 else ""
            text = f"{tr('Object')} {number}{count}: {tr(steps[clicks])}"
        if len(objects) > 1 and not clicks:
            text += ". " + tr("Add to the data at the end")
        return text

    def _first_number(self):
        """The numbers on the picture are those of the rows of the data set."""
        return 1 + sum(source == self._source() for source, _ in self._done)

    # Drawing

    def _draw(self, objects):
        for artist in self._artists:
            artist.remove()
        self._artists = []
        if self.ax is not None:
            if self.points["level"]:
                self._plot(self.points["level"], self.TARGETS["level"][2], "-")
            source = self._source()
            mine = [one for other, one in self._done if other == source]
            for number, one in enumerate(mine, start=1):
                self._draw_object(source[1], one, number, ("0.45", "0.45"), True)
            for number, one in enumerate(objects, start=len(mine) + 1):
                if one:
                    self._draw_object(source[1], one, number, (_COLOR, _SECOND),
                                      number < len(mine) + len(objects))
        self._refresh()

    def _draw_object(self, target, points, number, colors, complete):
        first, second = colors
        small = {"markersize": 4}
        if target == "outline":
            closed = [*points, points[0]] if complete else points
            self._plot(closed, first, "-", **small)
        elif target in ("ellipse", "pair"):
            self._plot(points[:2], first, "-", **small)
            if points[2:]:
                self._plot(points[2:], first if target == "ellipse" else second, "-", **small)
        else:
            self._plot(points[:1], first, "none", **small)
        if target == "ellipse" and complete:
            self._plot(clicked_ellipse(points), first, "-", marker="", linewidth=1)
        elif target == "ellipse" and len(points) in (2, 3):
            self._plot(crossing_axis(*points[:2]), first, "--", marker="")
        elif target == "circle" and complete:
            radius = np.hypot(*np.subtract(points[1], points[0]))
            t = np.linspace(0, 2 * np.pi, 61)
            self._plot(np.array(points[0]) + radius * np.column_stack([np.cos(t), np.sin(t)]),
                       first, "-", marker="", linewidth=1)
        shown = self.view.transform(points)
        corner = (shown[:, 0].max(), shown[:, 1].min())  # beside the object, not on it
        self._artists.append(self.ax.annotate(
            str(number), corner, (3, 3), textcoords="offset points",
            color=first, fontsize=9, fontweight="bold", clip_on=True,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.7, "pad": 0.5}))
