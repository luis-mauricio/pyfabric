"""Files with all the work of the window. They do not depend on the window.

A project is a zip file with project.json and, if there is a picture under the map, map.png.
"""

import io
import json
import os
import zipfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import is_color_like
from PIL import Image

from .. import __version__
from .data import DataSet
from .strain_plots import Ellipse

SUFFIX = ".pyfabric"
#: Changes when older versions of PyFabric cannot read the file any more.
FORMAT = 1
_MARKERS = ("o", "^", "s", "D")


def set_to_dict(item):
    """Everything of a data set, except for the history of undo and the file it came from."""
    whole = item.whole
    return {
        "name": item.name, "kind": item.kind, "system": item.system,
        "columns": whole.values.shape[1], "values": whole.values.tolist(),
        "used": whole.used.tolist(),
        "extra_names": list(item.extra_names), "extra": whole.extra.tolist(),
        "filter": None if item.filter is None else [item.filter[0], sorted(item.filter[1])],
        "declination": float(item.declination),
        "color": item.color, "marker": item.marker, "visible": item.visible,
        "surface": item.surface, "datum": item.datum,
        "diagram": item.diagram, "tilt": float(item.tilt), "tolerance": float(item.tolerance),
        "section": item.section,
        "ellipses": [[*key, float(one.first), float(one.second), float(one.angle)]
                     for key, one in item.ellipses.items() if one.adjusted],
        "cones": {inside: [None if angle is None else float(angle) for angle in angles]
                  for inside, angles in item.cones.items()
                  if any(angle is not None for angle in angles)},
    }


def set_from_dict(data):
    names = [str(name) for name in data["extra_names"]]
    values = np.array(data["values"], dtype=float).reshape(-1, int(data["columns"]))
    texts = [[str(text) for text in row] for row in data["extra"]]
    item = DataSet(str(data["name"]), data["kind"], values, system=data["system"],
                   extra=(names, texts) if names else None)
    used = np.array(data["used"], dtype=bool)
    if used.shape != (len(values),):
        raise ValueError("the check marks do not match the rows")
    item._used = used
    if data["filter"] is not None:
        item.set_filter(*data["filter"])
    item.declination = float(data["declination"])
    if is_color_like(data["color"]):
        item.color = data["color"]
    if data["marker"] in _MARKERS:
        item.marker = data["marker"]
    if data.get("surface") == "foliation":  # not in the first projects
        item.surface = "foliation"
    if data.get("datum") is not None:
        item.datum = str(data["datum"])
    item.visible, item.diagram = bool(data["visible"]), data["diagram"]
    item.tilt, item.tolerance = float(data["tilt"]), float(data["tolerance"])
    if data.get("section") is not None:
        item.section = str(data["section"])
    for diagram, normalised, *numbers in data["ellipses"]:
        item.ellipses[diagram, normalised] = Ellipse(*map(float, numbers), adjusted=True)
    for inside, angles in data["cones"].items():
        first, second = (None if angle is None else float(angle) for angle in angles)
        item.cones[inside] = [first, second]
    return item


def _picture(pixels):
    """The picture in 256 levels, as it is shown on the screen."""
    if pixels.dtype.kind == "f":
        pixels = np.round(np.clip(pixels, 0, 1) * 255)
    elif pixels.dtype != np.uint8:
        low, high = float(pixels.min()), float(pixels.max())
        pixels = np.round((pixels - low) * (255 / ((high - low) or 1)))
    return Image.fromarray(pixels.astype(np.uint8))


def write_project(path, state, sets, pixels=None):
    """Save the state of the window, a dict of texts and numbers, and the data sets.

    An existing file is only replaced at the end, so that it is not lost if there is an error.
    """
    path = Path(path)
    folder, items = path.resolve().parent, []
    for item in sets:
        one = set_to_dict(item)
        if item.path is not None and Path(item.path).resolve().is_relative_to(folder):
            # Other folders are left out: they do not exist in other computers.
            one["file"] = Path(item.path).resolve().relative_to(folder).as_posix()
        items.append(one)
    data = {"program": "PyFabric", "version": __version__, "format": FORMAT, **state,
            "sets": items}
    part = path.with_name(path.name + ".part")
    try:
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as file:
            file.writestr("project.json", json.dumps(data, ensure_ascii=False))
            if pixels is not None:
                png = io.BytesIO()
                _picture(pixels).save(png, "PNG")
                file.writestr("map.png", png.getvalue(), zipfile.ZIP_STORED)
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)


def read_project(path):
    """State, data sets and pixels of the picture, or None. ValueError if it is not valid."""
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as file:
            data = json.loads(file.read("project.json"))
            if data["program"] != "PyFabric":
                raise ValueError("another program")
            newer = data["format"] > FORMAT
            if not newer:
                sets = [set_from_dict(one) for one in data["sets"]]
                pixels = plt.imread(io.BytesIO(file.read("map.png"))) \
                    if "map.png" in file.namelist() else None
    except OSError as error:
        if isinstance(error, (FileNotFoundError, PermissionError, IsADirectoryError)):
            raise
        raise ValueError(f"{path.name} is damaged: {error}") from error
    except Exception as error:  # damaged files give many kinds of errors
        raise ValueError(
            f"{path.name} is not a project of PyFabric, or it is damaged ({error})") from error
    if newer:
        raise ValueError(f"{path.name} was saved by PyFabric {data['version']}, which is newer "
                         f"than this one ({__version__}). Update PyFabric to open it")
    for item, one in zip(sets, data["sets"]):
        if one.get("file"):
            item.path = path.resolve().parent / one["file"]
    return data, sets, pixels
