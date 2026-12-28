"""Tests for the cleaning steps in `src/cleaning.py`."""

import pandas as pd
import pytest

from src import cleaning

ID_VARS = ["Country Name", "Country Code", "Series Name", "Series Code"]


@pytest.fixture
def wide_wb():
    """Two indicators for two countries, plus the export's footer row."""
    return pd.DataFrame(
        {
            "Country Name": ["Portugal"] * 2 + ["Brazil"] * 2 + ["Last Up"],
            "Country Code": ["PRT", "PRT", "BRA", "BRA", None],
            "Series Name": ["GDP", "Population"] * 2 + [None],
            "Series Code": ["NY.GDP", "SP.POP"] * 2 + [None],
            "2001 [YR2001]": [1000.0, 10.0, 2000.0, 180.0, None],
            "2002 [YR2002]": [1100.0, None, 2200.0, 182.0, None],
        }
    )


def test_comparing_countries_lists_what_each_source_lacks():
    wb = pd.Series(["Portugal", "Brazil", "Bermuda", None])
    ef = pd.Series(["Brazil", "Taiwan", "Portugal"])

    assert cleaning.compare_countries(wb, ef) == (["Bermuda"], ["Taiwan"])


def test_melting_gives_one_row_per_year_with_an_integer_year(wide_wb):
    long = cleaning.melt_years(wide_wb, ID_VARS)

    assert len(long) == len(wide_wb) * 2
    assert sorted(long["Year"].unique()) == [2001, 2002]


def test_pivoting_gives_one_row_per_country_year_without_the_footer(wide_wb):
    long = cleaning.melt_years(wide_wb, ID_VARS)
    wide = cleaning.pivot_indicators(
        long, ["Country Name", "Country Code", "Year"]
    )

    assert len(wide) == 4
    assert {"GDP", "Population"} <= set(wide.columns)
    assert "Last Up" not in set(wide["Country Name"])


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("PRT", "Europe"),
        ("BRA", "South America"),
        ("JPN", "Asia"),
        ("USA", "North America"),
        ("AUS", "Oceania"),
        ("NGA", "Africa"),
        ("XKX", "Europe"),
        ("TLS", "Asia"),
    ],
)
def test_country_codes_resolve_to_continents(code, expected):
    assert cleaning.code_to_continent(code) == expected


@pytest.mark.parametrize("code", ["ZZZ", None, float("nan")])
def test_an_unknown_code_returns_na_instead_of_raising(code):
    assert pd.isna(cleaning.code_to_continent(code))


def test_adding_the_continent_does_not_mutate_the_input():
    df = pd.DataFrame({"Country Code": ["PRT"]})

    result = cleaning.add_continent_column(df)

    assert result["Continent"].tolist() == ["Europe"]
    assert "Continent" not in df.columns


def test_every_freedom_component_is_a_column_of_the_export():
    exported = pd.read_csv("data/processed/wb_economic_freedom_merged.csv")

    assert set(cleaning.FREEDOM_COMPONENTS) <= set(exported.columns)
