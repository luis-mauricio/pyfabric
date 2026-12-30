"""Draw stereonets."""

from itertools import cycle

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle
from matplotlib.transforms import Affine2D

from .clusters import find_clusters
from .density import (
    Contours,
    cell_angle,
    contour_levels,
    count_maximum,
    density_grid,
    scalar_product_mean,
)
from .fault_tensors import kinematic_axes
from .faults import (
    _axes_matrix,
    _check_ratio,
    _require_faults,
    _square_grid,
    _traction,
    compression_count,
    right_dihedra,
)
from .orientation import Line, Plane
from .projection import (
    _check_hemisphere,
    _check_projection,
    great_circle,
    project_vectors,
    small_circle,
    small_circle_area,
    unproject,
)
from .statistics import girdle_axis, mean_orientation, principal_axes
from .talbot import _check as _check_veins
from .talbot import vein_axes

# Okabe-Ito colours, distinguishable by people with colour blindness.
_COLOURS = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000")
_NAMES = {
    "equal_area": "Equal area",
    "equal_angle": "Equal angle",
    "orthographic": "Orthographic",
    "kavraiskii": "Kavraiskii",
}


def _with_count(label, n):
    return label if label is None or n == 1 else f"{label} (n = {n})"


def _each(data):
    return [data] if data.vector.ndim == 1 else data


