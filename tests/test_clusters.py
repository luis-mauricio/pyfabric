"""Clusters, also compared with the original Clodat algorithm.

The tests called "wrong" record errors of Fabric8 that PyFabric does not repeat.
They are explained in docs/fabric8_errors.en-US.md.
"""

from pathlib import Path

import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import (
    Line, Plane, Stereonet, angle_between, find_clusters, mean_orientation, read_planes, rotate,
)

DATA = Path(__file__).parents[1] / "data"
RIGHT = {"drop": False, "rounded": False, "reindex": False, "reset": True}


def scatter(rng, trend, plunge, spread, n):
    centre = Line(trend, plunge).vector
    return centre + rng.normal(0, np.radians(spread), (n, 3))


def whole(vectors, kind=Line):
    """Whole-degree measurements, as Fabric8 stores them."""
    data = kind.from_vector(vectors)
    a, i = (data.trend, data.plunge) if kind is Line else (data.dip_direction, data.dip)
    return [(int(x) % 360, int(y)) for x, y in zip(np.round(a), np.round(i))]


def simulated_sets(count, seed=0, kind=Line):
    rng = np.random.default_rng(seed)
    for _ in range(count):
        parts = [scatter(rng, rng.uniform(0, 360), rng.uniform(0, 90), rng.uniform(4, 14),
                         rng.integers(6, 40)) for _ in range(rng.integers(3, 8))]
        yield whole(np.vstack(parts), kind), float(rng.choice([2, 3, 5, 8]))


def same(ours, theirs):
    return (
        ours.n == theirs["n"]
        and ours.mean.preferred_orientation == pytest.approx(theirs["rp"], abs=0.1)
        and ours.mean.concentration == pytest.approx(theirs["k"], rel=0.01)
        and abs(ours.axes.cylindricity - theirs["cylindricity"]) <= 0.51
    )


def test_joint_sets():
    joints = read_planes(DATA / "joints.csv")
    result = find_clusters(joints)
    assert len(result.groups) == 3 and not result.pools
    for group, plane in zip(result.groups, [(225, 85), (140, 80), (330, 25)]):
        assert angle_between(group.mean.mean, Plane(*plane)) < 6
    everything = np.concatenate(
        [*(g.members for g in result.groups), *result.rejected, result.isolated])
    assert sorted(everything) == list(range(len(joints)))


def test_fold_is_one_girdle():
    group, = find_clusters(read_planes(DATA / "fold.csv")).groups
    assert group.axes.is_girdle and group.n == 60


def test_link_angle():
    """The circle of each measurement has the area 1 / (n × density)."""
    result = find_clusters(Line([0] * 10, [0] * 10), density=40)
    assert 1 - np.cos(np.radians(result.link_angle / 2)) == pytest.approx(1 / 400)
    near, far = result.link_angle - 0.1, result.link_angle + 0.1
    for step, groups in ((near, 1), (far, 0)):
        chain = Line(np.arange(10) * step, np.zeros(10))
        assert len(find_clusters(chain, density=40).groups) == groups


def test_does_not_depend_on_direction():
    data, _ = next(simulated_sets(1, seed=3))
    data = Line(*zip(*data))
    first, second = find_clusters(data), find_clusters(rotate(data, Line(30, 40), 77))
    assert [g.n for g in first.groups] == [g.n for g in second.groups]
    assert first.pools == second.pools


@pytest.mark.parametrize("options, message", [({"density": 0.5}, "density"),
                                              ({"confidence": 100}, "confidence")])
def test_wrong_options(options, message):
    with pytest.raises(ValueError, match=message):
        find_clusters(read_planes(DATA / "joints.csv"), **options)


def test_too_few_data():
    with pytest.raises(ValueError, match="at least 5"):
        find_clusters(Line([1, 2, 3, 4], [1, 2, 3, 4]))


