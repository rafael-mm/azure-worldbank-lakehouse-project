from __future__ import annotations
from functools import partial

import pandas as pd
import plotly.express as px
import streamlit as st
from config.theme import (
    CHOROPLETH_SCALE,
    INCOME_GROUP_COLORS,
    THEME,
    apply_plotly_theme,
)
from utils.metrics import compute_overview_kpis, format_human_number
from utils.plotly import _hover_label, _prepare_hover_data
from ..crossfilter import (
    filter_page_data,
    render_page_cross_filter,
    update_cross_filter_from_chart,
)
from ..kpi_cards import render_overview_kpis
from ._shared import _region_color_map


def render_tab_overview(
    df_full: pd.DataFrame,
    df_dim: pd.DataFrame,
    df_year: pd.DataFrame,
    selected_year: int,
) -> None:
    """
    Page 1: Global Population Analytics (KPIs + Choropleth + Top 10 +
    Regional/Income Breakdown).
    """
    page = "overview"
    kpis = compute_overview_kpis(
        df_full,
        filter_page_data(df_dim, page),
        selected_year,
    )
    render_overview_kpis(kpis)
    st.divider()
    render_page_cross_filter(page)

    col_map, col_top10 = st.columns([1.3, 1])

    # Map
    with col_map:
        st.subheader(f"Global Population Distribution ({selected_year})")
        df_map_source = filter_page_data(df_year, page, "map")
        df_map, _, map_labels = _prepare_hover_data(
            df_map_source,
            number_fields=("population",),
            percentage_fields=("yoy_growth_percentage",),
        )
        map_labels.update(
            {
                "current_region": _hover_label("current_region"),
                "current_income_group": _hover_label("current_income_group"),
                "country_name": _hover_label("country_name"),
                "country_code": _hover_label("country_code"),
            }
        )
        fig_map = px.choropleth(
            df_map,
            locations="country_code",
            locationmode="ISO-3",
            color="population",
            hover_name="country_name",
            labels=map_labels,
            custom_data=[
                "_population_hover",
                "_yoy_growth_percentage_hover",
                "current_region",
                "current_income_group",
                "country_code",
            ],
            color_continuous_scale=CHOROPLETH_SCALE,
        )
        fig_map.update_traces(
            hovertemplate=(
                "<b>%{hovertext}</b><br><br>"
                "Population: %{customdata[0]}<br>"
                "YoY Growth (%): %{customdata[1]}<br>"
                "Current Region: %{customdata[2]}<br>"
                "Income Group: %{customdata[3]}<extra></extra>"
            )
        )
        fig_map.update_geos(
            showframe=False,
            showcoastlines=True,
            coastlinecolor=THEME["border"],
            showland=True,
            landcolor=THEME["surface_light"],
            bgcolor=THEME["card_bg"],
            projection_type="natural earth",
        )
        fig_map.update_coloraxes(colorbar_title="Population")
        apply_plotly_theme(fig_map, height=420, show_legend=False)
        st.plotly_chart(
            fig_map,
            width="stretch",
            key="overview_map",
            on_select=partial(
                update_cross_filter_from_chart,
                page=page,
                source="map",
                dimension="country_code",
                chart_key="overview_map",
            ),
            selection_mode=["points", "box", "lasso"],
            alt=f"Population distribution by economy in {selected_year}",
        )

    # Top 10 Bar Chart
    with col_top10:
        st.subheader(f"Top 10 Economies by Population ({selected_year})")

        top10 = (
            filter_page_data(df_year, page, "top10")
            .nlargest(10, "population")
            .sort_values("population", ascending=True)
            .copy()
        )
        top10, _, _ = _prepare_hover_data(
            top10,
            number_fields=("population",),
            percentage_fields=("yoy_growth_percentage",),
        )

        top10["population_label"] = top10["population"].apply(format_human_number)

        fig_top10 = px.bar(
            top10,
            x="population",
            y="country_name",
            orientation="h",
            text="population_label",
            color_discrete_sequence=[THEME["accent"]],
            custom_data=[
                "_population_hover",
                "_yoy_growth_percentage_hover",
                "current_region",
                "current_income_group",
                "country_code",
            ],
        )

        fig_top10.update_traces(
            texttemplate="<b>%{text}</b>",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Economy: %{y}<br>"
                "Population: %{customdata[0]}<br>"
                "YoY Growth (%): %{customdata[1]}<br>"
                "Current Region: %{customdata[2]}<br>"
                "Income Group: %{customdata[3]}<extra></extra>"
            ),
        )

        fig_top10.update_layout(
            xaxis_title="Population",
            yaxis_title="",
        )

        apply_plotly_theme(fig_top10, height=420, show_legend=False)
        st.plotly_chart(
            fig_top10,
            width="stretch",
            key="overview_top10",
            on_select=partial(
                update_cross_filter_from_chart,
                page=page,
                source="top10",
                dimension="country_code",
                chart_key="overview_top10",
            ),
            selection_mode=["points", "box", "lasso"],
            alt=f"Population ranking of the ten largest economies in {selected_year}",
        )

    st.subheader(f"Population Share Breakdown ({selected_year})")
    st.caption(
        "These breakdown charts respond to selections elsewhere on this page, "
        "but cannot initiate cross-filters."
    )
    col_reg, col_inc = st.columns(2)

    # Circular Ring by Region
    with col_reg:
        df_reg = (
            filter_page_data(df_year, page, "region_share")
            .groupby("current_region", as_index=False)["population"]
            .sum()
            .sort_values("population", ascending=False)
        )
        df_reg, _, _ = _prepare_hover_data(df_reg, number_fields=("population",))
        region_color_map, unmapped_regions = _region_color_map(df_reg["current_region"])
        if unmapped_regions:
            st.warning(
                "No theme color is configured for these regions: "
                f"{', '.join(unmapped_regions)}. Using the accent color."
            )
        fig_reg = px.pie(
            df_reg,
            names="current_region",
            values="population",
            hole=0.55,
            color="current_region",
            color_discrete_map=region_color_map,
            title="By Current Region",
            labels={"current_region": _hover_label("current_region")},
        )
        fig_reg.update_traces(
            text=df_reg["_population_hover"].tolist(),
            textposition="inside",
            texttemplate="<b>%{percent}</b>",
            hovertemplate=(
                "Current Region: %{label}<br>"
                "Population: %{text}<br>"
                "Share: %{percent}<extra></extra>"
            ),
        )
        apply_plotly_theme(fig_reg, height=360)
        st.plotly_chart(
            fig_reg,
            width="stretch",
            alt=f"Population share by world region in {selected_year}",
        )

    # Circular Ring by Income Group
    with col_inc:
        df_inc = (
            filter_page_data(df_year, page, "income_share")
            .groupby("current_income_group", as_index=False)["population"]
            .sum()
            .sort_values("population", ascending=False)
        )
        df_inc, _, _ = _prepare_hover_data(df_inc, number_fields=("population",))
        fig_inc = px.pie(
            df_inc,
            names="current_income_group",
            values="population",
            hole=0.55,
            color="current_income_group",
            color_discrete_map=INCOME_GROUP_COLORS,
            title="By Current Income Group",
            labels={"current_income_group": _hover_label("current_income_group")},
        )
        fig_inc.update_traces(
            text=df_inc["_population_hover"].tolist(),
            textposition="inside",
            texttemplate="<b>%{percent}</b>",
            hovertemplate=(
                "Income Group: %{label}<br>"
                "Population: %{text}<br>"
                "Share: %{percent}<extra></extra>"
            ),
        )
        apply_plotly_theme(fig_inc, height=360)
        st.plotly_chart(
            fig_inc,
            width="stretch",
            alt=f"Population share by income group in {selected_year}",
        )
