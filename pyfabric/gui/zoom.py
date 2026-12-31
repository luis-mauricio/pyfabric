"""The zoom of the plots, which is kept when they are drawn again."""

import numpy as np


def name_axes(ax, *name, turned=0):
    """Tell what the axes show. The zoom is kept for axes with the same name.

    Two drawings need different names if the same numbers on their axes have different
    meanings.

    turned: angle of the drawing around the origin, in degrees, counterclockwise. The zoom
        follows it.
    """
    ax._zoom_name, ax._turned = name, turned
    return ax


def limits_of(ax):
    return (*map(float, ax.get_xlim()), *map(float, ax.get_ylim()))


def set_limits(ax, limits):
    ax.set_xlim(limits[:2])
    ax.set_ylim(limits[2:])


def centred(middle, limits):
    """Limits of the same size, with another point in the middle."""
    x, y = map(float, middle)
    width, height = limits[1] - limits[0], limits[3] - limits[2]
    return x - width / 2, x + width / 2, y - height / 2, y + height / 2


def middle_of(limits):
    return (limits[0] + limits[1]) / 2, (limits[2] + limits[3]) / 2


def show_zoom(toolbar, zooms):
    """Zoom axes that are drawn whole, so that the button Home shows them whole again.

    zooms: axes and limits of each one.
    """
    toolbar.update()  # forgets the views of the previous drawing
    if zooms:
        toolbar.push_current()
        for ax, limits in zooms:
            set_limits(ax, limits)
        toolbar.push_current()


class Zooms:
    """Zoom of each diagram of one tab."""

    def __init__(self):
        self._kept = {}

    def read(self, figure):
        """Keep the zoom that the figure has now. Call it before the figure is cleared."""
        for ax in figure.axes:
            name, whole = getattr(ax, "_zoom_name", None), getattr(ax, "_whole", None)
            if name is not None and whole is not None:
                limits = limits_of(ax)
                if np.allclose(limits, whole, rtol=1e-12, atol=0):
                    self._kept.pop(name, None)
                else:
                    self._kept[name] = limits, ax._turned

    def get(self, *name):
        """Limits of the zoom of the axes with this name, or None."""
        return self._kept.get(name, (None,))[0]

    def forget(self):
        self._kept.clear()

    def show(self, figure, toolbar):
        """Zoom the new drawing in the same way as the one before."""
        zooms = []
        for ax in figure.axes:
            name = getattr(ax, "_zoom_name", None)
            if name is not None:
                ax._whole = limits_of(ax)
                if name in self._kept:
                    limits, turned = self._kept[name]
                    if turned != ax._turned:
                        x, y = middle_of(limits)
                        middle = (x + 1j * y) * np.exp(1j * np.radians(ax._turned - turned))
                        limits = centred((middle.real, middle.imag), limits)
                    zooms.append((ax, limits))
        show_zoom(toolbar, zooms)
