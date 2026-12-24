"""Generate the synthetic example data. Usage: python data/generate_data.py

The correct answer for each data set is defined in ANSWERS before the
measurements are generated. A fixed seed makes the files reproducible.

Axes: x = north, y = east, z = down. Angles in degrees.

This script does not import pyfabric on purpose: the data must stay
independent of the code they are used to test.
"""

from pathlib import Path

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
}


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
    return data


if __name__ == "__main__":
    for name, (header, values) in generate().items():
        path = FOLDER / f"{name}.csv"
        np.savetxt(path, values, fmt="%.1f", delimiter=",", header=header, comments="")
        print(f"{path.name}: {len(values)} measurements")
