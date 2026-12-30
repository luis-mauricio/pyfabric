[Português](README.pt-BR.md)

# PyFabric

Open Python code for structural geology data analysis, based on the methods of Fabric8. Use it with the mouse, in a window, or by writing Python code.

> **Version 0.9.** The methods planned from Fabric8 are available in the code. The window has almost all of them: small circles around any axis and the corrections of a universal stage are only in the code. The results were compared with the source code and the manuals of Fabric8, but not yet with the program running on Windows; version 1.0 will come after that. See the [changes](CHANGELOG.md) and the [plan](PRD.md) (in Portuguese).

## What it does

| Subject | Methods | Window | Code |
|---|---|---|---|
| Orientations | Angles, intersections, planes through two lines, pitch, rotations, magnetic declination | Yes | Yes |
| Stereonet | Planes, poles, lines, density contours, statistics, clusters. Small circles around any axis only in the code | Yes | Yes |
| Rose diagram | Directions, with circular statistics | Yes | Yes |
| Shape of the fabric | Woodcock, Vollmer, R%-G% and significance | Yes | Yes |
| Faults | Striations, Hoeppener, right dihedra, stress inversion with error margins, stress ratio, shortening and extension axes (P, T), Mohr diagram | Yes | Yes |
| Folds | Fourier diagram, dip isogons, layer thickness | Yes | Yes |
| Strain | Rf/φ (also by shape matrices, with error margins), Fry, projection, Wellman, Flinn, Hsü, Talbot, Mohr diagram, shear box | Yes | Yes |
| Pictures | Folds, strain objects and stations of a map clicked on a picture | Yes | Yes |
| Pictures | Lineaments and points of a stereonet clicked on a picture | Yes | Yes |
| Structural map | Symbols of planes and lines at their stations, with a picture, stereonets and rose diagrams | Yes | Yes |

## Install

