"""Rose diagrams."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle

from .statistics import _directions

_STYLES = ("block", "star", "floating")


def _divides(part, whole):
    return part > 0 and abs(whole / part - round(whole / part)) < 1e-9


def rose_sectors(azimuths, lengths=None, polar=False, interval=20, increment=None):
    """Centre and content of each sector of a rose diagram.

    The content is the number of directions, or the sum of the lengths. Each
    sector includes its first border and not the last one. With increment, the
    sectors overlap: a new one starts every `increment` degrees.
    """
    azimuths, lengths = _directions(azimuths, lengths)
    period = 360 if polar else 180
    if interval > 90 or not _divides(interval, period):
        raise ValueError(f"interval must be at most 90 and divide {period} exactly, got {interval}")
    if increment is not None and not _divides(increment, interval):
        raise ValueError(f"increment must divide the interval ({interval}), got {increment}")
    starts = np.arange(round(period / (increment or interval))) * (increment or interval)
    inside = (azimuths[:, None] - starts) % period < interval
    return starts + interval / 2, lengths @ inside


class RoseDiagram:
    """Rose diagram of horizontal directions.

    rose = RoseDiagram([40, 45, 52, 130])
    rose.save("rose.png")

    lengths: length of each direction, to add lengths instead of counting.
    polar: False (the default) for axes such as strikes, drawn on both sides;
        True for directions with a sense, such as palaeocurrents.
    style: "block" (sectors), "star" (lines between the centres of the sectors)
        or "floating" (overlapping sectors, which give a smoother line).
    interval: width of the sectors, in degrees.
    increment: distance between floating sectors, in degrees.
    fill: True, or the colour of the fill.
    degrees: True writes the degrees around the diagram.
    ax: existing Matplotlib axes, to combine several plots in one figure.

    The longest sector has the radius of the circle; the others are
    proportional to their content. Other options, such as color and linewidth,
    go to Matplotlib.
    """

    def __init__(
        self, azimuths, lengths=None, polar=False, style="block", interval=20, increment=4,
        fill=False, degrees=False, ax=None, **options,
    ):
        if style not in _STYLES:
            raise ValueError(f"style must be one of {_STYLES}, got {style!r}")
        self.centres, self.values = rose_sectors(
            azimuths, lengths, polar, interval, increment if style == "floating" else None
        )
        self.n = np.size(azimuths)
        #: Content of the largest sector, in percent of the data or of the total length.
        self.maximum = float(100 * self.values.max() / _directions(azimuths, lengths)[1].sum())
        self.ax = plt.subplots(figsize=(6, 6))[1] if ax is None else ax
        self.figure = self.ax.figure
        self._draw_frame(degrees)

        centres, radii = self.centres, self.values / self.values.max()
        if not polar:
            centres, radii = np.concatenate([centres, centres + 180]), np.tile(radii, 2)
        if style == "block":
            # The outline of each sector: centre, arc, centre.
            arc = np.linspace(-interval / 2, interval / 2, 21)
            angles = np.concatenate([[c, *(c + arc), c] for c in centres])
            lengths = np.concatenate([[0, *np.full(len(arc), r), 0] for r in radii])
        else:
            angles, lengths = np.append(centres, centres[0]), np.append(radii, radii[0])
        x, y = lengths * np.sin(np.radians(angles)), lengths * np.cos(np.radians(angles))
        if "c" not in options:
            options = {"color": "#0072B2", **options}
        line, = self.ax.plot(x, y, **{"linewidth": 1.5, "zorder": 3, **options})
        if fill is not False and fill is not None:
            self.ax.fill(
                x, y, facecolor=line.get_color() if fill is True else fill, edgecolor="none",
                alpha=0.4, zorder=2,
            )

    def _draw_frame(self, degrees):
        ax = self.ax
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-1.2, 1.2)
        ax.add_patch(Circle((0, 0), 1, facecolor="white", edgecolor="black", linewidth=1.2))
        for angle in range(0, 360, 10 if degrees else 90):
            x, y = np.sin(np.radians(angle)), np.cos(np.radians(angle))
            end = 1.03 if angle % 90 == 0 else 1.015
            ax.plot([x, end * x], [y, end * y], color="black", linewidth=1.2)
            if degrees and angle:  # N marks the zero
                ax.text(1.08 * x, 1.08 * y, angle, ha="center", va="center", fontsize=7)
        ax.text(0, 1.05, "N", ha="center", va="bottom", fontsize=12)
        ax.text(
            0, -1.13 if degrees else -1.07, f"n = {self.n}, maximum = {self.maximum:.1f}%",
            ha="center", va="top", fontsize=8, color="0.35",
        )

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")
