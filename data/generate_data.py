"""Generate the synthetic example data. Usage: python data/generate_data.py

The correct answer for each data set is defined in ANSWERS before the
measurements are generated. A fixed seed makes the files reproducible.

Axes: x = north, y = east, z = down. Angles in degrees.

This script does not import pyfabric on purpose: the data must stay
independent of the code they are used to test.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FOLDER = Path(__file__).parent
SEED = 2026

ANSWERS = {
    "foliation": {"dip_direction": 120, "dip": 30, "kappa": 50, "n": 50},
    "lineation": {"trend": 210, "plunge": 25, "kappa": 40, "n": 50},
    "fold": {"trend": 40, "plunge": 20, "noise": 4, "n": 60},
    "fractures": {"strikes": (45, 135), "spread": 8, "n": 40},
    "joints": {"planes": ((225, 85), (140, 80), (330, 25)), "kappa": 80, "n": (30, 25, 20),
               "scattered": 10},
    "faults": {"sigma1": (30, 0), "sigma3": (120, 0), "ratio": 0.4, "noise": 5, "n": 40},
    # Similar fold: the thickness divided by that of the hinge is the cosine of the dip.
    "fold_upper": {"thickness": 100, "noise": 0.5, "n": 21},
    "fold_lower": {"thickness": 100, "noise": 0.5, "n": 21},
    # Four quarter folds, with the inflection point at (0, 0).
    "quarter_folds": {"shapes": ("chevron", "sine", "parabola", "semi-ellipse"),
                      "height": (100, 150, 200, 200), "vergence": (0, 0, 20, 0), "width": 100},
    # Objects in a plane after the same strain. Angle from the horizontal, counterclockwise.
    "ellipses": {"ratio": 2, "angle": 30, "initial": (1.2, 2.5), "n": 80},
    "centres": {"ratio": 2, "angle": 30, "width": 600, "height": 400},
    "outlines": {"ratio": 2, "angle": 30, "initial": (1, 2), "n": 60, "corners": 16},
    # Two lines of deformed fossils, perpendicular before the strain.
    "markers": {"ratio": 2, "angle": 30, "noise": 1, "n": 12},
    # Pebbles, in whole numbers: ratios of the axes, with a random error of 8%.
    "ellipsoids": {"xy": 1.5, "yz": 2, "noise": 0.08, "n": 15},
    # Stretched and shortened veins. X and Y are perpendicular, and the volume is constant.
    "veins": {"x": (60, 20), "y": (150, 0), "xy": 3, "yz": 1.5, "noise": 2, "n": 120},
    # Fold with a plunging axis, in an imaginary area. Coordinates and size in minutes.
    "stations": {"axis": (40, 20), "limbs": 50, "noise": 4, "planes": 24, "lines": 8,
                 "centre": (-1350, -2580), "size": 2},
    # Two rocks with different foliations, five measurements in each outcrop.
    "outcrops": {"schist": (120, 30), "gneiss": (200, 60), "kappa": 80, "outcrops": 10,
                 "each": 5},
    # Five boundaries of four layers, from top to bottom. Class of Ramsay and thickness at
    # the hinge of each layer.
    "horizons": {"classes": ("1B", "1C", "2", "3"), "thickness": (40, 40, 50, 40),
                 "noise": 0.03, "n": 25},
}
#: Thickness of a layer with dip a, divided by that of the hinge.
THICKNESS = {"1B": lambda a: np.ones_like(a), "2": np.cos, "3": lambda a: np.cos(a) ** 2,
             "1C": lambda a: np.sqrt(np.cos(a) ** 2 + 0.5 * np.sin(a) ** 2)}

# Picture of an equal-area stereonet, lower hemisphere: size and ends of the east-west
# diameter in pixels, and lines around a fold axis at 040/20.
STEREONET = {
    "size": 500, "west": (40, 260), "east": (460, 260),
    "lines": ((35, 18), (38, 24), (41, 20), (44, 15), (46, 23), (40, 28), (33, 22), (49, 19),
              (150, 40), (290, 62)),
}


def stereonet_picture():
    """Grey levels of the picture: circle, cross in the centre, north mark and points."""
    a = STEREONET
    y, x = np.mgrid[: a["size"], : a["size"]]
    radius = (a["east"][0] - a["west"][0]) / 2
    x, y = x - a["west"][0] - radius, a["west"][1] - y
    distance = np.hypot(x, y)
    dark = abs(distance - radius) <= 1
    dark |= (np.minimum(abs(x), abs(y)) < 1) & (distance <= 8)
    dark |= (abs(x) < 1) & (y >= radius) & (y <= radius + 15)
    for v in (to_vector(*line) for line in a["lines"]):
        north, east = radius * v[:2] / np.sqrt(1 + v[2])
        dark |= np.hypot(x - east, y - north) <= 3.5
    return np.where(dark, 0, 255).astype(np.uint8)


# Picture of a folded layer, not level: a sine curve, turned counterclockwise. The two
# crosses are the inflection points of the upper boundary. Sizes in pixels.
FOLD = {"size": (760, 500), "centre": (380, 230), "height": 120, "width": 150,
        "thickness": 70, "turn": 10}


def fold_picture():
    """Grey levels of the picture. The thickness, measured vertically, is constant."""
    a = FOLD
    y, x = np.mgrid[: a["size"][1], : a["size"][0]]
    x, y = x - a["centre"][0], a["centre"][1] - y
    turn = np.radians(a["turn"])
    x, y = x * np.cos(turn) + y * np.sin(turn), y * np.cos(turn) - x * np.sin(turn)
    phase = np.pi * x / (2 * a["width"])
    curve = a["height"] * np.cos(phase)
    slope = a["height"] * np.pi / (2 * a["width"]) * np.sin(phase)
    down = curve - y  # below the upper boundary
    inside = (abs(x) <= 330)
    picture = np.where(inside & (down >= 0) & (down <= a["thickness"]), 200, 255)
    distance = np.minimum(abs(down), abs(down - a["thickness"])) / np.hypot(1, slope)
    dark = inside & (distance <= 1.2)
    for side in (-1, 1):
        across = abs(x - side * a["width"])
        dark |= (np.minimum(across, abs(y)) < 0.8) & (np.maximum(across, abs(y)) <= 10)
    return np.where(dark, 0, picture).astype(np.uint8)


#: Pictures of strained objects. The strain is that of "ellipses", in ANSWERS.
OBJECTS = {"size": (800, 600), "radius": (15, 19), "initial": (1, 2), "seed": 5}
FOSSILS = {"size": (800, 600), "columns": 4, "rows": 3, "radius": 52, "seed": 6}


# Imitation of a satellite image: relief in grey levels, and dark lineaments in two sets. The
# arrow of the north leans to the right. Angles from the north; lengths in pixels.
LINEAMENTS = {"size": (800, 680), "north": 12, "arrow": (90, 640), "seed": 7,
              "lines": ((31, 150), (104, 120), (25, 90), (38, 170), (112, 80), (29, 130),
                        (34, 60), (118, 140), (22, 110), (36, 100), (98, 160), (109, 70))}


def lineament_ends():
    """Pixels of the two ends of each lineament, and then of the start and tip of the arrow."""
    a = LINEAMENTS
    lines = [((100 + 200 * (i % 4), 100 + 200 * (i // 4)), *line)
             for i, line in enumerate(a["lines"])] + [(a["arrow"], 0, 60)]
    ends = []
    for centre, azimuth, length in lines:
        angle = np.radians(azimuth + a["north"])
        half = length / 2 * np.array([np.sin(angle), -np.cos(angle)])
        ends.append((centre - half, centre + half))
    return np.array(ends)


def lineament_picture():
    """Grey levels of the picture. Each lineament has its number."""
    a, rng = LINEAMENTS, np.random.default_rng(LINEAMENTS["seed"])
    width, height = a["size"]
    y, x = np.mgrid[:height, :width]
    relief = np.zeros(x.shape)
    for _ in range(40):  # waves of several sizes, in any direction
        size, angle, phase = rng.uniform((40, 0, 0), (300, np.pi, 2 * np.pi))
        relief += size * np.sin(
            2 * np.pi * (x * np.cos(angle) + y * np.sin(angle)) / size + phase)
    relief = (relief - relief.min()) / (relief.max() - relief.min())
    picture = 150 + 90 * relief + rng.normal(0, 4, x.shape)
    picture[600:] = 255  # margin with the arrow
    *lines, (start, tip) = lineament_ends()
    marks = [(line, 1.5, 30) for line in lines] + [((start, tip), 1.2, 0)]
    for side in (-25, 25):  # head of the arrow
        turn = np.radians(a["north"] + 180 + side)
        marks.append(((tip, tip + 16 * np.array([np.sin(turn), -np.cos(turn)])), 1.2, 0))
    for (first, second), half, grey in marks:
        along = second - first
        length = np.hypot(*along)
        t = ((x - first[0]) * along[0] + (y - first[1]) * along[1]) / length**2
        t = np.clip(t, 0, 1)
        distance = np.hypot(x - first[0] - t * along[0], y - first[1] - t * along[1])
        picture[distance <= half] = grey
    for number, (first, second) in enumerate(lines, start=1):
        down = np.prod(second - first) > 0  # to the right
        place = (first + second) / 2 + ((-22, 10) if down else (18, 4))
        left, top = np.round(place).astype(int)  # beside the line, not on it
        picture[top - 2:top + 16, left - 2:left + 8 * len(str(number))] = 255
        for column, digit in enumerate(str(number)):
            shape = np.array(list(_DIGITS[int(digit) - 1]), dtype=int)  # 0 is the last one
            shape = shape.reshape(7, 3).repeat(2, 0).repeat(2, 1) > 0
            i, j = top, left + 8 * column
            picture[i:i + 14, j:j + 6][shape] = 0
    return np.clip(picture, 0, 255).astype(np.uint8)


# Picture of a map with six planes of stations.csv, and of its back side, which is mirrored.
# "margins" in minutes: west, east, south and north. Corners of the frame in pixels.
MAP = {"size": (820, 680), "northwest": (40, 40), "southeast": (780, 640),
       "margins": (-2582, -2578, -1351.5, -1348.5), "rows": (0, 2, 3, 5, 6, 9)}
_DIGITS = ("010110010010010010111", "110001001010100100111", "110001001010001001110",
           "101101101111001001001", "111100100110001001110", "011100100110101101010",
           "111001001010010010010", "010101101010101101010", "010101101011001001110",
           "010101101101101101010")


def map_points(stations):
    """Pixels of the six stations on the front side of the map."""
    west, east, south, north = MAP["margins"]
    (left, top), (right, bottom) = MAP["northwest"], MAP["southeast"]
    points = []
    for row in MAP["rows"]:
        latitude, longitude = (
            -float(text[:2]) * 60 - float(text[3:9]) for text in stations[row][:2])
        points.append((left + (longitude - west) / (east - west) * (right - left),
                       top + (north - latitude) / (north - south) * (bottom - top)))
    return np.array(points)


def map_picture(stations, back=False):
    """Grey levels of the picture: frame, and a numbered point for each station."""
    width, height = MAP["size"]
    y, x = np.mgrid[:height, :width]
    (left, top), (right, bottom) = MAP["northwest"], MAP["southeast"]
    points = map_points(stations)
    if back:
        left, right = width - 1 - right, width - 1 - left
        points[:, 0] = width - 1 - points[:, 0]
    dark = ((np.minimum(abs(x - left), abs(x - right)) < 1) & (y >= top) & (y <= bottom)
            | (np.minimum(abs(y - top), abs(y - bottom)) < 1) & (x >= left) & (x <= right))
    for (across, down), digit in zip(points, _DIGITS):
        dark |= np.hypot(x - across, y - down) <= 3
        shape = np.array(list(digit), dtype=int).reshape(7, 3).repeat(2, 0).repeat(2, 1) > 0
        i, j = int(down) - 18, int(across) + 6
        dark[i:i + 14, j:j + 6] |= shape
    return np.where(dark, 0, 255).astype(np.uint8)


def strained_objects():
    """Centre and shape of each object of the picture, with x to the right and y up.

    The shape is a matrix that turns a circle with a radius of 1 into the object.
    """
    a, rng = OBJECTS, np.random.default_rng(OBJECTS["seed"])
    strain = stretch(ANSWERS["ellipses"]["ratio"], ANSWERS["ellipses"]["angle"])
    kept = np.empty((0, 4))
    for _ in range(12000):
        x, y, r = rng.uniform((-800, -800, a["radius"][0]), (800, 800, a["radius"][1]))
        long = r * np.sqrt(rng.uniform(*a["initial"]))
        if (np.hypot(kept[:, 0] - x, kept[:, 1] - y) > 1.05 * (kept[:, 3] + long)).all():
            kept = np.vstack([kept, (x, y, r, long)])
    result = []
    for x, y, r, long in kept:
        shape = r * strain @ stretch((long / r) ** 2, rng.uniform(0, 180))
        centre, half = strain @ [x, y], np.hypot(*shape.T)
        if (np.abs(centre) + half < np.array(a["size"]) / 2 - 3).all():
            result.append((centre, shape))
    return result


def strained_fossils():
    """Centre of each fossil and the matrix that strained it from its own position."""
    a, rng = FOSSILS, np.random.default_rng(FOSSILS["seed"])
    strain = stretch(ANSWERS["markers"]["ratio"], ANSWERS["markers"]["angle"])
    width, height = a["size"][0] / a["columns"], a["size"][1] / a["rows"]
    result = []
    for i in range(a["columns"] * a["rows"]):
        centre = ((i % a["columns"] + 0.5) * width - a["size"][0] / 2,
                  a["size"][1] / 2 - (i // a["columns"] + 0.5) * height)
        t = rng.uniform(0, 2 * np.pi)
        turn = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        result.append((np.array(centre), a["radius"] * strain @ turn))
    return result


def strained_picture(size, objects, lines=False):
    """Grey levels of a picture of strained circles, with two lines in each one or not."""
    rows, columns = np.mgrid[: size[1], : size[0]]
    places = np.stack([columns - size[0] / 2, size[1] / 2 - rows], axis=-1)
    picture = np.full(rows.shape, 255)
    for centre, shape in objects:
        own = (places - centre) @ np.linalg.inv(shape).T  # where the object is a circle
        distance = np.hypot(own[..., 0], own[..., 1])
        # Approximate distance to the edge, in pixels.
        edge = np.abs(distance - 1) * np.sqrt(abs(np.linalg.det(shape)))
        picture[distance <= 1] = 205
        picture[edge <= 1] = 60
        if lines:  # hinge line, along a diameter, and median line, from its middle
            for along, across, low in ((0, 1, -1), (1, 0, 0)):
                away = np.abs(own[..., across]) * np.hypot(*shape[:, across])
                picture[(away <= 1.3) & (own[..., along] >= low) & (own[..., along] <= 1)] = 0
    return picture.astype(np.uint8)


def stretch(ratio, angle):
    """Strain in a plane, without a change of area: long axis at an angle from x."""
    a = np.radians(angle)
    axes = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return axes @ np.diag([ratio**0.5, ratio**-0.5]) @ axes.T


def to_vector(azimuth, inclination):
    a, i = np.radians(azimuth), np.radians(inclination)
    return np.array([np.cos(a) * np.cos(i), np.sin(a) * np.cos(i), np.sin(i)])


def to_angles(v):
    """Azimuth and inclination of (n, 3) vectors, in the lower hemisphere."""
    v = np.where(v[:, 2:] < 0, -v, v)
    azimuth = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360
    inclination = np.degrees(np.arcsin(np.clip(v[:, 2], -1, 1)))
    return azimuth, inclination


def perpendicular_pair(axis):
    """Two unit vectors perpendicular to the axis and to each other."""
    helper = np.array([0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(axis, helper)
    u /= np.linalg.norm(u)
    return u, np.cross(axis, u)


def fisher(rng, centre, kappa, n):
    """Sample of the Fisher distribution around a vector (Fisher, 1953)."""
    w = 1 + np.log(1 - rng.random(n) * (1 - np.exp(-2 * kappa))) / kappa
    phi = rng.uniform(0, 2 * np.pi, n)
    r = np.sqrt(1 - w**2)
    u, v = perpendicular_pair(centre)
    return w[:, None] * centre + (r * np.cos(phi))[:, None] * u + (r * np.sin(phi))[:, None] * v


def poles_to_planes(poles):
    azimuth, inclination = to_angles(poles)
    return (azimuth + 180) % 360, 90 - inclination


def minutes(value, letters):
    """Text such as 22°30.125'S, from minutes that are negative in the south and west."""
    size = round(abs(value), 3)
    return f"{int(size // 60):02d}°{size % 60:06.3f}'{letters[int(value < 0)]}"