def test_plot():
    net = Stereonet()
    data = Line(*zip(*next(d for d, m in simulated_sets(100) if find_clusters(
        Line(*zip(*d))).pools)))
    result = net.clusters(data)
    net.legend()
    labels = [t.get_text() for t in net.ax.get_legend().get_texts()]
    assert labels[:len(result.groups)] == [
        f"Group {i} (n = {g.n})" for i, g in enumerate(result.groups, 1)]
    assert any(label.startswith("Not separated") for label in labels)
    assert "Not separated" in str(result)
    plt.close("all")


@pytest.mark.parametrize("kind", [Line, Plane])
def test_same_as_fabric8(kind):
    """Without its errors, the original gives the same groups and pools."""
    pools = 0
    for data, multiple in simulated_sets(100, kind=kind):
        ours = find_clusters(kind(*zip(*data)), multiple)
        clusters, groups, pooled = fabric8.clodat(data, kind is Plane, multiple, **RIGHT)
        assert len(ours.groups) == len(groups)
        for group, original in zip(ours.groups, groups):
            assert [i + 1 for i in group.members] == clusters[original["cluster"] - 1]
            assert same(group, original)
        assert ours.pools == tuple(p["groups"] for p in pooled)
        assert all(same(a, b) for a, b in zip(ours.pooled, pooled))
        pools += len(pooled)
    assert pools > 5


def test_ignored_data_is_wrong():
    """Fabric8 leaves out shallow lines to the northeast, and the cluster is lost."""
    vectors = scatter(np.random.default_rng(1), 0, 5, 5, 30)
    for trend, found in ((45, False), (135, True)):
        a = np.radians(trend)
        turn = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
        data = whole(vectors @ turn)
        complete = [g for g in fabric8.clodat(data, False)[1] if "empty" not in g]
        ours, = find_clusters(Line(*zip(*data))).groups
        assert ours.n == 30
        assert len(complete) == found
        if found:
            assert same(ours, complete[0])


def test_empty_group_is_wrong():
    """The steep southwest-dipping joints are a group without results in Fabric8."""
    joints = read_planes(DATA / "joints.csv")
    data = [(int(a) % 360, int(i)) for a, i in
            zip(np.round(joints.dip_direction), np.round(joints.dip))]
    first = fabric8.clodat(data, True)[1][0]
    assert first["empty"] and first["used"] < first["n"] == 30
    assert find_clusters(joints).groups[0].mean.concentration > 80


def test_rounded_distances_are_wrong():
    different = 0
    for data, multiple in simulated_sets(40):
        clusters = [fabric8.clodat(data, False, multiple, drop=False, rounded=r)[0]
                    for r in (True, False)]
        different += clusters[0] != clusters[1]
    assert different > 10


def test_pools_are_wrong():
    """Wrong groups after a rejected cluster, and data counted again."""
    index = count = 0
    for data, multiple in simulated_sets(150, seed=7):
        options = {"drop": False, "rounded": False}
        right, moved, added = (
            fabric8.clodat(data, False, multiple, **options, reindex=a, reset=b)[2]
            for a, b in ((False, True), (True, True), (False, False)))
        index += right != moved
        count += [p["n"] for p in right] != [p["n"] for p in added]
    assert index > 0 and count > 0


