"""Generic helpers shared across the notebooks.

The coverage helpers exist because indicator availability in this dataset is
strongly year-dependent: the most recent year is complete for some columns and
entirely empty for others (life expectancy has no 2025 values at all). Picking
a single global `df["Year"].max()` therefore produces silently empty or
unrepresentative snapshots, so the reference year is chosen per indicator.

The panel helpers below serve the same honesty for statistics computed across
all years rather than in a single one: a country-year panel supports two quite
different correlations, and reporting only the pooled figure hides which of
them a claim actually rests on.
"""

import math
from statistics import NormalDist

import pandas as pd


def coverage_by_year(df, columns, year_column="Year"):
    """Fraction of non-null values per year, one column per named indicator."""
    return df.groupby(year_column)[list(columns)].apply(
        lambda group: group.notna().mean()
    )


def coverage(df, columns, year, year_column="Year"):
    """Lowest non-null fraction across the named columns in a single year."""
    snapshot = df[df[year_column] == year]
    if snapshot.empty:
        return 0.0
    return min(snapshot[column].notna().mean() for column in columns)


def latest_complete_year(df, columns, threshold=0.9, year_column="Year"):
    """Most recent year in which every column clears a coverage threshold.

    Raises rather than falling back to the latest year: a column that never
    reaches the threshold (secondary school enrollment peaks at ~71%) is not
    suited to a single-year snapshot at all, and silently substituting a
    different year would hide that.
    """
    for year in sorted(df[year_column].unique(), reverse=True):
        if coverage(df, columns, year, year_column) >= threshold:
            return year

    raise ValueError(
        f"No year reaches {threshold:.0%} coverage for all of "
        f"{list(columns)}. These columns need a trend view, not a snapshot."
    )


def coverage_note(df, columns, year, year_column="Year"):
    """Chart subtitle stating how many countries actually reported in a year.

    Snapshot charts otherwise drop non-reporting countries in silence; in 2025
    that quietly removes Liechtenstein, the highest GDP per capita in the
    dataset, from the top ten.
    """
    snapshot = df[df[year_column] == year]
    reported = snapshot[list(columns)].notna().all(axis=1).sum()

    return f"{reported} of {len(snapshot)} countries reported in {year}"


def panel_note(df, columns, group="Country Name", year_column="Year"):
    """Chart subtitle stating the panel behind an all-years statistic.

    The counterpart to `coverage_note` for charts that pool every year: the
    rows surviving a listwise drop vary a great deal by column (Labor Freedom
    is ~19.5% missing before 2009), so a correlation needs to say what it was
    computed on.
    """
    complete = df.dropna(subset=list(columns))

    return (
        f"{complete[group].nunique()} countries, "
        f"{complete[year_column].min()}–{complete[year_column].max()}, "
        f"{len(complete):,} country-years"
    )


def log10_column(series):
    """Base-10 log of a column, with non-positive values returned as NaN.

    Kept to the standard library rather than adding numpy to the project's
    declared dependencies: at a few thousand rows an elementwise map costs
    nothing, and the columns this is used on are strictly positive anyway.
    """
    return series.map(
        lambda value: (
            math.log10(value)
            if pd.notna(value) and value > 0
            else float("nan")
        )
    )


def demean(df, columns, by):
    """Subtract each group's mean from the named columns.

    Returns a new frame, so the same panel can be demeaned along a second
    dimension without the first pass being undone.
    """
    df = df.copy()
    for column in columns:
        df[column] = df[column] - df.groupby(by)[column].transform("mean")
    return df


