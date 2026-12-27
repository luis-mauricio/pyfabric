[Português](fabric8_errors.pt-BR.md)

# Errors found in Fabric8 and solutions in pyfabric

Errors found in the Fabric8 source code during the migration, up to Sprint 9, and what pyfabric does in each case. The files are in the `Quellen` folder of Fabric8; the number after the name is the line.

**How each error was checked**

- **Run:** the original routine was transcribed to Python, and the error appeared with test data.
- **Read:** the error was identified by reading the code, without running the routine.
- **Manual:** the wrong result also appears in a picture of the original program, in its manual.

The pictures of all the `.doc` manuals were examined, in English and in German, including those of an older version in the `Kopie` folder. They confirm 15 errors. For most of the others, no picture has the data needed to check them. Some pictures are of Fabric7, the previous version. The original program (`Fabric8.exe`) was not run; this is planned for the end of the project. Before citing one of these errors in a publication, confirm it in the program.

The `Kopie` folder also has an older copy of the source code. Errors 19, 51, 60, 67, 68 and 70 are not in it, so they came with later changes. The other errors were not all compared: some files do not exist in that copy.

## Summary

| No. | Error | Where | Check |
|---|---|---|---|
| 1 | Dips of 0 and 90 and azimuth 0 changed when opening files | `Dateien.pas:239` | Read |
| 2 | Dips above 87° become 85° in files of pairs | `Dateien.pas:138` | Read |
| 3 | A strike above 180° reverses the side of the dip | `Unit5.pas:664` | Run |
| 4 | A plane that dips east ends up dipping west | `Unit5.pas:638` | Run |
| 5 | A click on the edge of the net shows a plunge of 90° | `Unit12.pas:3039` | Read |
| 6 | Constant 1.14148 instead of √2 | `Kalkulat.pas:372` | Run |
| 7 | A nearly vertical mean loses its azimuth | `Kalkulat.pas:413` | Run |
| 8 | A mean close to N or S can point the opposite way | `Kalkulat.pas:412` | Run |
| 9 | Cone of confidence with a negative angle | `Kalkulat.pas:398` | Run |
| 10 | Girdle arc always in the Lambert projection | `Plotten.pas:501` | Read |
| 11 | Lineaments with length added as if they had a sense | `Einausga.pas:376` | Run |
| 12 | Directions with a sense treated as if they had none | `Einausga.pas:376` | Run |
| 13 | Wrong skewness and kurtosis | `Einausga.pas:374`, `386`, `407` | Run, manual |
| 14 | Azimuth 360 is not counted in the rose diagram | `Rose.pas:115` | Run |
| 15 | Floating intervals too wide, and with a gap at north | `Rose.pas:131-142` | Run |
| 16 | Contours at the wrong level with fewer than 100 data | `Isolinie1.pas:94` | Read |
| 17 | Position of the maximum shifted by 3° | `Isolinie1.pas:66` | Run, manual |
| 18 | User-defined levels rounded to whole numbers | `Isolinie1.pas:80` | Read |
| 19 | Colour steps do not match the legend | `Plotten.pas:1118` | Read, manual |
| 20 | Counting sometimes misses a point of the grid | `Iso.pas:35` | Run |
| 21 | The mean changes with the order of the data | `Einausga.pas:376`, `Kalkulat.pas:365` | Run |
| 22 | Limits of the significance test in the wrong position | `Unit77.pas:453-467` | Read, manual; positions measured on the image |
| 23 | Clodat ignores some of the data | `Clounit3.pas:66` | Run |
| 24 | Clodat puts the wrong groups together | `Clounit4.pas:154` | Run |
| 25 | Two or more sets of groups put together | `Clounit4.pas:135-148` | Run |
| 26 | Group without results in the list | `Clounit3.pas:107` | Run |
| 27 | Rounded distances change the groups | `Clounit2.pas:43`, `108` | Run, manual |
| 28 | Division by zero if λ1 is 0 | `Unit45.pas:608`, `Unit47.pas:617`, `Unit77.pas:506` | Read |
| 29 | Stress ratio by iteration: poles converted twice, and the side of the angle lost | `Unit99.pas:742-743`, `Paleostress.pas:65` | Run |
| 30 | Direct stress ratio: dip line used as the pole, and σ1 and σ3 exchanged in the Mohr diagram | `Unit100.pas:739`, `797` | Run |
| 31 | Wrong angle of the striation in the plane, in part of the directions | `FormFak.pas:143`, `Unit100.pas:776` | Run |
| 32 | Eigenvalue method exchanges λ2 and λ3 in the wrong place | `Unit34.pas:911`, `930` | Run |
| 33 | Theoretical lines of the Hoeppener diagram turned the wrong way | `Kalkulat.pas:619` | Run |
| 34 | Movement reversed when an almost horizontal striation is corrected | `Kalkulat.pas:755` | Run |
| 35 | Contours of the dihedra do not match the legend | `Unit29.pas:1108` | Run, manual |
| 36 | Striations of normal faults rotated as if they pointed up | `FormFak.pas:58` | Run |
| 37 | Sense of the theoretical striation reversed if σ1 is in the fault plane | `Kalkulat.pas:735` | Run |
| 38 | Hoeppener arrow without a defined side for horizontal striations | `Plotten.pas:713` | Read |
| 39 | Division by zero in the Mohr diagram | `Unit91.pas:619`, `691` | Read |
| 40 | Negative R taken as positive in the direct method | `Unit100.pas:785` | Run |
| 41 | Nearly vertical lines become vertical when rotated | `Kalkulat.pas:91` | Run |
| 42 | σ1 and σ3 marked with the mouse are read 18 pixels away | `Unit29.pas:2840`, `Unit33.pas:3135` | Run, manual |
| 43 | Lengths converted as if they were angles, in gon | `Unit92.pas:523`, `544` | Read |
| 44 | Angles in gon used as degrees | `Unit4.pas:1361`, `Unit27.pas:512`, `Unit14.pas:410` | Read |
| 45 | The length of the isogon is used instead of the thickness | `Unit69.pas:1348`, `1356` | Run, manual |
| 46 | A fold keeps thicknesses of the previous fold | `Unit69.pas:1472-1486` | Read |
| 47 | The vergence works in the opposite direction to the label | `Fourier.pas:55` | Run |
| 48 | Isogons every 5° cannot be chosen | `Unit74.pas:1569` | Read |
| 49 | Rf/φ: the mean direction of the long axes is wrong in some cases | `RfPhi.pas:153` | Run |
| 50 | Rf/φ: with a steep mean, the line and the symmetry are wrong | `RfPhi.pas:154` | Run |
| 51 | Rf/φ: objects counted out of place | `RfPhi.pas:223`, `224` | Run |
| 52 | Rf/φ: classes of χ² out of place | `RfPhi.pas:375`, `380` | Run |
| 53 | Fry: the calculated ellipse shows the shape of the picture | `Unit67.pas:1351` | Run |
| 54 | Fry: the angle of the calculated ellipse has the opposite sign | `Unit67.pas:1381` | Run |
| 55 | Fry: the radius of polygons is too long | `Unit67.pas:826` | Run |
| 56 | Rf/φ: no limit of symmetry for some numbers of objects | `RfPhi.pas:255` | Read |
| 57 | Rf/φ: angles from a picture are clockwise | `Unit87.pas:798` | Read, manual |
| 58 | Fry: horizontal ellipse causes an error | `Unit67.pas:1197`, `1915` | Read |
| 59 | Hsü: the amount of strain is inverted | `Unit98.pas:673` | Run, manual |
| 60 | Shear box: flattening is too strong | `Unit59.pas:1057` | Run, manual |
| 61 | Hsü: the points do not follow the grid | `Unit98.pas:753` | Run |
| 62 | Flinn and Hsü: a sphere causes an error | `Unit98.pas:612`, `673`, `674` | Read |
| 63 | Flinn and Hsü: long axes can be too large for the calculation | `Unit98.pas:665` | Read |
| 64 | Wellman: the centre of the ellipse is out of place | `Unit102.pas:1490`, `1491` | Run |
| 65 | Wellman: the first ellipse can have R below 1 | `Unit102.pas:1488`, `1489` | Run |
| 66 | Wellman: horizontal ellipse causes an error | `Unit102.pas:1337`, `1342`, `1967`, `2004` | Read |
| 67 | Talbot: missing brackets in the formula for extension | `Unit63.pas:1250` | Run, manual |
| 68 | Talbot: the angles for shortening are measured from the wrong axis | `Unit63.pas:1255`, `1256` | Run |
| 69 | Talbot: stretched veins replace shortened ones | `Unit63.pas:1373` | Run |
| 70 | Talbot: two axes with exchanged names | `Plotten.pas:638-645` | Run, manual |
| 71 | Mohr diagram for strain: wrong vertical scale | `Unit91.pas:971` | Run, manual |
| 72 | Talbot: azimuth 0 is always shortening | `Unit61.pas:306`, `410` | Read |
| 73 | Talbot: typed azimuths are not converted | `Unit61.pas:291`, `409` | Read |
| 74 | Mohr diagram for strain: angle of 0 causes an error | `Unit91.pas:968` | Read |
| 75 | Theoretical striations: the list loses the minus sign | `Unit57.pas:1161` | Run, manual |
| 76 | Map: longitudes drawn as long as latitudes | `Unit81.Pas:825`, `990` | Run |
| 77 | Map: small areas and single stations fall outside | `Karte.pas:192-221`, `Unit81.Pas:699` | Run |
| 78 | Map: planes and lines exchanged after cutting the map | `Unit81.Pas:1397`, `1627`, `1847`, `1939` | Read |
| 79 | Map: PNG and pasted pictures do not fit the margins | `Unit81.Pas:873`, `971` | Read |
| 80 | Map: margins in metres never move inwards | `Unit81.Pas:778-781` | Read |
| 81 | Clicks on a map: wrong scale if the picture comes from a file | `Unit83.pas:620`, `981` | Run |
| 82 | Clicks on a map: pasted pictures are out of place | `Unit83.pas:576` | Read |
| 83 | Clicks on the back side of a map: wrong mirror | `Unit83.pas:1358` | Read |
| 84 | Excel: wrong seconds in coordinates | `Unit84.pas:517`, `532` | Run |
| 85 | Map from Excel: gon and Brunton are ignored | `Unit84.pas:566` | Read |
| 86 | Rose diagram from a picture: north that points down | `Unit78.pas:1138` | Read |
| 87 | Clicks on photos: division by zero | `Unit67.pas:1091`, `Unit68.pas:716`, `Unit69.pas:1283`, `Unit74.pas:1140`, `Unit102.pas:1271` | Read |
| 88 | East and west changed by 1° in the conversion to strike | `Unit4.pas:1470` | Read |
| 89 | Rf/φ files: φ of 90 and 180 changed, and objects left out | `Unit88.pas:614` | Read |
| 90 | Rf/φ: a symmetry equal to the limit is rejected | `Unit88.pas:672` | Read |
| 91 | Rf/φ: one degree of freedom too many | `RfPhi.pas:387`, `395` | Read |

