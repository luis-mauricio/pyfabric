"""Plots of the window. This file does not depend on the window."""

import math
from dataclasses import dataclass

from ..fabric_shape import (
    OrientationCylindricityDiagram, SignificanceDiagram, VollmerDiagram, WoodcockDiagram,
    fabric_indices, significance,
)
from ..rose import RoseDiagram
from ..statistics import circular_statistics, girdle_axis, mean_orientation, principal_axes
from ..stereonet import Stereonet
from .data import FOLD_KINDS, STRAIN_KINDS
from .zoom import name_axes

NOTHING_CHECKED = "Check the data in the list to show them."


@dataclass
class StereonetOptions:
    projection: str = "equal_area"
    hemisphere: str = "lower"
    poles: bool = True
    great_circles: bool = False
    contours: bool = False
    method: str = "count"
    cell: float | None = None
    smoothing: int = 4
    levels: list | None = None
    style: str = "lines"
    statistics: bool = False
    margin: bool = False  #: error margin of axis 1, only with the statistics
    clusters: bool = False
    cluster_density: float = 2
    confidence: float = 99
    grid: float | None = None
    degrees: str | None = None
    legend: bool = True

    @property
    def can_contour(self):
        return (self.projection, self.hemisphere) == ("equal_area", "lower")


@dataclass
class RoseOptions:
    style: str = "block"
    interval: float = 20
    increment: float = 4
    polar: bool = False
    use_lengths: bool = True
    fill: bool = True
    degrees: bool = False


@dataclass
class FabricOptions:
    diagram: str = "woodcock"


def _orientation_cylindricity(data):
    mean, axes = mean_orientation(data), principal_axes(data)
    return (f"Preferred orientation R: {mean.preferred_orientation:.0f}%\n"
            f"Cylindricity G: {axes.cylindricity:.0f}%")


#: Diagrams of the shape of fabrics, and the function that gives the results of each one.
FABRIC_DIAGRAMS = {
    "woodcock": (WoodcockDiagram, fabric_indices),
    "vollmer": (VollmerDiagram, fabric_indices),
    "orientation_cylindricity": (OrientationCylindricityDiagram, _orientation_cylindricity),
    "significance": (SignificanceDiagram, significance),
}


#: Data that are not drawn on the stereonet and in the diagrams of fabric shape.
ELSEWHERE = {"directions": "directions are shown in the rose diagram.",
             "faults": "faults are shown in the tab Faults.",
             **{kind: "it is shown in the tab Folds." for kind in FOLD_KINDS},
             **{kind: "it is shown in the tab Strain." for kind in STRAIN_KINDS}}


def _try(title, function):
    """The result and its text, or the reason why it could not be calculated."""
    try:
        result = function()
    except ValueError as error:
        return None, f"{title}: {error}"
    return result, str(result)


