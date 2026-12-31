"""Plots of faults and stress. This file does not depend on the window."""

import warnings
from dataclasses import dataclass

import numpy as np

from ..fault_tensors import kinematic_axes, stress_inversion
from ..faults import (
    _LARGE_CORRECTION, _axes_matrix, _deviations, _fluctuation, _up, resolved_stress,
    right_dihedra, stress_axes, stress_ratio,
)
from ..mohr import MohrDiagram
from ..orientation import Line
from ..stereonet import Stereonet
from .plots import NOTHING_CHECKED
from .zoom import name_axes

#: Diagrams drawn on a stereonet, and the others.
ON_NET = ("striations", "hoeppener", "dihedra", "kinematic")
DIAGRAMS = (*ON_NET, "ratio", "mohr")


@dataclass
class FaultOptions:
    diagram: str = "striations"
    axes_from: str = "dihedra"  #: or "inversion", or "given" to use sigma1 and sigma3 below
    margins: bool = False  #: error margins, only with the inversion
    sigma1: Line | None = None
    sigma3: Line | None = None
    method: str = "iteration"  #: or "typed", to use ratio
    ratio: float = 0.5
    lines: bool = True
    second: bool = False  #: theoretical lines for a second ratio
    second_ratio: float = 0.5
    smooth: bool = False
    style: str = "steps"
    projection: str = "equal_area"
    hemisphere: str = "lower"
    legend: bool = True


@dataclass(frozen=True)
class Stress:
    """Result of solve_stress. What could not be calculated is None."""

    report: str
    axes: Line | None = None  #: sigma 1, 2 and 3
    ratio: float | None = None
    result: object = None  #: of stress_ratio, or None with a typed ratio
    deviations: np.ndarray | None = None  #: of all faults, also the unchecked ones
    sense_agrees: np.ndarray | None = None
    inversion: object = None  #: result of stress_inversion, if it was used


def solve_stress(item, options):
    """Axes, ratio and deviations of a data set of faults, with the checked ones."""
    faults = item.used_data
    n = len(faults)
    if not n:
        return Stress("No fault is checked.")
    report, axes, result, inversion = [], None, None, None
    dihedra = right_dihedra(faults)
    if options.axes_from != "inversion" or options.diagram == "dihedra":
        report.append(str(dihedra))
    if options.axes_from == "inversion":
        try:
            inversion = stress_inversion(faults, margins=options.margins)
        except ValueError as error:
            report.append(f"Inversion: {error}")
            return Stress("\n\n".join(report))
        axes = Line.from_vector(np.array([
            axis.vector for axis in (inversion.sigma1, inversion.sigma2, inversion.sigma3)]))
        report.append(inversion.axes_text())
    try:
        if options.axes_from == "given":
            if options.sigma1 is None or options.sigma3 is None:
                raise ValueError("give σ1 and σ3")
            with warnings.catch_warnings():  # the report tells it
                warnings.simplefilter("ignore")
                axes = stress_axes(options.sigma1, options.sigma3)
            off = np.degrees(np.arccos(min(1, abs(axes[2].vector @ options.sigma3.vector))))
            moved = (f"\nσ3 was moved by {off:.0f}°, to be perpendicular to σ1"
                     if off >= 0.5 else "")
            report.append(
                f"Axes given: σ1 {axes[0]}, σ2 {axes[1]}, σ3 {axes[2]}{moved}")
        elif inversion is None:
            axes = Line.from_vector(np.array([
                axis.vector for axis in (dihedra.sigma1, dihedra.sigma2, dihedra.sigma3)]))
        if options.method == "typed":
            ratio = options.ratio
            angles = _deviations(_up(faults.plane), np.atleast_2d(faults.slip),
                                 _axes_matrix(axes[0], axes[2]), ratio)
            against = int(np.count_nonzero(angles > 90))
            text = f"R = {ratio:.2f} (typed), fluctuation {_fluctuation(angles):.1f}°"
            if against:
                text += f"\n{against} of {n} faults moved against the expected sense"
            report.append(text)
        else:
            result = stress_ratio(faults, axes[0], axes[2], options.method)
            ratio = result.ratio
            report.append(str(result))
    except ValueError as error:
        report.append(f"Stress ratio: {error}")
        return Stress("\n\n".join(report), axes, inversion=inversion)
    if inversion is not None and options.margins:
        report.append(inversion.margins_text(ratio=options.method == "iteration"))
    every = item.data
    angles = _deviations(_up(every.plane), np.atleast_2d(every.slip),
                         _axes_matrix(axes[0], axes[2]), ratio)
    return Stress("\n\n".join(report), axes, ratio, result,
                  np.minimum(angles, 180 - angles), angles <= 90, inversion)


