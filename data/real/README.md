[Português](README.pt-BR.md)

# Real data

Published measurements, with the name of the source and the conditions of use. **The MIT license of PyFabric does not cover these files.** If you use or share them, keep the reference to the source.

## Weissenstein, Swiss Jura

| File | Content |
|---|---|
| `weissenstein_beds.csv` | 719 beds, with dip direction, dip, latitude and longitude (WGS 84). `polarity`: 572 upright, 133 overturned and 14 not given. `sheet`: number of the map sheet |
| `weissenstein_thrusts.csv` | Azimuth and length, in metres, of 139 thrust traces drawn on the same map |

**Source:** © swisstopo, Federal Office of Topography. [GeoCover](https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.geologie-geocover), sheets 1106 (Moutier), 1107 (Balsthal), 1126 (Büren an der Aare) and 1127 (Solothurn), downloaded on 29 December 2026.

**Conditions:** the [terms of swisstopo](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices) allow the use, the processing and the distribution of its free geodata, with the reference to the source.

**What was changed**

- Only the area from 47.22° to 47.28° N and from 7.40° to 7.60° E.
- Beds without a dip direction or a dip were left out. The others keep the values of the map.
- The Swiss coordinates (LV95) were converted with the approximate formulas of swisstopo, with errors of about 1 m.
- The names in German were translated.
- Thrusts: each trace became one straight line, from its first to its last point inside the area. Those shorter than 50 m were left out.

The notebook [12](../../examples/12_real_fold.en-US.ipynb) uses these data.

## Albertine Rift, Uganda

| File | Content |
|---|---|
| `albertine_faults.csv` | 23 normal faults with striations, measured in 2022 on the border faults of the rift. `quality`: A (high), B (intermediate) or C (low), given by the authors. `in_article`: the 11 faults of the published stress inversion |

**Source:** Kolawole, F., Kiberu, J. M. and Atekwana, E. (2025). [Geological Paleoslip Fault Data for the Albertine Rift, Uganda](https://doi.org/10.5281/zenodo.15079001). Zenodo.

**Conditions:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It allows the use and the distribution, also of changed data, with the reference to the authors.

**What was changed**

- Strike and dip quadrant became dip direction.
- The coordinates became decimal degrees, and the names of the columns were changed. The date was left out. `number` is the number in the original file, where some are missing.
- The column `in_article` was added. The article does not list its faults: they were identified by the striations drawn in its figure 1e, which are within 0.4° of these.

**Article with the inversion:** Kwagalakwe, A. et al. (2025). [Constraining the Kinematics of the Victoria Microplate and the Northern Western Branch of the East African Rift System](https://doi.org/10.1029/2025GL116301). *Geophys. Res. Lett.* 52(20), e2025GL116301.

The notebook [13](../../examples/13_real_faults.en-US.ipynb) uses these data.