class Stereonet:
    """Stereonet.

    net = Stereonet()
    net.poles(Plane(120, 30), label="Bedding")
    net.legend()
    net.save("figure.png")

    projection: "equal_area" (Schmidt, the default), "equal_angle" (Wulff),
        "orthographic" or "kavraiskii".
    hemisphere: "lower" (the default) or "upper".
    grid: spacing of the grid in degrees, such as 10. The default is no grid.
    grid_tilt: plunge of the north-south axis of the grid, from -90 to 90.
        Positive values tilt it down to the north; 90 gives a polar grid.
    equator_color: colour of the equator of the grid, to highlight it.
    degrees: numbers around the stereonet, every 10 degrees: "clockwise",
        "counterclockwise" or None (the default).
    caption: False leaves out the name of the projection, for small stereonets.
    ax: existing Matplotlib axes, to combine several plots in one figure.

    The drawing methods accept Matplotlib options such as color, marker,
    markersize, linewidth and alpha. For other changes, use net.ax and net.figure.
    """

    def __init__(
        self, projection="equal_area", hemisphere="lower", grid=None, grid_tilt=0,
        equator_color=None, degrees=None, caption=True, ax=None,
    ):
        _check_projection(projection)
        _check_hemisphere(hemisphere)
        if grid is not None and not 0 < grid <= 90:
            raise ValueError("grid must be greater than 0 and at most 90, or None")
        if not -90 <= grid_tilt <= 90:
            raise ValueError("grid_tilt must be between -90 and 90")
        if equator_color is not None and grid is None:
            raise ValueError("equator_color needs a grid, such as grid=10")
        if degrees not in (None, "clockwise", "counterclockwise"):
            raise ValueError('degrees must be "clockwise", "counterclockwise" or None')
        self.projection = projection
        self.hemisphere = hemisphere
        self.ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        self.figure = self.ax.figure
        self._colours = cycle(_COLOURS)
        self._draw_frame(grid, grid_tilt, equator_color, degrees, caption)

    def _draw_frame(self, grid, grid_tilt, equator_color, degrees, caption):
        ax = self.ax
        ax.set_aspect("equal")
        ax.set_axis_off()
        limit = 1.12 if degrees is None else 1.2
        ax.set_xlim(-limit, limit)
        ax.set_ylim(-limit, limit)
        ax.add_patch(Circle((0, 0), 1, facecolor="white", edgecolor="none", zorder=0))
        if grid is not None:
            style = {"color": "0.85", "linewidth": 0.5, "zorder": 1}
            axis = Line(0 if grid_tilt >= 0 else 180, abs(grid_tilt))
            east = np.array([0.0, 1.0, 0.0])
            for angle in np.arange(grid, 90, grid):
                for curve in small_circle(axis, angle):
                    self._curve(curve, **style)
            equator = dict(style)
            if equator_color is not None:
                equator.update(color=equator_color, linewidth=1)
            self._curve(great_circle(Plane.from_vector(axis.vector)), **equator)
            # Great circles that contain the axis, on both sides of the vertical one.
            half = np.arange(0, 90, grid)
            for angle in np.radians(np.concatenate([half, -half[1:], [90]])):
                pole = np.cos(angle) * east + np.sin(angle) * np.cross(axis.vector, east)
                self._curve(great_circle(Plane.from_vector(pole)), **style)
        ax.add_patch(Circle((0, 0), 1, fill=False, edgecolor="black", linewidth=1.2, zorder=4))
        for angle in range(0, 360, 90 if degrees is None else 10):
            x, y = np.sin(np.radians(angle)), np.cos(np.radians(angle))
            end = 1.03 if angle % 90 == 0 else 1.015
            ax.plot([x, end * x], [y, end * y], color="black", linewidth=1.2, zorder=4)
            if degrees is not None and angle != 0:  # N marks the zero
                number = angle if degrees == "clockwise" else 360 - angle
                ax.text(1.08 * x, 1.08 * y, number, ha="center", va="center", fontsize=7)
        ax.text(0, 1.05, "N", ha="center", va="bottom", fontsize=12)
        if caption:
            ax.text(
                0, -1.07 if degrees is None else -1.13,
                f"{_NAMES[self.projection]}, {self.hemisphere} hemisphere",
                ha="center", va="top", fontsize=8, color="0.35",
            )

    def background(self, image, west=None, east=None, **options):
        """Draw the picture of a stereonet under the data, to compare or to trace it.

        image: name of the file, or an array of pixels.
        west, east: the two ends of the east-west diameter on the picture, in pixels from
            its upper left corner. By default, the picture is fitted to the square around
            the circle.
        """
        pixels = image if isinstance(image, np.ndarray) else plt.imread(image)
        rows, columns = pixels.shape[:2]
        if (west is None) != (east is None):
            raise ValueError("give west and east, or neither of them")
        if west is None:
            x, y = np.array([2 / columns, 0]), np.array([0, -2 / rows])
            centre = np.array([columns - 1, rows - 1]) / 2
        else:
            west, east = np.asarray(west, dtype=float), np.asarray(east, dtype=float)
            half = (east - west) / 2
            if west.shape != (2,) or east.shape != (2,) or not half.any():
                raise ValueError("west and east must be two different points (x, y)")
            centre, square = (west + east) / 2, half @ half
            x, y = half / square, np.array([half[1], -half[0]]) / square
        place = Affine2D([[*x, -x @ centre], [*y, -y @ centre], [0, 0, 1]])
        limits = self.ax.get_xlim(), self.ax.get_ylim()
        self.ax.imshow(pixels, transform=place + self.ax.transData,
                       **{"cmap": "gray", "zorder": 0.5, **options})
        self.ax.set_xlim(limits[0])
        self.ax.set_ylim(limits[1])
        self.ax.set_aspect("equal")

    def _curve(self, vectors, **style):
        return self.ax.plot(*project_vectors(vectors, self.projection, self.hemisphere), **style)

    def _style(self, options, **defaults):
        if "color" not in options and "c" not in options:
            defaults["color"] = next(self._colours)
        return {**defaults, **options}

    def _points(self, vectors, label, options):
        vectors = np.atleast_2d(vectors)
        style = self._style(
            options, marker="o", markersize=5, linestyle="none", markeredgecolor="white",
            markeredgewidth=0.5, zorder=5, clip_on=False,
        )
        self._curve(vectors, label=_with_count(label, len(vectors)), **style)

    def poles(self, planes, label=None, **options):
        """Plot the poles of planes as points."""
        _require(planes, Plane)
        self._points(planes.vector, label, options)

    def lines(self, lines, label=None, **options):
        """Plot lines as points."""
        _require(lines, Line)
        self._points(lines.vector, label, options)

    def planes(self, planes, label=None, **options):
        """Plot planes as great circles."""
        _require(planes, Plane)
        items = _each(planes)
        label = _with_count(label, len(items))
        style = self._style(options, linewidth=1.2, zorder=3)
        for i, plane in enumerate(items):
            self._curve(great_circle(plane), label=label if i == 0 else None, **style)

    def small_circle(self, axis, angle, label=None, fill=None, **options):
        """Plot a cone around an axis; angle is measured from the axis to the cone.

        For several cones, give several axes, and one angle for all or one for each.
        fill: colour of the area inside the cone, or True for the colour of the line.
        """
        _require(axis, Line)
        axes = _each(axis)
        angles = np.asarray(angle, dtype=float)
        if angles.shape not in ((), axis.trend.shape):
            raise ValueError("give one angle, or one angle for each axis")
        curves = [(one, a, small_circle(one, a))
                  for one, a in zip(axes, np.broadcast_to(angles, len(axes)))]
        label = _with_count(label, len(axes))
        style = self._style(options, linewidth=1.2, linestyle="--", zorder=3)
        for one, a, parts in curves:
            for curve in parts:
                line, = self._curve(curve, label=label, **style)
                label = None
            if fill is not None and fill is not False:
                for area in small_circle_area(one, a):
                    self.ax.fill(
                        *project_vectors(area, self.projection, self.hemisphere),
                        facecolor=line.get_color() if fill is True else fill,
                        edgecolor="none", alpha=0.3, zorder=2,
                    )

    def contours(
        self, data, method="count", levels=None, cell=None, smoothing=4, style="lines",
        cmap="Blues",
    ):
        """Draw the density of lines, or of the poles of planes.

        Densities are multiples of an even distribution (×). As in Fabric8, if you
        choose the levels of the counting method, they are the percentage of the
        data inside the cell, and the default cell is 1. With a cell of 1, both
        numbers are the same. For the scalar product, the levels you choose are
        the sum of the powers of the cosines, which grows with the number of
        data. Only for the equal-area projection and the lower
        hemisphere.

        method, cell, smoothing: see pyfabric.density.density.
        levels: increasing densities. The default is five levels on a
            logarithmic scale, from 1 to 80% of the maximum found by counting,
            for both methods, as in Fabric8.
        style: "lines", "steps" (one colour between two levels) or "floating"
            (continuous colours, above the first level).
        cmap: Matplotlib colour map, such as "Greys".

        Returns the maximum density, its position and the levels.
        """
        if (self.projection, self.hemisphere) != ("equal_area", "lower"):
            raise ValueError("contours need the equal-area projection and the lower hemisphere")
        if style not in ("lines", "steps", "floating"):
            raise ValueError(f'style must be "lines", "steps" or "floating", got {style!r}')
        percent = method == "count" and levels is not None
        summed = method == "scalar_product" and levels is not None
        if percent and cell is None:
            cell = 1
        along, values, maximum, position = density_grid(data, method, cell, smoothing)
        counted = count_maximum(data, cell)
        if method == "count":
            maximum, position = counted
        if percent:
            values, maximum = values * cell, maximum * cell
        if summed:
            mean = scalar_product_mean(data, smoothing)
            values, maximum = values * mean, maximum * mean
        unit = "%" if percent else "sum" if summed else "×"
        if levels is None:
            levels = contour_levels(counted[0])
        else:
            levels = np.atleast_1d(np.asarray(levels, dtype=float))
            if levels.ndim != 1 or not np.all(np.diff(levels, prepend=0) > 0):
                raise ValueError("levels must be positive and increasing")
        colours = plt.get_cmap(cmap)(np.linspace(0.35, 1, len(levels)))
        if style == "floating":
            shown = np.ma.masked_invalid(values)
            drawn = self.ax.imshow(
                np.ma.masked_less_equal(shown, levels[0]), cmap=cmap, vmin=0, vmax=maximum,
                extent=[along[0], along[-1]] * 2, origin="lower", interpolation="bilinear",
                zorder=1.5,
            )
            self.figure.colorbar(
                drawn, ax=self.ax, shrink=0.6,
                label={"%": "Percent of the data", "sum": "Sum of the powers of the cosines",
                       "×": "Multiples of an even distribution"}[unit],
            )
        elif style == "steps":
            drawn = self.ax.contourf(
                along, along, values, levels=[*levels, np.inf], colors=colours, zorder=1.5
            )
        else:
            drawn = self.ax.contour(
                along, along, values, levels=levels, colors=colours, linewidths=1.2, zorder=2.5
            )
        drawn.set_clip_path(Circle((0, 0), 1, transform=self.ax.transData))
        if style != "floating":
            mark = {"linestyle": "-"} if style == "lines" else {
                "linestyle": "none", "marker": "s", "markersize": 9}
            for level, colour in zip(levels, colours):
                self.ax.plot([], [], color=colour, label=f"{level:.1f} {unit}", **mark)
        return Contours(maximum=maximum, position=position, levels=levels, unit=unit)

    def _mark(self, vector, name, color):
        x, y = project_vectors(vector, self.projection, self.hemisphere)
        self.ax.text(
            x, y, name, color="white", fontsize=9, ha="center", va="center", zorder=7,
            bbox={"boxstyle": "circle,pad=0.2", "facecolor": color, "edgecolor": "white"},
        )

    def _mark_draws(self, vector, name, vectors, color, label=None):
        """Mark an axis over the axes of the draws of its error margin."""
        style = {"marker": "o", "linestyle": "none", "color": color, "markeredgewidth": 0}
        vectors = np.where(vectors[:, 2:] < 0, -vectors, vectors)  # only lines that point down
        self._curve(vectors, markersize=1.8, alpha=0.5, zorder=2.8, clip_on=False, **style)
        self.ax.plot([], [], markersize=5, label=f"{label or name}, 95% of the draws", **style)
        # The name goes beside the axis, towards the centre, to leave the draws visible.
        x, y = project_vectors(vector, self.projection, self.hemisphere)
        away = np.hypot(x, y)
        side = (0, 1) if away < 0.1 else (-x / away, -y / away)
        self.ax.plot(x, y, "o", color="black", markersize=3, zorder=6)
        self.ax.annotate(
            name, (x, y), xytext=(26 * side[0], 26 * side[1]), textcoords="offset points",
            color="white", fontsize=9, ha="center", va="center", zorder=7,
            bbox={"boxstyle": "circle,pad=0.2", "facecolor": "black", "edgecolor": "white"},
            arrowprops={"arrowstyle": "-", "color": "black", "linewidth": 0.8})

    def _girdle_arc(self, axes, color, label=None):
        half = np.radians(axes.circular_aperture / 2)
        t = np.linspace(-half, half, 361)[:, None]
        arc = np.cos(t) * axes.axes[2].vector + np.sin(t) * axes.axes[1].vector
        # Where the arc passes the edge, it continues on the opposite side.
        up = arc[:, 2] < 0
        arc[up] *= -1
        cuts = np.flatnonzero(np.diff(up)) + 1
        for i, part in enumerate(np.split(arc, cuts)):
            self._curve(
                part, color=color, linewidth=1.5, zorder=3, label=label if i == 0 else None
            )

    def statistics(self, data, confidence=99, color="black", margin=False):
        """Plot the mean (C) and the principal axes (1, 2 and 3) of planes or lines.

        It also draws the cone of confidence and the aperture: a small circle for
        clusters, or an arc for girdles. Returns the results of mean_orientation
        and principal_axes.

        margin: True to draw also the error margin of axis 1, only for girdles. See
            girdle_axis.
        """
        fold = girdle_axis(data) if margin else None
        mean, axes = mean_orientation(data, confidence), principal_axes(data)
        centre = Line.from_vector(mean.mean.vector)
        for vector, name in [*zip(axes.axes.vector, "123"), (centre.vector, "C")]:
            if name != "1" or fold is None:
                self._mark(vector, name, color)
        if fold is not None:
            self._mark_draws(fold.axis.vector, "1", fold.draws, "#D55E00", "Axis 1")
        cone, aperture = mean.confidence_cone, mean.spherical_aperture
        if 0 < cone < aperture:
            self.small_circle(
                centre, cone, label=f"Cone of confidence ({confidence:g}%)", color=color,
                linestyle=":",
            )
        if axes.is_girdle:
            self._girdle_arc(axes, color, "Circular aperture")
        elif aperture > 0:
            self.small_circle(centre, aperture, label="Spherical aperture", color=color)
        return mean, axes

    def clusters(self, data, density=2, confidence=99, pooled_color="black"):
        """Separate planes or lines into clusters and plot them.

        Each group has its own colour. A cluster has two small circles: the cone
        of confidence (dotted) and the spherical aperture. A girdle has its axes
        1, 2 and 3 and the arc of its circular aperture. Groups that are not
        separated also have the circles or the arc of all their data together,
        in pooled_color. The data in no group are grey.

        Returns the result of find_clusters.
        """
        result = find_clusters(data, density, confidence)
        plot = self.poles if isinstance(data, Plane) else self.lines
        colours = [next(self._colours) for _ in result.groups]
        names = [f"Group {i + 1}" for i in range(len(result.groups))]
        names += [f"Not separated {'+'.join(map(str, pool))}" for pool in result.pools]
        for i, (group, name) in enumerate(zip(result.groups + result.pooled, names)):
            together = i >= len(result.groups)
            colour = pooled_color if together else colours[i]
            if not together:
                plot(data[group.members], label=name, color=colour)
            label = f"{name} (n = {group.n})" if together else None
            if group.axes.is_girdle:
                self._girdle_arc(group.axes, colour, label)
                for vector, number in zip(group.axes.axes.vector, "123"):
                    self._mark(vector, number, colour)
                continue
            centre = Line.from_vector(group.mean.mean.vector)
            cone, aperture = group.mean.confidence_cone, group.mean.spherical_aperture
            if aperture > 0:
                self.small_circle(centre, aperture, color=colour, linestyle="-", label=label)
            if cone > 0:
                self.small_circle(centre, cone, color=colour, linestyle=":")
        others = np.concatenate([result.isolated, *result.rejected]).astype(int)
        if len(others):
            plot(data[others], label="In no group", color="0.6")
        return result

    def _arrows(self, starts, ends, color):
        for start, end in zip(starts, ends):
            self.ax.annotate(
                "", xy=end, xytext=start, zorder=6, annotation_clip=False,
                arrowprops={"arrowstyle": "-|>", "color": color, "linewidth": 1.2,
                            "shrinkA": 0, "shrinkB": 0, "mutation_scale": 8},
            )

    def faults(self, faults, label=None, arrows=0.1, **options):
        """Plot fault planes and striations, with arrows for the hanging wall.

        The arrows show the horizontal direction in which the hanging wall moved.
        arrows: length of the arrows, or 0 for none.
        """
        _require_faults(faults)
        style = self._style(options, linewidth=1)
        self.planes(faults.plane, label=label, **style)
        color = style.get("color", style.get("c"))
        lines, slips = np.atleast_2d(faults.striation.vector), np.atleast_2d(faults.slip)
        self._points(lines, None, {"color": color})
        across = np.hypot(slips[:, 0], slips[:, 1])
        moved = across > 1e-6  # vertical movement has no horizontal direction
        if arrows and np.any(moved):
            start = np.column_stack(
                project_vectors(lines[moved], self.projection, self.hemisphere))
            step = slips[moved][:, [1, 0]] / across[moved, None]
            self._arrows(start, start + arrows * step, color)

    def hoeppener(self, faults, label=None, arrows=5, **options):
        """Plot the poles of fault planes, with arrows for the hanging wall (Hoeppener, 1955).

        arrows: length of each half of the arrow, in degrees.
        """
        _require_faults(faults)
        if not 0 < arrows <= 30:
            raise ValueError("arrows must be greater than 0 and at most 30")
        style = self._style(options)
        color = style.get("color", style.get("c"))
        self._points(faults.plane.vector, label, style)
        self._arrows(*self._arc_ends(
            np.atleast_2d(faults.plane.vector), np.atleast_2d(faults.slip), arrows), color)

    def _arc_ends(self, poles, slips, angle):
        """Ends of short arcs around the poles, in the direction of the movement."""
        side = _check_hemisphere(self.hemisphere) * np.tan(np.radians(angle))
        ends = []
        for sign in (-1, 1):
            v = poles + sign * side * slips
            v = v / np.linalg.norm(v, axis=1)[:, None]
            ends.append(np.column_stack(project_vectors(v, self.projection, self.hemisphere)))
        return ends

    def slip_lines(self, sigma1, sigma3, ratio, label=None, **options):
        """Draw the theoretical striations at the poles of planes in every direction.

        Compare them with the arrows of `hoeppener`. Each short line shows the
        direction of the largest shear stress (Bott, 1959) on the plane with a pole there.
        """
        axes, ratio = _axes_matrix(sigma1, sigma3), float(_check_ratio(ratio))
        poles = _square_grid(10)
        _, shear = _traction(poles, axes, ratio)
        length = np.linalg.norm(shear, axis=1)
        # Leave out the edge, where each line would appear twice, and planes without shear.
        shown = (length > 0.02) & (poles[:, 2] > 0.02)
        start, end = self._arc_ends(poles[shown], shear[shown] / length[shown, None], 3)
        gaps = np.full(len(start), np.nan)
        style = self._style(options, linewidth=0.9, zorder=2.5)
        self.ax.plot(np.column_stack([start[:, 0], end[:, 0], gaps]).ravel(),
                     np.column_stack([start[:, 1], end[:, 1], gaps]).ravel(),
                     label=label or f"Theoretical, R = {ratio:g}", **style)

    def stress_axes(self, sigma1, sigma3, color="black"):
        """Mark sigma 1, 2 and 3. Sigma 3 is made perpendicular to sigma 1."""
        for vector, number in zip(Line.from_vector(_axes_matrix(sigma1, sigma3)).vector, "123"):
            self._mark(vector, f"σ{number}", color)

    def stress_margins(self, inversion):
        """Mark the stress axes, and the 95% of the draws of σ1 and σ3 closest to them.

        inversion: result of stress_inversion with margins=True.
        """
        if inversion.sigma1_draws is None:
            raise ValueError("calculate the inversion with margins=True")
        self._mark(inversion.sigma2.vector, "σ2", "black")
        for name, axis, vectors, color in (
                ("σ1", inversion.sigma1, inversion.sigma1_draws, "#D55E00"),
                ("σ3", inversion.sigma3, inversion.sigma3_draws, "#009E73")):
            self._mark_draws(axis.vector, name, vectors, color)

    def kinematic_axes(self, faults):
        """Plot the shortening (P) and extension (T) axes of faults, and the mean ones.

        Returns the result of pyfabric.kinematic_axes.
        """
        result = kinematic_axes(faults)
        self.lines(result.shortening, label="Shortening (P)", color="#0072B2", marker="D",
                   markersize=4)
        self.lines(result.extension, label="Extension (T)", color="#D55E00")
        for i, name in ((0, "P"), (2, "T")):
            self._mark(result.axes[i].vector, name, "black")
        return result

    def dihedra(self, faults, levels=(20, 40, 60, 80, 95), style="steps", smooth=False,
                cmap="Blues", axes=True):
        """Draw the right dihedra: directions in compression in most of the faults.

        levels: percentages of the faults.
        style: "steps" (one colour between two levels) or "lines".
        smooth: True spreads the counts with squared cosines, an option of Fabric8
            that gives wide, rounded areas. The levels are then percentages of the maximum.
        axes: mark the centres of the areas, σ1 and σ3, and σ2.

        Only for the equal-area projection and the lower hemisphere. Returns the
        result of right_dihedra.
        """
        if (self.projection, self.hemisphere) != ("equal_area", "lower"):
            raise ValueError("dihedra need the equal-area projection and the lower hemisphere")
        if style not in ("lines", "steps"):
            raise ValueError(f'style must be "lines" or "steps", got {style!r}')
        levels = np.atleast_1d(np.asarray(levels, dtype=float))
        if levels.ndim != 1 or not np.all(np.diff(levels, prepend=0) > 0) or levels[-1] > 100:
            raise ValueError("levels must be increasing percentages, up to 100")
        result = right_dihedra(faults)
        along = np.linspace(-1.01, 1.01, 401)
        x, y = np.meshgrid(along, along)
        r2 = np.minimum(x**2 + y**2, 1.03)
        scale = np.sqrt(2 - r2)
        points = np.stack([y * scale, x * scale, 1 - r2], axis=-1)
        if smooth:
            grid = _square_grid(10)
            weights = (compression_count(faults, grid) / (2 * result.n)) ** 2
            values = np.sum((points @ (grid.T * weights) @ grid) * points, axis=-1)
            limits = levels / 100 * values[x**2 + y**2 <= 1].max()
        else:
            values = compression_count(faults, points).astype(float)
            # Between two whole numbers of faults, so that the lines are clean.
            limits = np.ceil(levels / 100 * result.n - 1e-9) - 0.5
        colours = plt.get_cmap(cmap)(np.linspace(0.2, 0.9, len(levels)))
        # With few faults, several levels can have the same number: keep the highest.
        keep = np.append(np.diff(limits) > 0, True) & (limits < values.max())
        if style == "steps":
            drawn = self.ax.contourf(along, along, values, levels=[*limits[keep], np.inf],
                                     colors=colours[keep], zorder=1.5)
            mark = {"linestyle": "none", "marker": "s", "markersize": 9}
        else:
            drawn = self.ax.contour(along, along, values, levels=limits[keep],
                                    colors=colours[keep], linewidths=1.2, zorder=2.5)
            mark = {"linestyle": "-"}
        drawn.set_clip_path(Circle((0, 0), 1, transform=self.ax.transData))
        unit = "% of the maximum" if smooth else "% of the faults"
        for level, colour in zip(levels[keep], colours[keep]):
            self.ax.plot([], [], color=colour, label=f"≥ {level:g}{unit}", **mark)
        if axes:
            self.stress_axes(result.sigma1, result.sigma3)
        return result

    def veins(self, veins, extended, inside=None):
        """Plot stretched veins (orange circles) and shortened ones (blue diamonds).

        inside: the veins in the middle of the pattern, "extension" or "shortening",
            to mark the axes X, Y and Z as well. See pyfabric.talbot for the method.

        Returns the axes, or None without inside.
        """
        _, extended = _check_veins(veins, extended, inside or "extension")
        for chosen, name, color, marker in ((extended, "Extension", "#D55E00", "o"),
                                            (~extended, "Shortening", "#0072B2", "D")):
            if chosen.any():
                self.lines(veins[chosen] if veins.trend.ndim else veins, label=name,
                           color=color, marker=marker, markersize=5 if marker == "o" else 4)
        if inside is None:
            return None
        axes = vein_axes(veins, extended, inside)
        self._strain_axes(axes)
        return axes

    def _strain_axes(self, axes):
        for axis, name in zip(axes, "XYZ"):
            self._curve(great_circle(Plane.from_vector(axis.vector)), color="0.8",
                        linewidth=0.8, zorder=2)
            self._mark(axis.vector, name, "black")

    def strain_cone(self, strain, label="No change in length", **options):
        """Draw the cone of lines that kept their length, and X, Y and Z.

        strain: result of talbot.
        """
        cone = strain.cone
        up = cone[:, 2] < 0
        cone = np.where(up[:, None], -cone, cone)
        cone = cone / np.linalg.norm(cone, axis=1)[:, None]
        style = {"linewidth": 1.5, "zorder": 3, "color": "black", **options}
        for part in np.split(cone, np.flatnonzero(np.diff(up)) + 1):
            self._curve(part, label=label, **style)
            label = None
        self._strain_axes(strain.axes)

    def counting_net(self, divisions=12, cell=1, color="0.6"):
        """Draw the cells used to count densities, on the knots of a square grid.

        divisions: number of squares along the diameter.
        cell: size of the cells, in percent of the hemisphere.
        """
        if divisions not in range(2, 51):
            raise ValueError(f"divisions must be a whole number from 2 to 50, got {divisions}")
        along = np.linspace(-1, 1, divisions + 1)
        x, y = (a.ravel() for a in np.meshgrid(along, along))
        inside = x**2 + y**2 <= 1 + 1e-9
        knots = unproject(x[inside], y[inside], self.projection, self.hemisphere)
        self.small_circle(knots, cell_angle(cell), color=color, linewidth=0.7, linestyle="-")
        self._curve(
            knots.vector, color=color, marker="o", markersize=2, linestyle="none", zorder=3
        )

    def legend(self, **options):
        """Show the legend, to the right of the stereonet by default."""
        self.ax.legend(
            **{"loc": "upper left", "bbox_to_anchor": (1.0, 1.0), "frameon": False, **options}
        )

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


def _require(value, kind):
    if not isinstance(value, kind):
        raise TypeError(f"expected a {kind.__name__}, got {type(value).__name__}")