## Reading and converting data

### 1. Values changed when opening files
- **Error:** a dip of 90 becomes 89, a dip of 0 becomes 1 and azimuth 0 becomes 1, without a warning.
- **Solution:** values are read as they are. Impossible values give a message with the row number.

### 2. Steep dips in files of pairs
- **Error:** in the first measurement of each pair, a value above 87° becomes 85°.
- **Solution:** no value is changed.

### 3. Strike above 180°
- **Error:** when a file is converted from strike to dip direction, the plane dips to the opposite side if the strike is above 180°. Typing the same data gives the right result.
- **Solution:** the same correct conversion for every kind of input.

### 4. Plane that dips due east
- **Error:** `090/30`, converted to strike and back, becomes `270/30`.
- **Solution:** the side of the dip is kept for all 360 azimuths tested.

### 5. Click on the edge of the net
- **Error:** in the equal-area projection, a click on the edge shows a plunge of 90° instead of 0°.
- **Solution:** `unproject` returns 0° at the edge. The window uses this function.

### 43. Lengths in gon
- **Error:** when directions with length are read from Excel in gon, the length is also multiplied by 0.9 and rounded, as if it were an angle. Typed data are right.
- **Effect:** lengths 5, 10 and 15 become 4, 9 and 14. The proportions change most for short lengths.
- **Solution:** only angles are converted.

