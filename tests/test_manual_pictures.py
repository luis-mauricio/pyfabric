"""Values shown by the original program, read from the pictures of its manuals.

The .doc manuals of Fabric8 have pictures of the program running. Some of them are of
Fabric7, the previous version. Each test names the manual.
"""

import fabric8_reference as fabric8
import numpy as np
import pytest

from pyfabric import (
    Line,
    Plane,
    angle_between,
    circular_statistics,
    find_clusters,
    fold_shape,
    intersection,
    mean_orientation,
    principal_axes,
    rf_phi,
    rotate,
    stereonet_points,
    strain_along_line,
    stress_on_plane,
    talbot,
    theoretical_striations,
)
from pyfabric.density import count_maximum


def pairs(text):
    return [tuple(int(v) for v in item.split("/")) for item in text.split()]


# Plot_data.doc: the file Grane-ss.PLA of E. Wallbrecher, by rows.
GRANE = pairs("""
185/20 288/45 294/60 298/69 305/75 315/80 327/42 341/75 352/23 170/20
186/20 290/43 294/48 298/68 306/75 315/75 327/39 341/47 352/27 173/20
190/15 290/55 295/60 300/85 310/50 320/42 329/61 342/34 150/20 174/20
240/10 290/50 296/75 300/55 310/51 320/43 333/45 342/25 150/21 175/20
240/20 290/51 296/55 300/65 310/80 324/39 336/29 342/37 150/30 175/30
264/22 292/45 296/70 300/70 310/75 324/22 328/39 344/33 150/25 175/25
276/36 292/56 297/36 300/80 311/59 326/51 328/20 344/30 160/27 176/19
280/35 292/54 298/55 300/75 314/64 326/62 338/39 349/25 160/30 180/20
284/40 293/58 298/56 300/65 314/65 327/40 341/75 349/24 160/25 180/28
288/45 293/50 298/70 302/70 310/52 324/23 341/47 352/24 165/24 180/20
""")


# Kopie folder, Daten_plotten.doc: the file DEMO.PLA, by columns.
DEMO = pairs("""
186/20 190/15 240/10 240/20 264/22 276/36 280/35 284/40 288/45 288/48
290/43 290/55 290/50 290/51 292/45 292/56 292/54 293/58 293/50 294/60
294/48 295/60 296/75 296/55 296/70 297/36 298/55 298/56 298/70 298/69
298/68 300/85 300/55 300/65 300/70 300/80 300/75 300/65 302/70 305/75
306/75 310/50 310/51 310/80 310/75 311/59 314/64 314/65 310/52 315/80
315/75 320/42 320/43 324/39 324/22 326/51 326/62 327/40 324/23 327/42
327/39 329/61 333/45 336/29 328/39 328/20 338/39 341/75 341/47 341/75
341/47 342/34 342/25 342/37 344/33 344/30 349/25 349/24 352/24 352/23
352/27 150/20 150/21 150/30 150/25 160/27 160/30 160/25 165/24 170/20
173/20 174/20 175/20 175/30 175/25 176/19 180/20 180/28 180/20
""")


def test_statistics():
    """Fabric_statistics.doc."""
    planes = Plane(*zip(*GRANE))
    mean, axes = mean_orientation(planes), principal_axes(planes)
    assert str(mean).splitlines()[1:] == [
        "Preferred orientation: 66.0%",
        "Concentration parameter: 5.8",
        "Cone of confidence (99%): 8.0°",
        "Spherical aperture: 35.7°",
    ]
    assert (round(float(mean.mean.dip_direction)), round(float(mean.mean.dip))) == (304, 36)
    lines = str(axes).splitlines()
    for line, value in zip(lines, ("0.049", "0.238", "0.714")):
        assert value in line
    for line, expected in zip(lines, ((224, 7), (320, 39), (126, 50))):
        trend, plunge = line.split(": ")[1].split(" ")[0].split("/")
        assert (round(float(trend)), round(float(plunge))) == expected
    assert "62% (girdle)" in lines[3] and "87°" in lines[4]


