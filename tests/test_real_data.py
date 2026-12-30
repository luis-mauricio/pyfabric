"""Published real data, in data/real."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pyfabric import (
    Line, angle_between, circular_statistics, girdle_axis, read_directions, read_faults,
    read_stations, stress_inversion,
)

REAL = Path(__file__).parents[1] / "data" / "real"


def test_every_file_has_its_source():
    for name in ("README.md", "README.pt-BR.md"):
        text = (REAL / name).read_text(encoding="utf-8")
        assert "© swisstopo" in text and "10.5281/zenodo.15079001" in text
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


def test_faults_of_the_albertine_rift():
    """Kwagalakwe et al. (2025), figure 1e: the same faults, inverted with Win-Tensor."""
    path = REAL / "albertine_faults.csv"
    faults, table = read_faults(path), pd.read_csv(path)
    assert len(faults) == 23 and table["quality"].value_counts().to_dict() == {
        "A": 12, "C": 10, "B": 1}
    chosen = faults[np.flatnonzero(table["in_article"] == "yes")]
    # Striations measured on the figure, in the order of the file.
    drawn = Line([27, 56.8, 32.6, 38.5, 56.7, 56.8, 214.2, 225, 163.2, 199.4, 239.4],
                 [48.9, 23.1, 72, 66.8, 12, 9, 52, 49, 63.2, 62.2, 52.9])
    assert np.max(angle_between(chosen.striation, drawn)) < 0.6

    result = stress_inversion(chosen, margins=True)
    assert angle_between(result.sigma1, Line(294, 79)) < 6 < result.sigma1_margin
    assert angle_between(result.sigma3, Line(31, 1)) < 4 < result.sigma3_margin
    assert result.ratio == pytest.approx(0.48, abs=0.13)
