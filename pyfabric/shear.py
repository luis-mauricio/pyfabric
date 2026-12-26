"""Shear box: simple shear and flattening of points and pictures.

The bottom stays in place in both. The area does not change (plane strain).
"""

import numpy as np

# Fabric8 multiplies the shear at the top of the box by exp(0.0391 * (factor - 1)).
_GROWTH = 0.0391


def _points(points):
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or not len(points):
        raise ValueError("points must be a list of (x, y)")
    if not np.isfinite(points).all():
        raise ValueError("points has missing or infinite values")
    return points


def _picture(image):
    image = np.asarray(image)
    if image.ndim not in (2, 3) or 0 in image.shape:
        raise ValueError("image must be a picture, such as the result of plt.imread")
    return image


def _displacement(height, total, angle, factor):
    if not -90 < angle < 90:
        raise ValueError(f"angle must be between -90 and 90, got {angle}")
    if not 1 <= factor <= 50:
        raise ValueError(f"factor must be from 1 to 50, got {factor}")
    part = height / total if total > 0 else 0
    return height * np.tan(np.radians(angle)) * np.exp(_GROWTH * (factor - 1) * part)


def _percent(percent):
    if not 0 < percent <= 100:
        raise ValueError(f"percent must be above 0 and at most 100, got {percent}")
    return percent / 100


def simple_shear(points, angle, factor=1, base=None, height=None):
    """Simple shear of points: each one moves sideways, in proportion to its height.

    points: a list of (x, y), with y upwards.
    angle: shear angle, in degrees. Positive moves the top to the right. The shear
        strain is the tangent of this angle.
    factor: 1 for homogeneous shear. From 1 to 50, the shear grows towards the top,
        and straight lines become curves. 50 is about 7 times more at the top.
    base: y of the line that does not move. The default is the lowest point.
    height: height of the box, used only by factor. The default is that of the
        points. To deform several objects together, give the same base and height.
    """
    points = _points(points)
    base = points[:, 1].min() if base is None else base
    above = points[:, 1] - base
    height = above.max() if height is None else height
    return points + np.column_stack(
        [_displacement(above, height, angle, factor), np.zeros(len(points))])


def flatten(points, percent, origin=None):
    """Flattening (pure shear) of points: shorter upwards and longer sideways.

    points: a list of (x, y), with y upwards.
    percent: final height, in % of the original. With 50, the width doubles.
    origin: point that does not move. The default is the lower left corner.
    """
    points = _points(points)
    part = _percent(percent)
    origin = points.min(axis=0) if origin is None else np.asarray(origin, dtype=float)
    return origin + (points - origin) * [1 / part, part]


def simple_shear_image(image, angle, factor=1):
    """Simple shear of a picture. Returns a wider picture, with a white background.

    image: the result of plt.imread, for example. See simple_shear for the others.
    """
    image = _picture(image)
    rows, columns = image.shape[:2]
    above = np.arange(rows - 1, -1, -1)
    moves = np.rint(_displacement(above, rows - 1, angle, factor)).astype(int)
    moves -= moves.min()
    white = np.iinfo(image.dtype).max if image.dtype.kind in "iu" else 1
    result = np.full((rows, columns + moves.max(), *image.shape[2:]), white, dtype=image.dtype)
    for row, move in enumerate(moves):
        result[row, move:move + columns] = image[row]
    return result


def flatten_image(image, percent):
    """Flattening (pure shear) of a picture. See flatten for percent."""
    image = _picture(image)
    part = _percent(percent)
    rows, columns = image.shape[:2]
    new_rows, new_columns = max(1, round(rows * part)), round(columns / part)
    down = (np.arange(new_rows) + 0.5) * rows / new_rows
    across = (np.arange(new_columns) + 0.5) * columns / new_columns
    return image[down.astype(int)][:, across.astype(int)]
