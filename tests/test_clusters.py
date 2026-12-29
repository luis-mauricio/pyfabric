"""Clusters, also compared with the original Clodat algorithm.

The tests called "wrong" record errors of Fabric8 that PyFabric does not repeat.
They are explained in docs/fabric8_errors.en-US.md.
"""

from pathlib import Path

import fabric8_reference as fabric8
import matplotlib.pyplot as plt
import numpy as np
import pytest

from pyfabric import Line, Plane, Stereonet, angle_between, find_clusters, read_planes, rotate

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
