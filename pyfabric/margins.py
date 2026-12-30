"""Error margins by resampling (bootstrap).

The measurements are drawn again many times, with repetition, and the result is
calculated for each draw. The margin holds 95% of these results. It shows only the
effect of the scatter of the data: not a wrong assumption, such as mixed populations.

References:
Efron, B. (1979). Bootstrap methods: another look at the jackknife. Ann. Stat. 7, 1-26.
Michael, A. J. (1987). Use of focal mechanisms to determine stress: a control study.
J. Geophys. Res. 92(B1), 357-368. About 2000 draws for margins of 95%.
"""

import numpy as np

#: Number of draws.
SAMPLES = 2000
#: With fewer measurements, the margins tend to be too narrow.
FEW = 15
_AT_ONCE = 1_000_000  # numbers in memory, so that large data sets also fit


def draws(n):
    """Positions of the measurements in each draw, in blocks of rows.

    The same number of measurements always has the same draws, so that the results
    can be repeated.
    """
    random, rows = np.random.default_rng(1987), max(1, _AT_ONCE // n)
    for start in range(0, SAMPLES, rows):
        yield random.integers(0, n, (min(rows, SAMPLES - start), n))


def limits(values):
    """Limits that hold the 95% of the values in the middle."""
    low, high = np.quantile(values, (0.025, 0.975))
    return float(low), float(high)


def around(axis, vectors):
    """Angle (°) around an axis with 95% of the axes of the draws, and those inside it."""
    angles = np.degrees(np.arccos(np.clip(np.abs(vectors @ axis), 0, 1)))
    limit = float(np.quantile(angles, 0.95))
    return limit, vectors[angles <= limit]
