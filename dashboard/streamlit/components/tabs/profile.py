from __future__ import annotations
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config.theme import THEME, apply_plotly_theme
from utils.metrics import format_human_number
from utils.plotly import _hover_label


def render_tab_profile(df_dim: pd.DataFrame, selected_year: int) -> None:
    """
    Page 4: Economy Profile (Mirrors Power BI Drillthrough page for a single
    economy).
    """

    available = (
        df_dim[df_dim["year"] == selected_year][["country_code", "country_name"]]
        .drop_duplicates()
        .sort_values("country_name")
    )

    if available.empty:
        st.warning("No economies available for the selected filters and year.")
        return

    code_to_name = dict(zip(available["country_code"], available["country_name"]))

    available_codes = available["country_code"].tolist()

    col_sel = st.columns([1, 2])

    with col_sel[0]:
        selected_code = st.selectbox(
            "Select Economy to Inspect:",
            options=available_codes,
            format_func=lambda code: f"{code_to_name[code]} ({code})",
            key="profile_country_code",
        )

    selected_country = code_to_name[selected_code]

    df_country = (
        df_dim[df_dim["country_code"] == selected_code].sort_values("year").copy()
    )
    df_country["_population_hover"] = df_country["population"].map(format_human_number)
    distance_from_selected = (df_country["year"] - selected_year).abs()
    population_label_years = (
        (df_country["year"].mod(10).eq(0) & distance_from_selected.gt(5))
        | df_country["year"].eq(selected_year)
        | (
            df_country["year"].eq(df_country["year"].max())
            & distance_from_selected.gt(5)
        )
    )
    population_labels = df_country["_population_hover"].where(
        population_label_years, ""
    )

    row_year = df_country[df_country["year"] == selected_year]

    if row_year.empty:
        st.warning(f"No data available for {selected_country} in {selected_year}.")
        return

    rec = row_year.iloc[0]

    col_meta = st.columns(1)

    with col_meta[0]:
        st.subheader(rec["country_name"])
        with st.container(horizontal=True, gap="small", horizontal_alignment="left"):
            st.badge(f"{rec['country_code']}", color="blue")
            st.badge(f"{rec['current_region']}", color="green")
            st.badge(f"{rec['current_income_group']}", color="violet")

    # Single-Economy KPI Cards
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        label=f"Population ({selected_year})",
        value=format_human_number(rec["population"]),
        height="stretch",
    )

    c2.metric(
        label="YoY Growth Rate",
        value=(
            f"{rec['yoy_growth_percentage']:.2f}%"
            if pd.notna(rec["yoy_growth_percentage"])
            else "N/A"
        ),
        height="stretch",
    )

    c3.metric(
        label="Net Population Change YoY",
        value=(
            format_human_number(rec["population_added_yoy"])
            if pd.notna(rec["population_added_yoy"])
            else "N/A"
        ),
        height="stretch",
    )

    peak_idx = df_country["population"].idxmax()
    peak_row = df_country.loc[peak_idx]

    c4.metric(
        label=f"Historical Peak ({int(peak_row['year'])})",
        value=format_human_number(peak_row["population"]),
        height="stretch",
    )

    st.divider()

    left, right = st.columns(2)

    # Population Time Series
    with left:
        fig_pop = px.area(
            df_country,
            x="year",
            y="population",
            title=f"{selected_country} - Population Trajectory (1960–2025)",
            color_discrete_sequence=[THEME["accent"]],
            custom_data=["_population_hover"],
            labels={
                "year": _hover_label("year"),
                "population": _hover_label("population"),
            },
        )
        fig_pop.update_traces(
            hovertemplate="Year: %{x}<br>Population: %{customdata[0]}<extra></extra>",
        )

        for year, population, label in zip(
            df_country.loc[population_label_years, "year"],
            df_country.loc[population_label_years, "population"],
            population_labels.loc[population_label_years],
        ):
            fig_pop.add_annotation(
                x=year,
                y=population,
                text=f"<b>{label}</b>",
                xanchor="center",
                yanchor="bottom",
                yshift=8,
                showarrow=False,
                bgcolor="rgba(49, 50, 53, 0.6)",
                borderpad=3,
                font={"size": 9, "color": THEME["text_primary"]},
            )

        fig_pop.add_vline(
            x=selected_year,
            line_dash="dash",
            line_color=THEME["text_muted"],
        )

        fig_pop.update_layout(
            xaxis_title="Year",
            yaxis_title="Population",
        )

        apply_plotly_theme(
            fig_pop,
            height=380,
            show_legend=False,
        )

        st.plotly_chart(
            fig_pop,
            width="stretch",
            alt=(
                f"{selected_country} population trajectory from 1960 to "
                f"{int(df_country['year'].max())}"
            ),
        )

    # Year-over-Year Growth Rate Bar Chart
    with right:
        df_yoy = df_country.dropna(subset=["yoy_growth_percentage"]).copy()

        bar_colors = [
            THEME["accent"] if val >= 0 else THEME["accent_mid"]
            for val in df_yoy["yoy_growth_percentage"]
        ]

        fig_yoy = go.Figure(
            data=[
                go.Bar(
                    x=df_yoy["year"],
                    y=df_yoy["yoy_growth_percentage"],
                    marker_color=bar_colors,
                    name="YoY Growth (%)",
                    hovertemplate=(
                        "Year: %{x}<br>" "YoY Growth: %{value}<extra></extra>"
                    ),
                )
            ]
        )

        fig_yoy.add_vline(
            x=selected_year,
            line_dash="dash",
            line_color=THEME["text_muted"],
        )

        fig_yoy.update_layout(
            title=f"{selected_country} - Annual YoY Growth Rate (%)",
            xaxis_title="Year",
            yaxis_title="YoY Growth (%)",
        )

        apply_plotly_theme(
            fig_yoy,
            height=380,
            show_legend=False,
        )

        st.plotly_chart(
            fig_yoy,
            width="stretch",
            alt=f"Year-over-year population growth history for {selected_country}",
        )
