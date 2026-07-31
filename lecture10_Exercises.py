
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="CO2 Dashboard", page_icon="🌱", layout="wide")

# ── Data ──────────────────────────────────────────────────────────────────────
# @st.cache_data: Streamlit reruns the entire script on every widget interaction.
# Without caching, the CSV is read from disk on every interaction — slow and wasteful.
# cache_data stores the result after the first run and reuses it until the file changes.
@st.cache_data
def load_data():
    path = Path(__file__).parent.parent / 'data' / 'co2_emissions.csv'
    df = pd.read_csv(path)
    df['Date'] = pd.to_datetime(df['Year'].astype(str) + '-01-01')
    return df

df = load_data()

st.title("🌱 CO2 Emissions Explorer")
st.caption("Source: Our World in Data — ourworldindata.org/co2-emissions")

# ── TASK 1: Sidebar with 5 widgets ────────────────────────────────────────────
#   a) st.selectbox for Region (with 'All')
#   b) st.multiselect for Countries (updates based on region — chained)
#   c) st.date_input for date range (two-handle; convert years to Jan-1 dates)
#   d) st.radio for Metric: "Total CO2 (Mt)" vs "CO2 per capita"
#   e) st.checkbox labelled "Show only top emitter highlighted"
#
# Guards:
#   - empty countries → st.warning + st.stop()
#   - incomplete date_input → st.warning + st.stop()
# Convert date_input result to pd.Timestamp before filtering.
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Filters")

    # Region filter
    regions = ['All'] + sorted(df['Region'].unique())
    selected_region = st.selectbox("Region", regions)

    # Chained country filter
    if selected_region == "All":
        country_options = sorted(df['Country'].unique())
    else:
        country_options = sorted(
            df[df['Region'] == selected_region]['Country'].unique()
        )

    selected_countries = st.multiselect(
        "Countries",
        country_options,
        default=country_options[:3]
    )

    # Stop if no country is selected
    if not selected_countries:
        st.warning("Select at least one country.")
        st.stop()

    # Date range
    date_range = st.date_input(
        "Date range",
        value=(df['Date'].min().date(), df['Date'].max().date()),
        min_value=df['Date'].min().date(),
        max_value=df['Date'].max().date()
    )

    # Stop if only one date is selected
    if len(date_range) != 2:
        st.warning("Select a start and end date.")
        st.stop()

    # Metric selection
    metric = st.radio(
        "Metric",
        ["Total CO2 (Mt)", "CO2 per capita"]
    )

    # Highlight option
    highlight = st.checkbox("Show only top emitter highlighted")


# filtered = ...  # apply all filters and store here


# ── TASK 2: Filter summary caption ────────────────────────────────────────────
# Show: "X countries | Region | Date range | Metric"
# BBD rule: always show users how many records match current filters
# ─────────────────────────────────────────────────────────────────────────────
st.caption(
    f"{len(selected_countries)} countries | "
    f"{selected_region} | "
    f"{date_range[0]} to {date_range[1]} | "
    f"{metric}"
)


# ── TASK 3: Two charts reacting to ALL filters ────────────────────────────────
#   Left: line chart — selected metric over time, one line per country
#         If "Show only top emitter highlighted" checkbox is on:
#           - grey all lines except the highest emitter in the date range
#           - label that country at the end of its line (SWD grey-and-highlight)
#   Right: bar chart — ranking for the last year in selected date range
#
# BBD colour requirement: name the colour type in a comment next to each chart
# SWD requirements: white background, insight title, use_container_width=True
# ─────────────────────────────────────────────────────────────────────────────
col_left, col_right = st.columns([2, 1])

with col_left:

    if highlight:

        totals = filtered.groupby("Country")[y_col].sum()
        top_country = totals.idxmax()

        color_map = {
            country: ("red" if country == top_country else "lightgray")
            for country in selected_countries
        }

        fig = px.line(
            filtered,
            x="Date",
            y=y_col,
            color="Country",
            color_discrete_map=color_map,
            labels={y_col: y_label},
            title=f"{metric} Over Time"
        )

    else:

        fig = px.line(
            filtered,
            x="Date",
            y=y_col,
            color="Country",
            labels={y_col: y_label},
            title=f"{metric} Over Time"
        )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white"
    )

    st.plotly_chart(fig, use_container_width=True)

with col_right:

    latest_year = filtered["Year"].max()

    latest = filtered[
        filtered["Year"] == latest_year
    ].sort_values(y_col)

    fig2 = px.bar(
        latest,
        x=y_col,
        y="Country",
        orientation="h",
        title=f"{latest_year} Ranking",
        color_discrete_sequence=["steelblue"]
    )

    fig2.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white"
    )

    st.plotly_chart(fig2, use_container_width=True)


# ── EXTENSION: KPI row above the charts ───────────────────────────────────────
#   - Total CO2 in last year of selected range (sum across selected countries)
#   - % change from first to last year
#   - Country with highest emissions in last year
# ─────────────────────────────────────────────────────────────────────────────
latest_year = filtered["Year"].max()

latest = filtered[filtered["Year"] == latest_year]

first_year = filtered["Year"].min()

first_total = filtered[filtered["Year"] == first_year][y_col].sum()

last_total = latest[y_col].sum()

change = ((last_total - first_total) / first_total * 100) if first_total != 0 else 0

top_country = latest.sort_values(y_col, ascending=False).iloc[0]["Country"]

k1, k2, k3 = st.columns(3)

k1.metric("Total CO₂", f"{last_total:,.0f}")

k2.metric("% Change", f"{change:.1f}%")

k3.metric("Top Country", top_country)