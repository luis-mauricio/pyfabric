[Português](changed_procedures.pt-BR.md)

# Procedures changed in PyFabric

Where PyFabric calculates or draws in a different way from Fabric8, what changed and why. The numbers are those of the [error report](fabric8_errors.en-US.md), which has the details. Without a number, the change is a choice, not the correction of an error.

| Procedure | Fabric8 | PyFabric | Why | Error |
|---|---|---|---|---|
| Rounding | Rounds azimuth and dip to whole degrees at each step | Rounds only what is shown | The rounding adds up over several steps | – |
| Angle between planes or between lines | Rounds half of the angle and multiplies it by 2; the result is always even | Does not round | An angle of 5° was shown as 4° | – |
| Reading and converting data | Changes some values (0, 90 and above 87), and uses different formulas for typed data and for files | Keeps the values, uses a single conversion and shows the rows with impossible values | The same measurement changed with the way of entering it | 1, 2, 3, 4, 88 |
| Click on the edge of the net | Shows a plunge of 90° | `unproject` gives 0° | The edge of the net is horizontal | 5 |
| Values of a click on the net | Shows a line or a plane, by the kind of data, in whole degrees | Shows both, the line and the plane with that pole, with one decimal place | A click has the two meanings | – |
| Windows | One set of screens for each method; the plot comes after all the choices | A single window; the plot changes with each choice | The same data can be seen in several ways without opening them again | – |
| Saving data | Replaces the file | Asks first if it is the file that the data came from. All the rows are saved, also those left out by a filter | The names of the columns can change and the other sheets are lost; in some kinds of data, such as folds and outlines, the other columns too | – |
| Rotation of nearly vertical lines | Above 87.4°, the plunge becomes 90° | Calculates the plunge in every case | Error of up to 2.6° | 41 |
| Cases without a single answer: intersection of parallel planes, symmetry of perpendicular planes | Shows a result anyway | Shows a message | There is no single answer | – |
| Mean of planes, lines and directions | Compares each measurement with the sum of the previous ones, once, with the limit 1.14148 | Starts from a direction that does not depend on the order, uses the limit √2 and repeats until no measurement changes side | The mean changed with the order of the data, and the limit was wrong | 6, 21 |
| Azimuth of the mean and of the axes | Becomes 0 if the direction is nearly vertical; the quadrant is chosen after rounding | Calculates the azimuth in every case, without rounding | The azimuth was lost or reversed | 7, 8 |
| Cone and aperture of scattered data | Shows 0 or a negative angle | Shows "not defined" if *k* is below 4 or the cone is above 90° | The number had no meaning | 9 |
| Arc of the girdle | Always in the Lambert projection | In the projection of the plot | The arc was away from the data | 10 |
| Directions with length or with a sense | Decides how to add them by the presence of lengths | Decides by the option `polar`: axes or directions with a sense | Opposite lineaments cancelled out, and opposite currents were added | 11, 12, 13 |
| Sectors of the rose diagram | The floating interval adds one extra step; 360 is not counted | The sector has the width requested, and the count goes through north | The sectors had the wrong width and lost data | 14, 15 |
| Lines of the density contours | Interpolates points every 3° | Uses a fine grid. The maximum and the levels still use the points of Fabric8 | More faithful lines, with the same values | – |
| Unit of the default contour levels | Number of data in the cell | Multiples of an even distribution | With fewer than 100 data, the level was wrong | 16 |
| Density maximum and count | Position 3° too high; sometimes skips a point of the grid | Position of the point itself; counts at every point | The position given was not the one of the maximum | 17, 20 |
| Density maximum shared by several points | Gives the last point of the count | Gives the centre of the largest area formed by these points. The maximum is the same | With few data, the last point can be at the edge of the area: typically 12° from its centre with 10 poles, and 1.5° with 20 or 30 | – |
| Levels and colours of the contours | Rounds the levels typed; the colour bands use fixed limits | Uses the levels given in the lines, the colours and the legend | The plot did not match the legend | 18, 19 |
| Limits of the significance test | Curves of an image | Limits calculated by simulation; at least 5 data | The image was in the wrong position | 22 |
| Links between data in Clodat | Compares distances rounded to three decimal places, and leaves out some data | Compares the angles without rounding, with all the data | Groups changed because of the rounding and of the direction | 23, 27 |
| Groups of Clodat: acceptance and pooling | Some groups have no results; pooling can read the data of another group or count them again | Each group keeps its own data; each pool is calculated separately | The results could belong to other data | 24, 25, 26 |
| Error margin of axis 1 of a girdle, such as the fold axis | Does not have it | Optional 95% margin | It shows how precise the axis is | – |
| Eigenvalue diagrams | Use eigenvalues with three decimal places | Use the measurements directly | The smallest eigenvalue could become 0 | 28 |
| Correction of the striation | Keeps the sign of the plunge | Changes the sign if the line starts to plunge to the other side | To keep the same movement of the hanging wall | 34 |
| Dihedra: σ1 and σ3 | The user clicks on them | Calculates the centres of the best areas; other axes can be typed or clicked | The result can be repeated | – |
| Dihedra: contours | Smooths the counts, with levels between the minimum and the maximum | Draws the exact counts, in percent of the faults. The option with squared cosines still exists | The levels did not match the legend | 35 |
| R by iteration and by the direct method | Uses angles between azimuths, after rotating the data | Compares directions as vectors, without rotating | The poles, the side of the angle and the sense were lost on the way | 29, 30, 31, 36 |
| Direct R: faults used | Drops the sign of a negative R and uses the fault | Leaves the fault out and tells how many were used | No R from 0 to 1 explains these faults | 40 |
| Sense of movement in the calculation of R | Gives no information | R still does not consider the sense, as in Fabric8, but the result tells how many faults moved against the expected one | Helps to notice wrong axes or mixed data | – |
| R by eigenvalues: exchange of λ2 and λ3 | Exchanges them if λ2 decreases or if a first estimate of R is 0.5 or more | Identifies each one by its axis: closer to σ1 or to σ3 | The exchange does not always happen at 0.5; it depends on the planes measured | 32 |
| R by eigenvalues: step of the curve | Uses the last step where λ2 is still smaller than the measured one | Uses the step closest to the measured point. The interpolation inside it is the same | Near R = 0 and R = 1 the curve can turn back, and the wrong step was chosen | 32 |
| Theoretical lines of the Hoeppener diagram | Calculates them in a fixed frame and rotates them to σ1 and σ3 | Calculates them directly with σ1 and σ3 | The rotation could go to the wrong side | 33 |
| Theoretical striation and Hoeppener arrow | The sense and the side come from comparing angles or pixels | They come from the stress vector and the movement of the hanging wall | The sense was reversed in borderline cases | 37, 38 |
| Points of the 3D Mohr diagram | Each fault uses its own R, but the circles use the mean R | `resolved_stress` uses the R that you give. In the examples, it is the same for all faults | With the same R, the points always fall between the circles | – |
| Scale of the Mohr diagram | Divides by the angle and by the largest stress | The scale depends only on the stresses given | There was a division by zero | 39 |
| σ1 and σ3 from faults: a second method | Only the right dihedra | The same by default. Also the linear inversion, with optional error margins | In simulations, the axes were closer to the real ones, and the margins show how precise they are | – |
| Shortening and extension axes (P, T) | Does not have them | Diagram with the axes of each fault and the mean ones | They show the strain of the faults, without assuming a stress | – |
| Angles in gon | The pitch, its plane and the opening of small circles are not converted; some lengths are | Converts all angles, and only angles | Degrees and gon were mixed | 43, 44 |
| σ1 and σ3 from a click | Measured from the middle of the picture, in the Lambert projection | Measured from the centre of the net, in the projection of the plot | The position was wrong | 42 |
| Points of the quarter fold | Whole numbers, with y always positive | Decimals and negative values; a synform gives the same shape as an antiform | With negative values, b3 would keep the wrong sign | – |
| Order of the points of the quarter fold | Not checked | They must go from the inflection point to the hinge | Points out of order give a shape without meaning | – |
| Vergence | Positive to the left in the calculation, and to the right on the label | Positive to the right | The label and the calculation disagreed | 47 |
| Fourier diagram and thickness plot | Points outside the limits are not shown; the curve breaks above 1.5 | The axes grow to show them | Data disappeared without a warning | – |
| Lines of the Fourier diagram | The printed version has some lines in other positions | Always uses those of the screen | The screen lines follow the ideal shapes more closely | – |
| Missing thickness | Typed as 0 | `None` or `nan`; 0 is not accepted | 0 is a thickness, not a missing value | – |
| Thickness from the profile | Length of the isogon, from clicks on a picture | Distance perpendicular to the layer, from points along the two boundaries. The points can be clicked on a picture | Similar folds were shown as parallel | 45, 46 |
| Dip isogons | Drawn by hand, with a line that follows the mouse | Calculated from a smooth curve through the points of each boundary | It can be repeated, and gives the thickness | 48 |
| Plot of the counting cells | Leaves out the knots on the right and bottom edges, and draws some knots just outside the net | Draws all the knots inside the net, up to the edge | The plot was not symmetrical; no result depends on it | – |
| Rf/φ: angles from pictures | Clockwise | Counterclockwise, from the horizontal, as in the other methods | The methods could not be compared | 57 |
| Rf/φ: opening files | Changes φ of 90 and 180 by 1°, and leaves out ratios below 1 | Keeps the angles, and shows a message for ratios below 1 | Data were changed or lost without a warning | 89 |
| Rf/φ: mean direction and its line | Wrong between −45° and −90°; the line is 90° away above 45° | Calculated in the right quadrant | The direction of the strain was wrong | 49, 50 |
| Rf/φ: symmetry index | Counts pixels of the plot, out of place | Compares the original values, by the angle to the mean | Symmetrical data were rejected | 50, 51 |
| Rf/φ: limits of the symmetry test | Some numbers of objects have no limit | They belong to the class below. The table is the same | The result had no meaning | 56 |
| Rf/φ: symmetry equal to the limit | Asymmetrical | Symmetrical, as in Lisle (1985) | Symmetrical data were rejected more often | 90 |
| Rf/φ: χ² | Classes out of place; angles rounded | Classes with the same width, without rounding. The numbers of classes and the tested ratios are the same | The strain ratio was too low | 52 |
| Rf/φ: degrees of freedom of χ² | 8 or 2 | 7 or 1: the number of classes minus 3, as in Lisle (1985) | The fit seemed better than it is | 91 |
| Strain from ellipses: a second method | Only the smallest χ² | The same by default. Also the mean of the shape matrices, with optional error margins | It gives the ratio and the direction directly, without steps of 0.1, and shows how precise they are | – |
| Fry: calculated ellipse | Mean distance between all pairs | Not included; the ellipse is given by the user | It showed the shape of the picture | 53, 54 |
| Fry: ellipse drawn on the plot | Four clicks, and axes that can be moved | Ratio, angle and size, typed or from clicks on the ends of the two axes. In the window, the ends of the axes can be dragged | It can be repeated | 58 |
| Normalised Fry | Divides by the mean of the two radii | Divides by the sum, as in the manual of Fabric8 | Objects that touch each other are at a distance of 1. The ratio and the angle do not change | – |
| Radius of the outlines | Distance to the nearest corner | Distance to the nearest side | The radius was too long | 55 |
| Angle in the projection method | From 1° to 180° | From −89° to 90°, which are the same axes | The three methods use the same angles | – |
| Hsü: amount of strain | Inverted formula | Formula of Nádai (εs) | The least strained ellipsoids seemed the most strained | 59 |
| Hsü: position of the points | 2/3 · arctan ν | 30° · ν, as in the grid | The points did not match the grid | 61 |
| Flinn and Hsü: input | Whole numbers; one type of data at a time | Decimals are accepted; the elongations are converted to axes, as in Fabric8 | More precise, and without a limit of size | 63 |
| Flinn and Hsü: sphere | Not considered | Drawn at the origin | It caused an error | 62 |
| Shear box: flattening | Wrong height | The height is the percentage given | The area changed | 60 |
| Shear box: objects | Lines, circles, rectangles and pictures drawn on the screen | Any points and pictures; shear to both sides | It also works without the window | – |
| Wellman: crossing of the lines | Clicked on the picture | Calculated from the directions of the two lines, typed or from clicks on their ends | It can be repeated | – |
| Wellman: centre | Middle of the extreme points | Middle of the reference line | The ellipse was out of place | 64 |
| Wellman: ellipse | Starts from the extreme points; its axes are moved with the mouse | Ratio and angle. By default, it passes through the two points of the reference line, as the strain ellipse does | One value less to adjust, and no error with 0° | 65, 66 |
| Talbot: ends of the cone | Two clicks on the net | Two lines or two angles from the axis of the cone. The lines can also be clicked on the net | It can be repeated | – |
| Talbot: ratios of the axes | Cubic equation, with a missing bracket or with the angles from another axis; angles rounded to even degrees | Quadratic equation: 1 is always a solution of the cubic one, and means no strain. Angles without rounding | The ratios were wrong | 67, 68 |
| Talbot: impossible cones | Gives a result anyway | Shows a message if the angles do not fit a constant volume | The ratios would have no meaning | – |
| Talbot: veins on the wrong side | Not reported | Reports how many veins do not agree with the cone | It helps to choose the ends | – |
| Talbot: axes | Uses some veins of the other type; two names are exchanged | Uses only the veins inside the cone; Y is the middle axis | The axes were out of place | 69, 70 |
| Talbot: cone on the net | Ellipse on the plane of the plot, turned to its place | The calculated cone | It shows exactly the limit used for the ratios | – |
| Talbot: input | Negative azimuths for shortening | A column with the type of strain; the same conversions as for other lines | Some azimuths were read with the wrong type or unit | 72, 73 |
| Mohr diagram for strain | Scale from the shear of the chosen line; λ rounded to two decimal places | Scale from the circle; no rounding | The scale was wrong, and 0° caused an error | 71, 74 |
| Theoretical striations: sense | Sign of the plunge, lost in the list | Written as normal or reverse | Normal faults looked reverse | 75 |
| Map: proportion | Minutes of latitude and longitude with the same length | Right proportion at the middle latitude | The directions on the map did not agree with the symbols | 76 |
| Map: margins | Rounded to whole minutes or metres; can be moved in steps | Not rounded; can be given as coordinates. The extra space is still 20% on each side | Small areas fell outside the map | 77, 80 |
| Map: cutting an area | Stations outside are deleted from the data | They are only hidden | The types were exchanged | 78 |
| Map: background picture | Depends on the format | Always fits the margins given | Some pictures were out of place | 79 |
| Map: arrow of a line | The tip is at the station | The tail is at the station; `station="tip"` gives the arrow of Fabric8 | The arrow starts where the line was measured, as in the [American standard](https://ngmdb.usgs.gov/fgdc_gds/geolsymstd/fgdc-geolsym-sec09.pdf) (FGDC) | – |
| Map: horizontal, vertical and overturned beds | The same symbol for all the planes, and the same arrow for all the lines | Symbols of the [American standard](https://ngmdb.usgs.gov/fgdc_gds/geolsymstd/fgdc-geolsym-sec06.pdf) for dips and plunges that round to 0 and 90, for the beds marked as overturned, and for the foliation; `symbols="fabric8"` gives only one | With only one symbol, a horizontal bed seems to have a strike | – |
| Map: side of the coordinates | One sector (NE, NW, SE or SW) for all the data | Each coordinate can have its own letter or sign; `sector` is for those without one | Areas across the Equator or Greenwich are possible | – |
| Map: coordinates from tables | Degrees with minutes or seconds; whole metres | Also decimal degrees, and metres with decimals | Common in GPS files | 84, 85 |
| Map: diagrams | GIF files with a radius in mm | A stereonet or rose diagram drawn directly on the map, with a diameter in mm | No need to save a picture first | – |
| Clicks on pictures | In each screen | One window, `click_points`, that opens from a script. The calculations are separate functions, which also accept typed points | The points can be saved, and the calculation repeated. A notebook cannot open the window | – |
| Photo that is not level | The picture is turned | The points are turned, and not the picture | Exact, for any angle | 87 |
| Reconstruction: level of the picture | The centre is at the height of the second click | A tilted picture is corrected with the two ends of the east-west diameter | A scanned picture may not be level | – |
| Reconstruction: values | Whole degrees. A point level with the centre is moved by 1 pixel, to avoid a division by zero | Not rounded or moved | More precise | – |
| Reconstruction: points outside the circle | Ignored | Up to 2% outside, moved to the edge; farther, an error message | Horizontal lines are easily clicked a little outside | – |
| Rose diagram from a picture | The tip of the arrow first, then its start; length divided by 5 and rounded | The start first, then the tip; length in pixels | The usual order | 86 |
| Clicks on a map | The type and the angles are typed after each click | The measurements and the points are given separately | They can come from a table | 81, 82, 83 |
| Window: faults that do not fit | Erased from the data with a click in the Hoeppener diagram | Unchecked with a click or in the table; they leave the calculations, turn grey and can be checked again | No measurement is lost, and the choice can be reviewed | – |
| Window: σ2 in the Mohr diagram | Dragged with the mouse | The value of R is typed, and the circles follow it | The same value can be repeated | – |
| Window: deviation of each fault | Only the mean (fluctuation) | Also a column with the angle of each fault | Shows which faults do not fit | – |
| Window: vergence on the picture (Fourier) | The picture is sheared until the axial plane is vertical | The picture is not sheared: the guide lines at 1/3 and 2/3 lean instead, and the vergence goes into the calculation | The picture is not distorted | – |
| Window: isogons on the picture | Drawn one by one, dragging lines to the tangent | Calculated from points clicked on the two boundaries of the layer, with smooth curves that can be as far from the points as the error given (2 pixels for clicks) | It can be repeated, and the points can be saved | – |
| Window: ellipse of Fry and Wellman | One menu for each change (long axis, short axis, size, rotation by steps) | The ends of the axes and the line are dragged directly, or R, φ and the length are typed | Fewer steps, and the same values can be repeated | – |
| Window: first ellipse of Wellman | Taken from the extent of the points; R can be below 1 | A circle through the two reference points, marked as not being a result | It does not suggest a value, and R is never below 1 | 65 |
| Window: crossings of Wellman | The user clicks on each crossing of the lines | Calculated from the two lines of each object | Removes one click, and its error, from each object | – |
| Window: first ellipse of Fry | Defined with four clicks | A circle, to be dragged | The same result with fewer clicks | – |
| Window: cone of Talbot | Two clicks, first the long end and then the short one; to change them, start again | Two clicks in any order: each end goes to the closest axis. The ends can be dragged or typed | The angles stay right if a click is not exactly on the axis, and the values can be repeated | – |
| Window: precision of Talbot | Not shown | The ratios of all the cones, in steps of 1°, with the same number of veins on the wrong side or fewer | Several cones separate the veins equally well: in `veins.csv`, those with 3 veins or fewer on the wrong side have X/Y from 2.4 to 4.9 | – |
| Window: Flinn and Hsü | One type of data at a time | All the checked data together, also the result of Talbot | They can be compared | – |
| Window: shear box | Each deformation replaces the objects on the screen | The original and the result side by side, with the same scale. Several deformations can be made one after the other, and undone | The original is not lost | – |
| Window: strain in the shear box | Only γ | Also R and φ of the ellipse that a circle becomes, if the strain is the same at every height | It can be compared with the other methods | – |
| Window: stations clicked on a map | The type and the angles are typed after each click | The same, or the places are given to the rows of data already open | Measurements that are already in a table do not have to be typed again | – |
| Window: diagrams on the map | GIF files | Drawn from the data, with the options of the tabs *Stereonet* and *Rose diagram*. They can be dragged | They follow the corrections made in the data | – |
| Window: north of the lineaments | The picture is turned pixel by pixel | Only the drawing on the screen is turned; the azimuths are calculated from the pixels of the file. Without the north, the top of the picture is the north | The picture does not lose quality, and any angle works | 86 |
| Window: diameter of the published stereonet | The picture is cropped to the circle after the clicks | The picture is not cropped. A dashed circle through the two clicks shows if they are right | A wrong diameter, or a picture with different scales in the two directions, can be seen | – |
| Window: magnetic declination | Not found in the source code | An optional correction of the azimuths, when opening a file or later. The results and the saved files tell the value applied | Compasses measure from the magnetic north. Without a correction, the values do not change | – |
| Window: other columns of a file | A filter by them was not found in the source code | They are shown, can be corrected and are saved. A filter by their values, or one data set for each value. The results tell the filter | Measurements of different rocks or outcrops, together, can give a mean or a fold axis that does not exist. Without a filter, the values do not change | – |
| Window: project file | Keeps some settings in `Fabric.ini`, such as the folders and the language. A file with all the work was not found in the source code | One file with the data, the corrections, the options and the adjustments made by hand | To go on with the work on another day. The values do not change | – |