def correlation_decomposition(
    df, columns, target, group="Country Name", year_column="Year"
):
    """Split each column's correlation with a target into between and within.

    Three numbers per column, because a country-year panel answers two
    different questions that a single `.corr()` silently averages together:

    - `pooled` treats every country-year as an independent observation,
      which is what a plain correlation reports.
    - `between` collapses each country to its long-run mean first, so it
      answers "do countries scoring higher tend to be richer?".
    - `within` removes both the country mean and the year mean, leaving only
      movement relative to a country's own average and to the global year.
      It answers "when a country's score moves, does its outcome move with
      it?". The year term is not optional here: GDP is in current US dollars
      and drifts upwards for everyone, which a country-only demeaning would
      leave in and mistake for signal.

    Sorted by `between` descending, so the ordering matches how the ranking
    is usually read.
    """
    rows = []
    for column in columns:
        panel = df[[group, year_column, column, target]].dropna()
        if panel.empty:
            continue

        means = panel.groupby(group)[[column, target]].mean()
        pair = [column, target]
        within = demean(demean(panel, pair, group), pair, year_column)

        rows.append(
            {
                "component": column,
                "pooled": panel[column].corr(panel[target]),
                "between": means[column].corr(means[target]),
                "within": within[column].corr(within[target]),
                "countries": panel[group].nunique(),
            }
        )

    return (
        pd.DataFrame(rows)
        .set_index("component")
        .sort_values("between", ascending=False)
    )


def period_change(
    df, columns, start_year, end_year, group="Country Name", year_column="Year"
):
    """Change in each column between two years, one row per country.

    Countries that do not report in both years are dropped rather than
    filled: a change needs both endpoints to mean anything, and carrying a
    one-sided country through would put it at the origin as if it had held
    still.

    Raises for a column that is empty in either endpoint year, rather than
    returning a frame without it. Coverage here is strongly year-dependent
    (life expectancy has no 2025 values at all), so quietly dropping the
    column would hand the caller a `KeyError` further downstream, pointing
    at the column name when the problem is the year.
    """
    endpoints = df[df[year_column].isin([start_year, end_year])]

    changes = {}
    for column in columns:
        wide = endpoints.pivot_table(
            index=group, columns=year_column, values=column
        )
        empty = [
            year for year in (start_year, end_year) if year not in wide.columns
        ]
        if empty:
            raise ValueError(
                f"{column!r} has no values in {empty}, so no change can be "
                f"computed for it. Check coverage with "
                f"`coverage_by_year` before asking for these years."
            )
        changes[column] = wide[end_year] - wide[start_year]

    return pd.DataFrame(changes).dropna()


def quantile_transitions(
    df,
    column,
    start_year,
    end_year,
    bands=5,
    group="Country Name",
    year_column="Year",
):
    """Count countries moving between quantile bands of a column.

    Each year is banded against its own distribution rather than against a
    fixed cut-off, so the matrix reads as mobility relative to the rest of
    the world. With a fixed threshold the global drift in scores would show
    up as movement even if every country held its place.
    """
    wide = (
        df[df[year_column].isin([start_year, end_year])]
        .pivot_table(index=group, columns=year_column, values=column)
        .dropna()
    )

    labels = [f"Q{band}" for band in range(1, bands + 1)]

    return pd.crosstab(
        pd.qcut(wide[start_year], bands, labels=labels),
        pd.qcut(wide[end_year], bands, labels=labels),
    )


def real_income_index(
    df,
    growth_column="GDP growth (annual %)",
    population_column="Population, total",
    group="Country Name",
    year_column="Year",
):
    """Constant-price GDP per capita, indexed to each country's first year.

    Built by cumulating real growth in local currency, so it carries
    neither the exchange rate nor US dollar inflation. That is what a PPP
    series would be bought for in the time dimension, and the ingredients
    are already in the table.

    The base year differs by country, so the level means nothing across
    countries and the movement means what it should within one. This exists
    for the within comparison, not the between one.

    Returned on the input frame's index, NaN wherever growth is missing, so
    it can be assigned straight back as a column.
    """
    ordered = df.sort_values([group, year_column])
    usable = ordered[ordered[growth_column].notna()].copy()

    usable["factor"] = 1 + usable[growth_column] / 100
    real = usable.groupby(group)["factor"].cumprod()
    population = usable[population_column] / usable.groupby(group)[
        population_column
    ].transform("first")

    return log10_column(real / population).reindex(df.index)