### 44. Angles in gon used as degrees
- **Error:** with angles in gon and the dip direction notation, the plane is not converted before the pitch is used. The pitch is never converted, nor is the opening of a small circle.
- **Example:** for the plane 100/50 and the pitch 50, in gon, the line is 047/36. The right answer, in degrees, is 035/30.
- **Solution:** all angles are converted.

## Rotation

### 41. Nearly vertical lines
- **Error:** after a rotation, any line with a plunge above about 87.4° gets a plunge of 90°.
- **Effect:** a difference of up to 2.6°, besides the rounding. Example: the line `180/68`, rotated 20° around `090/00`, should go to `180/88`, but goes to `180/90`. The same happens to nearly horizontal planes, whose poles are nearly vertical.
- **Solution:** the plunge is calculated in every case.

## Statistics of planes and lines

### 6. Constant 1.14148
- **Error:** to add measurements without polarity, the program reverses the vectors more than 90° from the partial mean. The correct limit is √2 = 1.41421; the code uses 1.14148, probably a typing error. Vectors between 90° and 110.4° are not reversed.
- **Effect:** none for clustered data. For very scattered data, the mean changes. The symmetry plane of two planes can also be wrong: for `090/50` and `270/50`, it is horizontal instead of vertical.
- **Solution:** the exact limit of 90°. In addition, the reversal starts at the main eigenvector and repeats until it is stable, so the mean does not depend on the order of the data.

### 7. Nearly vertical mean
- **Error:** when the mean plunge is above about 82°, the azimuth is replaced by 0. The same happens to planes with a mean dip below about 8°, because their pole is nearly vertical.
- **Example:** bedding with a mean of `056/05` is given as `000/05`.
- **Solution:** the azimuth is always calculated. The same replacement in the eigenvectors (`Kalkulat.pas:265`, above 87°) was also removed.

### 8. Mean close to north or south
- **Error:** the azimuth is rounded before finding the quadrant. A mean of 179.7 becomes 0, and one of 359.7 becomes 180. It only affects means less than 0.5° from N or S, on one side. The eigenvectors have the same code (`Kalkulat.pas:264`).
- **Solution:** the quadrant is found without rounding.

### 9. Negative cone of confidence
- **Error:** with 2 or 3 scattered data, the angle of the cone can be negative, such as −31.5°.
- **Solution:** the cone is "not defined" when it is wider than 90°. The cone and the aperture are also "not defined" when *k* is below 4, where Fabric8 shows 0.

### 10. Girdle arc
- **Error:** the arc of the circular aperture is always drawn in the Lambert projection. In the other three projections, it does not follow the data.
- **Solution:** the arc uses the projection of the plot.

## Circular statistics

### 11. Lineaments with length
- **Error:** directions with length, such as photolineaments, are added as if they had a sense, even in the range from 0 to 180°.
- **Example:** lineaments around N-S, with azimuths such as 002 and 178, give a mean of 090.
- **Solution:** `polar=False` (the default) treats the data as axes, with or without length. The preferred orientation uses the formula for axes, `(πR̄ − 2)/(π − 2)`; Fabric8 uses `R̄` in this case.

### 12. Directions with a sense
- **Error:** the option from 0 to 360° is not used in the calculation. Opposite palaeocurrents are reversed and added as if they were the same.
- **Example:** in one test, the mean was 076 instead of 101, and the preferred orientation was negative.
- **Solution:** `polar=True` adds the directions without reversing any. The preferred orientation is `R̄`, as Fabric8 does for directions with length.

### 13. Skewness and kurtosis
- **Error:** three independent causes:
  - when a direction is reversed, the program also reverses the double-angle term, which should not change (lines 386-387);
  - the lengths are not used in this term, although the result is divided by their sum (lines 374-375);
  - the skewness is calculated before the quadrant is corrected, so its sign can be wrong (line 407).
- **Example:** the same data set, with half of the data written in the opposite direction, gave a kurtosis of −1670 instead of 2.96.
- **In the manual:** two screens show a kurtosis of −227.66 (`Circular_measures.doc`) and −36.60 (`Masszahlen_zirkular.doc`). By this formula, it can never be below −4.
- **Solution:** the three causes were corrected. Reversing a measurement does not change the result, and a length of 3 counts as three measurements.

### 21. The mean changes with the order of the data
- **Error:** each measurement is compared only with the sum of the previous ones, and the program does not go back to check the first ones. For scattered data, the same list in another order gives another mean. This applies to directions (0 to 180°) and also to planes and lines.
- **Example:** the directions 020, 030, 080 and 170 give a mean of 029. In the order 080, 170, 020, 030, they give 173.
- **Effect:** none for clustered data. In tests with 30 directions, the order changed the Fabric8 mean in 1% of the data sets with a spread of 20°, and in 36% with a spread of 30°.
- **Solution:** the reversal starts at a direction that does not depend on the order, and repeats until no measurement changes side. The vector sum found is usually the longest possible, but this is not guaranteed for very scattered data.

## Rose diagram

### 14. Azimuth 360
- **Error:** a measurement typed as 360 is not counted in any sector.
- **Solution:** 360 is the same as 0.

### 15. Floating intervals
- **Error:** with an interval of 20° and an increment of 4°, each sector adds up 24°. In the rose from 0 to 360°, the sectors close to north lose data.
- **Solution:** each sector has exactly the chosen width, and the count continues across north.

## Density contours

### 16. Fewer than 100 data
- **Error:** the counting cell grows to hold one measurement on average, but the level of the contours does not follow. With 50 data, the line "1" is 0.5 times an even distribution.
- **Solution:** the density is always calculated in multiples of an even distribution, for any number of data.

### 17. Position of the maximum
- **Error:** the position given is 3° too high in azimuth and 3° too high in inclination. In addition, the centre of the net (vertical) is left out of the search.
- **In the manual:** `Isolinien.doc` gives the maximum at 171/21 for the 100 planes listed in `Plot_data.doc`. The right position is 168/24.
- **Solution:** the position of the point with the highest density itself is given.

### 18. User-defined levels
- **Error:** the program accepts levels with one decimal place, but rounds them to whole numbers for contour lines.
- **Solution:** the levels are used as given.

