from __future__ import annotations
import streamlit as st
from utils.metrics import format_human_number


def render_overview_kpis(kpis: dict) -> None:
    """Renders the 4 top KPI cards for Page 1 (Global Overview)."""
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        label="Total Population",
        value=format_human_number(kpis["total_population"]),
        height="stretch",
        help=(
            "Sum of population across economies matching the selected region and "
            "income-group filters."
        ),
    )

    global_yoy = kpis["global_yoy_pct"]
    delta_pp = kpis["global_yoy_delta_pp"]
    c2.metric(
        label="Global YoY Growth",
        value=f"{global_yoy:.2f}%" if global_yoy is not None else "N/A",
        delta=f"{delta_pp:+.2f} pp vs prev year" if delta_pp is not None else None,
        delta_color="off",
        delta_arrow="off",
        height="stretch",
        help="""Population growth across all individually available economies,
        regardless of the selected region and income-group filters.""",
    )

    c3.metric(
        label="Economies Analyzed",
        value=f"{kpis['economies_analyzed']:,}",
        height="stretch",
        help=(
            "Number of economies matching the selected region and income-group "
            "filters."
        ),
    )

    c4.metric(
        label="Largest Region",
        value=f"{kpis['largest_region_share']:.1f}%",
        delta=kpis["largest_region_name"],
        delta_color="off",
        delta_arrow="off",
        height="stretch",
        help="Percentage of total population in the largest region.",
    )


def render_growth_kpis(kpis: dict) -> None:
    """Renders the 4 top KPI cards for Page 2 (Growth Dynamics & Trends)."""
    c1, c2, c3, c4 = st.columns(4)

    pop_added = kpis["population_added_yoy"]
    c1.metric(
        label="Population Added YoY",
        value=(
            format_human_number(pop_added)
            if pop_added is not None
            else "N/A (Base Year)"
        ),
        height="stretch",
        help=(
            "Total population added across all economies matching the selected region "
            "and income-group filters."
        ),
    )

    group_yoy = kpis["group_yoy_pct"]
    c2.metric(
        label="Filtered Group YoY Growth",
        value=f"{group_yoy:.2f}%" if group_yoy is not None else "N/A",
        height="stretch",
        help=(
            "Population growth across all economies matching the selected region "
            "and income-group filters."
        ),
    )

    avg_yoy = kpis["avg_economy_yoy_pct"]
    c3.metric(
        label="Avg Economy YoY Growth",
        value=f"{avg_yoy:.2f}%" if avg_yoy is not None else "N/A",
        height="stretch",
        help="""
        Represents the unweighted arithmetic average of year-over-year population growth
        rates across economies
        with available data for the reference year.

        Each economy contributes equally to the calculation, regardless of its
        population size. Therefore,
        this metric differs from the Global YoY Growth Rate, which reflects the change
        in total population.
        """,
    )

    cagr = kpis["cagr_1960_pct"]
    c4.metric(
        label="Population CAGR (1960–Selected)",
        value=f"{cagr:.2f}%" if cagr is not None else "N/A",
        height="stretch",
        help="""
        Compound Annual Growth Rate (CAGR) of population from 1960 to the selected year,
        across all economies matching the selected region and income-group filters.
        """,
    )
