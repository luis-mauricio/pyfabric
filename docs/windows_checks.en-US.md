[Português](windows_checks.pt-BR.md)

# Checks to run in the original program

List of what is worth testing in `Fabric8.exe`, on Windows, at the end of the project. Nothing here has been run in the original program yet. The "expected" values come from routines transcribed to Python, or from reading the code.

Errors 13, 17, 19, 22, 27, 35, 42, 45, 57, 59, 60, 67, 70, 71 and 75 already appear in pictures of the original program, in its manuals. If time is short, leave them for last. Errors 19, 51, 60, 67, 68 and 70 depend on the version: an older one did not have them.

**Before starting**

1. Write down the version shown by the program. The `.exe` may be different from the source code.
2. Use whole degrees: Fabric8 does not accept decimals in angles.
3. For each check, save a screenshot and the numbers.

## Possible errors

| Priority | Check | What to do | Expected in Fabric8 | PyFabric | Error |
|---|---|---|---|---|---|
| High | Opening files | Save and reopen planes with dips 0 and 90 and azimuth 0 | 0 becomes 1, 90 becomes 89 | The same values | 1 |
| High | Conversion of strike | Convert a file with strikes above 180 | The plane dips to the opposite side | The same side as when typed | 3 |
| High | Symmetry plane | Planes 090/50 and 270/50 | Horizontal plane | Vertical plane, 090/90 | 6 |
| High | Mean of gentle planes | 056/05, 050/08, 062/04 and 056/06 | 000/06 | 055/06 | 7 |
| High | Order of the data | Directions 020, 030, 080, 170; then 080, 170, 020, 030 | 029, then 173 | 029 in both | 21 |
| High | Lineaments with length | 002, 178, 005 and 176, all with length 1 | Mean 090 | Mean 000 | 11 |
| High | Significance test | `data/joints.csv`, in whole degrees; photograph the diagram | Position of the curves: 95% limit near 1.57 for 50 data | Near 2.08 | 22 |
| High | Clodat | `data/joints.csv`, in whole degrees, density 2 | The group of 30 planes near 225/86 has no results | Mean 225/86, *k* = 96 | 23, 26 |
| High | R by iteration | The 12 faults below, σ1 000/90, σ3 120/00 | R = 0.92, mean deviation 15.6° | R = 0.80, 0.2° | 29, 36 |
| High | Direct R | The same faults | Uses only 3 faults; mean R 0.83 | R = 0.80 | 30, 31 |
| High | R by eigenvalues | The same faults | R = 1.00 | R = 0.80 | 32 |
| High | Theoretical lines of the Hoeppener diagram | σ1 030/00 and R = 0.4, with σ3 120/00 and then 300/00 (the same axis) | Two different patterns | The same pattern | 33 |
| High | σ1 with the mouse | Dihedra with any faults: click on the centre of the net and choose σ1 | 180/85, or close to it | A vertical axis is 000/90 | 42 |
| High | Thickness from a picture | Open [this similar fold](windows_checks_similar_fold.png). Click on the two hinge points (0°) and then on the two ends of each line | Ratios close to 1.00 at every dip | 0.98 at 10°, 0.87 at 30° and 0.64 at 50° | 45 |
| High | Vergence | Fourier, typed: vergence 20, points 144,120, 276,208 and 387,240. Repeat with −20 | b1 = 0.74 with +20 and 1.26 with −20 | 1.26 with 20, and 0.74 with −20 | 47 |
| High | Fry: calculated ellipse | `data/centres.csv`, conventional method: draw any ellipse with the four clicks and read the calculated one | R = 1.5 | Not included. The strain is 2.0 | 53 |
| High | Rf/φ: strain ratio and symmetry | The first 40 objects of `data/ellipses.csv`, angles in whole degrees, 5% | Rs = 1.7, symmetry 0.60 | Rs = 2.2, symmetry 0.80 | 51, 52 |
| High | Rf/φ: mean direction | Rf 2.0, 2.4, 1.8, 2.2, 3.0 and 2.6, with φ −50, −55, −60, −65, −70 and −58 | Mean 60, line drawn at −30, symmetry 0.00 | Mean −60, symmetry 0.67 | 49, 50 |
| High | Wellman: centre and first ellipse | Text file `test.wel`: any first line, and then 520,279, 504,213, 393,224, 354,245 and 320,271, one point in each line. Open the option to rotate the ellipse and press OK without turning it | Centre at 420,246 and R = 0.33 | The points are on an ellipse with centre 400,300, R = 2 and 30° | 64, 65 |
| High | Talbot: ratios, extension | Any file of veins with the stretched ones in the middle. Choose "Extension" and click on the ends of the ellipse. Note the points clicked | For a cone of 24° and 22°, 7.7 and 2.2, as in the manual | 15.6 and 1.1 | 67 |
| High | Talbot: ratios, shortening | Shortened veins in the middle; choose "Shortening" and click at about 74° and 69° from Z | 1.2 and 1.65 | 1.5 and 3.0 | 68 |
| High | Talbot: axes with mixed veins | Shortened veins 000/80, 090/80, 180/80 and 270/80, each one followed by the stretched vein 045/05. Choose "Shortening" | One axis at 045/05, the stretched vein | Z at 000/90 | 69 |
| Medium | Correction of the striation | Type the fault 070/37, striation 165/−2 | 342/−1 | 342/+2, the same movement | 34 |
| Medium | Legend of the dihedra | The 12 faults below | The "20%" line is where 1 of the 12 faults agrees | At 20% of the faults | 35 |
| Medium | Mohr diagram | σ1 100, σ2 20, angle 0 | Error message or program closes | σn 100, τ 0 | 39 |
| Medium | Horizontal striation in the Hoeppener diagram | Fault 090/90, striations 000/0 and 180/0 | The arrow does not change side as it should | Opposite arrows | 38 |
| Medium | Rose diagram | Measurements at 360; then floating intervals of 20° with a step of 4° | 360 is not counted; sectors of 24° | 360 is the same as 0; sectors of 20° | 14, 15 |
| Medium | Position of the density maximum | `data/foliation.csv`, in whole degrees | 3° more in azimuth and in inclination than the darkest point | The darkest point | 17 |
| Medium | Rotation of a nearly vertical line | Line 180/68, 20° around 090/00 (the sense of the rotation matters) | 180/90 | 180/88 | 41 |
| Medium | Directions with a sense | 080, 085, 090, 095, 100 and 270, without length, range 0 to 360° | Preferred orientation 98% | 66%, with `polar=True` | 12 |
| Medium | Skewness and kurtosis | 060, 242, 065, 250, 071, 256 and 090, range 0 to 180°. Calculate the statistics **before** drawing the rose diagram, which changes the data | Skewness −19.7 and kurtosis −4618 | −2.61 and −0.10 | 13 |
| Medium | Clodat: data of another group | [Data 24](windows_checks_clodat_24.csv), lines, density 8 | Groups 1 and 2 pooled: 41 data, *k* = 3.5 | Groups 1, 2 and 3 pooled: 41 data, *k* = 16.7 | 24, 27 |
| Medium | Clodat: two pools | [Data 25](windows_checks_clodat_25.csv), lines, density 5 | Only the last pool is shown, with 77 data, *k* = 3.0 | Two pools, with 23 and 45 data | 25, 27 |
| Medium | Clodat: rounding | [Data 27](windows_checks_clodat_27.csv), lines, density 8 | Two groups, with 10 and 8 data | One group with 10 and a rejected one with 7 | 27 |
| Medium | Negative direct R | Only the fault 141/78, striation 172/−76, σ1 000/90, σ3 120/00 | R = 0.43 | Message: no R explains the fault | 40, 30 |
| Medium | Pitch in gon | Angles in gon, dip direction: plane 100/50, pitch 50 clockwise | 047/36 | 035/30 | 44 |
| Medium | Thicknesses of another fold | From a picture: one fold with 5 isogons and a new one with 2. Save and open the file | The second fold has 5 thicknesses | It has 2 | 46 |
| Medium | Fry: angle of the calculated ellipse | Click on points that fill an area elongated upwards to the right | Negative angle | Not included | 54 |
| Medium | Rf/φ: angle from a picture | Click on an ellipse that rises to the right by 30° | 150 | 30 | 57 |
| Medium | Fry: horizontal ellipse | Draw an ellipse with φ = 0 and move its long axis | Error message | Accepted | 58 |
| Medium | Hsü: amount of strain | Axes 120/100/100 and 140/120/80 | The first point at the edge, at 1.32, and the second at 0.61. The first value is in a picture of the manual | 0.15 and 0.41 | 59 |
| Medium | Shear box: flattening | Rectangle or picture, flattening to 70% and then to 40% | 45% of the height, as in the manual; then upside down or nothing | 70% and 40% | 60 |
| Medium | Hsü: grid | Axes 140/120/80 | Point at 0.54 between the lines of ν | 0.45 | 61 |
| Medium | Talbot: names of the axes | Stretched veins 000/00, 040/00, 320/00, 000/10 and 180/10. Choose "Extension" | Y at 000/90 and Z at 090/00 | Y at 090/00 and Z at 000/90 | 70 |
| Medium | Mohr for strain: vertical scale | e1 0.2, e2 −0.3, angle −23 | −0.48 at the edge of the circle, as in the manual | −0.67 | 71 |
| Medium | Map: proportion | Geographic coordinates, sector NE. Planes 000/10 at 47°00.000' 007°00.000', and 000/20 at 47°30.000' 007°44.196' | The line between the two symbols is at about 056 | 045, the direction on the ground | 76 |
| Medium | Map: single station | Geographic coordinates, sector NE, plane 120/30 at 50°35.234' 007°40.534' | The symbol is not on the map | The symbol in the middle | 77 |
| Medium | Map: cut an area | Type a plane, a line and a plane, from west to east, and cut the map without the first one | The line is drawn as a plane, and the plane as a line | No change of type | 78 |
| Medium | Clicks on a map | Open a square picture from a file, with margins of 4 × 4 minutes, and click on its lower right corner | About 3.2 minutes from the upper left corner | 4 minutes | 81 |
| Medium | Map from Excel: seconds | Coordinates as dd°mm'ss.s'', with 12.5 seconds | 12.2 seconds (0.203 minutes) | 12.5 (0.208 minutes) | 84 |
| Low | File of pairs | Open a file of faults where a plane has a dip of 88 | 85 | 88 | 2 |
| Low | Plane dipping east | Convert the file with 090/30 to strike and back | 270/30 | 090/30 | 4 |
| Low | Click on the edge | Click on the outer circle, in Lambert | Plunge 90 | 0 | 5 |
| Low | Mean close to south | Lines 179/30, 180/30 and 180/31 | 000/30 | 180/30 | 8 |
| Low | Cone of confidence | Lines 120/40 and 148/40, confidence of 99% | Angle of −42° | Not defined | 9 |
| Low | Arc of the girdle | `data/fold.csv`, in whole degrees, equal-angle projection | The arc does not follow the poles | The arc follows the poles | 10 |
| Low | Contours with 50 data | `data/foliation.csv`, in whole degrees, default levels | The line "1" is where the density is 0.5 times an even distribution | Where the density is 1 time an even distribution | 16 |
| Low | Typed levels | Contour lines with the level 2.0 and then 2.4 | The same line | Different lines | 18 |
| Low | Colour bands | Counting method, in bands, with the levels 3, 6, 9, 12 and 15 | The colours change at 1, 2, 4, 8 and 16 data | They change at the levels requested | 19 |
| Low | Eigenvalue of zero | Woodcock diagram with very similar lines, so that λ1 is shown as 0.000 | Error message | Point on the diagram | 28 |
| Low | Sense of the theoretical striation | Plane 120/68, σ1 030/00, σ3 120/00, R = 0.98 | Reverse fault | Normal fault | 37 |
| Low | Angle between planes | 000/10 and 000/15 | 4 | 5 | – |
| Low | Lengths in gon | Excel, directions with length, in gon: 50 with length 5 and 150 with length 15 | Lengths 4 and 14 | 5 and 15 | 43 |
| Low | Isogons every 5° | Isogons on a picture: choose 5 in the list of angles | Error message | Accepted | 48 |
| Low | Rf/φ: limit of symmetry | Any file with exactly 29 objects | A limit without meaning, or an error | 0.3 to 0.6, from the table | 56 |
| Low | Fry: radius of polygons | Polygon file with the square 100,100, 200,100, 200,200 and 100,200 | Radius 70.7 | 50 | 55 |
| Low | Flinn and Hsü: sphere | Axes 100/100/100 | Error message | Point at the origin | 62 |
| Low | Flinn and Hsü: long axes | Axes 1500/1400/1300 | Error message or wrong elongations | 0.07, 0.00 and −0.07 | 63 |
| Low | Wellman: horizontal ellipse | Rotate the ellipse to φ = 0 and move its long axis | Error message | Accepted | 66 |
| Low | Talbot: azimuth 0 | Type a stretched vein 000/20 | Plotted as shortening | Extension | 72 |
| Low | Talbot: gon and Brunton | In gon, type the stretched vein 100/50 | Plotted at 100/45 | 090/45 | 73 |
| Low | Mohr for strain: angle 0 | e1 0.2, e2 −0.3, angle 0 | Error message | Elongation of 20%, no shear | 74 |
| Low | Theoretical striations: sign | σ1 080/35, σ3 180/10, R 0.5, and click on the plane 159/78 | 238/44 in the list, −44 in the saved file | Normal fault | 75 |
| Low | Map: PNG and pasted pictures | A map that is not square, with a PNG picture and then with a pasted one | The picture does not fit the map | It fits | 79 |
| Low | Map: margins in UTM | Move one margin inwards | The map becomes larger | Smaller | 80 |
| Low | Clicks on a pasted map | Paste a picture wider than high, do not cut it, and click on its corners | The latitudes are not those of the margins | The margins | 82 |
| Low | Clicks on the back side | Choose "back side" and click on two points with known longitudes | Wrong longitudes | The known ones | 83 |
| Low | Map from Excel: gon | Choose gon, with a plane 100/50 in the sheet | 100/50 | 090/45 | 85 |
| Low | Rose from a picture: north | A picture turned by 180°, with clicks on the south and north ends | It stays upside down | It is turned | 86 |
| Low | Fry: vertical ellipse | Click on the two ends of the long axis with the same x | Error message | Accepted | 87 |
| Low | Conversion to strike: east | Type the plane 090/30 in the conversion from dip direction to strike | 089/30 and 179/30 N | 090/30 and N-S/30E | 88 |
| Low | Rf/φ: opening a file | Save objects with φ 90 and 180, close the program and open the file | φ 89 and −1 in the list | 90 and 0 (the same as 180) | 89 |
| Low | Rf/φ: symmetry equal to the limit | 20 objects, 5%: ten with Rf 3 and φ 5, five with Rf 2 and φ 10, five with Rf 2 and φ −25 | Symmetry 0.50 (0.50), probably asymmetrical | 0.50, symmetrical | 90 |
| Low | Rf/φ: degrees of freedom | The same 20 objects; calculate χ² | 2 | 1 | 91 |
| Do not test | Point skipped in the count | The effect is rare and negligible in the plot | – | – | 20 |

