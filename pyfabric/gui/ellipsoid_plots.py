"""Flinn, Hsü and Talbot diagrams of the tab Strain. This file does not depend on the window."""

import numpy as np

from ..ellipsoid import FlinnDiagram, HsuDiagram, ellipsoid_shape
from ..orientation import Line
from ..projection import project, unproject
from ..stereonet import Stereonet
from ..talbot import VeinStrain, _cone_lengths, _possible, talbot, vein_axes
from .zoom import name_axes

_RED = "#D55E00"
#: Ends of the cones that are compared with the one on the net, in degrees.
_ANGLES = np.arange(1.0, 90)


def _table(shape):
    """Results in columns, with the number of each row of the data."""
    lines = ["\t".join(("", "X/Y", "Y/Z", "k", "ν", "εs"))]
    rows = zip(shape.xy, shape.yz, shape.k, shape.lode, shape.intensity)
    for number, row in enumerate(rows, start=1):
        lines.append("\t".join((str(number), *(f"{value:.2f}" for value in row))))
    return "\n".join(lines)


def draw_ellipsoids(figure, sets, options):
    """Draw all the sets of ellipsoids together. Returns the diagram and the results."""
    ax = name_axes(figure.add_subplot(), options.diagram, options.logarithmic)
    plot = (HsuDiagram(ax=ax) if options.diagram == "hsu"
            else FlinnDiagram(options.logarithmic, ax=ax))
    report = []
    for item in sets:
        plot.add(item.values, label=item.name, color=item.color, marker=item.marker)
        report.append(f"{item.name} ({item.kind}, n = {len(item)})\n"
                      f"{_table(ellipsoid_shape(item.values))}")
    return plot, "\n\n".join(report)


