"""Plots of the window. This file does not depend on the window."""

from dataclasses import dataclass

from ..rose import RoseDiagram
from ..statistics import circular_statistics, mean_orientation, principal_axes
from ..stereonet import Stereonet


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


def _try(title, function):
    """The result and its text, or the reason why it could not be calculated."""
    try:
        result = function()
    except ValueError as error:
        return None, f"{title}: {error}"
    return result, str(result)


def draw_stereonet(figure, sets, selected, options):
    """Draw the visible sets, and the contours and statistics of the selected one.

    Returns the stereonet and the results as text.
    """
    figure.clear()
    net = Stereonet(options.projection, options.hemisphere, grid=options.grid,
                    degrees=options.degrees, ax=figure.add_subplot())
    report = []
    usable = selected is not None and selected.kind != "directions" and len(selected) > 0
    if usable:
        report.append(f"{selected.name} ({selected.kind}, n = {len(selected)})")
        if options.contours and options.can_contour:
            count = options.method == "count"
            _, text = _try("Contours", lambda: net.contours(
                selected.data, options.method, options.levels, options.cell if count else None,
                options.smoothing, options.style))
            report.append(text)
    for item in sets:
        if not item.visible or not len(item) or item.kind == "directions":
            continue
        style = {"color": item.color}
        if item.kind == "lines":
            net.lines(item.data, label=item.name, marker=item.marker, **style)
            continue
        if options.great_circles:
            net.planes(item.data, label=item.name, linewidth=0.8, **style)
        if options.poles:
            net.poles(item.data, label=f"{item.name}, poles", marker=item.marker, **style)
    if usable:
        for title, function in (
            ("Mean", lambda: mean_orientation(selected.data, options.confidence)),
            ("Axes", lambda: principal_axes(selected.data)),
        ):
            report.append(_try(title, function)[1])
        if options.statistics:
            _try("Statistics", lambda: net.statistics(selected.data, options.confidence))
    if options.legend and net.ax.get_legend_handles_labels()[0]:
        net.legend()
    return net, "\n\n".join(report)


def draw_rose(figure, selected, options):
    """Draw the rose diagram of a data set. Returns the diagram, or None, and the results."""
    figure.clear()
    if selected is None or not len(selected):
        return None, ""
    # A strike has no sense: only lines and directions can be polar.
    polar = options.polar and selected.kind != "planes"
    lengths = selected.lengths if options.use_lengths else None
    ax = figure.add_subplot()
    rose, text = _try("Rose diagram", lambda: RoseDiagram(
        selected.azimuths, lengths, polar, options.style, options.interval, options.increment,
        fill=options.fill, degrees=options.degrees, ax=ax, color=selected.color))
    if rose is None:
        figure.clear()
        return None, text
    source = {"planes": "strikes of planes", "lines": "trends of lines"}.get(
        selected.kind, "directions")
    _, statistics = _try(
        "Statistics", lambda: circular_statistics(selected.azimuths, lengths, polar))
    return rose, f"{selected.name} ({source}, n = {len(selected)})\n\n{statistics}"