def test_statistics_of_the_older_version():
    """Kopie folder, Fabric_statistics.doc and Isolinien.doc: DEMO.PLA, with 99 planes."""
    assert len(DEMO) == 99
    planes = Plane(*zip(*DEMO))
    mean, axes = mean_orientation(planes), principal_axes(planes)
    assert str(mean).splitlines()[1:] == [
        "Preferred orientation: 66.3%",
        "Concentration parameter: 5.9",
        "Cone of confidence (99%): 8.0°",
        "Spherical aperture: 35.5°",
    ]
    assert (round(float(mean.mean.dip_direction)), round(float(mean.mean.dip))) == (304, 36)
    lines = str(axes).splitlines()
    for line, value in zip(lines, ("0.049", "0.234", "0.717")):
        assert value in line
    for line, expected in zip(lines, ((224, 7), (320, 40), (126, 49))):
        trend, plunge = line.split(": ")[1].split(" ")[0].split("/")
        assert (round(float(trend)), round(float(plunge))) == expected
    assert "61% (girdle)" in lines[3] and "86°" in lines[4]
    poles = [((a + 180) % 360, 90 - d) for a, d in DEMO]
    count, trend, plunge = fabric8.isol(poles, 1)
    assert (count, (trend + 180) % 360, 90 - plunge) == (18, 171, 21)
    assert round(count_maximum(planes, 1)[0]) == 18


STRIATIONS = [
    # Kopie folder, Reconstruction.doc and Rekonstruktion.doc: planes, striations in the list
    ("159/78 176/72 196/75 212/86 135/76 152/59 175/52 202/53 222/68",
     "238/44 130/65 120/42 125/34 225/-2 197/49 139/45 137/29 144/29"),
    ("160/78 176/74 193/74 207/82 139/78 154/64 174/55 196/58 214/67",
     "236/48 128/67 119/44 123/35 228/-5 206/52 141/50 132/37 138/31"),
]


@pytest.mark.parametrize("planes, shown", STRIATIONS)
def test_theoretical_striations(planes, shown):
    """The list loses the minus sign of plunges with two digits. Error 75."""
    shown = pairs(shown)
    ours = theoretical_striations(Plane(*zip(*pairs(planes))), Line(80, 35), Line(180, 10), 0.5)
    lines = Line([trend for trend, _ in shown], [abs(plunge) for _, plunge in shown])
    assert np.max(angle_between(ours.striation, lines)) < 2  # the planes are rounded
    assert (ours.sense == -1).all()  # normal faults
    for plane, (_, plunge) in zip(pairs(planes), shown):
        theirs = fabric8.bott(plane, (80, 35), (180, 10), 0.5)[1]
        assert theirs < 0 and abs(abs(theirs) - abs(plunge)) <= 3
        assert int(fabric8.listed_plunge(theirs)) == (theirs if theirs > -10 else -theirs)


def test_position_of_the_maximum():
    """Isolinien.doc: 19.0% at 171/21. Error 17."""
    poles = [((a + 180) % 360, 90 - d) for a, d in GRANE]
    count, trend, plunge = fabric8.isol(poles, 1)
    assert (count, (trend + 180) % 360, 90 - plunge) == (19, 171, 21)
    value, position = count_maximum(Plane(*zip(*GRANE)), 1)
    assert value == pytest.approx(19)
    assert angle_between(position, Plane(168, 24)) < 0.01


def test_clusters():
    """Clodat-E.doc: DEMO.PLA has 99 data."""
    data = DEMO
    assert len(data) == 99
    planes = Plane(*zip(*data))
    result = find_clusters(planes, 3)
    assert [g.n for g in result.groups][:2] == [20, 46] and sum(g.n for g in result.groups) == 92
    assert round(result.link_angle, 1) == 9.4
    # At 10 multiples, the picture has 79 data and 21 in the second group. Error 27.
    clusters, groups, pools = fabric8.clodat(data, True, 10.0)
    assert sum(map(len, clusters)) == 79 and [g["n"] for g in groups][:2] == [20, 21]
    assert [p["groups"] for p in pools] == [(4, 5)]
    assert sum(map(len, fabric8.clodat(data, True, 10.0, rounded=False)[0])) == 77
    assert sum(g.n for g in find_clusters(planes, 10).groups) == 77