# Published example: Wallbrecher (1978, Geol. Rundsch. 67, 840-857), table 2: lineations of
# the Apuan Alps, trend/plunge, one group per row (the second lines continue the row). The
# table lists 167 of the 201 measurements: the others are in no group.
PUBLISHED = """
80/11 271/0 85/15 82/13 84/12 80/10 88/15 87/8 74/12 82/13 90/5 80/15 90/0 85/10 88/13
74/0 245/20 68/7 70/5 257/7 82/0 254/13 258/10 260/10 260/5 248/15 260/10 260/5 72/5 258/0
22/18 25/14 38/12 36/8 28/7 31/15 30/10 40/5 39/12 40/15 30/10 42/12 40/10 23/5 40/10
225/5 218/10 216/5 220/7 211/5 225/5
280/15 285/12 280/5 275/7 287/8 110/30 270/7 134/8 286/4 108/7 302/1 278/10 100/8 96/10 300/15
  298/10 306/0 104/8 132/3 141/3 111/10 140/9 138/0 141/11 130/5 319/0 125/2 293/6 134/15 305/6
  300/18 303/12 298/7 292/5 280/4 284/3 294/2 112/6 120/15 118/13 304/5 135/10 122/11 114/15
  136/12 130/10 120/15 142/5 280/8 138/5 300/5 120/10 126/15 115/13 142/15 115/20 112/25
150/30 160/15 180/12 150/15 150/10 150/8 338/0 170/28 186/17 168/30 160/25 184/12 156/13 181/22
  174/21 176/20 168/32 176/25 160/20 165/25 174/30 178/10 180/20 190/10 157/25 150/24 154/5
  155/15 151/9
2/17 10/10 11/22 15/7 8/20 10/10 10/15 12/20
35/25 29/22 34/24 45/30 40/35 40/28 50/30
128/35 125/25 135/30 132/30 120/35 125/30 130/28
92/34 90/30 85/35 88/30
325/6 323/16 325/15 323/12
"""
#: Number, R%, k, cone of confidence (99%) and mean of each group, in the same table.
PUBLISHED_RESULTS = [
    (15, 98.69, 142.19, 4.11, (84, 10)), (15, 97.41, 71.98, 5.80, (255, 5)),
    (15, 98.30, 109.62, 4.69, (34, 11)), (6, 99.16, 197.69, 6.49, (219, 6)),
    (57, 91.02, 21.87, 5.15, (119, 3)), (29, 93.62, 30.29, 6.22, (166, 19)),
    (8, 98.83, 149.54, 6.00, (10, 15)), (7, 98.46, 111.45, 7.67, (39, 28)),
    (7, 99.18, 209.55, 5.58, (128, 31)), (4, 99.70, 499.38, 6.00, (89, 32)),
    (4, 99.51, 305.30, 7.68, (324, 12))]


def published_groups():
    rows = PUBLISHED.strip().replace("\n  ", " ").split("\n")
    return [np.array([[float(x) for x in m.split("/")] for m in row.split()]) for row in rows]


def test_published_values_of_the_groups():
    groups = published_groups()
    assert len(groups) == 11
    for values, (n, preferred, k, cone, mean) in zip(groups, PUBLISHED_RESULTS):
        result = mean_orientation(Line(*values.T), 99)
        assert result.n == n
        assert result.preferred_orientation == pytest.approx(preferred, abs=0.0051)
        assert result.concentration == pytest.approx(k, abs=0.0051)
        assert result.confidence_cone == pytest.approx(cone, abs=0.0051)
        assert angle_between(result.mean, Line(*mean)) < 0.75  # whole degrees in the table


def test_published_groups_are_found():
    """With the angle of the article: 201 measurements, 3 times an even distribution."""
    groups = published_groups()
    values, number = np.vstack(groups), np.repeat(np.arange(11), [len(g) for g in groups])
    density = 3 * 201 / len(values)
    # With 99%, the cone of small groups is wider than their aperture, and Fabric8 rejects
    # them. The article does not have this rule.
    result = find_clusters(Line(*values.T), density, confidence=90)
    assert result.link_angle == pytest.approx(6.60, abs=0.005)
    # PyFabric, as Fabric8, needs 5 measurements in a group, and the article 4.
    assert [set(number[g.members]) for g in result.groups] == [{i} for i in range(9)]
    assert [g.n for g in result.groups] == [n for n, *_ in PUBLISHED_RESULTS[:9]]
    assert set(number[result.isolated]) == {9, 10} and len(result.isolated) == 8
    result = find_clusters(Line(*values.T), density, confidence=99)
    assert [set(number[members]) for members in result.rejected] == [{3}, {7}, {8}]


@pytest.mark.parametrize("confidence, smallest", [(90, 5), (95, 6), (99, 8)])
def test_smallest_cluster_that_is_accepted(confidence, smallest):
    """The rule of the cone and the aperture depends only on the number of data, if they
    are close to each other."""
    for n in range(5, 12):
        data = Line.from_vector(scatter(np.random.default_rng(n), 40, 30, 1, n))
        result = find_clusters(data, density=1, confidence=confidence)
        if not (result.groups and result.groups[0].axes.is_girdle):
            assert len(result.groups) == (n >= smallest)