### 19. Colour steps
- **Error:** in the steps mode of the counting method, the colours always change at 1, 2, 4, 8 and 16 data. The legend shows other values.
- **In the manual:** in `Isolinien.doc`, the last colour should start at 14.4 times an even distribution. Places with 15 of the 99 data (15.2 times) still have the previous colour. In a screen of Fabric7 (`Contour_lines.doc`), the colours follow the legend.
- **Solution:** the colours and the legend use the same levels.

### 20. Points missed in the count
- **Error:** the search for grid points inside the counting cell sometimes misses a point at its rim: 7 in about 106,000 points tested. The effect on the plot is negligible. In 2 of 600 data sets tested, it changed the position of the maximum, or its value by one measurement.
- **Solution:** the distance to every measurement is calculated at every point.

## Significance test

### 22. Limits in the wrong position
- **Error:** the 90, 95 and 99% curves are an image, stretched over axes that do not match it. The left edge of the image, which corresponds to about 5 data, is drawn close to 1. The limits are therefore too low.
- **Effect:** random data often look significant. In simulations with 20 to 100 data, about half of the random data sets were above the 95% curve, instead of 5%.

| Number of data | 95% limit of λ3/λ1 in Fabric8 | Simulated |
|---|---|---|
| 10 | 2.85 | 6.75 |
| 20 | 2.05 | 3.39 |
| 50 | 1.57 | 2.08 |
| 100 | 1.37 | 1.67 |

- **In the manual:** the curves of `Test_of_Significance.doc` are in the same wrong place: the 95% limit is at 2.88 for 10 data and at 1.57 for 50.
- **Solution:** the limits were calculated by simulation, the method of Woodcock and Naylor (1983), and are drawn on the same axes as the data.

## Clusters (Clodat)

### 23. Ignored data
- **Error:** a measurement only enters the calculation if the sum of the three components of its vector is below 1.01. This leaves out lines that plunge less than about 13° to the northeast, and nearly vertical planes that dip southwest. They are still counted in *n*. The reason for this condition is not known.
- **Effect:** the results of a cluster depend on its direction. With 30 joints around 225/85 (`data/joints.csv`), only 8 were used and the group had no results.
- **Solution:** all the data are used.

### 24. Wrong groups put together
- **Error:** groups that are not separated are put together to calculate their common statistics. If a cluster was rejected before them, the numbers are shifted, and the program reads the data of another cluster.
- **Effect:** in 1,500 simulated data sets, 223 had groups put together, and 82 of these had a wrong number.
- **Solution:** each group keeps its own data.

### 25. Two or more sets of groups put together
- **Error:** the number of data is not reset, so the second set also counts the data of the first. In addition, the list of groups is cleared each time, and only the last set is shown.
- **Solution:** each set is calculated separately, and all are shown.

### 26. Group without results
- **Error:** when the spherical aperture cannot be calculated (*k* below about 2), the program leaves the routine, but the group is still counted. It has a number and no results. In the tests, this practically only happened because of error 23.
- **Solution:** scattered clusters are rejected, and girdles are always shown.

### 27. Rounded distances
- **Error:** the distance between two measurements and the limit to link them are rounded to three decimal places. This makes the limit larger than the chosen one, mainly with many data.
- **Effect:** in 400 simulated data sets with whole degrees, 3% of the data, on average, entered or left a cluster, and the number of clusters changed in 27% of the sets. For the chosen multiple 2:

| Number of data | Correct limit | Fabric8 limit |
|---|---|---|
| 50 | 16.2° | 16.4° |
| 500 | 5.1° | 5.7° |
| 5000 | 1.6° | 2.6° |

- **In the manual:** `Clodat-E.doc` shows 79 data in clusters for the multiple 10. The same data give 79 with rounding and 77 without it. The data are the 99 planes of `DEMO.PLA`, listed in `Daten_plotten.doc` of the `Kopie` folder.
- **Solution:** the angles are compared without rounding.

## Eigenvalue diagrams

### 28. Smallest eigenvalue equal to 0
- **Error:** the eigenvalues are given with three decimal places. In a very strong fabric, λ1 can be rounded to 0, and ln(λ3/λ1) has a division by zero.
- **Solution:** the diagrams use the data directly. If a typed eigenvalue is 0, a message asks for more decimal places.

## Faults

### 29. Stress ratio by iteration
- **Error:** the planes are already converted to poles, but the formula converts them again. The angles of the striations above 90° are also folded, and the side to which the striation is inclined is lost.
- **Effect:** with perfect simulated striations, in 45 data sets:

| True R | R of Fabric8 | Mean deviation of Fabric8 | R of pyfabric |
|---|---|---|---|
| 0.20 | 0.12 to 0.30 | 4° to 7° | 0.20 |
| 0.50 | 0.34 to 0.75 | 8° to 19° | 0.50 |
| 0.80 | 0.55 to 1.00 | 11° to 20° | 0.80 |

- **Solution:** the angle between the measured and the theoretical striation is calculated with vectors.

### 30. Direct stress ratio
- **Error:** the formula needs the pole of the plane, but receives the dip line. In the Mohr diagram, the normal stress also uses the σ3 direction where it should use σ1.
- **Effect:** in the same data sets, only 8% of the faults had a ratio within 0.05 of the true one. The mean for R = 0.80 went from 0.11 to 0.73. pyfabric gives 0.78 to 0.81.
- **Solution:** the ratio and the stresses are calculated with vectors, from the pole.

### 31. Angle of the striation in the plane
- **Error:** the angle between the strike and the striation depends on comparing two azimuths, which only works for some directions. It also changes in steps of 2°.
- **Effect:** in 44% of the simulated faults, the angle was more than 10° wrong. It affects the direct method and the first estimate of the eigenvalue method.
- **Solution:** the same as number 30.

### 32. Exchange of eigenvalues
- **Error:** from R = 0 to R = 1, the two largest eigenvalues exchange places. Fabric8 decides where by the values: when λ2 decreases, or when the first estimate of R is 0.5 or more. This does not always match the real exchange.
- **Effect:** with perfect striations and the correct first estimate, 15% of 1,080 data sets had an error above 0.05 in R.
- **Solution:** each eigenvalue is identified by the direction of its axis, closer to σ1 or to σ3. The step of the theoretical curve closest to the measured point is used, because the curve can turn back near R = 0 and R = 1. The interpolation inside the step is the one of Fabric8.