ROTATIONS = [
    # Rotation-E.doc and Rotation.doc: axis, angle, lines, rotated lines
    ((120, 30), 40, "010/68 070/56 082/43 095/50 102/65 107/60 112/50 120/40 126/85 140/75 "
                    "177/58 237/72 252/33 265/22 270/25",
     "036/34 070/29 085/22 088/33 077/46 085/44 098/40 112/37 049/57 067/60 "
     "110/77 011/67 301/48 303/32 309/31"),
    ((120, 40), 55, "15/10 105/75 113/70 111/75 127/63 100/30 138/68 185/30 45/22 315/25 "
                    "335/52 15/30 345/75 352/70 343/69 352/2 346/72",
     "233/31 071/47 079/49 071/49 091/53 117/21 083/57 211/71 260/13 179/01 "
     "026/15 232/11 040/35 041/29 037/29 204/37 039/32"),
    ((120, 55), 35, "15/10 105/75 113/70 111/75 127/63 100/30 138/68 185/30 45/22 315/25 "
                    "335/52 15/30 345/75 352/70 343/69 352/2 346/72",
     "224/10 083/65 095/64 085/66 115/63 118/26 113/70 210/49 072/04 350/14 "
     "015/36 044/10 031/56 032/51 027/51 200/16 030/53"),
    # The same manuals in the Kopie folder
    ((120, 30), 45, "010/68 070/56 082/43 095/50 102/65 107/60 112/50 120/40 126/85 140/75 "
                    "177/58 237/72 252/33 265/22 270/25",
     "038/29 071/25 086/19 088/30 077/43 084/42 097/39 111/37 050/53 066/57 "
     "095/76 016/63 308/47 308/31 315/31"),
    ((120, 40), 35, "034/56", "051/30"),
]


@pytest.mark.parametrize("axis, angle, before, after", ROTATIONS)
def test_rotations(axis, angle, before, after):
    lines, rotated = Line(*zip(*pairs(before))), Line(*zip(*pairs(after)))
    assert np.max(angle_between(rotate(lines, Line(*axis), angle), rotated)) < 0.75  # rounding


def test_intersections():
    """Calculations.doc and Berechnungen.doc, in both folders."""
    first = Plane(*zip(*pairs(
        "023/12 045/45 123/44 025/67 035/55 035/55 045/45 23/45 32/55 302/44 213/34 123/45 345/67")))
    second = Plane(*zip(*pairs(
        "234/45 056/56 156/77 076/77 123/75 285/75 124/66 "
        "67/56 70/62 315/56 246/23 234/56 67/76")))
    shown = Line(*zip(*pairs(
        "319/05 347/28 074/33 019/67 054/53 357/49 060/44 19/45 29/55 247/29 267/22 171/34 9/65")))
    assert np.max(angle_between(intersection(first, second), shown)) < 0.75  # rounding


@pytest.mark.parametrize("points, shown", [
    (((3, 3), (6, 6), (9, 9)), (1.30, -0.17, 0.09)),
    (((3, 6), (6, 12), (9, 18)), (2.61, -0.35, 0.19)),
    (((3, 8), (6, 8), (9, 8)), (1.74, 0.47, 0.12)),
    (((3, 2), (6, 7), (9, 8)), (1.29, -0.23, -0.12)),
    (((10, 50), (20, 86), (30, 100)), (5.22, 0.00, 0.02)),
    (((10, 100), (20, 172), (30, 200)), (10.44, 0.00, 0.04)),
])
def test_fourier(points, shown):
    """Fourier_analysis.doc."""
    shape = fold_shape(points)
    assert (shape.b1, shape.b3, shape.b5) == pytest.approx(shown, abs=0.0051)


