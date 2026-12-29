"""The records of the migration in docs/: complete, and with the right values."""

import csv
import importlib
import re
from pathlib import Path

import fabric8_reference as fabric8
import numpy as np
import pytest

from pyfabric import (
    Fault,
    Line,
    Plane,
    __version__,
    angle_between,
    circular_statistics,
    ellipsoid_shape,
    find_clusters,
    fold_shape,
    line_from_pitch,
    mean_orientation,
    outline_centres,
    projection_strain,
    read_centres,
    read_ellipses,
    read_lines,
    rf_phi,
    rotate,
    strain_along_line,
    stress_ratio,
    talbot,
    theoretical_striations,
    vein_axes,
)
from pyfabric.notation import parse_coordinate

DOCS = Path(__file__).parents[1] / "docs"


def rows(name, language):
    text = (DOCS / f"{name}.{language}.md").read_text(encoding="utf-8")
    return [[c.strip() for c in line.strip("|").split("|")]
            for line in text.splitlines() if line.startswith("|")]


@pytest.mark.parametrize("language", ["en-US", "pt-BR"])
def test_every_error_is_in_the_three_records(language):
    text = (DOCS / f"fabric8_errors.{language}.md").read_text(encoding="utf-8")
    described = sorted(int(n) for n in re.findall(r"^### (\d+)\.", text, re.M))
    assert described == list(range(1, len(described) + 1))
    summary = [int(r[0]) for r in rows("fabric8_errors", language) if len(r) == 4
               and r[0].isdigit() and r[2].startswith("`")]
    assert summary == described
    for name, columns in (("changed_procedures", 5), ("windows_checks", 6)):
        cited = {int(n) for r in rows(name, language) if len(r) == columns
                 for n in re.findall(r"\d+", r[-1])}
        assert cited == set(described), name


@pytest.mark.parametrize("name", ["fabric8_errors", "changed_procedures", "windows_checks"])
def test_same_rows_in_both_languages(name):
    english, portuguese = (rows(name, language) for language in ("en-US", "pt-BR"))
    assert [(len(r), re.findall(r"\d+", r[-1])) for r in english] == [
        (len(r), re.findall(r"\d+", r[-1])) for r in portuguese]


def test_orientation_values():
    assert fabric8.rotation(180, 68, 90, 0, 20) == (180, 90)  # error 41
    assert angle_between(rotate(Line(180, 68), Line(90, 0), 20), Line(180, 88)) < 1e-6
    assert fabric8.rechnen_angle(2, 0, 10, 0, 15) == 4
    assert angle_between(Plane(0, 10), Plane(0, 15)) == pytest.approx(5)
    south = [(179, 30), (180, 30), (180, 31)]
    assert fabric8.algorithmus(south, False)[:2] == (0, 30)
    assert mean_orientation(Line(*zip(*south))).mean.trend == pytest.approx(179.7, abs=0.05)
    assert round(fabric8.algorithmus([(120, 40), (148, 40)], False)[4]) == -42


def test_direction_values():
    currents = [80, 85, 90, 95, 100, 270]
    assert round(fabric8.ausgabe6(currents)[2]) == 98
    assert round(circular_statistics(currents, polar=True).preferred_orientation) == 66
    axes = [60, 242, 65, 250, 71, 256, 90]
    assert fabric8.ausgabe6(axes)[3:] == pytest.approx((-19.7, -4618), abs=0.2)
    ours = circular_statistics(axes)
    assert (ours.skewness, ours.kurtosis) == pytest.approx((-2.61, -0.10), abs=0.01)


@pytest.mark.parametrize("error, density, groups, pool, ours, pools", [
    (24, 8, [24, 17], (41, 3.5), [12, 12, 17], [(41, 16.7)]),
    (25, 5, [12, 11, 39, 15, 10], (77, 3.0), [12, 11, 30, 15, 10], [(23, 37.6), (45, 21.3)]),
    (27, 8, [10, 8], None, [10], []),
])
def test_clodat_values(error, density, groups, pool, ours, pools):
    data = read_lines(DOCS / f"windows_checks_clodat_{error}.csv")
    whole = [(int(a), int(i)) for a, i in zip(data.trend, data.plunge)]
    _, theirs, pooled = fabric8.clodat(whole, False, density)
    assert [g["n"] for g in theirs] == groups
    assert (pooled[-1]["n"], round(pooled[-1]["k"], 1)) == pool if pool else not pooled
    result = find_clusters(data, density)
    assert [g.n for g in result.groups] == ours
    assert [(p.n, round(p.mean.concentration, 1)) for p in result.pooled] == pools


