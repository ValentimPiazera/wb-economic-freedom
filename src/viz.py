"""Reusable plotting helpers for the exploratory analysis notebook.

matplotlib is used for the static, portfolio-facing panels (it renders on
GitHub, which plotly's interactive output does not), and plotly.express for
the two animated charts where interactivity is the point.
"""

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import plotly.express as px
from adjustText import adjust_text
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter, LogLocator, MaxNLocator

# One shared palette, so every chart in the notebook reads as a single system.
PAPER = "#fcfcfb"
INK = "#0b0b0b"
MUTED = "#52514e"
FAINT = "#898781"
GRID = "#e1e0d9"
ACCENT = "#2a78d6"
LEADER = "#c3c2b7"

# For values below zero, so the negative components and losses stand out.
ACCENT_NEG = "#c2492f"

# A fixed number of steps rather than a time limit, so labels land in the same
# place on every run and an unchanged chart exports an unchanged file.
LABEL_ITERATIONS = 400

HEAT = LinearSegmentedColormap.from_list("paper_accent", [PAPER, ACCENT])


def usd_short(value, _pos=None):
    """Format a GDP-per-capita tick as $850 / $2.5k / $100k."""
    return f"${value / 1000:g}k" if value >= 1000 else f"${value:g}"


def log10_multiple(value, _pos=None):
    """Format a log10 change as the multiple it stands for (0.5 -> x3.2)."""
    return f"×{10**value:.2g}"