def test_mohr():
    """Mohr´s_Circle.doc."""
    assert stress_on_plane(240, 60, 35) == pytest.approx((180.8, 84.6), abs=0.051)
    assert stress_on_plane(100, -30, -57) == pytest.approx((8.6, -59.4), abs=0.051)


def test_rf_phi():
    """Rf-Phi-Method(engl).doc: 37 objects, read from the points of the plot.

    The first 23 are also in the list of the picture. It shows 8, 10, 9 and 10 objects
    around the means and a symmetry of 0.97. The current source code gives 0.81: error 51
    is not in the older copy of the code.
    """
    objects = [
        (1.5, -39), (2.6, -22), (1.8, 5), (1.7, -8), (3.6, -9), (2.7, 8), (2.3, -16), (2.2, 3),
        (1.4, -37), (1.3, -29), (1.9, -31), (1.9, -36), (1.8, -9), (1.4, -18), (1.3, -17),
        (1.1, -31), (1.4, -48), (2.4, -23), (3.1, -25), (3.0, -30), (2.4, -39), (1.7, -6),
        (2.2, -29), (1.3, -34), (1.5, -11), (1.7, -35), (1.9, -15), (2.0, -21), (2.0, -19),
        (2.1, -11), (2.2, -34), (2.2, -26), (2.2, -22), (2.2, -18), (2.8, -28), (2.8, -16),
        (3.7, -19),
    ]
    text = str(rf_phi(*zip(*objects)))
    assert "37 objects: harmonic mean of Rf 1.92, mean angle -22°" in text
    assert "Symmetry 0.97 > 0.51" in text
    assert fabric8.rf_symmetry(*zip(*objects)) == pytest.approx(0.81, abs=0.005)


def test_clicked_axes():
    """Palaeo-Stress.doc: σ1 and σ3 drawn at 166/24 and 260/10 but read as below. Error 42."""
    assert fabric8.clicked_axis(165.8, 24) == (167, 19)
    assert fabric8.clicked_axis(259.5, 9.5) == (256, 8)


def test_levels_of_the_dihedra():
    """Palaeo-Stress.doc: at most 102 of 118 faults, but there is a "95%" line. Error 35."""
    levels = fabric8.dihedra_levels(16, 102, 102)
    assert 102 / 118 < 0.87
    assert levels[-1] / 118 == pytest.approx(0.86, abs=0.005)


def test_kurtosis_has_a_lower_limit():
    """Circular_measures.doc shows −227.66, and Masszahlen_zirkular.doc −36.60. Error 13.

    The mean of cos 2θ is never below 2R̄² − 1, so the kurtosis is never below −(1 + R̄)².
    """
    generator = np.random.default_rng(3)
    for _ in range(300):
        azimuths = generator.uniform(0, 360, generator.integers(3, 12))
        assert circular_statistics(azimuths, polar=True).kurtosis >= -4 - 1e-6


def test_talbot():
    """Talbot-Methode.doc and Talbot_Method.doc: ends of the ellipse read from the plot.

    X is at 277/13, and the ends at 254/21 and 286/33 or 287/33. The angles are rounded to
    even degrees. Error 67. The older version of the program (picture in the Kopie folder)
    had the right formula.
    """
    x, long, short = (277, 13), (254, 21), (286, 33)
    angles = [fabric8.rechnen_angle(3, *x, *end) for end in (long, short)]
    assert angles == [24, 22]
    assert fabric8.talbot(24, 22, "extension") == pytest.approx((7.7, 2.2), abs=0.051)
    assert fabric8.talbot(22, 22, "extension") == pytest.approx((7.6, 2.4), abs=0.051)
    assert fabric8.talbot(24, 22, "extension", True) == pytest.approx((15.6, 1.1), abs=0.051)
    veins = Line([277, 270, 284, 277], [13, 13, 13, 18])
    result = talbot(veins, [1, 1, 1, 1], "extension", 24, 22)
    assert (result.xy, result.yz) == pytest.approx((15.6, 1.1), abs=0.051)
    old = talbot(veins, [1, 1, 1, 1], "extension", 42, 25)
    assert (old.xy, old.yz) == pytest.approx((4.8, 1.6), abs=0.051)
    assert fabric8.talbot(42, 25, "extension") == pytest.approx((7.1, 1.1), abs=0.051)