def generate():
    """Return {name: (header, measurements)}."""
    rng = np.random.default_rng(SEED)
    data = {}

    a = ANSWERS["foliation"]
    pole = to_vector(a["dip_direction"] + 180, 90 - a["dip"])
    planes = poles_to_planes(fisher(rng, pole, a["kappa"], a["n"]))
    data["foliation"] = ("dip_direction,dip", np.column_stack(planes))

    a = ANSWERS["lineation"]
    lines = fisher(rng, to_vector(a["trend"], a["plunge"]), a["kappa"], a["n"])
    data["lineation"] = ("trend,plunge", np.column_stack(to_angles(lines)))

    # Cylindrical fold: the poles are spread perpendicular to the axis.
    a = ANSWERS["fold"]
    axis = to_vector(a["trend"], a["plunge"])
    u, v = perpendicular_pair(axis)
    turn = rng.uniform(0, np.pi, a["n"])
    noise = np.radians(rng.normal(0, a["noise"], a["n"]))
    in_plane = np.cos(turn)[:, None] * u + np.sin(turn)[:, None] * v
    poles = np.cos(noise)[:, None] * in_plane + np.sin(noise)[:, None] * axis
    data["fold"] = ("dip_direction,dip", np.column_stack(poles_to_planes(poles)))

    # Two fracture sets, measured in map view only (strike from 0 to 180).
    a = ANSWERS["fractures"]
    sets = [rng.normal(s, a["spread"], a["n"]) % 180 for s in a["strikes"]]
    data["fractures"] = ("strike", np.concatenate(sets)[:, None])

    # Three joint sets and planes in any direction.
    a = ANSWERS["joints"]
    poles = [fisher(rng, to_vector(d + 180, 90 - i), a["kappa"], n)
             for (d, i), n in zip(a["planes"], a["n"])]
    random = rng.normal(size=(a["scattered"], 3))
    poles.append(random / np.linalg.norm(random, axis=1)[:, None])
    data["joints"] = ("dip_direction,dip", np.column_stack(poles_to_planes(np.vstack(poles))))

    # Faults that slip in the direction of the largest shear stress.
    a = ANSWERS["faults"]
    s1, s3 = to_vector(*a["sigma1"]), to_vector(*a["sigma3"])
    s2 = np.cross(s1, s3)
    tensor = np.outer(s1, s1) + a["ratio"] * np.outer(s2, s2)
    normals, slips = [], []
    while len(normals) < a["n"]:
        normal = rng.normal(size=3)
        normal /= np.linalg.norm(normal)
        normal *= -np.sign(normal[2])  # up, into the hanging wall
        dip = np.degrees(np.arccos(-normal[2]))
        shear = tensor @ normal - (normal @ tensor @ normal) * normal
        if 20 < dip < 88 and np.linalg.norm(shear) > 0.2:  # faults need enough shear stress
            turn = np.radians(rng.normal(0, a["noise"]))
            slip = -shear / np.linalg.norm(shear)
            normals.append(normal)
            slips.append(np.cos(turn) * slip + np.sin(turn) * np.cross(normal, slip))
    normals, slips = np.array(normals), np.array(slips)
    # As in Fabric8, a negative plunge is a normal fault: the hanging wall moved down.
    trend, plunge = to_angles(slips)
    data["faults"] = ("dip_direction,dip,trend,plunge", np.column_stack(
        [*poles_to_planes(normals), trend, np.where(slips[:, 2] > 0, -plunge, plunge)]))

    # Boundaries of a folded layer, with small errors as in a digitised photograph.
    for name in ("fold_upper", "fold_lower"):
        a = ANSWERS[name]
        x = np.linspace(-200, 200, a["n"])
        y = 200 - x**2 / 200 - (a["thickness"] if name == "fold_lower" else 0)
        points = np.column_stack([x, y]) + rng.normal(0, a["noise"], (a["n"], 2))
        data[name] = ("x,y", points)

    a = ANSWERS["quarter_folds"]
    part = np.array([1, 2, 3]) / 3
    curves = {"chevron": part, "sine": np.sin(part * np.pi / 2),
              "parabola": 1 - (1 - part) ** 2, "semi-ellipse": np.sqrt(1 - (1 - part) ** 2)}
    rows = []
    for shape, height, vergence in zip(a["shapes"], a["height"], a["vergence"]):
        y = height * curves[shape]
        x = a["width"] * part + y * np.tan(np.radians(vergence))  # leaning to the right
        rows.append([*np.column_stack([x, y]).ravel(), vergence])
    data["quarter_folds"] = ("x_1,y_1,x_2,y_2,x_3,y_3,vergence", np.array(rows))

    # Elliptical objects in any direction, and then strained.
    a = ANSWERS["ellipses"]
    rows = []
    for ratio, turn in zip(rng.uniform(*a["initial"], a["n"]), rng.uniform(0, 180, a["n"])):
        axes, size, _ = np.linalg.svd(stretch(a["ratio"], a["angle"]) @ stretch(ratio, turn))
        angle = np.degrees(np.arctan2(axes[1, 0], axes[0, 0]))
        rows.append([size[0] / size[1], (angle + 90) % 180 - 90])
    data["ellipses"] = ("ratio,angle", np.array(rows))

    # Circles of several sizes that do not touch, strained and seen in a picture.
    a = ANSWERS["centres"]
    strain = stretch(a["ratio"], a["angle"])
    circles = np.empty((0, 3))
    for _ in range(12000):
        x, y, r = rng.uniform((-600, -600, 12), (600, 600, 24))
        if (np.hypot(circles[:, 0] - x, circles[:, 1] - y) > 1.05 * (circles[:, 2] + r)).all():
            circles = np.vstack([circles, (x, y, r)])
    x, y = strain @ circles[:, :2].T + np.array([[a["width"]], [a["height"]]]) / 2
    inside = (0 < x) & (x < a["width"]) & (0 < y) & (y < a["height"])
    short = circles[:, 2] / np.sqrt(a["ratio"])  # shortest distance to the edge
    data["centres"] = ("x,y,radius", np.column_stack([x, y, short])[inside])

    a = ANSWERS["outlines"]
    t = np.linspace(0, 2 * np.pi, a["corners"], endpoint=False)
    rows = []
    for i in range(a["n"]):
        shape = strain @ stretch(rng.uniform(*a["initial"]), rng.uniform(0, 180))
        x, y = rng.uniform(15, 25) * shape @ np.array([np.cos(t), np.sin(t)])
        rows.append(np.column_stack(
            [np.full(len(t), i + 1), x + 100 * (i % 10) + 50, y + 100 * (i // 10) + 50]))
    data["outlines"] = ("object,x,y", np.vstack(rows))

    a = ANSWERS["markers"]
    turn = np.radians(rng.uniform(0, 180, a["n"]))
    lines = []
    for t in (turn, turn + np.pi / 2):
        x, y = stretch(a["ratio"], a["angle"]) @ np.array([np.cos(t), np.sin(t)])
        angle = np.degrees(np.arctan2(y, x)) + rng.normal(0, a["noise"], a["n"])
        lines.append((angle + 90) % 180 - 90)
    data["markers"] = ("angle_1,angle_2", np.column_stack(lines))

    a = ANSWERS["ellipsoids"]
    short = rng.uniform(20, 60, a["n"])
    middle = short * a["yz"] * np.exp(rng.normal(0, a["noise"], a["n"]))
    long = middle * a["xy"] * np.exp(rng.normal(0, a["noise"], a["n"]))
    data["ellipsoids"] = ("long,middle,short", np.rint(np.column_stack([long, middle, short])))

    a = ANSWERS["veins"]
    x, y = to_vector(*a["x"]), to_vector(*a["y"])
    frame = np.stack([x, y, np.cross(x, y)])
    middle = (a["yz"] / a["xy"]) ** (1 / 3)
    lengths = np.array([a["xy"] * middle, middle, middle / a["yz"]])
    lines = rng.normal(size=(a["n"], 3))
    lines /= np.linalg.norm(lines, axis=1)[:, None]
    extended = ((lines @ frame.T / lengths) ** 2).sum(axis=1) < 1
    measured = lines + rng.normal(0, np.radians(a["noise"]), lines.shape)
    measured /= np.linalg.norm(measured, axis=1)[:, None]
    data["veins"] = ("trend,plunge,strain", np.column_stack([*to_angles(measured), extended]))

    # The dip direction turns across the area, from one limb of the fold to the other.
    a = ANSWERS["stations"]
    axis = to_vector(*a["axis"])
    side = np.array([-axis[1], axis[0], 0]) / np.hypot(axis[0], axis[1])
    top = np.cross(axis, side)
    east, north = rng.uniform(-a["size"], a["size"], (2, a["planes"] + a["lines"]))
    across = (north * side[0] + east * side[1]) / a["size"]
    turn = np.radians(a["limbs"]) * across[: a["planes"]]
    poles = np.cos(turn)[:, None] * top + np.sin(turn)[:, None] * side
    poles += rng.normal(0, np.radians(a["noise"]), poles.shape)
    poles /= np.linalg.norm(poles, axis=1)[:, None]
    poles[poles[:, 2] < 0] *= -1
    trend, plunge = to_angles(poles)
    lines = axis + rng.normal(0, np.radians(a["noise"]), (a["lines"], 3))
    lines /= np.linalg.norm(lines, axis=1)[:, None]
    azimuth, inclination = (np.concatenate(both) for both in zip(
        ((trend + 180) % 360, 90 - plunge), to_angles(lines)))
    types = ["plane"] * a["planes"] + ["line"] * a["lines"]
    latitude, longitude = a["centre"]
    data["stations"] = ("latitude,longitude,type,azimuth,inclination", np.array([
        (minutes(latitude + y, "NS"), minutes(longitude + x, "EW"), kind, f"{az:.0f}", f"{dip:.0f}")
        for x, y, kind, az, dip in zip(east, north, types, azimuth, inclination)]))
    rows = data["stations"][1][list(MAP["rows"])]
    data["lineaments"] = ("azimuth,length", np.array(LINEAMENTS["lines"], dtype=float))
    data["map_planes"] = ("dip_direction,dip", rows[:, 3:].astype(float))

    # The outcrops with odd numbers are of schist, and the others of gneiss.
    a, rows = ANSWERS["outcrops"], []
    for number in range(1, a["outcrops"] + 1):
        rock = "schist" if number % 2 else "gneiss"
        direction, dip = a[rock]
        poles = fisher(rng, to_vector(direction + 180, 90 - dip), a["kappa"], a["each"])
        rows += [(f"{number}", rock, f"{azimuth:.0f}", f"{inclination:.0f}")
                 for azimuth, inclination in zip(*poles_to_planes(poles))]
    data["outcrops"] = ("outcrop,lithology,dip_direction,dip", np.array(rows))

    # The tangent with dip a is at the distance p(a) from the origin. Below a layer, p is
    # smaller by the thickness, and the points come from p and its derivative.
    a, rows = ANSWERS["horizons"], []
    dips, step = np.radians(np.linspace(-60, 60, a["n"])), 1e-5

    def distance(dip, layers):
        return 50 / np.cos(dip) + 150 * np.cos(dip) - sum(
            t * THICKNESS[name](dip)
            for name, t in zip(a["classes"][:layers], a["thickness"][:layers]))

    for number in range(len(a["classes"]) + 1):
        p = distance(dips, number)
        slope = (distance(dips + step, number) - distance(dips - step, number)) / (2 * step)
        points = np.column_stack([-p * np.sin(dips) - slope * np.cos(dips),
                                  p * np.cos(dips) - slope * np.sin(dips)])
        points = points[::-1] + rng.normal(0, a["noise"], points.shape)
        rows += [(f"Horizon {number + 1}", f"{x:.2f}", f"{y:.2f}") for x, y in points]
    data["horizons"] = ("horizon,x,y", np.array(rows))
    return data


if __name__ == "__main__":
    for name, (header, values) in generate().items():
        path = FOLDER / f"{name}.csv"
        np.savetxt(path, values, fmt="%s" if values.dtype.kind == "U" else "%.1f", delimiter=",",
                   header=header, comments="", encoding="utf-8")
        print(f"{path.name}: {len(values)} measurements")
    plt.imsave(FOLDER / "stereonet.png", stereonet_picture(), cmap="gray", vmin=0, vmax=255)
    plt.imsave(FOLDER / "fold.png", fold_picture(), cmap="gray", vmin=0, vmax=255)
    stations = generate()["stations"][1]
    for name, picture in (
        ("map", map_picture(stations)), ("map_back", map_picture(stations, back=True)),
        ("lineaments", lineament_picture()),
        ("objects", strained_picture(OBJECTS["size"], strained_objects())),
        ("fossils", strained_picture(FOSSILS["size"], strained_fossils(), lines=True)),
    ):
        plt.imsave(FOLDER / f"{name}.png", picture, cmap="gray", vmin=0, vmax=255)
