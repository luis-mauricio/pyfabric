"""Mohr diagrams: stress, in two or three dimensions, and strain in two dimensions."""

from dataclasses import dataclass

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


class _Diagram:
    def points(self, normal, shear, label=None, **options):
        """Plot points, from their values on the two axes."""
        style = {"color": "#D55E00", "marker": "o", "markersize": 5, "linestyle": "none",
                 "markeredgecolor": "white", "markeredgewidth": 0.5, "zorder": 3, **options}
        self.ax.plot(np.atleast_1d(normal), np.atleast_1d(shear), label=label, **style)

    def _radius(self, centre, x, y, label, options):
        self.ax.plot([centre, x], [0, y], color="0.4", linewidth=1)
        self.points(x, y, label=label, **options)
        self.ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1, 1))

    def save(self, path, dpi=300):
        """Save the figure. The extension sets the format: .png, .svg or .pdf."""
        self.figure.savefig(path, dpi=dpi, bbox_inches="tight")


class MohrDiagram(_Diagram):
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

    def angle(self, angle, **options):
        """Plot the plane whose normal makes this angle with sigma 1, in two dimensions.

        Returns the normal and the shear stress.
        """
        if len(self.stresses) != 2:
            raise ValueError("this needs a diagram with two stresses")
        normal, shear = stress_on_plane(*self.stresses, angle)
        self._radius(sum(self.stresses) / 2, normal, shear,
                     f"{angle:g}°: σn = {normal:.1f}, τ = {shear:.1f}", options)
        return float(normal), float(shear)


@dataclass(frozen=True)
class LineStrain:
    """Results of strain_along_line."""

    #: Elongation of the line (0.5 = 50% longer).
    elongation: float
    #: Shear strain, γ.
    shear_strain: float
    #: Shear angle, ψ, in degrees.
    shear_angle: float

    def __str__(self):
        return (f"elongation {100 * self.elongation:.1f}%, shear strain {self.shear_strain:.3f}, "
                f"shear angle {self.shear_angle:.1f}°")


def _reciprocals(e1, e2):
    """Reciprocal quadratic elongations, λ' = 1 / (1 + e)², of the long and short axes."""
    if not (np.isfinite([e1, e2]).all() and e1 >= e2 > -1):
        raise ValueError("the elongations must be in order, e1 >= e2, and above -1 (-100%)")
    return 1 / (1 + e1) ** 2, 1 / (1 + e2) ** 2


def strain_along_line(e1, e2, angle):
    """Elongation and shear strain of one line, in two dimensions.

    e1, e2: elongations along the long and the short axis of the strain ellipse
        (0.2 = 20% longer, -0.3 = 30% shorter).
    angle: from the long axis to the line, after the strain, in degrees. The shear
        has the sign of the angle.
    """
    long, short = _reciprocals(e1, e2)
    turn = 2 * np.radians(float(angle))
    reciprocal = (long + short) / 2 - (short - long) / 2 * np.cos(turn)
    shear = (short - long) / 2 * np.sin(turn) / reciprocal
    return LineStrain(float(reciprocal**-0.5 - 1), float(shear),
                      float(np.degrees(np.arctan(shear))))


class StrainMohrDiagram(_Diagram):
    """Mohr diagram for strain in two dimensions: γ/λ against 1/λ.

    λ = (1 + e)² is the quadratic elongation. e1 and e2 are the elongations along the
    long and the short axis of the strain ellipse:
        mohr = StrainMohrDiagram(0.2, -0.3)
        mohr.angle(-23)

    With the measured axes of an ellipse, if the area did not change:
        mohr = StrainMohrDiagram.from_axes(12, 5)
    """

    def __init__(self, e1, e2, ax=None):
        self._ends = long, short = _reciprocals(e1, e2)
        if long == short:
            raise ValueError("the elongations are equal, so there is no circle")
        self.elongations = e1, e2
        self.ax = ax = plt.subplots(figsize=(7, 4.5))[1] if ax is None else ax
        self.figure = ax.figure
        centre, radius = (long + short) / 2, (short - long) / 2
        t = np.linspace(0, 2 * np.pi, 361)
        ax.plot(centre + radius * np.cos(t), radius * np.sin(t), color="black", linewidth=1.2,
                zorder=2)
        ax.axhline(0, color="black", linewidth=0.8, zorder=2)
        for value, name, side in ((long, "1/λ1", "right"), (short, "1/λ2", "left")):
            ax.annotate(name, (value, 0), xytext=(-5 if side == "right" else 5, -5),
                        textcoords="offset points", va="top", ha=side)
        ax.margins(x=0.18)
        ax.set_aspect("equal")
        ax.set_ylim(-1.15 * radius, 1.15 * radius)
        ax.set_xlabel("Reciprocal quadratic elongation 1/λ")
        ax.set_ylabel("γ/λ")
        ax.spines[["top", "right"]].set_visible(False)

    @classmethod
    def from_axes(cls, long, short, ax=None):
        """From the axes of an ellipse that was a circle, if its area did not change."""
        if not (np.isfinite([long, short]).all() and long >= short > 0):
            raise ValueError("the axes must be in order, long >= short, and above 0")
        size = np.sqrt(long * short)
        return cls(long / size - 1, short / size - 1, ax=ax)

    def angle(self, angle, **options):
        """Plot the line at this angle from the long axis, after the strain.

        Returns the result of strain_along_line.
        """
        result = strain_along_line(*self.elongations, angle)
        x = (1 + result.elongation) ** -2
        label = (f"{angle:g}°: e = {100 * result.elongation:.1f}%, "
                 f"γ = {result.shear_strain:.3f}")
        self._radius(sum(self._ends) / 2, x, result.shear_strain * x, label, options)
        return result
