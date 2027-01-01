[Português](validation.pt-BR.md)

# Checks against independent sources

Fabric8 can be wrong in theory or in programming. The methods of PyFabric are therefore also compared with other programs and with publications. The errors of Fabric8 are in [this report](fabric8_errors.en-US.md).

## Results

| Method | Independent source | Result |
|---|---|---|
| Angles, intersections, rotations | APSG 2.1.1 | Same (300 cases for each operation) |
| Magnetic declination | Rule of [NOAA](https://www.ngdc.noaa.gov/geomag/calculators/help/bearingHelp.html): true azimuth = magnetic azimuth + declination, positive to the east; rotation around a vertical axis | Same (300 planes and 300 lines) |
| Conversion of coordinates | UTM formulas (series of Krüger) and the parameters of [IBGE](https://geoftp.ibge.gov.br/metodos_e_outros_documentos_de_referencia/outros_documentos_tecnicos/pmrg/revista_ponto_de_referencia.pdf) from SAD 69 to SIRGAS 2000, written again in the tests | Same, within 2 mm (3 places in Brazil). Real Swiss data: within 1.5 m of the approximate formulas of swisstopo |
| Mean orientation, *k*, cone of confidence | APSG 2.1.1; simulation | Same; the 95% cone contains the true mean in 93% to 96% of the samples |
| Eigenvalues and axes | APSG 2.1.1 | Same |
| Cylindricity | Parameter K of Woodcock (1977), calculated with APSG | Same: a cylindricity of 50% is K = 1, the limit between cluster and girdle |
| Woodcock and Vollmer indices | APSG 2.1.1 | Same |
| Limits of the significance test | Values of Woodcock and Naylor (1983), quoted in another paper | **Close**: 95% limit of 2.08 for 50 data (2.09 quoted) and 2.63 for 30 (2.72 quoted). The quoted eigenvalues have only two decimal places |
| Clusters (Clodat) | Lineations of the Apuan Alps in table 2 of Wallbrecher (1978): 167 of the 201 measurements, in 11 groups | Same link angle (6.60°). The 9 groups with 5 or more data are linked in the same way; with 99% of confidence, the rule of Fabric8 rejects 3 of them, with 6 and 7 data (see the limits). For the 11 groups, R%, *k* and the cone are the same to two decimal places, and the means to the whole degree |
| Error margin of the fold axis | 400 simulated samples for each case, with 10 to 60 poles over 120° or 180° and errors of 5° or 10° | The 95% margin has the real axis in 90% to 96% of the samples with 15 to 60 poles, and in 89% to 92% with 10 |
| Right dihedra | APSG 2.1.1 | Same (40 faults, 2,000 directions) |
| Theoretical striations (Bott, 1959) | Formula used by Fabric8, compared with the shear stress calculated with vectors | Same, except for rounding |
| Stress ratio | Simulated striations with a known R | Recovered by the three methods; with an error of 8° in the striations and 60 faults, the typical error of R is 0.02 to 0.04 for iteration and eigenvalues, and up to 0.07 for the direct method |
| Stress inversion: axes | Two sites with real faults in Angelier (1990), in Crete: AVB (33) and TYM (38) | AVB: 078/75 and 334/04, and his are 076/72 and 331/05. TYM: 228/84 and 335/02, and his are 232/80 and 325/00 |
| Stress inversion: R | The same two sites | Lower: 0.15 and 0.13. His two methods give 0.47 and 0.30 for AVB, and 0.23 and 0.07 for TYM. See the limits below |
| Stress inversion: another program | 11 real faults of the Albertine Rift, inverted with Win-Tensor by Kwagalakwe et al. (2025) | 307/84, 213/00 and R = 0.44, and theirs are 294/79, 031/01 and 0.48 ± 0.13: σ1 at 5° and σ3 at 3°. With the centres of the dihedra, R is 0.85 |
| Striations that are not on the fault plane | The same 11 striations, up to 13° from their planes, measured on figure 1e of the article | The corrected striations of PyFabric are within 0.4° of those drawn by Win-Tensor |
| Error margins of the inversion | 300 simulated samples for each case, with errors of 8° or 15° and 10 to 60 faults | The 95% margins have the real σ1 and σ3 in 92% to 95% of the samples, and the real R in 96% to 98% |
| Shortening and extension axes | Single faults with a known answer, and 45° from the plane and from the slip | Same |
| Fourier coefficients of folds | Exact solution for points at 1/3, 2/3 and 1 of the distance | Same; the chevron, sine, parabola, semi-ellipse and box fall on the expected lines of the diagram |
| Thickness and dip isogons | Geometry of ideal folds: concentric circles and shifted parabolas | Same: t'α = 1 in the parallel fold and cos α in the similar one. With errors of 1% of the thickness in the points, the largest error of t'α is typically 0.03 |
| Thickness of several layers: real fold | The 8 layers of figure 14 of Nabavi and Fossen (2021), traced again on the photo by another person; 57 values read on the right limb and 39 on the left | Typical difference of t'α (median): 0.04 on the right and 0.06 on the left; 9 in 10 are within 0.11 on the right. On the left, layers 5 and 6 differ by 0.23 and 0.37, and by 0.05 if they are exchanged: they **seem** to be exchanged in the figure. 40 of 51 classes are the same on the right, and 16 of 34 on the left (23 with the exchange) |
| Thickness of several layers: another program | The same traces, in a program that is not fully independent: its isogons follow the same pages of Ramsay (1967); 108 values | Median difference of 0.004, and at most 0.08 |
| Rf/φ: strain ratio | Simulated ellipses with a known strain | Recovered on average. With a strain of 2.5 and an even spread before it, the typical error is 0.3 for 30 to 60 objects and 0.13 for 200 |
| Rf/φ: limits of the symmetry test | Simulation of symmetrical data (400 samples for each case) | The table is the same as in Lisle (1985). The simulation is **close** to it: differences of up to 0.07, and of up to 0.2 for a strain of 1.5 with fewer than 50 objects |
| Strain by the shape matrices | Three mean matrices in table I of Shimamoto and Ikeda (1976); exact and simulated strains | The three ratios are the same (1.045, 1.066 and 1.089). The angles of the table are 90° away from equation 5 of the article: they are those of the short axis. With known strains, the long axis is found in the right direction |
| Error margins of the strain by the matrices | 400 simulated samples for each case, with strains of 1.5, 2.5 and 4 | The 95% margins have the true ratio in 91% to 96% of the samples with 15 to 150 objects, and in 88% to 89% with 10. The direction: 89% to 96%, and 88% to 90% |
| Fry diagram | Simulated points with a known strain | The empty area has the shape of the strain ellipse |
| Projection method | Ellipses with a known shape, and simulated objects | Same for equal ellipses; for 500 objects in any direction and a strain of 2, R from 1.9 to 2.1 |
| Wellman diagram | Lines with a known strain | All the points are on the strain ellipse |
| Flinn and Hsü diagrams | Values calculated by hand; elongations of 7 ellipsoids in a picture of the manual of Fabric8; formulas of [structr](https://tobiste.github.io/structr/reference/hsu_plot.html) | Same |
| Simple shear and flattening | Exact solution for a circle; shift of each pixel in Fabric8, with and without a growing shear | Same as the solution; differences of up to 1% from Fabric8 |
| Talbot method | Ten ellipsoids with a known shape and constant volume | The ratios are recovered exactly from the right angles of the cone |
| Mohr diagram for strain | A right angle strained with a matrix | Same |
| Structural map | Two places at a known direction on the ground; symbols of Fabric8 | Same direction on the map; same shape of the symbols |
| Reconstruction from a stereonet | Points drawn at known positions, in the four projections and both hemispheres, on level and tilted pictures | Recovered |
| Directions and coordinates from pictures | Drawings with known directions, turned by every 15° | Recovered |
| Spherical aperture | Formula in Wang et al. (2002); angular standard deviation, 81°/√*k* | Same formula. Almost the same as the standard deviation for clustered data; it contains about 65% of the data |
| Circular aperture | Girdles with a known opening | **Smaller than the real opening** (see below) |
| Counting | mplstereonet 0.6.3, 1% cell | Same at 3,721 points for each data set |
| Scalar product | Only the exact mean density, which must be 1 | **Close, not equal**: it follows the calculation of Fabric8 (see below) |
| Mean, skewness and kurtosis of directions with a sense | astropy 8.0.3 and pycircstat2 0.1.15 | Same |
| Mean of directions without a sense | Doubled angles | **Close, not equal** for scattered data (see below) |
| Sectors of the rose diagram | NumPy histogram | Same |
| Universal stage (axes) | Example published by Langway (1958) | **Same form; the convention must be checked** (see below) |
| Universal stage (poles) | None found | Only compared with Fabric8 |

## Results shown by the original program

The manuals of Fabric8 have pictures of the program with data and results. PyFabric was compared with them, and the values are checked in [`tests/test_manual_pictures.py`](../tests/test_manual_pictures.py). Some pictures are of Fabric7, the previous version.

| Method | Data in the pictures | Result |
|---|---|---|
| Mean orientation, eigenvalues, cylindricity and apertures | 100 planes, and 99 planes in an older version | Same, in all the values shown |
| Rotation | 65 lines, 5 cases | Same, except for rounding |
| Intersection of planes | 13 pairs | Same, except for rounding |
| Fourier coefficients of folds | 6 folds | Same |
| Stress on a plane (Mohr) | 2 cases | Same |
| Strain of a line (Mohr) | 1 case | Same values; the scale differs because of error 71 |
| Talbot method | 2 cones | Same as the older version (4.8 and 1.6); the current one differs because of error 67 |
| Rf/φ: means and symmetry | 37 objects, read from the plot | Same |
| Theoretical striations in the Hoeppener diagram | About 290 lines, measured on the picture | Same: typical difference of 1.2°, the precision of the measurement |
| Theoretical striations | 18 planes | Same: differences of up to 1.9°, because the planes in the picture are rounded. The signs differ because of error 75 |
| Reconstruction from a stereonet | 52 points on 5 screens, measured on the picture | Same: differences of up to 1.0°, from the whole degrees of the list and from the measurement |
| Density contours | 100 and 99 planes | Same maximum (19% and 18%); the position differs because of error 17 |
| Clusters | 99 planes | Same groups with a density of 3; different with 10 because of error 27 |

The 100 planes are from the file `Grane-ss.PLA`, by E. Wallbrecher, listed in the manual `Plot_data.doc`.

## Care when interpreting

**Spherical aperture.** It is comparable to a standard deviation, not to the radius of the area with data. Wang et al. (2002) describe it as the radius of a circle with evenly spread data and the same R%, but the formula gives less: 21.5° for a circle of 30°.

**Circular aperture.** It is an index defined by Wallbrecher, `2·arcsin √(2λ₂)`, not the measured opening of the girdle. For poles spread evenly along an arc:

| Real opening | Circular aperture |
|---|---|
| 60° | 49° |
| 90° | 74° |
| 120° | 100° |
| 180° | about 180° |

**Mean of directions without a sense.** Fabric8 and PyFabric turn the data to the same side before adding them. The most common method in publications doubles the angles. With 40 directions, the typical difference is 0.03° for a spread of 10°, 0.8° for 30° and 2.5° for 45°.

**Very scattered planes and lines.** *k*, the cone and the aperture use the Fisher distribution, made for vectors with a sense. For axes, it is only suitable for clustered data. APSG recommends the Watson or Bingham distributions. For this reason, the cone and the aperture are not calculated when *k* is below 4.

**Significance test.** It only tells whether the data can come from an even distribution. Several sets in different directions can look random together, so a low result does not prove that there is no structure.

**Clusters.**
- The groups depend on the chosen density. Compare several values.
- The article of 1978 accepts groups with 4 measurements, and compares only the cones of confidence. PyFabric follows the code of Fabric8: at least 5 measurements, and cone + aperture.
- Fabric8 also rejects the clusters with a cone wider than the aperture, a rule that was not found in the article. In practice, a cluster needs at least 8 measurements with 99% of confidence, 6 with 95% and 5 with 90%, even if they are almost parallel. To see small groups, use 90%.
- "Not separated" is a practical rule: the circles (cone + aperture) of two groups overlap. It is not a formal statistical test.
- A chain of close measurements is one group, even if its ends are far apart.

**Faults and stress.**
- The dihedra show areas where σ1 and σ3 can be, not a single solution, and [do not give R](https://en.wikipedia.org/wiki/Paleostress_inversion). With 60 simulated faults, the centres of the areas were typically 2° to 7° from the true axes. Fewer faults, or faults with similar directions, give larger areas.
- R depends on σ1 and σ3. If they are wrong, R is wrong as well.
- The theoretical striations assume that a fault slips in the direction of the largest shear stress, and that all faults had the same stress. [Numerical models](https://opac.geologie.ac.at/ais312/dokumente/EGU/EGU2014-4103.pdf) show that this is not always so.
- The fluctuation does not consider the sense, as in Fabric8. PyFabric reports how many faults moved against the expected sense.
- The direct method leaves out faults that no R explains, and tends towards 0.5 if the data are scattered. Prefer the iteration.
- The inversion assumes that all the faults had the same stress, and shear stresses of about the same size. The error margins show only the scatter of the data: they do not show a mixture of events.
- R depends on what is taken as the best fit. For the faults of AVB, R from 0.10 to 0.30 gives almost the same fluctuation (8.1° to 8.6°), and the 95% margin goes from 0.03 to 0.40. The 0.47 of Angelier is outside it.
- If R is close to 0, σ2 and σ3 can exchange places, and the margin of σ3 becomes wide: 47° in TYM. If R is close to 1, the same happens to σ1 and σ2.
- The shortening and extension axes show strain, not stress. All the faults have the same weight, because their displacements are not known.

**Folds.**
- Three points describe only the general shape of a quarter fold. Choose the inflection point and the hinge with care: they change b3 more than the other points.
- The thickness needs a section perpendicular to the fold axis. In an oblique section, the shape and the thickness change.
- The definition of thickness as the [distance between the two tangents](https://psgt.earth.lsa.umich.edu/chapter/8/folds_sm.html) and the thickness at the hinge of the same layer as the reference were checked in Ramsay (1967, p. 360). Hudleston (1973) was not read in the original.

**Strain from objects.**
- The three methods assume that the objects had no preferred orientation, or were evenly spaced, before the strain. They measure the strain of the objects, which can be smaller than that of the rock if the matrix is softer.
- "Symmetrical" in the Rf/φ method does not prove this. In simulations with a strain of 2, objects already aligned with the strain, or perpendicular to it, passed the test in 78% to 100% of the samples, and the strain ratio ranged from 1.2 to 4.9.
- The mean of the shape matrices has the same limit: the objects cannot have had a preferred orientation before the strain. The error margins do not show this problem.
- With a weak strain, the mean of the matrices is too high on average: without any strain, 60 objects give 1.05. The error margins then start at 1.00, and the program says that there may be no strain. With a strain of 1.1 and 10 objects, the margins have the true ratio in only 82% of the samples.
- The harmonic mean of Rf is always above the strain ratio, mainly for small strains.
- In the Fry method, the ellipse is fitted by eye. Two people can find different values.
- Lisle (1985) was read in the original: the symmetry index, the means and the 50 limits of table 4.1 are the same. He uses 5, 10 or 20 classes for χ², depending on the number of objects. PyFabric keeps the 4 or 10 of Fabric8: in simulations with a strain of 2, the mean result was between 1.99 and 2.01 with any of them.
- Fry (1979), Erslev (1988) and Panozzo (1984) were not read in the original.

**Counting cell with fewer than 100 data.** The size of 100/n percent is the rule of Fabric8. No publication was found to support it. To use 1%, give `cell=1`.

**Scalar product.** PyFabric follows Fabric8, which finds the mean density from the pixels of the plot, without the ones at the edge.
- This mean differs from the exact one. For a single measurement, it goes from 11% lower to 1% higher with `smoothing=4` (default), and down to 36% lower with `smoothing=1`.
- The deviation is larger for almost horizontal lines or almost vertical planes. The densities are then too high, by the same factor over the whole plot.
- Levels chosen by the user are the sum of the powers of the cosines, and grow with the number of data. They are not suitable for comparing data sets of different sizes.

**Universal stage.**
- The published example (A1 = 60°, A2 = 30° W) confirms that the plunge is the tilt read, and that the azimuth decreases when A1 increases.
- The zero of the azimuth and the sign of the tilt depend on the stage and on how the section is mounted. The result can be turned by 180°. Check it with a grain of known orientation.
- The conversion is for an axis laid down, parallel to the E-W axis of the stage (equatorial position). If the axis was set vertical (polar position), use `90 − tilt` and the opposite side.
- The refractive index is not corrected.

**Wellman, Flinn and Hsü, and shear box.**
- The Wellman method assumes that the strain is the same in all the fossils and that the two lines were perpendicular. If the points do not form an ellipse, one of these is not true. Lines close to the reference line give points close to its ends, which say little about the ellipse.
- The amount of strain and the shape do not depend on the volume. The elongations do: they assume that the volume did not change. For this reason, they can be different from the ones in the file.
- In the shear box, `factor` only shows what a shear that grows upwards looks like. It is the formula of Fabric8, without a physical meaning.
- Wellman (1962), Flinn (1962), Hossack (1968) and Hsu (1966) were not read in the original.

**Talbot method.**
- The ratios change a lot with the two angles. In simulations with X/Y = 3 and Y/Z = 1.5, an error of 2° in each angle gave X/Y from 2.6 to 3.4 in 80% of the cases. Close to a cone of 24° and 22°, as in the manual, 2° take X/Y from 12 to 20.
- The axes need veins in every direction. With 60 veins in all directions and an error of 2°, the typical error was 8° for X with the stretched veins in the middle, and 15° for Z with the shortened ones. The other two axes were less certain, with 11° to 32°. If the outcrops hide some directions, the error is larger.
- If the cone is almost round, the other two axes are not defined.
- The method assumes a constant volume, and that the veins follow the rock. Veins stronger than the rock may show less strain, so the result is a minimum. A vein that was first shortened and then stretched should be left out.
- Talbot (1970) was read in the original. Its formulas give the same ratios as PyFabric in 1,560 ellipsoids.
- Talbot plots mostly the **poles** of the veins. Fabric8 and PyFabric use **lines**: the directions of the veins on the outcrop surface. He considers lines more appropriate in theory, but slower to measure. With poles, the ratios would be wrong.

**Structural map.**
- All the data on a map must use the same coordinate system, with the same zone and datum. `convert_coordinates` changes the system, which Fabric8 does not do. CSV and Excel files do not tell the datum: it has to be given. GeoJSON and GeoPackage files tell it.
- The files written by `write_stations` were read by GDAL 3.12.4, the library that QGIS uses, and the files written by GDAL were read by PyFabric, with 719 points in the Swiss system. The coordinates and the dips were the same. The GeoPackage files also passed the validator of GDAL. The files were not opened in QGIS itself.
- Two shapefiles written by GDAL with the same 719 points, with different encodings of the letters, were read by PyFabric. The coordinates, dips and dip directions were the same. A shapefile without a `.prj` file is taken as latitude and longitude if all its coordinates fit in 90° and 180°; otherwise the system has to be given.
- The accuracy of a conversion is that of the method available. SAD 69 and Corrego Alegre 1970-72 have 5 m; the grids of IBGE, which are better, are only used if they are installed in pyproj.
- With latitude and longitude, the proportion is right only at the middle latitude. This is enough for local and regional maps, not for continents.
- In UTM and Gauss-Krüger, north on the map is the north of the grid. Measurements with a compass refer to the magnetic north; correct them with the magnetic declination, when opening the file or in the menu *Calculate*. For these maps, use the angle between the grid north and the magnetic north.
- The arrow shows the true north in the middle of the map, and the symbols are not turned. The angle was compared with that of PROJ in five places, in UTM and in the Swiss system, with differences below 0.001°. A UTM zone without a datum is enough for it.
- The scale bar gives lengths on the ground in the middle of the map, from east to west. In latitude and longitude, the scale from north to south can differ by up to about 0.7%, because the proportion of the map is that of a sphere.
- A background picture must have the north at the top and the same coordinates as the map. A map scanned in UTM does not fit margins in latitude and longitude exactly.
- In the window, a map shows the data of one coordinate system: that of the selected data. The report names the data left out. Data with the same system name are not checked for the same datum.
- Effect of the clicks on a map, in 300 simulations for each case, with `data/map.png` (740 × 600 pixels for 6.9 × 5.6 km). The errors are in the two corners and in the stations. With 1, 2 and 3 pixels, 95% of the stations were less than 21, 40 and 62 m from their places. A pixel is 9 m.

**Measurements from pictures.**
- The precision is that of the clicks. On a stereonet with a radius of 200 pixels, 1 pixel is about 0.4° in the centre. At the edge of an orthographic net it is much worse. Use a large picture.
- Points that overlap on a stereonet count as one, so statistics from a reconstruction can differ from those of the original data.
- The picture must have the same scale in both directions. Photos must be taken perpendicular to the plane that is measured; PyFabric does not correct perspective.
- Effect of the clicks on strain, in 300 simulations for each case, with a true R of 2 at 30°. The ranges have 90% of the results. With 15 objects of `data/objects.png` and an error of 2 pixels, R was 1.7 to 2.2 with ellipses and 1.7 to 2.1 with outlines, and φ was 24° to 36°. With an error of 1 pixel the range is almost the same: it comes from the small number of objects. With the 12 fossils of `data/fossils.png` and an error of 2 pixels, R was 1.8 to 2.2.
- Effect of the clicks on a stereonet, in 300 simulations for each case, with `data/stereonet.png` (radius of 210 pixels). The errors are in the diameter and in the points. With 1, 2 and 3 pixels, 95% of the lines were less than 0.9°, 1.9° and 2.8° from the right ones, and the axis of the group less than 0.8°, 1.5° and 2.3°.
- Effect of the clicks on lineaments, in 300 simulations for each case, with `data/lineaments.png`. The errors are in the north arrow, which has only 60 pixels, and in the lineaments. With 1, 2 and 3 pixels, 95% of the azimuths were less than 2.3°, 4.4° and 6.1° from the right ones, most of it because of the short arrow. Use the longest north line of the picture, such as a meridian.
- Outlines need only 6 to 8 corners. In objects with a diameter of 30 pixels and an error of 2 pixels, a true R of 2 became 1.9 with 8 corners and 1.6 with 20, because the errors make the outline larger in every direction.
- The window was tested on a Mac, with simulated clicks. It was not tested on Windows or Linux.

## Sources

- Angelier, J. (1990). Inversion of field data in fault tectonics to obtain the regional stress. III. *Geophys. J. Int.* 103, 363-376. Only the tables with the data and the results were read.
- Bott, M. H. P. (1959). The mechanics of oblique slip faulting. *Geol. Mag.* 96, 109-117.
- Fisher, R. A. (1953). Dispersion on a sphere. *Proc. R. Soc. London A* 217, 295-305.
- Kwagalakwe, A. et al. (2025). [Constraining the Kinematics of the Victoria Microplate and the Northern Western Branch of the East African Rift System](https://doi.org/10.1029/2025GL116301). *Geophys. Res. Lett.* 52(20), e2025GL116301. The text, figure 1e and Text S1 were read for the inversion.
- Langway, C. C. (1958). [Ice fabrics and the universal stage](https://erdc-library.erdc.dren.mil/server/api/core/bitstreams/81b728f8-7e92-4ef8-e053-411ac80adeb3/content). SIPRE Technical Report 62.
- Lisle, R. J. (1985). *Geological Strain Analysis: A Manual for the Rf/φ Method*. Pergamon.
- Marrett, R. and Allmendinger, R. W. (1990). Kinematic analysis of fault-slip data. *J. Struct. Geol.* 12, 973-986. The parts on the method were read.
- Michael, A. J. (1984). Determination of stress from slip data: faults and folds. *J. Geophys. Res.* 89(B13), 11517-11526. The parts on the method were read.
- Michael, A. J. (1987). [Use of focal mechanisms to determine stress: a control study](https://doi.org/10.1029/JB092iB01p00357). *J. Geophys. Res.* 92(B1), 357-368. Only the parts on the error margins were read.
- Nabavi, S. T.; Fossen, H. (2021). [Fold geometry and folding: a review](https://doi.org/10.1016/j.earscirev.2021.103812). *Earth-Science Reviews* 222, 103812. The parts on the geometry and classification of folded layers were read, and the values of figure 14.
- Mulchrone, K. F., O'Sullivan, F. and Meere, P. A. (2003). [Finite strain estimation using the mean radial length of elliptical objects with bootstrap confidence intervals](https://doi.org/10.1016/S0191-8141(02)00049-4). *J. Struct. Geol.* 25, 529-539. Only the parts on the error margins were read.
- Shimamoto, T. and Ikeda, Y. (1976). [A simple algebraic method for strain estimation from deformed ellipsoidal objects. 1. Basic theory](https://doi.org/10.1016/0040-1951(76)90107-4). *Tectonophysics* 36, 315-337. The part on two dimensions was read.
- Talbot, C. J. (1970). [The minimum strain ellipsoid using deformed quartz veins](https://doi.org/10.1016/0040-1951(70)90027-2). *Tectonophysics* 9, 47-76.
- Wallbrecher, E. (1978). [Ein Cluster-Verfahren zur richtungsstatistischen Analyse tektonischer Daten](https://doi.org/10.1007/BF01983240). *Geol. Rundsch.* 67, 840-857. The method, the example and its results were read.
- Wallbrecher, E., Fritz, H. and Unzog, W. (1996). Estimation of the shape factor of a palaeostress ellipsoid by comparison with theoretical slickenline patterns and application of an eigenvalue method. *Tectonophysics* 255, 177.
- Wang, Y. et al. (2002). [A vertical girdle fabric in the NorthGRIP deep ice core](https://doi.org/10.3189/172756402781817301). *Ann. Glaciol.* 35, 515-520. It gives the formulas of R% (from Wallbrecher, 1978) and of the spherical aperture.
- Woodcock, N. H. (1977). Specification of fabric shapes using an eigenvalue method. *Geol. Soc. Am. Bull.* 88, 1231-1236.
- Woodcock, N. H. and Naylor, M. A. (1983). [Randomness testing in three-dimensional orientation data](https://www.sciencedirect.com/science/article/abs/pii/0191814183900585). *J. Struct. Geol.* 5, 539-548.
- Limits quoted from that paper: [Random variation of fabric eigenvalues](https://www.researchgate.net/publication/230522370_Random_variation_of_fabric_eigenvalues_Implications_for_the_use_of_A-axis_fabric_data_to_differentiate_till_facies).
- Doubled angles: [Multimodal Distributions for Circular Axial Data](https://arxiv.org/pdf/2504.04681v2).
- Circular kurtosis: [arXiv 2601.19117](https://arxiv.org/pdf/2601.19117) and [arXiv 1712.01824](https://arxiv.org/pdf/1712.01824).
- Programs: [APSG](https://github.com/ondrolexa/apsg) and [mplstereonet](https://mplstereonet.readthedocs.io/en/latest/mplstereonet.html).

Bott (1959), Fisher (1953), Woodcock (1977), Woodcock and Naylor (1983) and Wallbrecher (1986) were not read in the original. The formulas of Fisher and Woodcock were checked through programs and papers that cite them; those of R% and of the spherical aperture, in Wang et al. (2002); the circular aperture, only through the Fabric8 help.
