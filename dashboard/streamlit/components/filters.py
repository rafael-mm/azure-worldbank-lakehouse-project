from __future__ import annotations
import pandas as pd
import streamlit as st


def _reset_top_slicers(default_year: int) -> None:
    st.session_state["slicer_year"] = default_year
    st.session_state["slicer_region"] = []
    st.session_state["slicer_income"] = []


def render_top_slicers(df: pd.DataFrame) -> tuple[int, list[str], list[str]]:
    """
    Renders slicers at the top of the canvas mirroring Power BI.
    """
    years = sorted(df["year"].unique(), reverse=True)
    regions = sorted(df["current_region"].dropna().unique())
    incomes = sorted(df["current_income_group"].dropna().unique())

    with st.container(border=True):
        col_year, col_region, col_income, col_reset = st.columns(
            [1, 2, 2, 1.2],
            vertical_alignment="bottom",
        )

        with col_year:
            selected_year = st.selectbox(
                "Reference Year",
                options=years,
                index=0,
                key="slicer_year",
            )

        with col_region:
            selected_regions = st.multiselect(
                "Current Region",
                options=regions,
                default=[],
                placeholder="All Regions",
                key="slicer_region",
            )

        with col_income:
            selected_incomes = st.multiselect(
                "Current Income Group",
                options=incomes,
                default=[],
                placeholder="All Income Groups",
                key="slicer_income",
            )

        with col_reset:
            st.button(
                "Reset Filters",
                width="stretch",
                on_click=_reset_top_slicers,
                args=(int(years[0]),),
            )

    effective_regions = selected_regions if selected_regions else regions
    effective_incomes = selected_incomes if selected_incomes else incomes

    return int(selected_year), effective_regions, effective_incomes
