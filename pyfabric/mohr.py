"""Mohr diagram for stress, in two or three dimensions."""

import matplotlib.pyplot as plt
import numpy as np


def stress_on_plane(sigma1, sigma2, angle):
    """Normal and shear stress on a plane, in two dimensions.

    sigma1, sigma2: largest and smallest principal stress (compression positive).
    angle: from sigma 1 to the normal of the plane, in degrees.
    """
    _check_order(sigma1, sigma2)
    turn = 2 * np.radians(np.asarray(angle, dtype=float))
    centre, radius = (sigma1 + sigma2) / 2, (sigma1 - sigma2) / 2
    return centre + radius * np.cos(turn), radius * np.sin(turn)


def _check_order(*stresses):
    if not np.all(np.isfinite(stresses)):
        raise ValueError("the stresses must be numbers")
    if any(a < b for a, b in zip(stresses, stresses[1:])):
        raise ValueError("the stresses must be in decreasing order")


class MohrDiagram:
    """Mohr diagram.

    Two dimensions, with one circle:
        mohr = MohrDiagram(100, 20)
        mohr.angle(30)

    Three dimensions, with three half circles, such as for a stress ratio R:
        mohr = MohrDiagram(1, R, 0)
        mohr.points(*resolved_stress(planes, sigma1, sigma3, R))
    """

    def __init__(self, *stresses, ax=None):
        if len(stresses) not in (2, 3):
            raise ValueError("give two or three principal stresses")
        _check_order(*stresses)
        if stresses[0] == stresses[-1]:
            raise ValueError("the principal stresses are equal, so there is no circle")
        self.stresses = stresses
        self.ax = ax = plt.subplots(figsize=(7, 4.5))[1] if ax is None else ax
        self.figure = ax.figure
        flat = len(stresses) == 2
        t = np.linspace(0, 2 * np.pi if flat else np.pi, 361)
        pairs = [(stresses[0], stresses[-1])]
        if not flat:
            pairs += [(stresses[0], stresses[1]), (stresses[1], stresses[2])]
        for i, (high, low) in enumerate(pairs):
            x = (high + low) / 2 + (high - low) / 2 * np.cos(t)
            y = (high - low) / 2 * np.sin(t)
            if not flat:  # the possible stresses are between the three circles
                ax.fill(x, y, color="0.92" if i == 0 else "white", linewidth=0, zorder=1 + i / 10)
            ax.plot(x, y, color="black", linewidth=1.2, zorder=2)
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)
        if stresses[-1] < 0 < stresses[0]:
            ax.axvline(0, color="0.6", linewidth=0.8, zorder=0)
        for i, value in enumerate(stresses):
            # Beside the full circle, or below the half circles.
            side = (1 if i == 0 else -1) if flat else 0
            ax.annotate(f"σ{i + 1}", (value, 0), xytext=(5 * side, -5),
                        textcoords="offset points", va="top",
                        ha={1: "left", 0: "center", -1: "right"}[side])
        ax.margins(x=0.12)
        ax.set_aspect("equal")
        radius = (stresses[0] - stresses[-1]) / 2
        ax.set_ylim(-1.15 * radius if flat else -0.2 * radius, 1.15 * radius)
        ax.set_xlabel("Normal stress σn")
        ax.set_ylabel("Shear stress τ")
        ax.spines[["top", "right"]].set_visible(False)

    def points(self, normal, shear, label=None, **options):
        """Plot normal and shear stresses."""
        style = {"color": "#D55E00", "marker": "o", "markersize": 5, "linestyle": "none",
                 "markeredgecolor": "white", "markeredgewidth": 0.5, "zorder": 3, **options}
        self.ax.plot(np.atleast_1d(normal), np.atleast_1d(shear), label=label, **style)

    def angle(self, angle, **options):
        """Plot the plane whose normal makes this angle with sigma 1, in two dimensions.

        Returns the normal and the shear stress.
        """
        if len(self.stresses) != 2:
            raise ValueError("this needs a diagram with two stresses")
        normal, shear = stress_on_plane(*self.stresses, angle)
        self.ax.plot([sum(self.stresses) / 2, normal], [0, shear], color="0.4", linewidth=1)
        self.points(normal, shear, label=f"{angle:g}°: σn = {normal:.1f}, τ = {shear:.1f}",
                    **options)
        self.ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1, 1))
        return float(normal), float(shear)

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")