class ConeHandles:
    """Cone of the Talbot method, with squares at the ends of its two diameters.

    The ends are on the two axes that are perpendicular to that of the cone. For this
    reason, only their angles from it are kept, in `angles`: the first one is towards the
    middle eigenvector and the second one towards the other. None is an end not placed.
    """

    def __init__(self, net, veins, inside, angles):
        self.net, self.ax, self.inside, self.angles = net, net.ax, inside, angles
        self.veins, self.held, self._artists = veins, None, []
        self.result, self.same = None, False
        x, y, z = vein_axes(*veins, inside).vector
        self.centre, self.towards = (x, (y, z)) if inside == "extension" else (z, (y, x))
        self.squares, = self.ax.plot(
            [], [], color=_RED, marker="s", markersize=8, linestyle="none",
            markeredgecolor="white", zorder=9)
        self.show()

    @property
    def complete(self):
        return None not in self.angles

    def _end(self, i, side=1):
        angle = np.radians(self.angles[i])
        return Line.from_vector(
            np.cos(angle) * self.centre + side * np.sin(angle) * self.towards[i])

    def _places(self):
        """Position of the squares, and the diameter of each one."""
        ends = [(self._end(i, side), i) for i in (0, 1) if self.angles[i] is not None
                for side in (1, -1)]
        places = [project(end, self.net.projection, self.net.hemisphere) for end, _ in ends]
        return np.array(places, dtype=float).reshape(-1, 2), [i for _, i in ends]

    def _solve(self, angles):
        long, short = np.argsort(angles)[::-1]
        if angles[0] == angles[1]:
            long, short = 0, 1
        return talbot(*self.veins, self.inside, self._end(long), self._end(short))

    def show(self):
        """Draw the cone and the axes again, without the veins."""
        for artist in self._artists:
            artist.remove()
        before = set(self.ax.get_children())
        self.result, self.error = None, ""
        if self.complete:
            try:
                self.result = self._solve(self.angles)
            except ValueError as error:
                self.error = str(error)
            self.net.strain_cone(self.result or self._cone())
        else:
            self.net._strain_axes(vein_axes(*self.veins, self.inside))
        self._artists = [artist for artist in self.ax.get_children() if artist not in before]
        for artist in self._artists:
            artist.set_in_layout(False)  # the net keeps its place
        places, _ = self._places()
        self.squares.set_data(*places.T)

    def _cone(self):
        """The cone of angles without a solution, only to be drawn."""
        axes = vein_axes(*self.veins, self.inside)
        middle, third = self.angles
        return VeinStrain(axes, self.inside, middle, third, (1, 1, 1), np.array([]), 0)

    # Mouse

    def _angle(self, line):
        """Angle from the axis of the cone. The ends cannot be on it, nor at 90°."""
        cosine = min(1.0, abs(float(line.vector @ self.centre)))
        return float(np.clip(np.degrees(np.arccos(cosine)), 1, 89))

    def line_at(self, x, y):
        distance = np.hypot(x, y)
        if distance > 1:
            x, y = x / distance, y / distance
        return unproject(x, y, self.net.projection, self.net.hemisphere)

    def place(self, x, y):
        """Put an end where the net was clicked. The diameter is the closest one."""
        if np.hypot(x, y) > 1.03 or self.complete:
            return False
        line = self.line_at(x, y)
        i = int(abs(line.vector @ self.towards[1]) > abs(line.vector @ self.towards[0]))
        self.same = self.angles[i] is not None
        self.angles[i] = self._angle(line)
        self.show()
        return True

    def part_at(self, x, y):
        """Diameter with an end near a place on the screen, in pixels, or None."""
        places, parts = self._places()
        if not parts:
            return None
        away = np.hypot(*(self.ax.transData.transform(places) - (x, y)).T)
        nearest = int(np.argmin(away))
        near = away[nearest] <= 12 * self.ax.figure.canvas.device_pixel_ratio
        return ("first", "second")[parts[nearest]] if near else None

    def move(self, x, y):
        self.angles[self.held == "second"] = self._angle(self.line_at(x, y))
        self.show()

    def type_angle(self, which, angle):
        """Change the long or the short end, from its angle in degrees."""
        known = [-1 if one is None else one for one in self.angles]
        long = int(known[1] > known[0])
        self.angles[long if which == "long" else 1 - long] = float(angle)
        self.same = False
        self.show()

    def ends(self):
        """Angles of the long and of the short end, or None."""
        known = sorted((one for one in self.angles if one is not None), reverse=True)
        if len(known) == 1 and self.angles[1] is not None:
            return None, known[0]
        return (*known, None, None)[:2]

    def set_editable(self, on):
        self.squares.set_visible(on)

    # Results

    def describe(self):
        if not self.complete:
            if self.angles == [None, None]:
                return ("Click on the edge between the two groups: on one end of the long "
                        "diameter, and then on one end of the short one.")
            again = ("The two clicks were on the same diameter, and the last one was kept. "
                     if self.same else "")
            return (f"{again}Now click on an end of the other diameter of the cone, towards the "
                    "other axis.")
        if self.result is None:
            return f"No result: {self.error}"
        return f"{self.result}\n{self._range()}\nDrag the red squares to change the cone."

    def _range(self):
        """Ratios of all the cones that separate the veins as well as this one.

        Between the two groups there are few veins, so the cone can change much and still
        leave the same number of them on the wrong side.
        """
        result, vectors = self.result, np.atleast_2d(self.veins[0].vector)
        extended = np.atleast_1d(np.asarray(self.veins[1])).astype(bool)
        long, short = (one.ravel() for one in np.meshgrid(_ANGLES, _ANGLES))
        kept = (long >= short) & _possible(long, short, self.inside)
        lengths = _cone_lengths(long[kept], short[kept])  # axis of the cone, Y, third axis
        if self.inside == "shortening":
            lengths = lengths[::-1]
        stretched = (vectors @ result.axes.vector.T) ** 2 @ lengths ** -2.0 < 1
        wrong = (stretched != extended[:, None]).sum(axis=0)
        x, y, z = lengths[:, wrong <= len(result.misplaced)]
        xy, yz = np.append(x / y, result.xy), np.append(y / z, result.yz)
        return (f"Cones with {len(result.misplaced)} or fewer on the wrong side: "
                f"X/Y {xy.min():.2f} to {xy.max():.2f}, Y/Z {yz.min():.2f} to {yz.max():.2f}")


def draw_veins(figure, item, options):
    """Draw the veins and the cone. Returns the stereonet and the handles."""
    lines, extended = item.data
    if len(item) < 3:
        raise ValueError(f"at least 3 veins with {options.inside} are needed")
    net = Stereonet(ax=name_axes(figure.add_subplot(), "net"))
    net.veins(lines, extended)
    handles = ConeHandles(net, item.data, options.inside,
                          item.cones.setdefault(options.inside, [None, None]))
    net.legend(loc="upper left", bbox_to_anchor=(0.86, 1.08), fontsize=8)
    return net, handles
