[Português](README.pt-BR.md)

# pyfabric

Open Python code for structural geology data analysis, based on the methods of Fabric8.

> **Work in progress.** Available now: reading and saving data, angles, intersections, rotations, stereonets, statistics, rose diagrams, density contours, fabric shape diagrams, significance test, clusters, fault analysis, fold analysis, structural maps, measurements from pictures and strain (Rf/φ, Fry, projection, Wellman and Talbot methods, Flinn, Hsü and Mohr diagrams, shear box). See the [plan](PRD.md) (in Portuguese).

## Getting started

Requires Python 3.12 or newer. Download the project, open a terminal in its folder and run:

**Mac and Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
```

If the tests pass, everything is ready.

## Example

Run it from the project folder:

```python
from pyfabric import Plane, intersection, read_planes

print(intersection(Plane(120, 30), Plane(270, 60)))  # 187.4/12.5

foliation = read_planes("data/foliation.csv")
```

A stereonet:

```python
from pyfabric import Stereonet

net = Stereonet()
net.poles(foliation, label="Foliation")
net.save("stereonet.png")
```

Density contours and a rose diagram:

```python
from pyfabric import RoseDiagram, mean_orientation, read_directions

net = Stereonet()
net.contours(foliation)
print(mean_orientation(foliation))

RoseDiagram(read_directions("data/fractures.csv")).save("rose.png")
```

Clusters and the shape of the fabric:

```python
from pyfabric import WoodcockDiagram, significance

joints = read_planes("data/joints.csv")
net = Stereonet()
print(net.clusters(joints))
print(significance(joints))
WoodcockDiagram({"Foliation": foliation, "Joints": joints}).save("woodcock.png")
```

Faults: directions of σ1 and σ3, and the stress ratio R:

```python
from pyfabric import read_faults, stress_ratio

faults = read_faults("data/faults.csv")
net = Stereonet()
axes = net.dihedra(faults)
print(axes)
print(stress_ratio(faults, axes.sigma1, axes.sigma3))
net.save("dihedra.png")
```

Folds: shape, layer thickness and dip isogons:

```python
from pyfabric import FourierDiagram, ThicknessDiagram, dip_isogons, read_folds, read_profile

FourierDiagram(read_folds("data/quarter_folds.csv")).save("fourier.png")
isogons = dip_isogons(read_profile("data/fold_upper.csv"), read_profile("data/fold_lower.csv"))
print(isogons)
diagram = ThicknessDiagram()
diagram.add(*isogons.limb("right"))
diagram.save("thickness.png")
```

Strain, from the shape, the outlines or the centres of objects:

```python
from pyfabric import (
    FryDiagram, projection_strain, read_centres, read_ellipses, read_outlines, rf_phi,
)

print(rf_phi(*read_ellipses("data/ellipses.csv")))
print(projection_strain(read_outlines("data/outlines.csv")))
diagram = FryDiagram(*read_centres("data/centres.csv", radii=True))
diagram.ellipse(ratio=2, angle=30, long_axis=4)
diagram.save("fry.png")
```

Shape of strain ellipsoids:

```python
from pyfabric import HsuDiagram, ellipsoid_shape, read_ellipsoids

print(ellipsoid_shape(read_ellipsoids("data/ellipsoids.csv")))
diagram = HsuDiagram()
diagram.add(read_ellipsoids("data/ellipsoids.csv"))
diagram.save("hsu.png")
```

Strain in three dimensions, from stretched and shortened veins:

```python
from pyfabric import read_veins, talbot

veins, extended = read_veins("data/veins.csv")
strain = talbot(veins, extended, inside="extension", long_end=50, short_end=30)
print(strain)
net = Stereonet()
net.veins(veins, extended)
net.strain_cone(strain)
net.save("talbot.png")
```

Structural map, with the measurements at the places where they were taken:

```python
from pyfabric import StructuralMap, read_stations

planes, lines = read_stations("data/stations.csv", "both")
area = StructuralMap()
area.planes(planes, label="Foliation")
area.lines(lines, label="Lineation")
area.legend()
area.save("map.png")
```

Measurements from the picture of a stereonet. The points are in pixels; to click on them, run `python examples/click_on_a_picture.py`:

```python
from pyfabric import stereonet_points

points = [(350, 117), (313, 369), (182, 235)]
print(stereonet_points(points, west=(40, 260), east=(460, 260)))
```

For step-by-step guides, run `jupyter lab` and open the notebooks in `examples/` that end in `en-US`.

## Window

To work with the mouse instead of writing code, install one more library and open the window:

```bash
pip install -r requirements-gui.txt
python -m pyfabric.gui
```

Use *File > Open* to read a CSV or Excel file, such as those in `data/`. You can correct the values in the table, and click on the stereonet to see an orientation and its great circle. The window has stereonets, statistics, density contours, clusters, rose diagrams and the diagrams of fabric shape (Woodcock, Vollmer, R%-G% and significance). The *Calculate* menu has angles, intersections, planes through two lines, pitch, rotations, theoretical striations and the stress on a plane.

Files with faults open in the *Faults* tab: striations, Hoeppener diagram, right dihedra, stress ratio and Mohr diagram. σ1 and σ3 come from the dihedra, from typed values or from clicks on the net. In the Hoeppener diagram, a click on a fault leaves it out of the calculations, without deleting it.

The *Folds* tab has the Fourier diagram, dip isogons and the relative thickness. The points come from files, from typed values or from clicks on a picture, such as `data/fold.png`.

The *Strain* tab has the Rf/φ, Fry, projection and Wellman methods. The objects come from files, from typed values or from clicks on a picture, such as `data/objects.png` and `data/fossils.png`. In the Fry and Wellman diagrams, drag the red squares until the ellipse fits, or type its values.

Over a picture, the pointer is a cross, and a magnifier shows the place around it 4 times larger. It can be turned off.

For now, the other methods are available in the code and in the notebooks.

## Folders

| Folder | Content |
|---|---|
| `pyfabric/` | Code |
| `tests/` | Tests |
| `examples/` | Notebooks, in English and Portuguese, and a script to click on a picture |
| `data/` | Synthetic example data |
| `docs/` | [Errors found in Fabric8](docs/fabric8_errors.en-US.md) and their solutions; [changed procedures](docs/changed_procedures.en-US.md); [checks to run on Windows](docs/windows_checks.en-US.md); [what was read and migrated](docs/coverage.en-US.md); [checks against independent sources](docs/validation.en-US.md) |

## Credits

Fabric8 was developed by Prof. Dr. Eckart Wallbrecher and others. His family released the source code in 2017, in his honour, under the MIT License. pyfabric is an independent project and is not related to Microsoft Fabric.

## License

[MIT](LICENSE)
