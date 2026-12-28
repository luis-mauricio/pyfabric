"""Objects and pictures deformed in the shear box. This file does not depend on the window.

The box goes from 0, 0 to its width and height, with y upwards. The bottom does not move.
"""

from dataclasses import dataclass, field, replace

import numpy as np

from ..shear import _displacement, flatten, flatten_image, simple_shear, simple_shear_image

#: Shapes drawn with the mouse, from one corner or end to the other.
SHAPES = {"circle": "Circle", "ellipse": "Ellipse", "square": "Square",
          "rectangle": "Rectangle", "line": "Line"}
#: Pictures are reduced to this size, in pixels, to follow the controls.
_LARGEST = 1200
_WIDEST = 20000


@dataclass
class Step:
    angle: float = 0.0  #: of shear, in degrees; positive moves the top to the right
    factor: float = 1.0  #: from 1 to 50, how much the shear grows towards the top
    percent: float = 100.0  #: final height
    shear_first: bool = True

    @property
    def matrix(self):
        """The deformation, or None if it is not the same at every height."""
        if self.factor != 1 and self.angle != 0:
            return None
        shear = np.array([[1, np.tan(np.radians(self.angle))], [0, 1]])
        part = self.percent / 100
        flattening = np.diag([1 / part, part])
        return flattening @ shear if self.shear_first else shear @ flattening


def shape(kind, start, end):
    """Points along a shape, close enough to become curves. Lines are not closed."""
    (x1, y1), (x2, y2) = start, end
    if kind == "line":
        return np.linspace(start, end, 41)
    if kind in ("square", "circle"):  # equal sides, towards the pointer
        side = min(abs(x2 - x1), abs(y2 - y1))
        x2, y2 = x1 + np.copysign(side, x2 - x1), y1 + np.copysign(side, y2 - y1)
    if kind in ("circle", "ellipse"):
        t = np.linspace(0, 2 * np.pi, 121)
        return np.column_stack([(x1 + x2) / 2 + (x2 - x1) / 2 * np.cos(t),
                                (y1 + y2) / 2 + (y2 - y1) / 2 * np.sin(t)])
    corners = np.array([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], dtype=float)
    return np.vstack([np.linspace(a, b, 31) for a, b in zip(corners, corners[1:])])


@dataclass
class ShearBox:
    """What is in the box. `deformed` gives another box and does not change this one."""

    width: float = 400
    height: float = 300
    objects: list = field(default_factory=list)  #: points of each object
    picture: np.ndarray | None = None
    left: float = 0  #: x of the left side of the picture
    frame: np.ndarray = None  #: outline of the box

    def __post_init__(self):
        if self.frame is None:
            self.frame = shape("rectangle", (0, 0), (self.width, self.height))

    @classmethod
    def of_picture(cls, pixels):
        pixels = np.asarray(pixels)
        every = int(np.ceil(max(pixels.shape[:2]) / _LARGEST))
        pixels = pixels[::every, ::every]
        return cls(pixels.shape[1], pixels.shape[0], picture=pixels)

    def inside(self, x, y):
        """The closest point of the area where objects can be drawn."""
        return (float(np.clip(x, self.frame[:, 0].min(), self.frame[:, 0].max())),
                float(np.clip(y, 0, self.height)))

    @property
    def extent(self):
        """Sides of the picture: left, right, bottom and top."""
        return self.left, self.left + self.picture.shape[1], 0, self.height

    def deformed(self, step):
        if step.shear_first:
            return self._sheared(step)._flattened(step)
        return self._flattened(step)._sheared(step)

    def _sheared(self, step):
        if step.angle == 0:
            return self
        top = float(_displacement(self.height, self.height, step.angle, step.factor))
        self._check_width(abs(top) + (0 if self.picture is None else self.picture.shape[1]))

        def move(points):
            return simple_shear(points, step.angle, step.factor, base=0, height=self.height)

        picture, left = self.picture, self.left
        if picture is not None:
            picture = simple_shear_image(picture, step.angle, step.factor)
            left += min(0.0, top)
        return replace(self, objects=[move(one) for one in self.objects], picture=picture,
                       left=left, frame=move(self.frame))

    def _flattened(self, step):
        if step.percent == 100:
            return self
        part = step.percent / 100
        self._check_width((0 if self.picture is None else self.picture.shape[1]) / part)
        picture = None if self.picture is None else flatten_image(self.picture, step.percent)
        return replace(
            self, width=self.width / part, height=self.height * part,
            objects=[flatten(one, step.percent, origin=(0, 0)) for one in self.objects],
            picture=picture, left=self.left / part,
            frame=flatten(self.frame, step.percent, origin=(0, 0)))

    def _check_width(self, width):
        if self.picture is not None and width > _WIDEST:
            raise ValueError("the picture would be too wide: use a smaller deformation")


def strain_ellipse(matrix):
    """Axial ratio and direction of the ellipse that a circle becomes, from -90 to 90."""
    directions, lengths, _ = np.linalg.svd(matrix)
    x, y = directions[:, 0]
    angle = np.degrees(np.arctan2(y, x))
    return float(lengths[0] / lengths[1]), float((angle + 90) % 180 - 90)


def describe(matrices):
    """Text about the last step and, if there are others, about all of them together."""
    def ellipse(matrix, start):
        ratio, angle = strain_ellipse(matrix)
        if ratio < 1.0005:
            return f"{start} stays a circle"
        return f"{start} becomes an ellipse with R = {ratio:.2f} and long axis at {angle:.0f}°"

    if matrices[-1] is None:
        return "The strain is not the same at every height"
    texts = [ellipse(matrices[-1], "In this step, a circle" if len(matrices) > 1 else "A circle")]
    if len(matrices) > 1 and all(matrix is not None for matrix in matrices):
        total = np.eye(2)
        for matrix in matrices:
            total = matrix @ total
        texts.append(ellipse(total, "In all the steps, it"))
    return ". ".join(texts)
