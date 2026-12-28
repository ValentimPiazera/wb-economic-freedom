# wb-economic-freedom

World Bank development indicators merged with the Heritage Foundation's Index of Economic Freedom, covering 185 countries from 2001 to 2025. The question behind it is whether economic freedom tracks with prosperity, and the answer depends on whether you compare countries with each other or a country with its own past.

![Correlation of each freedom component with GDP per capita, between and within countries](figures/06-correlation-decomposition.png)

## What the data shows

1. **Freer countries are, on the whole, richer countries.** The Overall Score correlates 0.71 with log GDP per capita across countries (0.79 in 2025 alone), and the pattern holds inside every continent.
2. **Within a country, most of that goes away.** Once each country's own average and each year's global average are removed, 0.24 is left. Comparing 2001 with 2024 directly gives 0.41.
3. **One component beats the total.** `Government Integrity` alone correlates 0.83, against 0.71 for the score it feeds into. `Government Spending` and `Tax Burden` run the other way, partly because Heritage computes both from ratios to GDP.
4. **Geography accounts for about half the spread in income**, and countries move slowly: 40% end 2024 in the freedom quintile they started 2001 in.

![Change in freedom score against change in GDP per capita, 2001 to 2024](figures/07-freedom-change-vs-gdp-change.png)

None of this is causal. Rich states can afford the clean administration and independent courts the Index rewards, GDP is in current US dollars, and data tends to go missing where things go wrong. Part V of the analysis notebook sets out the limits.

There is no predictive model here on purpose. Scores barely move from year to year, and the components add up to the score they would be predicting, so a model would look better than it is.

## The notebooks

1. [`I-cleaning.ipynb`](notebooks/I-cleaning.ipynb): two messy sources reconciled into one table, with the reason for each decision.
2. [`II-analysis.ipynb`](notebooks/II-analysis.ipynb): rankings, continent panels, the between/within comparison and mobility over time. Two of its charts are interactive and do not render on GitHub; open the notebook in Colab to see them.

## The data

| Source | File |
| --- | --- |
| [World Bank, World Development Indicators](https://databank.worldbank.org/source/world-development-indicators) | `data/raw/world_bank_indicators.csv` |
| [Heritage Foundation, Index of Economic Freedom](https://www.heritage.org/index/) | `data/raw/economic_freedom_data.csv` |

The result is `data/processed/wb_economic_freedom_merged.csv`: 4,581 country-years × 25 columns. It holds nine World Bank indicators, the Overall Score with ten of its components (0 to 100, higher meaning freer), and two derived columns, `GDP per capita` and `Continent`. Nothing is imputed, so a blank cell means the source did not report it. The World Bank's own definitions are in `data/reference/world_bank_metadata.csv`.

Worth knowing before using it:

- **`Tax Burden` and `Government Spending` are inverted.** A high number means *low* taxes and *low* spending.
- **`Labor Freedom` is empty from 2001 to 2004**, because the component joined the Index later.
- **`School enrollment` is a gross ratio**, so it can exceed 100%. It is 31% missing overall and almost empty for 2025.
- **`Foreign direct investment` is dominated by financial centres.** Liechtenstein, Malta, Cyprus and Luxembourg reach several hundred percent of GDP.
- **`Life expectancy` has no 2025 values**, and two implausible readings for the Central African Republic (2009 and 2022) were blanked.
- **The years are slightly offset.** The Index for year *N* is graded on data up to roughly mid-*N-1*.
- **2025 is provisional.** The World Bank extract is dated 07/01/2026.

Three columns were dropped for being more than 60% empty: the $3.00 poverty headcount, `Fiscal Health` and `Judicial Effectiveness`. Countries present in only one source, such as Taiwan, South Sudan and Greenland, are not in the table.

## Running it

```bash
pip install -r requirements.txt
```

Run `I-cleaning.ipynb` first; it writes the CSV that `II-analysis.ipynb` reads. The first cell of each notebook moves to the repository root, and on Colab or Kaggle it also clones the project (on Kaggle, turn on *Settings → Internet* first).

```text
data/        raw sources, the merged table, indicator definitions
notebooks/   the narrative
src/         cleaning.py, utils.py (panel statistics), viz.py (charts)
tests/       pytest suite for src/
figures/     the eight static charts, written by II-analysis
```

For development, install `requirements-dev.txt`, then:

```bash
pytest
ruff check src tests notebooks
ruff format --check src tests
```

## Built with

pandas for the data, matplotlib and adjustText for the static charts, plotly for the two interactive ones, and pycountry_convert for continents.

The project layout and the habit of testing `src/` come from *Software Engineering for Data Scientists* (Catherine Nelson); the pandas idiom comes from *Python for Data Analysis*, 3rd edition (Wes McKinney). Claude (Anthropic) worked alongside me on interpreting the data and reviewing the code and conclusions.

## License

The data comes from the World Bank (CC BY-4.0) and the Heritage Foundation. The code is under the [MIT License](LICENSE).
