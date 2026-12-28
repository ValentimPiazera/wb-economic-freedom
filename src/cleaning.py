"""Reshaping and matching steps for the two raw sources.

Each function returns a new frame, so a notebook cell can be re-run without
compounding earlier edits.
"""

import pandas as pd
import pycountry_convert as pc

# World Bank spelling to Heritage spelling.
COUNTRY_NAME_MAPPING = {
    "Korea, Rep.": "South Korea",
    "Slovak Republic": "Slovakia",
    "Turkiye": "Türkiye",
    "Russian Federation": "Russia",
    "Hong Kong SAR, China": "Hong Kong",
    "Somalia, Fed. Rep.": "Somalia",
    "Venezuela, RB": "Venezuela",
    "Bahamas, The": "The Bahamas",
    "Syrian Arab Republic": "Syria",
    "Cote d'Ivoire": "Côte d'Ivoire",
    "Micronesia, Fed. Sts.": "Micronesia",
    "Myanmar": "Burma",
    "Gambia, The": "The Gambia",
    "Viet Nam": "Vietnam",
    "St. Vincent and the Grenadines": "Saint Vincent and the Grenadines",
    "Congo, Rep.": "Republic of Congo",
    "St. Lucia": "Saint Lucia",
    "Egypt, Arab Rep.": "Egypt",
    "Lao PDR": "Laos",
    "Congo, Dem. Rep.": "Democratic Republic of Congo",
    "Korea, Dem. People's Rep.": "North Korea",
    "Macao SAR, China": "Macau",
    "Czechia": "Czech Republic",
    "Yemen, Rep.": "Yemen",
    "Iran, Islamic Rep.": "Iran",
    "Sao Tome and Principe": "São Tomé and Príncipe",
    "Philippines": "The Philippines",
}

# The two ISO3 codes in this dataset that pycountry_convert cannot resolve:
# Kosovo's is user-assigned rather than official, and Timor-Leste is missing
# from the library's continent table.
CONTINENT_OVERRIDES = {
    "XKX": "Europe",
    "TLS": "Asia",
}

# The Index sub-components kept after cleaning; Fiscal Health and Judicial
# Effectiveness are dropped in Part VI of I-cleaning.ipynb.
FREEDOM_COMPONENTS = [
    "Property Rights",
    "Government Integrity",
    "Tax Burden",
    "Government Spending",
    "Business Freedom",
    "Labor Freedom",
    "Monetary Freedom",
    "Trade Freedom",
    "Investment Freedom",
    "Financial Freedom",
]


def compare_countries(wb_names, ef_names):
    """List the names each source has and the other lacks."""
    wb, ef = set(wb_names.dropna()), set(ef_names.dropna())

    return sorted(wb - ef), sorted(ef - wb)


def melt_years(df, id_vars):
    """Melt the year columns into rows, turning "2001 [YR2001]" into 2001."""
    df_long = df.melt(id_vars=id_vars, var_name="Year", value_name="Value")
    df_long["Year"] = df_long["Year"].str[:4].astype(int)

    return df_long


def pivot_indicators(df, index_cols):
    """Pivot indicators into columns, one row per country-year.

    Rows without a country code, such as the export's metadata footer, drop
    out here.
    """
    df_wide = df.pivot_table(
        index=index_cols,
        columns="Series Name",
        values="Value",
        aggfunc="first",
    ).reset_index()
    df_wide.columns.name = None

    return df_wide


def code_to_continent(code):
    """Resolve an ISO3 country code to a continent name, or NA if unknown."""
    if code in CONTINENT_OVERRIDES:
        return CONTINENT_OVERRIDES[code]

    # KeyError for unknown codes, TypeError for anything not a string.
    try:
        alpha2 = pc.country_alpha3_to_country_alpha2(code)
        continent_code = pc.country_alpha2_to_continent_code(alpha2)
    except (KeyError, TypeError):
        return pd.NA

    return pc.convert_continent_code_to_continent_name(continent_code)


def add_continent_column(df):
    """Add a Continent column derived from each row's ISO3 code.

    Follows the six-continent model: Central America and the Caribbean fall
    under North America, Russia under Europe, Türkiye and the Caucasus under
    Asia.
    """
    return df.assign(Continent=df["Country Code"].map(code_to_continent))
