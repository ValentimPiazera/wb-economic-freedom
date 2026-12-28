"""Chart notes and panel statistics for the analysis notebook.

A country-year panel supports two different correlations, one between
countries and one within them. The functions here keep the two apart.
"""

import pandas as pd


def coverage_note(df, columns, year):
    """Chart subtitle stating how many countries reported in a year.

    A ranking silently leaves out every country that did not report.
    """
    snapshot = df[df["Year"] == year]
    reported = snapshot[columns].notna().all(axis=1).sum()

    return f"{reported} of {len(snapshot)} countries reported in {year}"


def panel_note(df, columns):
    """Chart subtitle stating the panel behind an all-years statistic."""
    complete = df.dropna(subset=columns)

    return (
        f"{complete['Country Name'].nunique()} countries, "
        f"{complete['Year'].min()}–{complete['Year'].max()}, "
        f"{len(complete):,} country-years"
    )


def demean(df, columns, by):
    """Subtract each group's mean from the named columns."""
    df = df.copy()
    df[columns] = df[columns] - df.groupby(by)[columns].transform("mean")

    return df


def correlation_decomposition(df, columns, target):
    """Split each column's correlation with a target into between and within.

    - `pooled` treats every country-year as an independent observation.
    - `between` compares each country's long-run average with the others'.
    - `within` removes each country's average and each year's, leaving only
      movement relative to a country's own record. The year average matters
      because GDP in current dollars drifts upwards for everyone.
    """
    rows = {}
    for column in columns:
        pair = [column, target]
        panel = df[["Country Name", "Year", *pair]].dropna()
        means = panel.groupby("Country Name")[pair].mean()
        within = demean(demean(panel, pair, "Country Name"), pair, "Year")

        rows[column] = {
            "pooled": panel[column].corr(panel[target]),
            "between": means[column].corr(means[target]),
            "within": within[column].corr(within[target]),
            "countries": len(means),
        }

    return pd.DataFrame.from_dict(rows, orient="index").sort_values(
        "between", ascending=False
    )


def period_change(df, columns, start_year, end_year):
    """Change in each column between two years, one row per country.

    Countries missing either endpoint are dropped.
    """
    by_country = df.set_index("Country Name")
    start = by_country.loc[by_country["Year"] == start_year, columns]
    end = by_country.loc[by_country["Year"] == end_year, columns]

    return (end - start).dropna()


def quantile_transitions(df, column, start_year, end_year, bands=5):
    """Count countries moving between quantile bands of a column.

    Each year is banded against its own distribution, so the matrix shows
    mobility relative to the rest of the world rather than a global drift.
    """
    wide = df.pivot_table(index="Country Name", columns="Year", values=column)
    wide = wide[[start_year, end_year]].dropna()
    labels = [f"Q{band}" for band in range(1, bands + 1)]

    return pd.crosstab(
        pd.qcut(wide[start_year], bands, labels=labels),
        pd.qcut(wide[end_year], bands, labels=labels),
    )
