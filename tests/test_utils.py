"""Tests for the chart notes and panel statistics in `src/utils.py`."""

import pandas as pd
import pytest

from src import utils


@pytest.fixture
def panel():
    """Three countries built so between and within disagree in sign.

    Higher-scoring countries have higher outcomes on average, but inside
    every country the two move in opposite directions.
    """
    return pd.DataFrame(
        {
            "Country Name": ["A"] * 4 + ["B"] * 4 + ["C"] * 4,
            "Year": [2001, 2002, 2003, 2004] * 3,
            "score": [10, 20, 30, 40, 40, 45, 50, 55, 70, 72, 74, 76],
            "outcome": [4, 3, 2, 1, 7, 6.5, 6, 5.5, 9, 8, 7, 6],
        }
    )


def test_the_coverage_note_counts_only_complete_rows(panel):
    panel.loc[panel["Country Name"] == "C", "outcome"] = None

    note = utils.coverage_note(panel, ["score", "outcome"], 2004)

    assert note == "2 of 3 countries reported in 2004"


def test_the_panel_note_counts_only_complete_rows(panel):
    panel.loc[panel["Country Name"] == "C", "outcome"] = None

    note = utils.panel_note(panel, ["score", "outcome"])

    assert note == "2 countries, 2001–2004, 8 country-years"


def test_demeaning_subtracts_the_group_mean_without_mutating_the_input():
    df = pd.DataFrame({"g": ["a", "a", "b", "b"], "v": [1.0, 3, 10, 20]})

    result = utils.demean(df, ["v"], "g")

    assert result["v"].tolist() == [-1.0, 1.0, -5.0, 5.0]
    assert df["v"].tolist() == [1.0, 3.0, 10.0, 20.0]


def test_between_and_within_can_disagree_in_sign(panel):
    row = utils.correlation_decomposition(panel, ["score"], "outcome").loc[
        "score"
    ]

    assert row["between"] > 0.9
    assert row["within"] < 0
    assert row["within"] < row["pooled"] < row["between"]
    assert row["countries"] == 3


def test_components_are_ordered_by_the_between_correlation(panel):
    panel["mirror"] = -panel["score"]

    result = utils.correlation_decomposition(
        panel, ["mirror", "score"], "outcome"
    )

    assert result.index.tolist() == ["score", "mirror"]


def test_a_change_drops_countries_missing_either_endpoint(panel):
    panel.loc[(panel["Country Name"] == "C") & (panel["Year"] == 2004)] = None

    result = utils.period_change(panel, ["score", "outcome"], 2001, 2004)

    assert result.index.tolist() == ["A", "B"]
    assert result.loc["A"].tolist() == [30.0, -3.0]


def test_a_reversed_ranking_swaps_the_outer_bands():
    movers = pd.DataFrame(
        {
            "Country Name": list("ABCDEF") * 2,
            "Year": [2001] * 6 + [2024] * 6,
            "score": [1, 2, 3, 4, 5, 6, 6, 5, 4, 3, 2, 1],
        }
    )

    matrix = utils.quantile_transitions(movers, "score", 2001, 2024, bands=3)

    assert matrix.to_numpy().sum() == 6
    assert matrix.loc["Q1", "Q3"] == matrix.loc["Q3", "Q1"] == 2
    assert matrix.loc["Q1", "Q1"] == 0