## What should be the same

| Check | Expected in both |
|---|---|
| Mean of `data/foliation.csv`, in whole degrees | 124/29, R% 96.5, *k* 56.3, cone 3.4°, aperture 10.8° |
| Circles and axes on the stereonet, in the four projections | The same figure |
| Density contours, by both methods | The same maximum and levels, except for errors 16 to 19 |
| Woodcock, Vollmer and R%-G% diagrams | The same positions |
| Dihedra of the 12 faults: maximum and minimum | 12 and 0, with a possible difference of 1 |
| Fourier, typed: vergence 0, points 100,100, 200,200 and 300,300 | b1 = 1.30, b3 = −0.17 and b5 = 0.09 |
| Projection method: one polygon, 100,200, 300,100, 320,140 and 120,240 | R = 4.91, Theta 38° |
| Universal stage: one grain of known orientation | The same conversion; it could only be compared with the code |

## Simulated faults

In [`windows_checks_faults.csv`](windows_checks_faults.csv): normal faults made with σ1 000/90, σ3 120/00 and R = 0.80. The negative sign means normal.

| Plane | Striation |
|---|---|
| 090/47 | 133/−38 |
| 087/70 | 163/−33 |
| 322/66 | 260/−46 |
| 276/85 | 005/−14 |
| 297/73 | 323/−71 |
| 079/78 | 165/−19 |
| 005/78 | 278/−13 |
| 197/59 | 127/−30 |
| 127/59 | 107/−57 |
| 092/57 | 146/−42 |
| 315/68 | 259/−54 |
| 356/42 | 300/−27 |