### 33. Theoretical lines of the Hoeppener diagram
- **Error:** the last rotation uses the angle to σ3 without its sense, so it can turn to the wrong side.
- **Effect:** the lines can be about 25° wrong. This happened with σ1 060/00 and σ3 000/90, and with σ3 300/00, but not with 120/00, which is the same axis. These lines are used to choose the data to remove, so good data could be left out.
- **Solution:** the lines are calculated directly from the stress axes.

### 34. Correction of the striation
- **Error:** the striation is moved to the nearest direction in the plane. If it starts to plunge to the other side, the sign stays the same, and the movement is reversed.
- **Effect:** only in almost horizontal striations; 1% of the simulated data. For the plane 070/37 and the striation 165/−2, the result is 342/−1, the opposite movement.
- **Solution:** the sense changes with the side, and the movement is kept.

### 35. Contours of the dihedra
- **Error:** the levels are spread between the minimum and the maximum, but the legend shows 20, 40, 60, 80 and 95%.
- **Effect:** with 40 faults, the lines are at about 2, 27, 51, 75 and 99%.
- **In the manual:** `Palaeo-Stress.doc` has a "95%" line, but at most 102 of the 118 faults agree, which is 86%.
- **Solution:** each colour starts at the percentage of the faults shown in the legend.

### 36. Rotation of the striations of normal faults
- **Error:** the negative sign shows a normal fault, but the rotation reads it as a line that points up. The iteration and the eigenvalue method therefore rotate another line.
- **Solution:** the sense is separate from the orientation of the striation.

### 37. Sense of the theoretical striation
- **Error:** the sense depends on whether the pole is more or less than 90° from σ1. If σ1 is in the fault plane, the angle is exactly 90°, and the sense can be reversed.
- **Effect:** 6 of 1,408 simulated planes. The direction of the striation is right.
- **Solution:** the sense comes from the shear stress.

### 38. Hoeppener arrow for horizontal striations
- **Error:** the side of the arrow is chosen by the end closer to the centre. For a horizontal striation, both ends are at the same distance, and the rounding to pixels decides.
- **Solution:** the arrow follows the movement of the hanging wall.

### 39. Mohr diagram with zero
- **Error:** there is a division by zero if the angle or the largest stress is 0. If the largest stress is negative, the scale is reversed.
- **Solution:** every angle and stress is accepted.

### 40. Negative R in the direct method
- **Error:** if the formula gives a negative R, no value from 0 to 1 explains the striation. Fabric8 drops the sign and uses the value in the mean. In another routine with the same formula (`FormFak.pas:152`), negative values are left out.
- **Effect:** none with perfect striations. With errors of 8° in the striations, the routine would wrongly use 25% of the faults if R = 0.1, and 4% if R = 0.5. The mean changes little, up to 0.01. These numbers isolate this error, without numbers 30 and 31.
- **Solution:** these faults are left out of the mean, and the result tells how many were used.

### 42. σ1 and σ3 marked with the mouse
- **Error:** in the dihedra and in the Hoeppener diagram, the click is measured from the middle of the picture, but the centre of the net is 18 pixels below it. Besides, the plunge is always calculated for the Lambert projection, even if the Hoeppener diagram uses another one.
- **Effect:** the axes are 4.8° away from the clicked point on average, and up to 7°. A click on the centre gives 180/85 instead of a vertical axis. The error passes on to everything calculated from these axes.
- **In the manual:** in `Palaeo-Stress.doc`, σ1 and σ3 are drawn at 166/24 and 260/10, but the program reads 167/19 and 256/8. The code gives exactly these values.
- **Solution:** σ1 and σ3 are calculated or typed. The click, planned for Sprint 10, will use the centre and the projection of the net.

## Folds

### 45. Length of the isogon instead of the thickness
- **Error:** the thickness of the t'α/α method is the distance between the two tangents, perpendicular to the layer. When the points are taken from a picture, Fabric8 measures the straight line between the two tangent points, which is the length of the isogon. They are only equal in parallel folds. The texts of Fabric8 disagree with each other: the manual describes the distance between the tangents, and the help, the length of the isogon.
- **Effect:** in a similar fold, all isogons have the same length, and the ratio is always 1. The plot shows a **parallel** fold instead of a similar one. Typed thicknesses are not affected.
- **In the manual:** in `Talpha-E.doc`, the isogon at 70° has a ratio of 0.758. On the picture, its length gives 0.75, and the thickness gives 0.66.
- **Solution:** the perpendicular distance is used. The lengths are also available, with another name.

### 46. Thicknesses of the previous fold
- **Error:** the list of isogons is not cleared for a new fold. If it has fewer isogons than the previous one, the remaining values are those of the previous fold. The plot of the same session leaves them out, but they are saved, and appear when the file is opened.
- **Solution:** each fold has its own values.

### 47. Direction of the vergence
- **Error:** the label on the screen says that vergence to the right is positive. The hint of the same field says that left is positive, and the calculation follows the hint. With a fold leaning to the right and a positive value, the fold is sheared to the wrong side, and leans twice as much.
- **Example:** for the points 144,120, 276,208 and 387,240 (a sine curve leaning 20° to the right), +20 gives b1 = 0.74, and −20 gives the right value, 1.26.
- **Solution:** positive is to the right, as on the label, and the shear follows it.

### 48. Isogons every 5°
- **Error:** the first item of the list of angles, 5°, is never read. Without another item selected, there is no value, and the conversion fails.
- **Solution:** any interval is accepted.

## Strain

### 49. Rf/φ: the mean direction of the long axes is wrong in some cases
- **Error:** when the mean is between −45° and −90°, its sign is changed.
- **Effect:** six objects with angles between −50° and −70° have a mean of +60° instead of −60°.
- **Solution:** the angle is calculated in the right quadrant.

### 50. Rf/φ: with a steep mean, the line and the symmetry are wrong
- **Error:** if the mean is steeper than 45°, its line is drawn 90° away, and the objects are counted above and below this wrong line. Besides, angles on the two sides of the vertical (89° and −89°) are treated as distant.
- **Effect:** in 50 simulated samples with a mean of 60°, the symmetry index was below 0.3 on average; the right value is close to 0.9.
- **Solution:** the objects are counted by their angle to the mean.

