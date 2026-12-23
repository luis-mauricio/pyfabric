[Português](README.pt-BR.md)

# pyfabric

Open Python code for structural geology data analysis, based on the methods of Fabric8.

> **Work in progress.** Available now: reading data, angles, intersections and rotations. Stereonets and statistics come next. See the [plan](PRD.md) (in Portuguese).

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

For a step-by-step guide, run `jupyter lab` and open `examples/01_planes_and_lines.en-US.ipynb`.

## Folders

| Folder | Content |
|---|---|
| `pyfabric/` | Code |
| `tests/` | Tests |
| `examples/` | Notebooks, in English and Portuguese |
| `data/` | Synthetic example data |

## Credits

Fabric8 was developed by Prof. Dr. Eckart Wallbrecher and others. His family released the source code in 2017, in his honour, under the MIT License. pyfabric is an independent project and is not related to Microsoft Fabric.

## License

[MIT](LICENSE)
