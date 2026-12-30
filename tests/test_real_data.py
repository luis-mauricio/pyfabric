"""Published real data, in data/real."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pyfabric import (
    Line, angle_between, circular_statistics, girdle_axis, read_directions, read_stations,
)

REAL = Path(__file__).parents[1] / "data" / "real"


def test_every_file_has_its_source():
    for name in ("README.md", "README.pt-BR.md"):
        text = (REAL / name).read_text(encoding="utf-8")
        assert "© swisstopo" in text
        for path in REAL.glob("*.csv"):
            assert f"`{path.name}`" in text


def test_fold_of_the_weissenstein():
    path = REAL / "weissenstein_beds.csv"
    beds, polarity = read_stations(path, "planes"), pd.read_csv(path)["polarity"]
    assert polarity.value_counts().to_dict() == {
        "upright": 572, "overturned": 133, "not given": 14}
    assert len(beds) == 719
    assert beds.x.min() >= 7.40 and beds.x.max() <= 7.60
    assert beds.y.min() >= 47.22 and beds.y.max() <= 47.28
    axis = girdle_axis(beds.data)
    assert angle_between(axis.axis, Line(73.5, 1.4)) < 0.1 and axis.margin < 2.5
    # The poles of the overturned beds are in the same girdle.
    overturned = girdle_axis(beds.data[np.flatnonzero(polarity == "overturned")])
    assert angle_between(axis.axis, overturned.axis) < overturned.margin


def test_thrusts_have_the_direction_of_the_fold():
    azimuths, lengths = read_directions(REAL / "weissenstein_thrusts.csv", lengths=True)
    assert len(azimuths) == 139 and lengths.min() >= 50
    assert circular_statistics(azimuths, lengths).mean == pytest.approx(73.5, abs=2)