### 51. Rf/φ: objects counted out of place
- **Error:** to count the objects on each side of the means, their positions are calculated 5 pixels to the left and 10 pixels above the place where they are drawn.
- **Effect:** objects close to the means go to the wrong side, and the symmetry index is lower.
- **In the manual:** the count in `Rf-Phi-Method(engl).doc` is right (symmetry 0.97, as in pyfabric). For the same objects, the current code gives 0.81. An older copy of the code (`Kopie` folder) does not have this error, so it came in a later change.
- **Solution:** the original values are compared, not the pixels.

### 52. Rf/φ: classes of χ² out of place
- **Error:** the number of the class is rounded instead of cut. The first class has half of the width, and part of the last one is left out.
- **Effect:** the strain ratio is too low, mainly with fewer than 50 objects: 3.4 on average for a strain of 4.0 and 30 objects.
- **Solution:** all classes have the same width.

### 53. Fry: the calculated ellipse shows the shape of the picture
- **Error:** the ellipse is calculated from the mean distance between all pairs of objects in each direction. This depends on the outline of the picture, and not on the strain.
- **Effect:** unstrained points in a picture of 600 × 300 give R close to 2; a strain of 2 in a square picture gives about 1.2. The ellipse drawn with the four clicks does not have this problem.
- **In the manual:** `Fry-Method(english).doc` shows R = 1.39 and −20° for the calculated ellipse, and up to 1.62 and −39° for the one drawn by hand. In simulations with a picture of the same size, points without strain gave 1.4 to 1.5. This agrees with the error but does not prove it.
- **Solution:** the calculated ellipse is not included. The ellipse is compared by eye with the empty area, as in the paper of Fry.

### 54. Fry: the angle of the calculated ellipse has the opposite sign
- **Error:** the vertical coordinate of a picture grows downwards, and the sign is not changed.
- **Effect:** points in an area elongated at +30° give −29°. The curve of the ellipse drawn by hand, in the same plot, has the right sign, and the two cannot be compared.
- **Solution:** the calculated ellipse is not included (error 53).

### 55. Fry: the radius of polygons is too long
- **Error:** the radius should be the shortest distance from the centre to the edge, but only the corners are measured, and the last corner is left out.
- **Effect:** for a square with sides of 100, it gives 70.7 instead of 50.
- **Solution:** the distance to the sides is calculated.

### 56. Rf/φ: no limit of symmetry for some numbers of objects
- **Error:** with exactly 28, 29, 47, 80 or 150 objects, or a harmonic mean of exactly 2, 3, 4 or 5, no class is chosen, and the limit is read from outside the row of the table.
- **Effect:** the result of the symmetry test has no meaning.
- **Solution:** these values belong to the class below.

### 57. Rf/φ: angles from a picture are clockwise
- **Error:** the angle is calculated without considering that the vertical coordinate grows downwards. In the Fry and projection methods, angles are counterclockwise.
- **Effect:** a long axis that rises to the right by 30° is shown as 150° and drawn at −30°.
- **In the manual:** in `Rf-Phi-Methode.doc`, almost all the 37 ellipses rise to the right, between 6° and 48°. The list shows angles such as 141, 158 and 172, and the mean is −22° instead of +22°.
- **Solution:** all angles are counterclockwise.

### 58. Fry: horizontal ellipse causes an error
- **Error:** to move an axis of the ellipse, the angle is divided by its own absolute value. With 0°, this is a division by zero. The same happens if the two clicks of the long axis are on the same vertical line (line 1091).
- **Effect:** error message.
- **Solution:** the ellipse is drawn from its ratio, angle and size.

