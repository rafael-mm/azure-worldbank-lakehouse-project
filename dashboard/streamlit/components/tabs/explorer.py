from __future__ import annotations
import pandas as pd
import streamlit as st
from config.theme import THEME
from utils.metrics import format_human_number


def _open_economy_profile(country_code: str) -> None:
    st.session_state["profile_country_code"] = country_code
    st.session_state["main_navigation"] = "🧭 Economy Profile"


def _growth_cell_styles(values: pd.Series) -> list[str]:
    max_magnitude = values.abs().max()
    styles = []

    for value in values:
        if pd.isna(value) or not max_magnitude:
            styles.append("")
            continue

        color = THEME["accent"] if value >= 0 else THEME["accent_mid"]
        red, green, blue = (int(color[index : index + 2], 16) for index in (1, 3, 5))
        opacity = 0.12 + 0.38 * abs(value) / max_magnitude
        styles.append(f"background-color: rgba({red}, {green}, {blue}, {opacity:.2f});")

    return styles


def render_tab_explorer(df_year: pd.DataFrame, selected_year: int) -> None:
    """Page 3: Economy Explorer (Searchable & formatted analytical table)."""
    st.subheader(f"Economy Explorer - {selected_year}")

    search_query = st.columns([1, 2])

    with search_query[0]:
        search_query = st.text_input(
            "Search economy by name or ISO-3 code:",
            placeholder="e.g. Brazil, India, USA, JPN...",
            key="economy_explorer_search",
        )

    df_table = df_year[
        [
            "country_code",
            "country_name",
            "current_region",
            "current_income_group",
            "population",
            "population_added_yoy",
            "yoy_growth_percentage",
        ]
    ].copy()

    if search_query:
        mask = df_table["country_name"].str.contains(
            search_query, case=False, na=False
        ) | df_table["country_code"].str.contains(search_query, case=False, na=False)
        df_table = df_table[mask]

    df_table = df_table.sort_values("population", ascending=False).reset_index(
        drop=True
    )
    for column in ("population", "population_added_yoy"):
        df_table[column] = df_table[column].map(format_human_number)

    styled_table = df_table.style.apply(
        _growth_cell_styles,
        subset=["yoy_growth_percentage"],
        axis=0,
    )

    selection = st.dataframe(
        styled_table,
        alt="Economies ranked by population with year-over-year growth rates",
        width="stretch",
        hide_index=True,
        height=520,
        key="economy_explorer_table",
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "country_code": st.column_config.TextColumn("Code", width="small"),
            "country_name": st.column_config.TextColumn("Economy", width="medium"),
            "current_region": st.column_config.TextColumn(
                "Current Region", width="medium"
            ),
            "current_income_group": st.column_config.TextColumn(
                "Income Group", width="medium"
            ),
            "population": st.column_config.TextColumn("Population"),
            "population_added_yoy": st.column_config.TextColumn(
                "Net Change YoY",
            ),
            "yoy_growth_percentage": st.column_config.NumberColumn(
                "YoY Growth Rate",
                format="%.2f%%",
            ),
        },
    )

    selected_rows = selection.selection.rows

    if df_table.empty:
        st.caption("No economies match the current filters and search.")
    elif selected_rows and 0 <= selected_rows[0] < len(df_table):
        selected_economy = df_table.iloc[selected_rows[0]]

        st.button(
            f"View {selected_economy['country_name']} Profile",
            type="primary",
            on_click=_open_economy_profile,
            args=(selected_economy["country_code"],),
            key="view_economy_profile",
        )
    else:
        st.caption("Select an economy to view its profile.")
