"""The records of the migration in docs/: complete, and with the right values."""

import re
from pathlib import Path

import fabric8_reference as fabric8
import numpy as np
import pytest

from pyfabric import (
    Fault,
    Line,
    Plane,
    angle_between,
    circular_statistics,
    find_clusters,
    mean_orientation,
    read_lines,
    rotate,
    stress_ratio,
    theoretical_striations,
)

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