You need [Python](https://www.python.org/downloads/) 3.12 or newer. On this page, choose *Code > Download ZIP* and extract the file. Then open a terminal in the project folder, the one with `requirements.txt`, and run the commands of your system.

**Mac and Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-gui.txt
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-gui.txt
```

If PowerShell does not accept the second command, run `Set-ExecutionPolicy -Scope Process RemoteSigned` and try again.

**conda**, on any system, instead of the commands above:

```bash
conda env create -f environment.yml
conda activate pyfabric
```

There are three files because the window is optional:

| File | What it installs |
|---|---|
| `requirements.txt` | What the code, the notebooks and the tests need |
| `requirements-gui.txt` | PySide6, a large library that only the window needs. Leave it out if you will only write code |
| `environment.yml` | Everything, for those who use conda. It reads the two files above |

## Run

Installing is done only once. After that, every time you open a new terminal, go to the project folder and activate the environment:

| System | Command |
|---|---|
| Mac and Linux | `source .venv/bin/activate` |
| Windows | `.venv\Scripts\Activate.ps1` |
| conda | `conda activate pyfabric` |

Then choose how to work:

| To use | Run |
|---|---|
| The window | `python -m pyfabric.gui` |
| The notebooks | `jupyter lab examples` |
| Your own code | `python my_script.py`, with the file saved in the project folder |

To check the installation, run `python -m pytest`. It takes one or two minutes, and all the tests should pass.

## Window

1. Open the window with `python -m pyfabric.gui`.
2. Choose *File > Open* and one of the files in `data/`, such as `foliation.csv`. CSV and Excel files are accepted, with a decimal point or comma, and also the GeoJSON, GeoPackage and shapefile files of GIS programs, such as QGIS.
3. The data appear in a table, where you can correct them, and in the diagrams. To leave a data set out of a diagram, uncheck it in the list.
4. Choose the diagram in the tabs and its options in the panel on the right.
5. Save the figure as PNG, SVG or PDF, and the data as CSV or Excel, in the *File* menu. Data with coordinates can also be saved as GeoPackage or GeoJSON.
6. To stop and go on another day, choose *File > Save project*. The `.pyfabric` file keeps the data, the corrections, the filters, the options of all the tabs, the adjustments made by hand and the map with its picture. It does not keep the undo history, the zoom, the pictures of the windows where you click points, and the values typed in the *Calculate* menu. Open it with *File > Open* or *File > Open recent*.
7. In *File > Settings*, choose the light mode, the dark mode or the colours of the system, which are the default. The diagrams are always white, as in the saved figures.

| Tab | Files to try | With the mouse |
|---|---|---|
| *Stereonet*, *Rose diagram*, *Fabric shape* | `foliation.csv`, `lineation.csv`, `fractures.csv`, `joints.csv` | Click on the stereonet to see an orientation and its great circle; click on the points of a published stereonet, such as `stereonet.png`, and on the lineaments of a satellite image, such as `lineaments.png` |
| *Faults* | `faults.csv` | Click on the net to place σ1 and σ3, or on a fault of the Hoeppener diagram to leave it out of the calculations |
| *Folds* | `quarter_folds.csv`; `fold_upper.csv` with `fold_lower.csv` | Click on the points of a fold on a picture, such as `fold.png` |
| *Strain* | `ellipses.csv`, `outlines.csv`, `centres.csv`, `markers.csv`, `ellipsoids.csv`, `veins.csv` | Click on objects on a picture, such as `objects.png` and `fossils.png`; drag the red squares to fit the ellipse or the cone |
| *Map* | `stations.csv` | Place stereonets and rose diagrams on the map and drag them; click on stations on the picture of a map, such as `map.png` |

The *Calculate* menu has the calculations between planes and lines, rotations, stress on a plane, strain along a line, the conversion of coordinates and the shear box, which deforms drawings and pictures.

## Code

Save this as `my_script.py` in the project folder and run it:

```python
from pyfabric import Plane, Stereonet, intersection, mean_orientation, read_planes

print(intersection(Plane(120, 30), Plane(270, 60)))  # 187.4/12.5

foliation = read_planes("data/foliation.csv")
print(mean_orientation(foliation))

net = Stereonet()
net.contours(foliation)
net.poles(foliation, label="Foliation")
net.legend()
net.save("stereonet.png")
```

Faults, with the directions of σ1 and σ3 and the stress ratio R:

```python
from pyfabric import Stereonet, read_faults, stress_ratio

faults = read_faults("data/faults.csv")
net = Stereonet()
axes = net.dihedra(faults)
print(axes)
print(stress_ratio(faults, axes.sigma1, axes.sigma3))
net.save("dihedra.png")
```

The notebooks explain each subject step by step:

| | Notebook |
|---|---|
| 1 | [Planes and lines](examples/01_planes_and_lines.en-US.ipynb) |
| 2 | [Stereonets](examples/02_stereonets.en-US.ipynb) |
| 3 | [Statistics, rose diagrams and contours](examples/03_statistics.en-US.ipynb) |
| 4 | [Fabric shape, significance and clusters](examples/04_clusters_and_fabric_shape.en-US.ipynb) |
| 5 | [Faults and stress](examples/05_faults.en-US.ipynb) |
| 6 | [Shape of folds](examples/06_folds.en-US.ipynb) |
| 7 | [Strain from objects](examples/07_strain_from_objects.en-US.ipynb) |
| 8 | [Wellman, Flinn and Hsü diagrams, and shear box](examples/08_wellman_flinn_hsu_shear.en-US.ipynb) |
| 9 | [Talbot method and Mohr diagram for strain](examples/09_talbot_and_strain_mohr.en-US.ipynb) |
| 10 | [Structural map](examples/10_structural_map.en-US.ipynb) |
| 11 | [Measurements from pictures](examples/11_pictures.en-US.ipynb) |
| 12 | [A real fold, in the Swiss Jura](examples/12_real_fold.en-US.ipynb) |
| 13 | [Real faults, in the Albertine Rift](examples/13_real_faults.en-US.ipynb) |

## Your data

Planes are written as dip direction and dip (`120/30`), and lines as trend and plunge. The compass notation, such as `N30E/30SE`, is also accepted. The columns of each type of file are described in [`data/README.md`](data/README.md).

Compasses measure from the magnetic north. To correct the azimuths, type the magnetic declination of the place and year when opening the file, or use *Calculate > Magnetic declination*. E is added and W is subtracted. In the code: `correct_declination(foliation, -21.5)` for 21.5° W.

The other columns of the file, such as the outcrop and the lithology, are kept. In the window, choose one of them in *Filter* to use only some of its values in all the diagrams and results, or *Separate* to make one data set for each value. Try it with `outcrops.csv`. Saving a file always includes all the rows.

GeoJSON and GeoPackage files carry the coordinate system, so PyFabric reads it from them. When saving, type the datum if PyFabric asks for it. GeoPackage keeps the coordinates; GeoJSON only accepts latitudes and longitudes in WGS 84, so the others are converted. Only points are read, not lines or polygons, and the altitude of the points is not kept. In the code: `read_stations("beds.gpkg", "planes")` and `write_stations("beds.gpkg", stations)`.

Shapefiles (`.shp`) can be opened, but not saved, because they cut the names of the columns to 10 letters. Keep the `.dbf` and `.prj` files in the same folder: they have the measurements and the coordinate system.

## Folders

| Folder | Content |
|---|---|
| `pyfabric/` | Code; the window is in `pyfabric/gui/` |
| `examples/` | Notebooks, in English and Portuguese, and a script to click on a picture |
| `data/` | Synthetic example data and, in [`data/real/`](data/real/README.md), published real data, which have their own conditions of use |
| `tests/` | Tests |
| `docs/` | Records of the project |

## Differences from Fabric8

The results should be the same as those of Fabric8, except for rounding and for errors found in it. The records are in `docs/`:

- [Errors found in Fabric8](docs/fabric8_errors.en-US.md) and their solutions
- [Changed procedures](docs/changed_procedures.en-US.md)
- [What was read and migrated](docs/coverage.en-US.md)
- [Checks against independent sources](docs/validation.en-US.md)
- [Checks to run on Windows](docs/windows_checks.en-US.md)

## Cite, report and contribute

To cite PyFabric, use the button *Cite this repository* on the GitHub page, and write the version you used. Please also cite Fabric8, where the methods come from.

Found an error or have a suggestion? See [how to contribute](CONTRIBUTING.md). You do not need to know how to program.

## Credits

Fabric8 was developed by Prof. Dr. Eckart Wallbrecher and others. His family released the source code in 2017, in his honour, under the MIT License. PyFabric is an independent project and is not related to Microsoft Fabric.

## License

[MIT](LICENSE), except for the data in `data/real/`, which have [their own conditions](data/real/README.md).
