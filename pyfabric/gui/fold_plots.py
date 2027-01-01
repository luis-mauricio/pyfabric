"""Plots of folds and points clicked on pictures. This file does not depend on the window."""

import re
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from ..fabric_shape import _MARKERS
from ..folds import FourierDiagram, ThicknessDiagram, _upright, dip_isogons, fold_shape
from ..pictures import picture_points
from ..stereonet import _COLOURS
from .data import DataSet
from .plots import NOTHING_CHECKED, _try
from .zoom import name_axes

#: Diagram for each kind of data.
DIAGRAMS = {"folds": "fourier", "boundary": "isogons", "thicknesses": "thickness"}
#: Kinds of data that each diagram uses.
_USES = {"fourier": ("folds",), "isogons": ("boundary",),
         "thickness": ("thicknesses", "boundary")}


@dataclass
class FoldOptions:
    diagram: str = "fourier"
    upper: DataSet | None = None  #: boundaries of the layer, for the isogons
    lower: DataSet | None = None
    #: Name, upper and lower boundary of each layer, to show all those of a section.
    layers: tuple = ()
    step: float = 10
    tilt: float = 0
    tolerance: float = 0  #: error of the points; 0 is automatic
    limbs: bool = True  #: thickness of the limbs, calculated from the isogons
    numbers: bool = True  #: row of each fold in the Fourier diagram


def draw_folds(figure, sets, options):
    """Draw a diagram of folds. Returns what was drawn, or None, and the results as text."""
    figure.clear()
    if options.diagram == "fourier":
        return _draw_fourier(figure, sets, options)
    if options.layers and (options.limbs or options.diagram == "isogons"):
        return _draw_section(figure, sets, options)
    isogons, text = None, _missing_boundary(sets)
    if options.upper is not None and options.lower is not None:
        isogons, text = _try("Isogons", lambda: dip_isogons(
            options.upper.values, options.lower.values, options.step, options.tilt,
            options.tolerance or None))
        smooth = ""
        if options.tolerance:
            smooth = f"\nSmoothed: up to {options.tolerance:g} from the points"
        elif isogons is not None and isogons.tolerance:
            smooth = (f"\nSmoothed automatically: up to {isogons.tolerance:g} from the points, "
                      "the least that leaves one hinge")
        text = f"{options.upper.name} and {options.lower.name}{smooth}\n{text}"
    if options.diagram == "isogons":
        if isogons is not None:
            ax = isogons.plot(name_axes(
                figure.add_subplot(), "isogons", options.upper, options.lower,
                turned=options.tilt))
            ax.set_title(f"{options.upper.name} and {options.lower.name}", fontsize=10)
        else:
            layer = [item for item in (options.upper, options.lower) if item is not None]
            _draw_boundaries(figure, layer if len(layer) == 2 else sets)
        return isogons, text
    return _draw_thickness(figure, sets, options, isogons, text)


@lru_cache(maxsize=100)
def _isogons(upper, lower, step, tilt, tolerance):
    """Isogons of a layer, and their text: kept, because a section can take a second.

    upper, lower: bytes of the points.
    """
    points = (np.frombuffer(values).reshape(-1, 2) for values in (upper, lower))
    return _try("No isogons", lambda: dip_isogons(*points, step, tilt, tolerance or None))


def _draw_section(figure, sets, options):
    """All the layers of a section: their isogons in one drawing, or their thicknesses.

    Returns the isogons of each layer, or None for a layer without them.
    """
    every, lines, problems = [], [], []
    for i, (name, upper, lower) in enumerate(options.layers, start=1):
        isogons, text = _isogons(
            *(array.tobytes() for array in (upper.values, lower.values)),
            options.step, upper.tilt, upper.tolerance)
        every.append(isogons)
        if isogons is None:
            problems.append(f"{i}: {name}\n{text}")
            continue
        notes = [f"thickness at the hinge {isogons.thickness[isogons.dips == 0][0]:.3f}"]
        if isogons.tolerance:
            how = "smoothed" if upper.tolerance else "smoothed automatically"
            notes.append(f"{how}: up to {isogons.tolerance:g} from the points")
        if isogons.tilt:
            notes.append(f"axial plane {isogons.tilt:g}°")
        lines.append(f"{i}: {name}\n   " + "\n   ".join(notes))
    report = [f"{len(every) - len(problems)} of {len(every)} layers with isogons", *lines,
              *problems]
    if lines:
        report.insert(1 + len(lines), _ratio_table(every))
    if options.diagram == "isogons":
        _draw_all_isogons(figure, sets, options.layers, every)
        return every, "\n\n".join(report)
    typed, more = _typed_thicknesses(sets)
    if lines or typed:
        _draw_limbs(figure, options.layers, every, typed)
    return every, "\n\n".join(report + more)