def test_fault_values():
    (ratio, _, _), = fabric8.direct([(141, 78)], [(172, -76)], (0, 90), (120, 0))
    assert round(ratio, 2) == 0.43  # error 40: the formula gives -0.43
    pole, = fabric8.sigrot((0, 90), (120, 0), [(141, 78)])
    line, = fabric8.sigrot((0, 90), (120, 0), [(172, 76)])
    m1, m, n = fabric8._cosines(pole)
    tangent = np.tan(np.radians(fabric8.measured_angle(pole, line)))
    assert (1 - n * n) * n / (m * m * n - tangent * m1 * m) == pytest.approx(-ratio)
    with pytest.raises(ValueError, match="no ratio"):
        stress_ratio(Fault.from_signed(141, 78, 172, -76), Line(0, 90), Line(120, 0), "direct")
    assert fabric8.bott((120, 68), (30, 0), (120, 0), 0.98)[1] == 68
    ours = theoretical_striations(Plane(120, 68), Line(30, 0), Line(120, 0), 0.98)
    assert ours.signed_plunge == pytest.approx(-68, abs=0.5)


def test_click_gon_and_fold_values():
    assert fabric8.clicked_axis(0, 90) == (180, 85)  # error 42
    errors = [
        angle_between(Line(t, p), Line(*fabric8.clicked_axis(t, p)))
        for t in range(0, 360, 5) for p in range(0, 91, 5)
    ]
    assert np.mean(errors) == pytest.approx(4.8, abs=0.05)
    assert 7 < max(errors) < 7.2
    assert [fabric8.neugrad(0, n)[1] for n in (5, 10, 15)] == [4, 9, 14]  # error 43
    assert fabric8.line_from_pitch(100, 50, 50, True) == (47, 36)  # error 44
    assert angle_between(line_from_pitch(Plane(90, 45), 45), Line(35, 30)) < 0.5
    leaning = [(144, 120), (276, 208), (387, 240)]  # error 47
    assert [round(fabric8.fourier(leaning, v)[0], 2) for v in (20, -20)] == [0.74, 1.26]
    assert [round(fold_shape(leaning, vergence=v).b1, 2) for v in (20, -20)] == [1.26, 0.74]
    shape = fold_shape([(100, 100), (200, 200), (300, 300)])
    assert [round(b, 2) for b in (shape.b1, shape.b3, shape.b5)] == [1.3, -0.17, 0.09]


def test_coverage_of_fabric8():
    with open(DOCS / "coverage.csv", encoding="utf-8", newline="") as file:
        table = list(csv.DictReader(file))
    assert len({row["file"] for row in table}) == 175
    counts = {}
    for row in table:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
        if row["status"] in ("migrated", "other method") and row["line"]:
            assert row["read"] != "no", row
        assert row["status"] != "later", row
    for language in ("en-US", "pt-BR"):
        shown = {r[0].strip("`"): int(r[1]) for r in rows("coverage", language)[2:]}
        assert shown == counts


def test_version_is_the_same_everywhere():
    root = DOCS.parent
    citation = (root / "CITATION.cff").read_text(encoding="utf-8")
    assert re.search(r"^version: (.+)$", citation, re.M)[1] == __version__
    date = re.search(r"^date-released: (.+)$", citation, re.M)[1]
    for name in ("CHANGELOG.md", "CHANGELOG.pt-BR.md"):
        text = (root / name).read_text(encoding="utf-8")
        assert re.search(r"^## (\d.+)$", text, re.M)[1] == f"{__version__} ({date})", name


def test_functions_in_the_coverage_list_exist():
    with open(DOCS / "coverage.csv", encoding="utf-8", newline="") as file:
        names = {n for row in csv.DictReader(file) for n in re.split("[;,] ", row["pyfabric"])}
    for name in names:
        if re.fullmatch(r"[a-z_]+(\.\w+)*", name) and name != "from_universal_stage":
            module, *path = name.split(".")
            if module == "gui":
                module = f"gui.{path.pop(0)}"
            found = importlib.import_module(f"pyfabric.{module}")
            if module == "stereonet" and path:
                found = found.Stereonet
            for part in path:
                found = getattr(found, part)


def test_strain_values():
    ratios, angles = read_ellipses(DOCS.parent / "data" / "ellipses.csv")  # errors 51 and 52
    ratios, angles = ratios[:40], [round(float(a)) for a in angles[:40]]
    ours = rf_phi(ratios, angles)
    assert round(fabric8.rf_chi2(ratios, angles), 1) == 1.7
    assert round(fabric8.rf_symmetry(ratios, angles), 2) == 0.6
    assert (round(ours.strain_ratio, 1), round(ours.symmetry, 2)) == (2.2, 0.8)
    ratios, angles = [2.0, 2.4, 1.8, 2.2, 3.0, 2.6], [-50, -55, -60, -65, -70, -58]
    drawn, shown = fabric8.rf_mean(angles)  # errors 49 and 50
    assert (round(drawn), shown, fabric8.rf_symmetry(ratios, angles)) == (-30, 60, 0)
    ours = rf_phi(ratios, angles)
    assert (round(ours.mean_angle), round(ours.symmetry, 2)) == (-60, 0.67)
    points = [tuple(p) for p in read_centres(DOCS.parent / "data" / "centres.csv")]
    assert round(fabric8.fry_curve(points)[0], 1) == 1.5  # error 53
    square = [(100, 100), (200, 100), (200, 200), (100, 200)]  # error 55
    assert round(fabric8.polygon_radius(square), 1) == 70.7
    assert outline_centres([square])[1][0] == pytest.approx(50)
    corners = np.array([(100, 200), (300, 100), (320, 140), (120, 240)])
    ratio, angle = fabric8.panozzo([corners])
    ours = projection_strain([corners * [1, -1]])
    assert (round(ratio, 2), angle) == (4.91, 38) == (round(ours.ratio, 2), ours.angle)