def weighted_median(values, weights):
    """Median of `values` with each observation counted `weights` times.

    A median across countries gives Kiribati and China the same vote. That
    is the right weighting for a statement about countries and the wrong
    one for a statement about people, and the two differ by more than
    twelve-fold in Oceania, so the pair belongs side by side rather than
    one of them alone.
    """
    frame = (
        pd.DataFrame({"value": values, "weight": weights})
        .dropna()
        .sort_values("value")
    )
    if frame.empty:
        return float("nan")

    share = frame["weight"].cumsum() / frame["weight"].sum()

    return frame.loc[share >= 0.5, "value"].iloc[0]


def correlation_interval(x, y, confidence=0.95):
    """Correlation and its confidence interval, through Fisher's z.

    Returned as a triple so a table can carry the interval beside the
    estimate. Nothing else in this notebook attaches uncertainty to a
    correlation, which is tolerable at 182 countries and misleading at
    twelve: South America's six-panel figure looks as precise as Africa's
    and is not.
    """
    pair = pd.DataFrame({"x": x, "y": y}).dropna()
    r = pair["x"].corr(pair["y"])

    # A correlation of exactly 1 has no interval, and floating point makes
    # it land a hair under or over, where atanh either explodes or raises.
    if len(pair) < 4 or pd.isna(r) or abs(r) >= 1 - 1e-12:
        return r, float("nan"), float("nan")

    spread = NormalDist().inv_cdf(1 - (1 - confidence) / 2) / math.sqrt(
        len(pair) - 3
    )
    centre = math.atanh(r)

    return r, math.tanh(centre - spread), math.tanh(centre + spread)


def variance_shares(df, columns, group="Country Name", year_column="Year"):
    """Share of each column's variance that survives the demeaning.

    A within-country correlation is computed on whatever is left once both
    sets of means come out. Where that remainder is a small slice of the
    total, the estimate rests on little real movement and on all of
    whatever measurement error the column carries, so the slice belongs
    beside the correlation rather than in a footnote.
    """
    rows = []
    for column in columns:
        panel = df[[group, year_column, column]].dropna()
        if panel.empty:
            continue

        by_country = demean(panel, [column], group)
        by_both = demean(by_country, [column], year_column)
        total = panel[column].var()

        rows.append(
            {
                "column": column,
                "within country": by_country[column].var() / total,
                "within country and year": by_both[column].var() / total,
            }
        )

    return pd.DataFrame(rows).set_index("column")


def horizon_changes(
    df, x, y, horizons, group="Country Name", year_column="Year"
):
    """Slope and correlation of a change in x against a change in y.

    The within-country estimate is a one-year change wearing a different
    hat, and one year is where transitory error in a slow-moving index
    weighs most heavily against real movement. Running the same comparison
    over longer gaps separates the two readings: a relationship that is
    genuinely absent stays flat as the gap widens, while one that is merely
    swamped by noise grows, because the true movement grows and the error
    does not.

    Every pair of years the requested gap allows is used, so the rows are
    overlapping samples and the count is country-pairs, not countries.
    """
    wide_x = df.pivot_table(index=group, columns=year_column, values=x)
    wide_y = df.pivot_table(index=group, columns=year_column, values=y)
    years = sorted(set(wide_x.columns) & set(wide_y.columns))

    rows = []
    for horizon in horizons:
        spans = [
            (start, start + horizon)
            for start in years
            if start + horizon in years
        ]
        changes = [
            pd.DataFrame(
                {
                    "dx": wide_x[end] - wide_x[start],
                    "dy": wide_y[end] - wide_y[start],
                }
            ).dropna()
            for start, end in spans
        ]
        if not changes:
            continue

        stacked = pd.concat(changes)
        rows.append(
            {
                "horizon": horizon,
                "pairs": len(stacked),
                "slope": stacked["dx"].cov(stacked["dy"])
                / stacked["dx"].var(),
                "correlation": stacked["dx"].corr(stacked["dy"]),
            }
        )

    return pd.DataFrame(rows).set_index("horizon")