def _strip_panel(ax, grid_axis="both"):
    """Apply the shared panel styling: no spines, soft grid, quiet ticks."""
    ax.set_facecolor(PAPER)
    ax.grid(True, axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(which="both", length=0, colors=FAINT, labelsize=9)
    for spine in ax.spines.values():
        spine.set_visible(False)


def _titles(ax, title, subtitle):
    """Left-aligned title with a muted subtitle sitting above the axes."""
    ax.set_title(
        title,
        fontsize=13,
        color=INK,
        loc="left",
        pad=22 if subtitle else 12,
    )
    if subtitle:
        ax.text(
            0,
            1.02,
            subtitle,
            transform=ax.transAxes,
            fontsize=9,
            color=FAINT,
            va="bottom",
        )


def plot_top_countries(
    df,
    value_col,
    year,
    title,
    xlabel,
    n=10,
    largest=True,
    color=ACCENT,
    subtitle=None,
):
    """Horizontal bar chart of the highest or lowest countries in a year."""
    snapshot = df[df["Year"] == year]
    ranked = (
        snapshot.nlargest(n, value_col)
        if largest
        else snapshot.nsmallest(n, value_col)
    )

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.patch.set_facecolor(PAPER)
    ax.barh(ranked["Country Name"], ranked[value_col], color=color)
    ax.set_xlabel(xlabel, fontsize=10, color=MUTED)
    _titles(ax, title, subtitle)
    _strip_panel(ax, grid_axis="x")
    ax.invert_yaxis()
    fig.tight_layout()

    return fig


def plot_score_distribution(
    df,
    year,
    title,
    xlabel,
    subtitle=None,
):
    """Histogram showing how a score is spread across countries in one year."""
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.patch.set_facecolor(PAPER)
    ax.hist(
        df[df["Year"] == year]["Overall Score"].dropna(),
        bins=20,
        color="slateblue",
        edgecolor=PAPER,
        linewidth=0.8,
    )
    ax.set_xlabel(xlabel, fontsize=10, color=MUTED)
    ax.set_ylabel("Number of Countries", fontsize=10, color=MUTED)
    _titles(ax, title, subtitle)
    _strip_panel(ax, grid_axis="y")
    fig.tight_layout()

    return fig


def scatter_freedom_development(df):
    """Animated scatter of economic freedom against GDP per capita."""
    gdp_col = "GDP per capita (current US$)"

    return px.scatter(
        df,
        x="Overall Score",
        y=gdp_col,
        hover_name="Country Name",
        animation_frame="Year",
        log_y=True,
        range_y=[100, 250000],
        range_x=[0, 100],
        color=gdp_col,
    )


def choropleth_freedom(df):
    """Animated world map of the economic freedom score by country."""
    fig = px.choropleth(
        df,
        locations="Country Code",
        color="Overall Score",
        hover_name="Country Name",
        animation_frame="Year",
        color_continuous_scale="RdYlGn",
    )
    fig.update_layout(
        width=1100,
        height=650,
        title={
            "text": "Overall Score by Country",
            "x": 0.5,
            "xanchor": "center",
            "y": 0.95,
            "font": {"size": 25},
        },
    )
    fig.update_geos(projection_type="natural earth", showcoastlines=True)

    return fig


def plot_correlation_decomposition(
    decomposition,
    title,
    xlabel="Correlation with the outcome",
    subtitle=None,
):
    """Dumbbell chart contrasting between-country and within-country r.

    Takes the frame returned by `utils.correlation_decomposition`.
    """
    # Reversed so the strongest correlation lands at the top, as in barh.
    order = decomposition.iloc[::-1].assign(row=range(len(decomposition)))
    positive = order[order["between"] >= 0]
    negative = order[order["between"] < 0]

    fig, ax = plt.subplots(figsize=(10, 6.5))
    fig.patch.set_facecolor(PAPER)

    ax.axvline(0, color=MUTED, linewidth=1, zorder=2)
    ax.hlines(
        order["row"],
        order["within"],
        order["between"],
        color=GRID,
        linewidth=2.5,
        zorder=3,
    )
    ax.scatter(
        order["within"],
        order["row"],
        s=55,
        color=FAINT,
        edgecolor=PAPER,
        linewidth=1,
        zorder=4,
        label="Within country (country and year effects removed)",
    )
    ax.scatter(
        positive["between"],
        positive["row"],
        s=95,
        color=ACCENT,
        edgecolor=PAPER,
        linewidth=1,
        zorder=5,
        label="Between countries (long-run means)",
    )
    if not negative.empty:
        ax.scatter(
            negative["between"],
            negative["row"],
            s=95,
            color=ACCENT_NEG,
            edgecolor=PAPER,
            linewidth=1,
            zorder=5,
            label="Between countries, negative",
        )

    ax.set_yticks(order["row"])
    ax.set_yticklabels(order.index, fontsize=10, color=MUTED)
    ax.set_xlabel(xlabel, fontsize=10, color=MUTED)
    ax.margins(y=0.05)
    _titles(ax, title, subtitle)
    _strip_panel(ax, grid_axis="x")
    ax.legend(
        loc="lower right",
        frameon=False,
        fontsize=9,
        labelcolor=MUTED,
        handletextpad=0.4,
    )
    fig.tight_layout()

    return fig


def plot_change_scatter(
    changes,
    x_col,
    y_col,
    title,
    xlabel,
    ylabel,
    subtitle=None,
    y_formatter=None,
):
    """Scatter of two period changes, with the largest movers labelled.

    Takes the frame returned by `utils.period_change`. Only the eight
    largest gains and losses are labelled, to keep the panel readable.
    """
    movers = set(changes.nlargest(8, x_col).index) | set(
        changes.nsmallest(8, x_col).index
    )

    gained = changes[changes[x_col] >= 0]
    lost = changes[changes[x_col] < 0]

    fig, ax = plt.subplots(figsize=(10, 7))
    fig.patch.set_facecolor(PAPER)

    ax.axhline(0, color=GRID, linewidth=1.2, zorder=1)
    ax.axvline(0, color=GRID, linewidth=1.2, zorder=1)
    for subset, colour in ((gained, ACCENT), (lost, ACCENT_NEG)):
        ax.scatter(
            subset[x_col],
            subset[y_col],
            s=42,
            color=colour,
            edgecolor=PAPER,
            linewidth=0.8,
            zorder=3,
        )

    labelled = changes.loc[sorted(movers)]
    texts = [
        ax.text(
            row[x_col],
            row[y_col],
            country,
            fontsize=8,
            color=INK,
            zorder=4,
            path_effects=[pe.withStroke(linewidth=2.5, foreground=PAPER)],
        )
        for country, row in labelled.iterrows()
    ]

    ax.set_xlabel(xlabel, fontsize=10, color=MUTED)
    ax.set_ylabel(ylabel, fontsize=10, color=MUTED)
    ax.margins(0.08)
    if y_formatter:
        ax.yaxis.set_major_formatter(FuncFormatter(y_formatter))
    _titles(ax, title, subtitle)
    _strip_panel(ax)

    # Run last, so labels are nudged apart against the final axis scaling.
    adjust_text(
        texts,
        x=labelled[x_col].to_numpy(),
        y=labelled[y_col].to_numpy(),
        ax=ax,
        expand=(1.3, 1.5),
        force_text=(0.4, 0.6),
        max_move=25,
        iter_lim=LABEL_ITERATIONS,
        arrowprops={"arrowstyle": "-", "color": LEADER, "linewidth": 0.5},
    )
    fig.tight_layout()

    return fig


def plot_transition_matrix(matrix, title, xlabel, ylabel, subtitle=None):
    """Heatmap of counts moving between bands, with the diagonal outlined.

    Takes the crosstab returned by `utils.quantile_transitions`. Countries on
    the diagonal held their place relative to the rest of the world.
    """
    fig, ax = plt.subplots(figsize=(8, 6.5))
    fig.patch.set_facecolor(PAPER)

    values = matrix.to_numpy()
    mesh = ax.imshow(values, cmap=HEAT, aspect="auto")

    # Annotate every cell: the counts are the substance, the shading is only
    # there to make the diagonal readable at a glance.
    threshold = values.max() * 0.6
    for row in range(values.shape[0]):
        for col in range(values.shape[1]):
            ax.text(
                col,
                row,
                values[row, col],
                ha="center",
                va="center",
                fontsize=11,
                color=PAPER if values[row, col] > threshold else INK,
            )
        ax.add_patch(
            plt.Rectangle(
                (row - 0.5, row - 0.5),
                1,
                1,
                fill=False,
                edgecolor=ACCENT_NEG,
                linewidth=2,
            )
        )

    ax.set_xticks(range(len(matrix.columns)), matrix.columns, fontsize=10)
    ax.set_yticks(range(len(matrix.index)), matrix.index, fontsize=10)
    ax.set_xlabel(xlabel, fontsize=10, color=MUTED)
    ax.set_ylabel(ylabel, fontsize=10, color=MUTED)
    _titles(ax, title, subtitle)
    ax.grid(False)
    ax.tick_params(which="both", length=0, colors=FAINT)
    for spine in ax.spines.values():
        spine.set_visible(False)

    bar = fig.colorbar(mesh, ax=ax, shrink=0.8)
    # Counts, so half a country on the scale would be nonsense.
    bar.locator = MaxNLocator(integer=True)
    bar.update_ticks()
    bar.set_label("Number of countries", fontsize=9, color=MUTED)
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, colors=FAINT, labelsize=9)

    fig.tight_layout()

    return fig