def test_ellipsoid_and_wellman_values():
    points = [(520, 279), (504, 213), (393, 224), (354, 245), (320, 271)]  # errors 64 and 65
    centre, ratio = fabric8.wellman_ellipse(points)
    assert (centre, round(ratio, 2)) == ((420, 246), 0.33)
    x, y = (np.array(points) - [400, 300]).T * [[1], [-1]]
    a = np.radians(30)
    long, short = x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a)
    size = np.hypot(long / 2**0.5, short * 2**0.5)  # one ellipse with R = 2 at 30°
    assert size == pytest.approx(100, abs=1)
    shape = ellipsoid_shape([(120, 100, 100), (140, 120, 80)])  # errors 59 and 61
    assert shape.intensity.round(2).tolist() == [0.15, 0.41]
    theirs = [fabric8.hsu_point(120, 100, 100), fabric8.hsu_point(140, 120, 80)]
    assert [round(distance, 2) for distance, _ in theirs] == [1.32, 0.61]
    assert (round(theirs[1][1] / 30, 2), round(shape.lode[1], 2)) == (0.54, 0.45)
    assert fabric8.flattened(190, 190, 70)[1] / 190 == pytest.approx(0.45, abs=0.005)  # error 60
    axes = (1500, 1400, 1300)
    assert np.prod(axes, dtype=np.int64) > 2**31  # error 63
    assert ellipsoid_shape(axes).elongations[0].round(2).tolist() == [0.07, 0, -0.07]


def test_talbot_values():
    veins = Line([277, 270, 284, 277], [13, 13, 13, 18])  # error 67
    ours = talbot(veins, [1] * 4, "extension", 24, 22)
    assert (ours.xy, ours.yz) == pytest.approx((15.6, 1.1), abs=0.051)
    assert fabric8.talbot(74.3, 68.6, "shortening") == pytest.approx((1.2, 1.65), abs=0.03)
    ours = talbot(Line([0, 90, 180, 270], [80] * 4), [0] * 4, "shortening", 74.3, 68.6)
    assert (ours.xy, ours.yz) == pytest.approx((1.5, 3.0), abs=0.02)  # error 68
    mixed = [(0, 80), (45, 5), (90, 80), (45, 5), (180, 80), (45, 5), (270, 80), (45, 5)]
    extended = [0, 1] * 4  # error 69
    assert fabric8.talbot_selection(mixed, extended) == [(45, 5)] * 4
    z = vein_axes(Line(*zip(*mixed)), extended, "shortening")[2]
    assert angle_between(z, Line(0, 90)) < 1e-6
    axes = vein_axes(Line([0, 40, 320, 0, 180], [0, 0, 0, 10, 10]), [1] * 5, "extension")
    assert angle_between(axes[1], Line(90, 0)) < 1e-6  # error 70
    assert angle_between(axes[2], Line(0, 90)) < 1e-6
    ours = strain_along_line(0.2, -0.3, 0)  # error 74
    assert (ours.elongation, ours.shear_strain) == pytest.approx((0.2, 0))


def test_map_values():
    size, points = fabric8.map_positions([3035.234], [460.534])  # error 77
    assert points[0][1] < 0 or points[0][1] > size[1]
    assert fabric8.map_click(1, 1, 4, 3, 1600, 1200) == pytest.approx((4.6, 3.45), abs=0.01)
    assert fabric8.map_click(1, 1, 4, 4, 900, 900) == pytest.approx((3.2, 3.2), abs=0.015)
    assert fabric8.excel_seconds("12.5''") == 12.2  # error 84
    for seconds in ("30''", "12.55''"):
        with pytest.raises(ValueError):
            fabric8.excel_seconds(seconds)
    ours = parse_coordinate("50°35'12.5''N", "latitude")
    assert ours == pytest.approx(50 + 35 / 60 + 12.5 / 3600)
    across = np.radians(44.196 / 60) * np.cos(np.radians(47.25))  # error 76
    assert np.degrees(np.arctan2(across, np.radians(0.5))) == pytest.approx(45, abs=0.05)
    assert fabric8.map_direction(47.25, 45) == pytest.approx(56, abs=0.3)