def draw_faults(figure, item, options, stress=None):
    """Draw the diagram of a data set of faults. The unchecked faults are grey.

    Returns the stereonet, or None for the diagrams without one, and the results as text.
    """
    figure.clear()
    if item is None:
        return None, ""
    if item.kind != "faults":
        return None, f"{item.name}: select a data set of faults."
    if not len(item):
        return None, ""
    if not item.visible:
        return None, f"{item.name}: {NOTHING_CHECKED}"
    stress = solve_stress(item, options) if stress is None else stress
    faults, others = item.used_data, item.data[~item.used]
    n = len(faults)
    unchecked = f", {len(others)} unchecked" if len(others) else ""
    report = [f"{item.name} (faults, n = {n}{unchecked})"]
    large = int(np.count_nonzero(item.data.correction > _LARGE_CORRECTION))
    if large:
        report.append(f"{large} striation(s) more than {_LARGE_CORRECTION}° away from the fault "
                      "plane: check the measurements.")
    kinematic = options.diagram == "kinematic"
    if kinematic and n:
        report.append(str(kinematic_axes(faults)))
    else:
        report.append(stress.report)
    net, notes = None, []
    if options.diagram in ON_NET:
        net = _draw_net(figure, item, faults, others, options, stress, notes)
    elif stress.ratio is None:
        notes.append("This diagram needs σ1, σ3 and R.")
    elif options.diagram == "ratio":
        if stress.result is None:
            notes.append("Choose a method to calculate R, to see its diagram.")
        else:
            stress.result.plot(
                name_axes(figure.add_subplot(), "ratio", stress.result.method))
    else:
        mohr = MohrDiagram(1, stress.ratio, 0, ax=name_axes(figure.add_subplot(), "mohr"))
        mohr.points(*resolved_stress(faults.plane, stress.axes[0], stress.axes[2], stress.ratio),
                    color=item.color)
    return net, "\n\n".join(report + notes)


def _draw_net(figure, item, faults, others, options, stress, notes):
    dihedra = options.diagram == "dihedra"
    projection, hemisphere = options.projection, options.hemisphere
    if dihedra:  # only possible in this net
        projection, hemisphere = "equal_area", "lower"
    net = Stereonet(projection, hemisphere, ax=name_axes(figure.add_subplot(), "net"))
    if options.diagram == "kinematic":
        if len(faults):
            net.kinematic_axes(faults)
    elif dihedra:
        if len(faults):
            net.dihedra(faults, style=options.style, smooth=options.smooth, axes=False)
    else:
        if options.diagram == "hoeppener" and options.lines and stress.ratio is not None:
            net.slip_lines(stress.axes[0], stress.axes[2], stress.ratio, color="0.6")
            if options.second:
                net.slip_lines(stress.axes[0], stress.axes[2], options.second_ratio,
                               color="#E69F00")
        plot = net.hoeppener if options.diagram == "hoeppener" else net.faults
        if len(faults):
            plot(faults, label=item.name, color=item.color)
        if len(others):  # on top, to be found and checked again
            plot(others, label="Unchecked", color="0.6")
    if options.diagram == "kinematic":
        pass  # they show strain: the axes of the stress would be confused with them
    elif stress.axes is not None:
        if stress.inversion is not None and options.margins:
            net.stress_margins(stress.inversion)
        else:
            net.stress_axes(stress.axes[0], stress.axes[2])
    elif options.axes_from == "given":  # not valid together: shown to be corrected
        for axis, name in ((options.sigma1, "σ1"), (options.sigma3, "σ3")):
            if axis is not None:
                net._mark(axis.vector, name, "black")
    if options.legend and net.ax.get_legend_handles_labels()[0]:
        net.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncols=2)
    return net


def fault_at(item, line, limit=4):
    """Position of the fault with the pole closest to a line, or None beyond the limit (°)."""
    if item is None or item.kind != "faults" or not len(item):
        return None
    cosines = np.abs(item.data.plane.vector @ line.vector)
    best = int(np.argmax(cosines))
    return best if cosines[best] >= np.cos(np.radians(limit)) else None