def _ratio_table(every):
    """Relative thickness of all the layers: one column for each, with its number.

    The columns have tabs, and are at most five, to fit in the box of the results.
    """
    known = [(i, dict(zip(one.dips, one.ratios)))
             for i, one in enumerate(every, start=1) if one is not None]
    tables = ["Relative thickness t'α of each layer. Negative dips: left limb"]
    for some in (known[first:first + 5] for first in range(0, len(known), 5)):
        dips = sorted({dip for _, ratios in some for dip in ratios})
        tables.append("\n".join("\t".join(row) for row in [
            ["dip", *(str(i) for i, _ in some)],
            *([f"{dip:g}", *(f"{ratios[dip]:.3f}" if dip in ratios else "–"
                             for _, ratios in some)] for dip in dips)]))
    return "\n\n".join(tables)


def _layer_style(i, upper):
    """Colour and marker of a layer. The markers change when the colours start again."""
    return {"color": upper.color, "marker": _MARKERS[i // len(_COLOURS) % len(_MARKERS)]}


def _draw_all_isogons(figure, sets, layers, every):
    """The section as it is in the file, without turning it."""
    ax = name_axes(figure.add_subplot(), "all isogons", layers[0][1].section)
    drawn = []
    # The dips are written only once, outside: an isogon goes on in the next layer.
    top = max((i for i, one in enumerate(every, start=1) if one is not None), default=None,
              key=lambda i: layers[i - 1][1].values[:, 1].max())
    for i, ((_, upper, lower), isogons) in enumerate(zip(layers, every), start=1):
        if isogons is None:
            continue
        isogons.plot(ax, color=upper.color, dips=i == top, upright=False)
        drawn += [upper, lower]
        left = (isogons.upper[0] + isogons.lower[0]) / 2
        ax.annotate(str(i), left @ _upright(isogons.tilt).T, ha="center",
                    va="center", fontsize=8, color=upper.color, zorder=6,
                    bbox={"boxstyle": "circle,pad=0.15", "facecolor": "white",
                          "edgecolor": upper.color, "linewidth": 0.6})
    for item in _boundaries(sets):  # those without isogons on any side
        if (item.visible and item.section == layers[0][1].section
                and not any(item is one for one in drawn)):
            ax.plot(*item.values.T, color="0.55", linewidth=1)
    ax.set_aspect("equal")
    ax.set_axis_off()


def _draw_limbs(figure, layers, every, typed):
    """One diagram for each limb, with all the layers."""
    axes = figure.subplots(1, 2, sharey=True)
    sides = ("left", "right")
    # Both before the curves: each new diagram starts the shared axis again.
    plots = [ThicknessDiagram(ax=name_axes(ax, "thickness", side)) for ax, side in zip(axes, sides)]
    for ax, side, plot in zip(axes, sides, plots):
        for text in ax.texts:
            text.set_fontsize(7)  # the diagrams are narrower
        for i, ((_, upper, _), isogons) in enumerate(zip(layers, every)):
            if isogons is not None:
                plot.add(*isogons.limb(side), label=str(i + 1), **_layer_style(i, upper))
        for dips, ratios, label, style in typed:
            plot.add(dips, ratios, label=label, **style)
        ax.set_title(f"{side.capitalize()} limb", fontsize=10)
        ax.get_legend().remove()
    axes[1].set_ylabel("")
    # Only the numbers: the names, which are in the results, can be longer than the figure.
    figure.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center",
                  ncols=3 if typed else 8, frameon=False, title="Layer")


def diagrams_for(sets, selected=None):
    """Diagrams of the selected data set or, if it has none, of all the checked ones."""
    shown = [item for item in sets if item.visible and item.kind in DIAGRAMS]
    if any(selected is item for item in shown):
        shown = [selected]
    return [name for name, kinds in _USES.items() if any(item.kind in kinds for item in shown)]


def _boundaries(sets):
    return [item for item in sets if item.kind == "boundary" and len(item)]


def _missing_boundary(sets):
    every = _boundaries(sets)
    checked = sum(item.visible for item in every)
    if checked >= 2:
        return ("The checked boundaries are not the upper and the lower one of the same layer. "
                "Check both of one layer, or choose them in the panel on the right.")
    if len(every) >= 2:
        return "The isogons need two boundaries: check the upper and the lower one in the list."
    return "The isogons need two boundaries: open the upper and the lower one."


def _draw_boundaries(figure, sets):
    """The checked boundaries, while there are no isogons."""
    shown = [item for item in _boundaries(sets) if item.visible]
    if shown:
        ax = name_axes(figure.add_subplot(), "boundaries", *shown)
        for item in shown:
            ax.plot(*item.values.T, color=item.color, marker=item.marker, markersize=4,
                    label=item.name)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.05), ncols=2, frameon=False)


