from __future__ import annotations
import streamlit as st
from components import (
    render_tab_explorer,
    render_tab_growth,
    render_tab_overview,
    render_tab_profile,
    render_top_slicers,
)
from components.crossfilter import sync_cross_filters_with_slicers
from config import inject_global_css
from utils import load_population_data


def main() -> None:
    st.set_page_config(
        page_title="World Bank - Global Population Analytics",
        page_icon="🌍",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    inject_global_css()

    # Header
    st.title("World Bank - Global Population Analytics")
    st.caption(
        "Analytical consumption layer • Powered by Azure Data Factory, "
        "ADLS Gen2 & Databricks Medallion Lakehouse (1960-2025)"
    )
    st.caption(
        "Independent portfolio project using World Bank Open Data. "
        "Not affiliated with or endorsed by the World Bank.",
        help=(
            "**Data source & attribution**  \n"
            "**Population data:** World Development Indicators (SP.POP.TOTL), "
            "retrieved through the World Bank API v2.  \n"
            "**Country metadata:** World Bank Country API.  \n"
            "**Retrieved:** November 2026.  \n"
            "**Project:** Independent portfolio project; not affiliated with or "
            "endorsed by the World Bank."
        ),
    )

    # Load Gold layer data
    df = load_population_data()

    # Power BI-style Slicers
    selected_year, selected_regions, selected_incomes = render_top_slicers(df)
    sync_cross_filters_with_slicers(
        selected_year,
        selected_regions,
        selected_incomes,
    )

    # Apply dimension filters
    df_dim = df[
        df["current_region"].isin(selected_regions)
        & df["current_income_group"].isin(selected_incomes)
    ].copy()
    df_year = df_dim[df_dim["year"] == selected_year].copy()

    # 4-Pages (mirrors Power BI pages)
    tab_overview, tab_growth, tab_explorer, tab_profile = st.tabs(
        [
            "📊 Global Overview",
            "📈 Growth Dynamics & Trends",
            "🔎 Economy Explorer",
            "🧭 Economy Profile",
        ],
        key="main_navigation",
        on_change="rerun",
    )

    with tab_overview:
        render_tab_overview(df, df_dim, df_year, selected_year)

    with tab_growth:
        render_tab_growth(df_dim, df_year, selected_year)

    with tab_explorer:
        render_tab_explorer(df_year, selected_year)

    with tab_profile:
        render_tab_profile(df_dim, selected_year)


if __name__ == "__main__":
    main()
