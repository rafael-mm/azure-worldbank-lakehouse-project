from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Literal, TypedDict

import pandas as pd
import streamlit as st

CrossFilterDimension = Literal["country_code", "current_region", "current_income_group"]


class PageCrossFilter(TypedDict):
    source: str
    dimension: CrossFilterDimension
    values: list[str]


_FILTER_LABELS: dict[CrossFilterDimension, str] = {
    "country_code": "Economies",
    "current_region": "Regions",
    "current_income_group": "Income groups",
}
_PAGE_NAMES = ("overview", "growth")
_SLICER_SIGNATURE_KEY = "_cross_filter_slicer_signature"


def _state_key(page: str) -> str:
    return f"_cross_filter_{page}"


def get_page_cross_filter(page: str) -> PageCrossFilter | None:
    selection = st.session_state.get(_state_key(page))
    if not isinstance(selection, dict):
        return None

    source = selection.get("source")
    dimension = selection.get("dimension")
    values = selection.get("values")
    if (
        not isinstance(source, str)
        or dimension not in _FILTER_LABELS
        or not isinstance(values, list)
        or not values
        or not all(isinstance(value, str) for value in values)
    ):
        return None

    return {
        "source": source,
        "dimension": dimension,
        "values": values,
    }


def filter_page_data(
    df: pd.DataFrame,
    page: str,
    visual: str | None = None,
) -> pd.DataFrame:
    return apply_cross_filter(df, get_page_cross_filter(page), visual)


def apply_cross_filter(
    df: pd.DataFrame,
    selection: PageCrossFilter | None,
    visual: str | None = None,
) -> pd.DataFrame:
    if selection is None or selection["source"] == visual:
        return df

    dimension = selection["dimension"]
    if dimension not in df.columns or not selection["values"]:
        return df
    return df[df[dimension].isin(selection["values"])].copy()


def selected_values_from_points(
    points: Sequence[Mapping[str, object]],
    customdata_index: int = -1,
) -> list[str]:
    selected_values: set[str] = set()
    for point in points:
        custom_data = point.get("customdata")
        if not isinstance(custom_data, Sequence) or isinstance(
            custom_data, (str, bytes)
        ):
            continue
        if not custom_data or (
            customdata_index >= len(custom_data)
            if customdata_index >= 0
            else abs(customdata_index) > len(custom_data)
        ):
            continue
        value = custom_data[customdata_index]
        if value is not None and not pd.isna(value):
            selected_values.add(str(value))
    return sorted(selected_values)


def update_cross_filter_from_chart(
    *,
    page: str,
    source: str,
    dimension: CrossFilterDimension,
    chart_key: str,
    customdata_index: int = -1,
) -> None:
    chart_state = st.session_state[chart_key]
    points = chart_state.selection.points
    selected_values = selected_values_from_points(points, customdata_index)

    st.session_state[_state_key(page)] = (
        {
            "source": source,
            "dimension": dimension,
            "values": selected_values,
        }
        if selected_values
        else None
    )


def clear_page_cross_filter(page: str) -> None:
    st.session_state[_state_key(page)] = None


def sync_cross_filters_with_slicers(
    selected_year: int,
    selected_regions: Sequence[str],
    selected_incomes: Sequence[str],
) -> None:
    signature = (
        selected_year,
        tuple(selected_regions),
        tuple(selected_incomes),
    )
    previous_signature = st.session_state.get(_SLICER_SIGNATURE_KEY)
    if previous_signature is not None and previous_signature != signature:
        for page in _PAGE_NAMES:
            clear_page_cross_filter(page)
    st.session_state[_SLICER_SIGNATURE_KEY] = signature


def render_page_cross_filter(page: str) -> None:
    selection = get_page_cross_filter(page)
    if selection is None:
        st.caption("Select chart data to filter the other visuals on this page.")
        return

    values = selection["values"]
    summary = ", ".join(values[:5])
    if len(values) > 5:
        summary += f", +{len(values) - 5} more"
    label = _FILTER_LABELS[selection["dimension"]]
    filter_col, clear_col = st.columns([5, 1], vertical_alignment="center")
    filter_col.info(
        f"Cross-filter active - {label}: {summary}",
        icon=":material/filter_alt:",
    )
    clear_col.button(
        "Clear selection",
        key=f"{page}_clear_cross_filter",
        on_click=clear_page_cross_filter,
        args=(page,),
    )