def usable_folds(sets, diagram):
    return [item for item in sets if item.visible and item.kind in _USES[diagram]]


def diagram_with_data(sets, diagram, checked=None):
    """The diagram to show after a change in the check marks.

    It is the one of the data set that was just checked: the last one that the user chose for
    it, or that of its kind. Otherwise it is the same or, if none of its data are checked,
    one that has checked data.
    """
    if checked is not None and checked.kind in DIAGRAMS:
        return checked.diagram or DIAGRAMS[checked.kind]
    kinds = {item.kind for item in sets if item.visible and len(item)}
    if kinds.intersection(_USES[diagram]):
        return diagram
    return next((DIAGRAMS[kind] for kind in DIAGRAMS if kind in kinds), diagram)


def _draw_fourier(figure, sets, options):
    every = [item for item in sets if item.kind == "folds" and len(item)]
    shown = [item for item in every if item.visible]
    if not shown:
        return None, NOTHING_CHECKED if every else (
            "Open a file with quarter folds, or click them on a picture.")
    shapes = [item.data for item in shown]
    plot = FourierDiagram([shape for one in shapes for shape in one],
                          ax=name_axes(figure.add_subplot(), "fourier"))
    points, report, first = plot.ax.lines[-len(plot.points):], [], 0
    for item, one in zip(shown, shapes):
        for i, shape in enumerate(one):
            points[first + i].set(color=item.color, marker=item.marker,
                                  label=item.name if i == 0 else None)
            if options.numbers:
                plot.ax.annotate(str(i + 1), (shape.b3, shape.b1), (6, 4),
                                 textcoords="offset points", fontsize=8, zorder=6)
        first += len(one)
        report.append("\n".join([f"{item.name} (quarter folds, n = {len(item)})",
                                 *(f"{i}: {shape}" for i, shape in enumerate(one, start=1))]))
    # Above and in a box: below the axis, its symbols looked like points of the diagram.
    plot.ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncols=2, title="Data")
    return plot, "\n\n".join(report)


def relative_thickness(item):
    """Dips and thicknesses divided by the thickness at the hinge."""
    dips, thickness = item.values.T
    hinge = thickness[dips == 0]
    if len(hinge) != 1:
        raise ValueError("give one thickness with dip 0, at the hinge")
    return dips, thickness / hinge[0]


def _typed_thicknesses(sets):
    """Curves of the checked data sets of thicknesses, and the text of each one."""
    curves, report = [], []
    for item in sets:
        if item.kind == "thicknesses" and len(item) and item.visible:
            result, message = _try("No curve", lambda: relative_thickness(item))
            if result is not None:
                curves.append((*result, item.name, {"color": item.color, "marker": item.marker}))
                order = np.argsort(result[0])
                message = "\n".join([" dip   t'α", *(
                    f"{dip:4g}  {ratio:.3f}" for dip, ratio in np.column_stack(result)[order])])
            report.append(f"{item.name} (thicknesses, n = {len(item)})\n{message}")
    return curves, report


def _draw_thickness(figure, sets, options, isogons, text):
    every = [item for item in sets if item.kind == "thicknesses" and len(item)]
    curves, report = [], []
    if options.limbs and isogons is not None:
        for side, line in (("left", "--"), ("right", "-")):
            curves.append((*isogons.limb(side), f"{side.capitalize()} limb",
                           {"color": options.upper.color, "linestyle": line}))
        report.append(text)
    typed, more = _typed_thicknesses(sets)
    curves, report = curves + typed, report + more
    if not curves:
        return None, "\n\n".join(report) or (NOTHING_CHECKED if every else text)
    plot = ThicknessDiagram(ax=name_axes(figure.add_subplot(), "thickness"))
    for dips, ratios, label, style in curves:
        plot.add(dips, ratios, label=label, **style)
    plot.ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncols=2, frameon=False)
    return plot, "\n\n".join(report)


# Points clicked on a picture, in pixels and with y down


def _right(level):
    """The two points of the horizontal line, from left to right."""
    return None if level is None else sorted(map(tuple, level))


def level_angle(level):
    """How much the picture has to be turned to be level, in degrees, clockwise."""
    first, second = np.array(_right(level), dtype=float)
    return float(np.degrees(np.arctan2(first[1] - second[1], second[0] - first[0])))


def axial_angle(axial, level=None):
    """Angle between a line on the axial plane and the vertical: positive to the right."""
    first, second = picture_points(axial, right=_right(level))
    x, y = (second - first) * (1 if second[1] > first[1] else -1)
    if abs(y) < 1e-9 * abs(x) or x == y == 0:
        raise ValueError("the axial plane cannot be horizontal")
    return float(np.degrees(np.arctan2(x, y)))