### 59. Hsü: the amount of strain is inverted
- **Error:** the formula of εs has the root in the denominator, and uses e1 − e3 twice instead of e1 − e2.
- **Effect:** the least strained ellipsoid is the farthest from the origin. In the picture of the manual (`Flinn-Hsu-E.doc`, Fig. 6), the ellipsoid 120/100/100 is at the edge of the diagram, at 1.32; the correct value is 0.15.
- **Solution:** εs = √[((e1 − e2)² + (e2 − e3)² + (e3 − e1)²) / 3], with natural strains. It is the formula of Nádai, also used by [structr](https://tobiste.github.io/structr/reference/hsu_plot.html).

### 60. Shear box: flattening is too strong
- **Error:** the bottom of the new picture is calculated from the new height, and not from the bottom of the box.
- **Effect:** in the picture of the manual (`Shear_box.doc`, Fig. 7), a flattening to 70% gives 45% of the height, with the width of 70%, so the area changes. Below about 50% the height is negative, and the picture would be upside down.
- **Solution:** the height is the percentage given, and the area does not change.

### 61. Hsü: the points do not follow the grid
- **Error:** the lines of ν are evenly spaced, but the points use 2/3 · arctan ν.
- **Effect:** points up to 2.7° away from their value on the grid. With ν = 0.45, the point is at 0.54.
- **Solution:** the points follow the grid, as in structr.

### 62. Flinn and Hsü: a sphere causes an error
- **Error:** there is no test for equal axes (X = Y = Z), and the difference between them is a divisor. In the Flinn diagram with linear scale, this happens if all the ellipsoids are spheres.
- **Effect:** error message.
- **Solution:** εs is 0, the point is at the origin, and ν and k are shown as `nan` (no value).

### 63. Flinn and Hsü: long axes can be too large for the calculation
- **Error:** the three axes are multiplied as whole numbers. Above about 1290 for each axis, the product does not fit in 32 bits. It depends on how the program was compiled.
- **Effect:** wrong elongations or an error message.
- **Solution:** decimal numbers, without this limit.

### 64. Wellman: the centre of the ellipse is out of place
- **Error:** the centre is halfway between the extreme points. The construction defines it as the middle of the reference line. The points on the opposite side are drawn from this wrong centre.
- **Effect:** in simulations with a strain of 2 at 30° to the reference line, the centre was typically 20% of the half-line out of place with 5 objects, and 6% with 10.
- **Solution:** the centre is the middle of the reference line.

### 65. Wellman: the first ellipse can have R below 1
- **Error:** the height of the group of points is always taken as the long axis.
- **Effect:** if the points form a group wider than high, R is below 1 until the user changes the ellipse.
- **Solution:** R below 1 is not accepted.

### 66. Wellman: horizontal ellipse causes an error
- **Error:** the same as error 58: the angle is divided by its own absolute value to move an axis.
- **Effect:** error message with 0°.
- **Solution:** the ellipse is drawn from its ratio and angle.

### 67. Talbot: missing brackets in the formula for extension
- **Error:** the length of one axis is calculated with `t1*ll/(ll-1)+t1*ll` instead of `t1*ll/(ll-1+t1*ll)`. The line below it, for the other axis, is right.
- **Effect:** both ratios are wrong. With X/Y = 3 and Y/Z = 1.5, the result is 4.5 and 1.3.
- **In the manual:** `Talbot-Methode.doc` shows 7.7 and 2.2 for a cone of 24° and 22°. The code gives exactly this; the right values are 15.6 and 1.1. A picture of an older version (`Kopie` folder) shows 4.8 and 1.6 for 42° and 25°, which is right, so the error came in a later change.
- **Solution:** the right formula. It recovers known strains exactly.

### 68. Talbot: the angles for shortening are measured from the wrong axis
- **Error:** with the shortened veins in the middle, the angles are measured from Z, but the formula needs them from X and from Y, as in the help.
- **Effect:** both ratios are wrong. With X/Y = 1.5 and Y/Z = 3, the result is 1.2 and 1.65.
- **Solution:** the angles from Z are used with the formula that corresponds to them.

### 69. Talbot: stretched veins replace shortened ones
- **Error:** a `begin` is missing after the test for shortened veins. Each stretched vein is written over the last shortened one.
- **Effect:** the axes are calculated from the wrong veins if the two types are mixed in the list. In 300 simulations with 60 veins, Z was typically (median) more than 30° away. If all the shortened veins come last, there is no effect.
- **Solution:** only the veins of the chosen type are used.

### 70. Talbot: two axes with exchanged names
- **Error:** the axis with the smallest eigenvalue is always called Y. For extension it is Z, and for shortening it is X, because the veins spread more towards Y. The ratios do not depend on the names.
- **Effect:** the plot shows Y in the place of Z (extension) or of X (shortening).
- **In the manual:** in a picture of the older version (`Kopie` folder), the axis with the middle eigenvalue, 137/03, is Y, which is right. In `Talbot_Method.doc`, Y is the one with the smallest.
- **Solution:** Y has the middle eigenvalue. If the ends of the cone are given as lines, Y is on the side of the long end.

### 71. Mohr diagram for strain: wrong vertical scale
- **Error:** the numbers of the vertical axis are calculated from the shear of the chosen line, but they are drawn as fractions of the radius of the circle.
- **Effect:** the scale is only right for a line at 45°. The values in the list on the right are correct.
- **In the manual:** `Mohr´s_Circle.doc` shows −0.48 at the edge of the circle, where the right value is −0.67.
- **Solution:** the scale does not depend on the angle.

### 72. Talbot: azimuth 0 is always shortening
- **Error:** when typing the data, a negative azimuth means shortening, and the test for extension is "greater than 0".
- **Effect:** a stretched vein with azimuth 0 is taken as shortened. With 360 it is right.
- **Solution:** the type of the vein has its own column.

### 73. Talbot: typed azimuths are not converted
- **Error:** in gon, the azimuth of a stretched vein is not converted, although its plunge is. With strike and side (Brunton), the list shows the converted azimuth, but the typed one is used.
- **Effect:** wrong directions. A stretched vein typed as 100/50 gon is used as 100/45, and not 090/45.
- **Solution:** the same conversion is used in every case.

### 74. Mohr diagram for strain: angle of 0 causes an error
- **Error:** the same as error 39: the angle is divided by its own absolute value to number the axis.
- **Effect:** error message with 0°.
- **Solution:** the scale does not depend on the angle.

### 75. Theoretical striations: the list loses the minus sign
- **Error:** the plunge is cut to its last two characters, so −44 becomes 44. Plunges with one digit, such as −5, keep the sign.
- **Effect:** in Fabric8 the minus sign means a normal fault, so normal faults look like reverse ones in the list. The saved file keeps the sign.
- **In the manual:** `Reconstruction.doc` and `Rekonstruktion.doc` show 16 positive values in 18, such as 238/44, and only −2 and −5 as negative. The code calculates −44.
- **Solution:** the sense is written next to each striation.

### 76. Map: longitudes drawn as long as latitudes
- **Error:** 1 minute of longitude has the same length as 1 minute of latitude. On the ground it is shorter, by the cosine of the latitude.
- **Effect:** the map is stretched from east to west: 1.09 times at 23° and 1.47 times at 47°. The symbols keep their angles, so they do not agree with the map: at 47°, two places aligned at 045 appear at 056. Gauss-Krüger and UTM are not affected.
- **Solution:** the map has the right proportion at its middle latitude.

### 77. Map: small areas and single stations fall outside
- **Error:** the margins are rounded to whole minutes (or metres), and the extra space of 20% is rounded too.
- **Effect:** with one station, or with stations less than about 1 minute apart (1.8 km), the map can have no width, and the symbols fall outside. A map of 1 degree is right.
- **Solution:** the margins are not rounded, and there is a minimum size.

### 78. Map: planes and lines exchanged after cutting the map
- **Error:** when stations are left out, coordinates and angles move up in the list, but the type (plane or line) does not. The names of diagrams do not move either.
- **Effect:** in files with planes and lines, some planes can be drawn as lines, and the opposite. Files with only one type are not affected.
- **Solution:** the margins only hide the stations; the data do not change.

### 79. Map: PNG and pasted pictures do not fit the margins
- **Error:** a PNG picture is stretched to a square of 660 × 660, and not to the size of the map. A pasted picture is not stretched at all. The other formats are right. The older copy of the code does not open PNG files.
- **Effect:** unless the map is square, the symbols are out of place on the picture.
- **Solution:** pictures of all formats fit the margins given.

### 80. Map: margins in metres never move inwards
- **Error:** the choice between inwards and outwards is used only with latitude and longitude.
- **Effect:** in Gauss-Krüger and UTM, moving a margin inwards makes the map larger.
- **Solution:** the margins are given directly.

### 81. Clicks on a map: wrong scale if the picture comes from a file
- **Error:** the picture is drawn in a space of 760 × 526, but the coordinates are calculated for 660 × 660. The older copy of the code does not have the numbers 760 and 526 in this place.
- **Effect:** at the lower right corner of a picture of 4 × 3 minutes, the distances from the upper left corner are 15% too long. With a square picture, they are 20% too short.
- **Solution:** the coordinates are calculated from two corners of the map on the picture itself, so its size on the screen does not matter.

### 82. Clicks on a map: pasted pictures are out of place
- **Error:** a pasted picture is centred, but the calculation assumes that it starts in the upper left corner.
- **Effect:** wrong coordinates unless the picture is square. If the picture is cut on the screen, it moves to the corner and this error does not happen.
- **Solution:** the same as for error 81.

### 83. Clicks on the back side of a map: wrong mirror
- **Error:** the click is mirrored with the width in minutes or metres, and not in pixels. The older copy of the code does the same.
- **Effect:** wrong longitudes in the option "back side".
- **Solution:** on a mirrored picture, the northwest corner is given on the right, and the same calculation is used.

### 84. Excel: wrong seconds in coordinates
- **Error:** the decimals are taken from the wrong place: the digit after the point is replaced by the digit before it.
- **Effect:** 12.5" is read as 12.2", an error of up to 0.9" (28 m). Seconds without decimals, or with two of them, cause an error message.
- **Solution:** the seconds are read as they were written.

### 85. Map from Excel: gon and Brunton are ignored
- **Error:** the screen lets the user choose gon and the Brunton compass, but the angles from Excel are never converted.
- **Effect:** wrong directions and dips, without a warning.
- **Solution:** the same conversions are used for every kind of input.

### 86. Rose diagram from a picture: north that points down
- **Error:** the picture is turned with the arctangent of two differences, which does not tell which end is the north.
- **Effect:** if the north of the picture points down, it stays upside down, and the directions with a sense are off by 180°. If the north is horizontal, there is a division by zero.
- **Solution:** the start and the tip of the north arrow are given, and the angle is calculated in the right quadrant.

### 87. Clicks on photos: division by zero
- **Error:** the angle between two clicks is calculated with a division, without a test for zero.
- **Effect:** error message if the long axis in the Fry diagram or the line between the inflection points is vertical, if the reference line of the Wellman method is vertical, or if the line between the hinges is horizontal.
- **Solution:** one function turns the points of a picture, and accepts every angle.

### 88. Conversion to strike: east and west
- **Error:** when a dip direction or a trend is typed to be converted to strike notation, 090 becomes 089 and 270 becomes 269. The changed value is also the one that is kept. The screen only has N or S for the side of the dip, and neither fits a plane that dips exactly east or west.
- **Effect:** 1° of difference, only for these two directions.
- **Solution:** nothing is changed. The strike notation also accepts E and W: `090/30` is `N-S/30E`.

### 89. Rf/φ files: changed and missing data
- **Error:** when a file is opened, φ = 90 becomes 89 and φ = 180 becomes 179. Objects with a ratio below 1 are left out without a warning.
- **Effect:** 1° of difference in these angles. If the axes were exchanged in some rows, the result uses fewer objects and the user does not know.
- **Solution:** the angles are kept, and a ratio below 1 gives an error message.

### 90. Rf/φ: symmetry equal to the limit
- **Error:** the data are called asymmetrical if the symmetry index is lower than the limit or equal to it. In Lisle (1985), the source of the table, only lower values are rejected.
- **Effect:** symmetrical data are rejected more often. In simulations with a strain of 2, at the 5% level: 6% instead of 2% with 20 objects, and 10% instead of 7% with 100 or 200.
- **Solution:** a value equal to the limit is symmetrical.

### 91. Rf/φ: degrees of freedom
- **Error:** the screen shows 8 degrees of freedom for 10 classes, and 2 for 4 classes. The critical values of Lisle (1985, table 4.3) are those of 7 degrees for 10 classes: the number of classes minus 3.
- **Effect:** the fit seems a little better than it is. The strain ratio does not change.
- **Solution:** 7 and 1. Lisle does not use 4 classes: the value of 1 follows from the same rule. In simulations, the mean of χ² was 1.1 for 4 classes and 6 for 10.

## Changed procedures

What pyfabric does differently, and why, is in [this list](changed_procedures.en-US.md). The checks planned for the original program are in [another one](windows_checks.en-US.md).

## Errors in the Fabric8 help

The code is right in these cases:

- **Kurtosis:** the formula in the help has `(1 − R̄)` where it should have `R̄⁴`. The form in the code appears in publications on circular statistics.
- **Clodat:** the manual asks for at least 4 measurements in a cluster and compares only the apertures. The code asks for 5, and uses the cone of confidence plus the aperture. pyfabric follows the code.
- **Concentration parameter:** the help shows `2 ≥ k ≥ ∞`; the signs are reversed.
- **Stress ratio:** an old help file says that R = 0.5 if σ2 = (σ1 − σ3)/2. The correct value is (σ1 + σ3)/2, as in the newer help.

## Tests

The errors marked "Run" are checked in [`tests/test_against_fabric8.py`](../tests/test_against_fabric8.py), [`tests/test_clusters.py`](../tests/test_clusters.py), [`tests/test_ellipsoid_shear.py`](../tests/test_ellipsoid_shear.py), [`tests/test_faults.py`](../tests/test_faults.py), [`tests/test_folds.py`](../tests/test_folds.py), [`tests/test_manual_pictures.py`](../tests/test_manual_pictures.py), [`tests/test_maps.py`](../tests/test_maps.py), [`tests/test_pictures.py`](../tests/test_pictures.py), [`tests/test_strain.py`](../tests/test_strain.py), [`tests/test_records.py`](../tests/test_records.py), [`tests/test_talbot.py`](../tests/test_talbot.py) and [`tests/test_statistics_against_fabric8.py`](../tests/test_statistics_against_fabric8.py), except number 36, which was checked separately.