def plot_continent_detail(snapshot, continents, year, gdp_col, subtitle=None):
    """Freedom vs GDP per capita by continent, labelled by ISO3 code."""
    fig, axes = plt.subplots(3, 2, figsize=(15, 19))
    fig.patch.set_facecolor(PAPER)

    for ax, continent in zip(axes.flat, continents, strict=True):
        countries = snapshot[snapshot["Continent"] == continent]

        ax.scatter(
            countries["Overall Score"],
            countries[gdp_col],
            s=42,
            color=ACCENT,
            edgecolor=PAPER,
            linewidth=0.8,
            zorder=2,
        )
        # The halo keeps the codes legible where they cross leader lines.
        texts = [
            ax.text(
                row["Overall Score"],
                row[gdp_col],
                row["Country Code"],
                fontsize=7,
                color=MUTED,
                zorder=3,
                path_effects=[pe.withStroke(linewidth=2.5, foreground=PAPER)],
            )
            for _, row in countries.iterrows()
        ]

        ax.set_title(
            f"{continent}  ·  {len(countries)} countries",
            fontsize=13,
            color=INK,
            loc="left",
            pad=10,
        )
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
        ax.yaxis.set_major_formatter(FuncFormatter(usd_short))
        ax.yaxis.set_minor_locator(LogLocator(base=10, subs=()))
        ax.margins(x=0.11, y=0.09)
        ax.set_xlabel("Economic Freedom Score", fontsize=9, color=MUTED)
        ax.set_ylabel("GDP per Capita (US$, log)", fontsize=9, color=MUTED)
        _strip_panel(ax)

        # Run last, so labels are nudged apart against the final axis scaling.
        adjust_text(
            texts,
            x=countries["Overall Score"].to_numpy(),
            y=countries[gdp_col].to_numpy(),
            ax=ax,
            expand=(1.25, 1.4),
            force_text=(0.4, 0.5),
            max_move=20,
            iter_lim=LABEL_ITERATIONS,
            arrowprops={"arrowstyle": "-", "color": LEADER, "linewidth": 0.5},
        )

    fig.suptitle(
        f"Economic Freedom vs GDP per Capita, within each continent ({year})",
        fontsize=17,
        color=INK,
        y=0.995,
    )
    if subtitle:
        fig.text(0.5, 0.972, subtitle, ha="center", fontsize=10, color=FAINT)

    fig.tight_layout(rect=[0, 0, 1, 0.968], h_pad=3.5, w_pad=3)

    return fig