def quarter_fold(points, level=None, vergence=0):
    """Row of a data set of folds, from the inflection point, the hinge and two points."""
    inflection, hinge, *others = picture_points(points, right=_right(level))
    three = np.array([*others, hinge]) - inflection
    x = three[:, 0] - three[:, 1] * np.tan(np.radians(vergence))
    if abs(x[0]) > abs(x[1]):  # clicked in the other order
        three[:2] = three[1::-1]
    row = [*(np.round(three, 2) + 0.0).ravel(), round(vergence, 2)]
    fold_shape(three, vergence=vergence)  # refuses points that are not a fold
    return row


def fold_guides(inflection, hinge, level=None, vergence=0):
    """Lines at 1/3 and 2/3 of the way to the hinge, where the other points should be."""
    right = _right(level)
    turn = picture_points(np.eye(2), right=right)
    x, y = (np.subtract(hinge, inflection)) @ turn
    slope = np.tan(np.radians(vergence))
    lines = [[(part * (x - y * slope) + end * y * slope, end * y) for end in (-0.1, 1.15)]
             for part in (1 / 3, 2 / 3)]
    return np.asarray(inflection) + np.array(lines) @ np.linalg.inv(turn)


def layer_boundaries(upper, lower, level=None):
    """Points of the two boundaries, from the first point of the upper one."""
    top, base = (picture_points(points, right=_right(level)) for points in (upper, lower))
    return np.round(top - top[0], 2) + 0.0, np.round(base - top[0], 2) + 0.0  # no -0


_SIDES = {"upper": "upper", "top": "upper", "superior": "upper", "topo": "upper",
          "lower": "lower", "bottom": "lower", "base": "lower", "inferior": "lower"}
_SIDE = re.compile(rf"(?<![^\W_])({'|'.join(_SIDES)})(?![^\W_])", re.IGNORECASE)


def layer_and_side(name):
    """Name of the layer, and "upper", "lower" or None: "fold 1, upper" is of "fold 1"."""
    found = _SIDE.search(name)
    if found is None:
        return name, None
    rest = (name[:found.start()].strip(" ,;_-"), name[found.end():].strip(" ,;_-"))
    return " ".join(part for part in rest if part), _SIDES[found[1].lower()]


def find_layers(sets):
    """Name, upper and lower boundary of each layer with both boundaries checked.

    The names tell which boundaries belong together. Two boundaries with other names are
    a layer if there are only these two: the higher one is the upper. In a section with more
    boundaries, each one makes a layer with the next one.
    """
    groups, others = {}, []
    for item in _boundaries(sets):
        if item.visible:
            name, side = layer_and_side(item.name)
            if side is None:
                others.append(item)
            else:
                groups.setdefault(name, {"upper": [], "lower": []})[side].append(item)
    layers, sections = [], {}
    for name, sides in groups.items():
        for i, (upper, lower) in enumerate(zip(sides["upper"], sides["lower"])):
            title = name or "layer"
            layers.append((title if i == 0 else f"{title} ({i + 1})", upper, lower))
    paired = [item for _, *layer in layers for item in layer]
    for item in _boundaries(sets):  # also those not checked, to keep the order
        if item.section is not None:
            sections.setdefault(item.section, []).append(item)
    in_order = [pair for section in sections.values()
                if not any(item is one for item in section for one in paired)
                for pair in zip(section, section[1:]) if all(item.visible for item in pair)]
    if not layers and not sections and not groups and len(others) == 2:
        in_order.append(others)
    for pair in in_order:
        lower, upper = sorted(pair, key=lambda item: item.values[:, 1].mean())
        layers.append((f"{upper.name} and {lower.name}", upper, lower))
    return layers


def find_sections(layers):
    """Layers of each section with more than one. Only these have the same origin."""
    sections = {}
    for layer in layers:
        _, upper, lower = layer
        if upper.section is not None and upper.section == lower.section:
            sections.setdefault(upper.section, []).append(layer)
    return {name: tuple(some) for name, some in sections.items() if len(some) > 1}


def choose_section(layers, upper, recent=None):
    """All the layers of the section of a data set just checked or selected, or of the same.

    It is empty if the data belong to a layer that is alone.
    """
    sections = find_sections(layers)
    for item in (recent, upper):
        if item is not None and any(item is one for _, *pair in layers for one in pair):
            return sections.get(item.section, ())
    return next(reversed(sections.values()), ())


def choose_layer(layers, upper, lower, recent=None):
    """The layer of a data set just checked or selected, the same one or the last one."""
    current = any(upper is top and lower is base for _, top, base in layers)
    if current and (recent is upper or recent is lower):
        return upper, lower
    for _, *pair in reversed(layers):
        if any(recent is item for item in pair):
            return tuple(pair)
    if current:
        return upper, lower
    return layers[-1][1:] if layers else (None, None)
