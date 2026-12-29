"""Figure of the window, with everything inside its edges."""

import numpy as np
from matplotlib.figure import Figure
from matplotlib.layout_engine import ConstrainedLayoutEngine


class _Layout(ConstrainedLayoutEngine):
    """Constrained layout that is repeated until the axes stop.

    Matplotlib fits the axes with only two steps for each drawing. This is not always enough
    if their shape is fixed and the legend is beside them: a part of it stays outside.
    """

    def execute(self, fig):
        before = None
        for _ in range(12):
            super().execute(fig)
            # The space for the axes can still change when the axes do not.
            places = np.array([ax.get_position(original).bounds
                               for ax in fig.axes for original in (True, False)])
            if before is not None and len(places) == len(before) and \
                    np.abs(places - before).max(initial=0) * max(fig.bbox.size) < 0.2:
                break
            before = places


def new_figure():
    return Figure(layout=_Layout())