def test_mohr_for_strain():
    """Mohr´s_Circle.doc: 5%, −0.538 and −28°. The vertical axis ends at −0.48. Error 71."""
    result = strain_along_line(0.2, -0.3, -23)
    assert round(100 * result.elongation) == 5
    assert result.shear_strain == pytest.approx(-0.538, abs=0.0051)
    assert round(result.shear_angle) == -28
    assert fabric8.strain_axis_label(0.2, -0.3, -23) == pytest.approx(-0.48, abs=0.005)
    radius = (1 / 0.7**2 - 1 / 1.2**2) / 2
    assert radius == pytest.approx(0.67, abs=0.005)


# Screens with clicked points, measured on the pictures of the manuals, in pixels: centre of
# the cross, right end of the circle, and points. The last part is the list on the same screen.
CLICKED = {
    "Reconstruction.doc, lines": ((451, 381), 780, """
336.5/212.5 324.5/238.5 322.5/282.5 335.5/328.5 362.5/358.5 406.5/386.5 487.5/398.5
539.5/376.5 565.5/324.5 568.5/280.5 548.5/222.5""", """
326/38 318/42 307/50 294/59 284/68 262/79 116/80 087/68 064/58 050/51 032/43"""),
    "Reconstruction.doc, planes": ((450, 380), 779, """
329.5/129.5 473.5/133.5 636.5/140.5 566.5/285.5 728.5/305.5 400.5/278.5 207.5/269.5
303.5/465.5 142.5/459.5 495.5/455.5 649.5/458.5""", """
154/73 186/64 218/81 231/38 255/76 154/28 114/69 060/43 075/86 329/22 292/55"""),
    "Rekonstruktion.doc, lines": ((448, 383), 777, """
328.5/161.5 301.5/194.5 280.5/242.5 281.5/309.5 310.5/369.5 366.5/417.5 429.5/439.5
505.5/429.5 550.5/365.5 563.5/274.5""", """
332/25 322/29 310/34 294/44 275/56 247/68 198/75 129/72 081/64 047/50"""),
    "Rekonstruktion.doc, planes": ((442, 370), 771, """
300.5/133.5 384.5/135.5 495.5/136.5 589.5/141.5 660.5/137.5 212.5/208.5 321.5/211.5
443.5/211.5 525.5/214.5 628.5/223.5 732.5/233.5""", """
149/72 166/62 193/62 213/71 223/86 125/74 143/50 181/40 208/44 232/61 245/87"""),
    "Reconstruction.doc, older version, planes": ((412, 373), 741, """
304.5/98.5 393.5/98.5 487.5/98.5 581.5/102.5 208.5/169.5 305.5/170.5 392.5/169.5 488.5/179.5
588.5/178.5""", """
159/78 176/72 196/75 212/86 135/76 152/59 175/52 202/53 222/68"""),
}


@pytest.mark.parametrize("name", CLICKED)
def test_reconstruction(name):
    """Up to 0.7° come from the whole degrees of the list, and the rest from the measurement."""
    (x, y), end, points, values = CLICKED[name]
    points = [tuple(map(float, item.split("/"))) for item in points.split()]
    planes = name.endswith("planes")
    found = stereonet_points(points, (2 * x - end, y), (end, y), "poles" if planes else "lines")
    expected = (Plane if planes else Line)(*zip(*pairs(values)))
    assert angle_between(found, expected).max() <= 1.05
