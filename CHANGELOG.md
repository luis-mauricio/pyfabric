[Português](CHANGELOG.pt-BR.md)

# Changes

## Next version

- The name is now written PyFabric. In the code, it is still `pyfabric`.
- Magnetic declination: correction of planes, lines, directions, faults and veins, when opening a file or in *Calculate > Magnetic declination*. In the code, `correct_declination`.
- Window: the other columns of a file, such as the outcrop and the lithology, are shown, can be corrected and are saved. The data can be filtered by them, or separated in one data set for each value.
- Window: a project file, `.pyfabric`, keeps all the work: data, corrections, filters, options of all the tabs, adjustments made by hand and the map. *File > Open recent* has the last 10 files.
- Window: *File > Settings* has a light mode and a dark mode. By default, the window follows the system.
- Correction in the window: a part of the legend could be outside the figure, for example in a maximized window.
- Strain from ellipses by the mean of their shape matrices (Shimamoto and Ikeda, 1976), beside the Rf/φ method of Fabric8, with optional error margins (95%). In the window, *Strain ratio from*, in the tab *Strain*. In the code, `matrix_strain`.
- Faults: σ1 and σ3 by linear inversion (Michael, 1984), beside the right dihedra of Fabric8, with optional error margins (95%) for σ1, σ3 and R. In the window, *From the inversion*, in the tab *Faults*. In the code, `stress_inversion`.
- Faults: diagram of the shortening (P) and extension (T) axes, with the mean ones (Marrett and Allmendinger, 1990). In the code, `kinematic_axes`.
- Stereonet: error margin (95%) of axis 1 of a girdle, such as the fold axis. In the window, *Error margin of axis 1*, below *Mean, axes and cones*. In the code, `girdle_axis`.
- Example with real data: 719 beds of a fold in the Swiss Jura, in `data/real`, and notebook 12.
- Example with real faults: 23 faults of the Albertine Rift, in Uganda, and notebook 13, compared with a published stress inversion.
- Map: symbols of the American standard (FGDC) for horizontal, vertical and overturned beds, and for horizontal and vertical lines. In the window, *Symbols* and *Overturned beds*, in the tab *Map*. The only symbol of Fabric8 is still available. Each data set can be bedding or foliation, in *Selected planes* or with `kind="foliation"`.
- Fixed: the latitudes of a wide map were written over each other.
- Conversion of coordinates between latitude and longitude, UTM and other systems, with the accuracy. In the window, *Calculate > Convert coordinates*. In the code, `convert_coordinates`. **It needs a new library, pyproj:** run the installation command again.
- GeoJSON and GeoPackage files, of GIS programs such as QGIS, can be opened and saved, with their coordinate system. Only points. In the code, `read_stations` and `write_stations`.
- Shapefiles of points can be opened, but not saved. In the code, `read_stations`. **They need a new library, pyshp:** run the installation command again.
- Map: scale bar and arrow to the true north, which follow the zoom. In UTM, *Results* gives the angle between the true north and the top of the map. In the window, *Scale bar* and *North arrow*, in the tab *Map*. In the code, `scale_and_north` and `north_angle`.
- Fixed: all the tabs, and the windows for pictures, keep the zoom when an option changes. The button *Home* shows the whole plot again. Each diagram has its own zoom.
- Fixed: the symbols of the legend of the map are beside their text.
- Fixed: coordinates very close to 0°, such as 0.000004°, were refused.
- The method of the clusters (Clodat) was checked with the example published by Wallbrecher (1978).
- Window: *File > Exit* closes the program, also on the Mac.
- Window: when saving, the folder of the last saved file is suggested, also after closing the program.
- Window: *File > Open* starts in the folder of the last file. If the window of the system to choose files stops answering, which happened on a Mac, *File > Settings > Window for files* has another one, *Of PyFabric*.
- Window: the messages at the bottom are in bold and stay for 20 seconds, aligned with the data.
- Folds with several layers: all the boundaries of a section can be opened at once, from one file with the name of each boundary, or from several files. In the list *Layer*, each boundary makes a layer with the next one. *File > Save checked boundaries in one file* puts them together. In the code, `read_boundaries` and `write_boundaries`.
- Folds with several layers: the isogons of all the layers of a section in one drawing, and their relative thickness with one diagram for each limb. In the window, *All the layers*, in the list *Layer*: it is chosen when a section is opened. In the code, `DipIsogons.plot` has new options: `color`, `label`, `dips` and `upright`.
- Isogons: if small errors of the points make more than one hinge, the boundaries are smoothed by the least that leaves one, up to 1% of the size of the fold, and *Results* gives the value. In the window, *Error of the points* in *Automatic*. In the code, `dip_isogons` with `tolerance=None`.
- Files of points ending in `.dat` can be opened, and a section can have `x` and `z` instead of `x` and `y`.
- Window: asks before replacing a file that also has other open data.

## 0.9.0 (2026-12-29)

First numbered version. It has the methods planned from Fabric8, in the code and in a window:

- Orientations, stereonets, rose diagrams, statistics, density contours and clusters
- Faults, folds and strain
- Structural maps, and measurements clicked on pictures
- Notebooks and documentation in English and Portuguese

**Known limits**

- The results were not yet compared with the original program running on Windows. The [list of checks](docs/windows_checks.en-US.md) is ready.
- The window was used with a real mouse only on a Mac. On Windows and Linux, it has only automatic tests.
- The method of the clusters (Clodat) has no independent source to check it yet.