def draw_stereonet(figure, sets, selected, options):
    """Draw the visible sets, and the contours and statistics of the selected one.

    An unchecked set is not drawn, even if it is selected.

    Returns the stereonet and the results as text.
    """
    figure.clear()
    clusters = None
    net = Stereonet(options.projection, options.hemisphere, grid=options.grid,
                    degrees=options.degrees, ax=name_axes(figure.add_subplot(), "net"))
    report = []
    usable = False
    if selected is not None and len(selected):
        if selected.kind in ELSEWHERE:
            report.append(f"{selected.name}: {ELSEWHERE[selected.kind]}")
        elif not selected.visible:
            report.append(f"{selected.name}: {NOTHING_CHECKED}")
        else:
            usable = True
    if usable:
        report.append(f"{selected.name} ({selected.kind}, n = {len(selected)})")
        if options.contours and options.can_contour:
            count = options.method == "count"
            _, text = _try("Contours", lambda: net.contours(
                selected.data, options.method, options.levels, options.cell if count else None,
                options.smoothing, options.style))
            report.append(text)
        if options.clusters:
            clusters, text = _try("Clusters", lambda: net.clusters(
                selected.data, options.cluster_density, options.confidence))
            report.append(text)
    for item in sets:
        if not item.visible or not len(item) or item.kind in ELSEWHERE:
            continue
        style = {"color": item.color}
        grouped = clusters is not None and item is selected  # already drawn by group
        if item.kind == "lines":
            if grouped:
                continue
            net.lines(item.data, label=item.name, marker=item.marker, **style)
            continue
        if options.great_circles:
            net.planes(item.data, label=item.name, linewidth=0.8, **style)
        if options.poles and not grouped:
            net.poles(item.data, label=f"{item.name}, poles", marker=item.marker, **style)
    if usable:
        for title, function in (
            ("Mean", lambda: mean_orientation(selected.data, options.confidence)),
            ("Axes", lambda: principal_axes(selected.data)),
        ):
            report.append(_try(title, function)[1])
        if options.statistics:
            fold = None
            if options.margin:
                fold, text = _try("Error margin", lambda: girdle_axis(selected.data))
                report.append(text)
            _try("Statistics", lambda: net.statistics(
                selected.data, options.confidence, margin=fold is not None))
    if options.legend and net.ax.get_legend_handles_labels()[0]:
        net.legend()
    return net, "\n\n".join(report)


def draw_rose(figure, sets, options):
    """Draw one rose diagram for each visible data set, side by side.

    Returns the diagrams and the results as text.
    """
    figure.clear()
    sets = [item for item in sets if item.kind not in (*FOLD_KINDS, *STRAIN_KINDS)]
    shown = [item for item in sets if item.visible and item.used.any()]
    if not shown:
        return [], NOTHING_CHECKED if any(len(item) for item in sets) else ""
    columns = math.ceil(math.sqrt(len(shown)))
    rows = math.ceil(len(shown) / columns)
    roses, report = [], []
    for position, item in enumerate(shown, start=1):
        # A strike has no sense: only lines and directions can be polar.
        polar = options.polar and item.kind not in ("planes", "faults")
        lengths = item.lengths if options.use_lengths else None
        ax = name_axes(figure.add_subplot(rows, columns, position), "rose", item)
        rose, text = _try("Rose diagram", lambda: RoseDiagram(
            item.azimuths, lengths, polar, options.style, options.interval, options.increment,
            fill=options.fill, degrees=options.degrees, ax=ax, color=item.color))
        source = {"planes": "strikes of planes", "lines": "trends of lines",
                  "faults": "strikes of faults"}.get(
            item.kind, "directions")
        if rose is None:
            ax.remove()
        else:
            roses.append(rose)
            if len(shown) > 1:
                ax.set_title(f"{item.name}\n{source}", fontsize=10, color=item.color)
            _, text = _try(
                "Statistics", lambda: circular_statistics(item.azimuths, lengths, polar))
        report.append(f"{item.name} ({source}, n = {len(item.azimuths)})\n{text}")
    return roses, "\n\n".join(report)


def draw_fabric(figure, sets, options):
    """Draw one diagram with a point for each visible data set of planes or lines.

    Returns the diagram, or None, and the results as text.
    """
    figure.clear()
    shown = [item for item in sets if item.visible and len(item)]
    if not shown:
        return None, NOTHING_CHECKED if any(len(item) for item in sets) else ""
    diagram, describe = FABRIC_DIAGRAMS[options.diagram]
    usable, report = [], []
    for item in shown:
        if item.kind in ELSEWHERE:
            text = ELSEWHERE[item.kind]
        else:
            result, text = _try("No result", lambda: describe(item.data))
            if result is not None:
                usable.append(item)
        report.append(f"{item.name} ({item.kind}, n = {len(item)})\n{text}")
    plot = None
    if usable:
        ax = name_axes(figure.add_subplot(), options.diagram)
        plot = diagram([item.data for item in usable], ax=ax)
        for point, item in zip(plot.ax.lines[-len(usable):], usable):
            point.set(color=item.color, marker=item.marker, label=item.name)
        plot.ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False)
    return plot, "\n\n".join(report)
