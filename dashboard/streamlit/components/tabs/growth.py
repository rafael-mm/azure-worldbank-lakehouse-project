from __future__ import annotations
from functools import partial

import pandas as pd
import plotly.express as px
import streamlit as st
from config.theme import INCOME_GROUP_COLORS, THEME, apply_plotly_theme
from ..crossfilter import (
    filter_page_data,
    render_page_cross_filter,
    update_cross_filter_from_chart,
)
from utils.metrics import (
    compute_growth_kpis,
    compute_population_index,
    format_human_number,
)
from utils.plotly import _hover_label, _prepare_hover_data
from ..kpi_cards import render_growth_kpis
from ._shared import _region_color_map, _short_region_label


def render_tab_growth(
    df_dim: pd.DataFrame,
    df_year: pd.DataFrame,
    selected_year: int,
) -> None:
    """Page 2: Growth KPIs, regional trends, and country-level growth comparisons."""
    page = "growth"
    kpis = compute_growth_kpis(
        filter_page_data(df_dim, page),
        selected_year,
    )
    render_growth_kpis(kpis)
    st.divider()
    render_page_cross_filter(page)

    region_color_map, unmapped_regions = _region_color_map(df_dim["current_region"])
    if unmapped_regions:
        st.warning(
            "No theme color is configured for these regions: "
            f"{', '.join(unmapped_regions)}. Using the accent color."
        )

    selector_trend_col = st.columns(1)
    with selector_trend_col[0]:
        trend_mode = st.segmented_control(
            "Trend Measure",
            options=["Absolute Population", "Population Index (1960 = 100)"],
            default="Absolute Population",
            key="growth_trend_mode",
        )

    title_trend_col, title_scatter_col, title_region_change_col = st.columns(
        [1.25, 1, 1]
    )
    with title_trend_col:
        st.markdown("#### Regional Population Trends (1960–2025)")
    with title_scatter_col:
        st.markdown("#### Population vs Growth")
    with title_region_change_col:
        st.markdown("#### YoY Population Change by Region")

    trend_col, scatter_col, region_change_col = st.columns([1.25, 1, 1])

    # Time Series Line Chart for Populational Trends by Region
    with trend_col:
        df_region_ts = (
            filter_page_data(df_dim, page, "trend")
            .groupby(["year", "current_region"], as_index=False)["population"]
            .sum()
            .sort_values(["current_region", "year"])
        )

        if trend_mode == "Population Index (1960 = 100)":
            df_region_ts = compute_population_index(df_region_ts, "current_region")
            y_col = "population_index_1960"
            y_label = "Index (1960 = 100)"
            df_region_ts["_hover_value"] = df_region_ts[y_col].map(
                lambda value: f"{value:,.2f}" if pd.notna(value) else "N/A"
            )
        else:
            y_col = "population"
            y_label = "Population"
            df_region_ts["_hover_value"] = df_region_ts[y_col].map(format_human_number)

        fig_trend = px.line(
            df_region_ts,
            x="year",
            y=y_col,
            color="current_region",
            color_discrete_map=region_color_map,
            custom_data=["_hover_value", "current_region"],
            labels={
                "year": _hover_label("year"),
                y_col: (
                    "Population"
                    if y_col == "population"
                    else _hover_label("population_index_1960")
                ),
                "current_region": _hover_label("current_region"),
            },
        )
        fig_trend.update_traces(
            hovertemplate=(
                "<b>%{fullData.name}</b><br>"
                "Year: %{x}<br>"
                f"{y_label}: %{{customdata[0]}}"
                "<extra></extra>"
            )
        )
        line_endpoints = []
        for trace in fig_trend.data:
            trace.line.color = region_color_map.get(str(trace.name), THEME["accent"])
            if len(trace.x) and len(trace.y):
                line_endpoints.append(
                    (
                        trace.x[-1],
                        float(trace.y[-1]),
                        str(trace.name),
                        trace.line.color,
                    )
                )

        line_endpoints.sort(key=lambda point: point[1])
        for index, (year, population, region, color) in enumerate(line_endpoints):
            vertical_offset = (index - (len(line_endpoints) - 1) / 2) * 14
            fig_trend.add_annotation(
                x=year,
                y=population,
                text=_short_region_label(region),
                xref="x",
                yref="y",
                xanchor="left",
                yanchor="middle",
                xshift=6,
                yshift=vertical_offset,
                showarrow=False,
                font={"size": 9, "color": color},
            )

        fig_trend.add_vline(
            x=selected_year,
            line_dash="dash",
            line_color=THEME["text_muted"],
            annotation_text=f"Selected: {selected_year}",
            annotation_position="top left",
        )
        fig_trend.update_layout(
            xaxis_title="Year",
            yaxis_title=y_label,
            showlegend=False,
        )
        if not df_region_ts.empty:
            fig_trend.update_xaxes(
                range=[
                    df_region_ts["year"].min(),
                    df_region_ts["year"].max() + 20,
                ]
            )
        apply_plotly_theme(fig_trend, height=420, show_legend=False)
        st.plotly_chart(
            fig_trend,
            width="stretch",
            key="growth_trend",
            on_select=partial(
                update_cross_filter_from_chart,
                page=page,
                source="trend",
                dimension="current_region",
                chart_key="growth_trend",
            ),
            selection_mode=["points", "box", "lasso"],
            alt="Historical population trends by world region",
        )

    # Scatter Plot
    with scatter_col:
        df_scatter = filter_page_data(df_year, page, "scatter").dropna(
            subset=["population", "yoy_growth_percentage", "current_income_group"]
        )
        df_scatter = df_scatter[df_scatter["population"] > 0]

        if df_scatter.empty:
            st.info("No country growth data is available for this selection.")
        else:
            df_scatter, scatter_hover_data, scatter_labels = _prepare_hover_data(
                df_scatter,
                number_fields=("population",),
                percentage_fields=("yoy_growth_percentage",),
            )
            scatter_hover_data.update(
                {
                    "current_region": True,
                    "current_income_group": True,
                    "country_code": True,
                }
            )
            scatter_labels.update(
                {
                    "country_name": _hover_label("country_name"),
                    "current_region": _hover_label("current_region"),
                    "current_income_group": _hover_label("current_income_group"),
                }
            )
            fig_scatter = px.scatter(
                df_scatter,
                x="population",
                y="yoy_growth_percentage",
                color="current_income_group",
                color_discrete_map=INCOME_GROUP_COLORS,
                hover_name="country_name",
                hover_data=scatter_hover_data,
                labels=scatter_labels,
            )
            fig_scatter.update_traces(
                hovertemplate=(
                    "<b>%{hovertext}</b><br><br>"
                    "Income Group: %{customdata[3]}<br>"
                    "Population: %{customdata[0]}<br>"
                    "YoY Growth (%): %{customdata[1]}<br>"
                    "Current Region: %{customdata[2]}<extra></extra>"
                )
            )
            fig_scatter.update_xaxes(type="log")
            fig_scatter.update_yaxes(ticksuffix="%")
            fig_scatter.update_layout(
                xaxis_title="Total Population (log scale)",
                yaxis_title="YoY Growth (%)",
                legend_title="Income Group",
            )
            apply_plotly_theme(fig_scatter, height=420)
            fig_scatter.update_layout(
                legend={
                    "orientation": "h",
                    "x": 0.0,
                    "xanchor": "left",
                    "y": 1.06,
                    "yanchor": "bottom",
                    "entrywidth": 0.48,
                    "entrywidthmode": "fraction",
                    "font": {"size": 11},
                },
                margin={"l": 16, "r": 16, "t": 84, "b": 16},
            )
            st.plotly_chart(
                fig_scatter,
                width="stretch",
                key="growth_scatter",
                on_select=partial(
                    update_cross_filter_from_chart,
                    page=page,
                    source="scatter",
                    dimension="country_code",
                    chart_key="growth_scatter",
                ),
                selection_mode=["points", "box", "lasso"],
                alt="Country population compared with year-over-year growth",
            )

    # Population Change Bar Chart
    with region_change_col:
        df_region_change = (
            filter_page_data(df_year, page, "region_change")
            .dropna(subset=["population_added_yoy"])
            .groupby("current_region", as_index=False)["population_added_yoy"]
            .sum()
            .sort_values("population_added_yoy", ascending=True)
        )

        if df_region_change.empty:
            st.info("No year-over-year population change is available for this year.")
        else:
            df_region_change, _, _ = _prepare_hover_data(
                df_region_change,
                number_fields=("population_added_yoy",),
            )
            df_region_change["region_label"] = df_region_change["current_region"].apply(
                _short_region_label
            )
            df_region_change["population_change_label"] = df_region_change[
                "population_added_yoy"
            ].apply(format_human_number)
            fig_region_change = px.bar(
                df_region_change,
                x="population_added_yoy",
                y="region_label",
                orientation="h",
                text="population_change_label",
                color="current_region",
                color_discrete_map=region_color_map,
                custom_data=["current_region", "_population_added_yoy_hover"],
                labels={"region_label": _hover_label("region_label")},
            )
            fig_region_change.update_traces(
                texttemplate="<b>%{text}</b>",
                textposition="auto",
                insidetextanchor="middle",
                cliponaxis=False,
                hovertemplate=(
                    "Current Region: %{customdata[0]}<br>"
                    "Net Population Change YoY: %{customdata[1]}<extra></extra>"
                ),
            )
            fig_region_change.update_layout(
                xaxis_title="Population Added YoY",
                yaxis_title="",
                xaxis_tickformat="~s",
            )
            apply_plotly_theme(fig_region_change, height=420, show_legend=False)
            fig_region_change.update_yaxes(tickfont={"size": 10})
            st.plotly_chart(
                fig_region_change,
                width="stretch",
                key="growth_region_change",
                on_select=partial(
                    update_cross_filter_from_chart,
                    page=page,
                    source="region_change",
                    dimension="current_region",
                    chart_key="growth_region_change",
                    customdata_index=0,
                ),
                selection_mode=["points", "box", "lasso"],
                alt="Year-over-year population change by world region",
            )

    st.space()
    selector_growth_col = st.columns(1)

    with selector_growth_col[0]:
        growth_mode = st.segmented_control(
            "Growth Measure",
            options=["Relative (%)", "Absolute (people)"],
            default="Relative (%)",
            key="growth_measure_mode",
        )

    growth_column = (
        "yoy_growth_percentage"
        if growth_mode == "Relative (%)"
        else "population_added_yoy"
    )
    growth_axis_title = (
        "YoY Growth (%)"
        if growth_mode == "Relative (%)"
        else "Population Change (people)"
    )
    col_grow, col_contract = st.columns(2)
    growth_fields = tuple(
        dict.fromkeys(("population", "population_added_yoy", growth_column))
    )
    if growth_column == "yoy_growth_percentage":
        growth_number_fields = tuple(
            field for field in growth_fields if field != growth_column
        )
        growth_percentage_fields = (growth_column,)
    else:
        growth_number_fields = growth_fields
        growth_percentage_fields = ()

    if growth_column == "yoy_growth_percentage":
        growth_hovertemplate = (
            "YoY Growth (%): %{customdata[4]}<br>"
            "Economy: %{y}<br>"
            "Population: %{customdata[1]}<br>"
            "Net Population Change YoY: %{customdata[3]}<br>"
            "Current Region: %{customdata[5]}<br>"
            "Income Group: %{customdata[6]}<extra></extra>"
        )
    else:
        growth_hovertemplate = (
            "Net Population Change YoY: %{customdata[2]}<br>"
            "Economy: %{y}<br>"
            "Population: %{customdata[1]}<br>"
            "Current Region: %{customdata[3]}<br>"
            "Income Group: %{customdata[4]}<extra></extra>"
        )

    # Top 10 Fastest Growing Economies Bar Chart
    with col_grow:
        st.subheader(f"Top 10 Fastest Growing Economies ({selected_year})")
        valid_growth = filter_page_data(
            df_year,
            page,
            "fastest_growing",
        ).dropna(subset=[growth_column])
        top_grow = valid_growth.nlargest(10, growth_column).sort_values(
            growth_column, ascending=True
        )
        top_grow, grow_hover_data, grow_labels = _prepare_hover_data(
            top_grow,
            number_fields=growth_number_fields,
            percentage_fields=growth_percentage_fields,
        )
        grow_hover_data.update(
            {
                "current_region": True,
                "current_income_group": True,
                "country_code": True,
            }
        )
        grow_labels.update(
            {
                "country_name": _hover_label("country_name"),
                "current_region": _hover_label("current_region"),
                "current_income_group": _hover_label("current_income_group"),
            }
        )
        fig_grow = px.bar(
            top_grow,
            x=growth_column,
            y="country_name",
            orientation="h",
            text=f"_{growth_column}_hover",
            color_discrete_sequence=[THEME["accent"]],
            hover_data=grow_hover_data,
            labels=grow_labels,
        )
        fig_grow.update_traces(
            texttemplate="<b>%{text}</b>",
            textposition="auto",
            cliponaxis=False,
            hovertemplate=growth_hovertemplate,
        )
        fig_grow.update_layout(xaxis_title=growth_axis_title, yaxis_title="")
        apply_plotly_theme(fig_grow, height=360, show_legend=False)
        st.plotly_chart(
            fig_grow,
            width="stretch",
            key="growth_fastest_growing",
            on_select=partial(
                update_cross_filter_from_chart,
                page=page,
                source="fastest_growing",
                dimension="country_code",
                chart_key="growth_fastest_growing",
            ),
            selection_mode=["points", "box", "lasso"],
            alt="Economies with the fastest population growth",
        )

    # Top 10 Fastest Contracting Economies Bar Chart
    with col_contract:
        st.subheader(f"Top 10 Fastest Contracting Economies ({selected_year})")
        valid_growth = filter_page_data(
            df_year,
            page,
            "fastest_contracting",
        ).dropna(subset=[growth_column])
        top_contract = valid_growth.nsmallest(10, growth_column).sort_values(
            growth_column, ascending=False
        )
        top_contract, contract_hover_data, contract_labels = _prepare_hover_data(
            top_contract,
            number_fields=growth_number_fields,
            percentage_fields=growth_percentage_fields,
        )
        contract_hover_data.update(
            {
                "current_region": True,
                "current_income_group": True,
                "country_code": True,
            }
        )
        contract_labels.update(
            {
                "country_name": _hover_label("country_name"),
                "current_region": _hover_label("current_region"),
                "current_income_group": _hover_label("current_income_group"),
            }
        )
        fig_contract = px.bar(
            top_contract,
            x=growth_column,
            y="country_name",
            orientation="h",
            text=f"_{growth_column}_hover",
            color_discrete_sequence=[THEME["accent"]],
            hover_data=contract_hover_data,
            labels=contract_labels,
        )
        fig_contract.update_traces(
            texttemplate="<b>%{text}</b>",
            textposition="auto",
            cliponaxis=False,
            hovertemplate=growth_hovertemplate,
        )
        fig_contract.update_layout(xaxis_title=growth_axis_title, yaxis_title="")
        apply_plotly_theme(fig_contract, height=360, show_legend=False)
        st.plotly_chart(
            fig_contract,
            width="stretch",
            key="growth_fastest_contracting",
            on_select=partial(
                update_cross_filter_from_chart,
                page=page,
                source="fastest_contracting",
                dimension="country_code",
                chart_key="growth_fastest_contracting",
            ),
            selection_mode=["points", "box", "lasso"],
            alt="Economies with the fastest population decline",
        )
