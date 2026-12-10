from __future__ import annotations
import plotly.graph_objects as go
import streamlit as st
from utils.plotly import _style_hoverlabels

# Core palette mirrored from dashboard/powerbi/AzureWorldBankDark_v2.json
THEME: dict[str, str] = {
    "name": "AzureWorldBankDark",
    "canvas_bg": "#0D1117",
    "outspace_bg": "#090D12",
    "card_bg": "#161B22",
    "surface_light": "#21262D",
    "border": "#30363D",
    "accent": "#38BDF8",
    "accent_mid": "#0284C7",
    "accent_dark": "#1E3A5F",
    "text_primary": "#F1F5F9",
    "text_callout": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "text_muted": "#64748B",
    "text_disabled": "#475569",
    "good": "#34D399",
    "neutral": "#FBBF24",
    "bad": "#F84C59",
    "visited": "#818CF8",
    "font_family": "'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif",
}

DATA_COLORS: list[str] = [
    "#38BDF8",
    "#34D399",
    "#818CF8",
    "#FBBF24",
    "#F472B6",
    "#FF8A5C",
    "#89EC5C",
    "#F84C59",
]

# Colors for the geographic regions
REGION_COLORS: dict[str, str] = {
    "East Asia & Pacific": "#36B9E9",
    "South Asia": "#FF8A5C",
    "Sub-Saharan Africa": "#89EC5C",
    "Europe & Central Asia": "#34C895",
    "Latin America & Caribbean": "#958AF4",
    "Middle East, North Africa, Afghanistan & Pakistan": "#F5C451",
    "North America": "#F472B6",
}

# Colors for income classifications
INCOME_GROUP_COLORS = {
    "High income": "#818CF8",
    "Upper middle income": "#38BDF8",
    "Lower middle income": "#34D399",
    "Low income": "#FBBF24",
    "Not classified": "#64748B",
}

# Colors for the map
CHOROPLETH_SCALE: list[list[float | str]] = [
    [0.0, THEME["accent_dark"]],
    [0.5, THEME["accent_mid"]],
    [1.0, THEME["accent"]],
]


def inject_global_css() -> None:
    """
    Applies AzureWorldBankDark styling to Streamlit containers, KPI cards,
    and top slicers.
    """
    st.markdown(
        f"""
        <style>
        /* Base canvas & typography */
        .stApp {{
            background-color: {THEME["canvas_bg"]};
            color: {THEME["text_primary"]};
            font-family: {THEME["font_family"]};
        }}

        header[data-testid="stHeader"] {{
            background-color: {THEME["canvas_bg"]};
        }}

        /* Reduce excessive top padding for widescreen 16:9 captures */
        .block-container {{
            padding-top: 1.75rem;
            padding-bottom: 2rem;
            max-width: 1840px;
        }}

        /* Titles & captions */
        h1, h2, h3 {{
            color: {THEME["text_callout"]} !important;
            font-family: {THEME["font_family"]};
        }}

        /* KPI Cards (mirrors cardVisual) */
        div[data-testid="stMetric"] {{
            background-color: {THEME["card_bg"]};
            border: 1px solid {THEME["border"]};
            border-radius: 10px;
            padding: 16px 20px;
            position: relative;
            text-align: center;
        }}

        [data-testid="stMetricLabel"] {{
            color: {THEME["text_secondary"]} !important;
            font-size: 0.85rem;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            width: 100%;
            text-align: center !important;
        }}

        [data-testid="stMetricLabel"] > div {{
            max-width: calc(100% - 16px);
        }}

        [data-testid="stMetricLabel"] > span {{
            position: absolute;
            top: 8px;
            right: 8px;
        }}

        [data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"] {{
            text-align: center !important;
        }}

        [data-testid="stMetricValue"] {{
            color: {THEME["text_callout"]} !important;
            font-weight: 700;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            width: 100%;
            text-align: center !important;
        }}

        [data-testid="stMetricDelta"] {{
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            width: fit-content;
            max-width: 100%;
            margin-left: auto;
            margin-right: auto;
            text-align: center !important;
        }}

        /* Top Slicer containers (mirrors slicer visualStyles) */
        div[data-baseweb="select"] > div {{
            background-color: {THEME["surface_light"]} !important;
            border-color: {THEME["border"]} !important;
            border-radius: 8px !important;
            color: {THEME["text_primary"]} !important;
        }}

        /* Tabs styling */
        button[data-baseweb="tab"] {{
            color: {THEME["text_secondary"]} !important;
            font-weight: 600;
        }}

        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {THEME["accent"]} !important;
            border-bottom-color: {THEME["accent"]} !important;
        }}

        hr {{
            border-color: {THEME["border"]};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(
    fig: go.Figure,
    *,
    height: int | None = None,
    show_legend: bool = True,
) -> go.Figure:
    """Standardizes Plotly figures to match Power BI visual cards and gridlines."""
    layout_updates: dict = {
        "paper_bgcolor": THEME["card_bg"],
        "plot_bgcolor": THEME["card_bg"],
        "font": {
            "family": THEME["font_family"],
            "color": THEME["text_primary"],
            "size": 12,
        },
        "title": {
            "font": {
                "size": 15,
                "color": THEME["text_callout"],
            },
            "x": 0.01,
        },
        "xaxis": {
            "gridcolor": THEME["surface_light"],
            "linecolor": THEME["border"],
            "zerolinecolor": THEME["border"],
            "tickfont": {"color": THEME["text_secondary"]},
            "title_font": {"color": THEME["text_secondary"]},
        },
        "yaxis": {
            "gridcolor": THEME["surface_light"],
            "linecolor": THEME["border"],
            "zerolinecolor": THEME["border"],
            "tickfont": {"color": THEME["text_secondary"]},
            "title_font": {"color": THEME["text_secondary"]},
        },
        "legend": {
            "bgcolor": "rgba(0,0,0,0)",
            "font": {"color": THEME["text_secondary"]},
        },
        "showlegend": show_legend,
        "hovermode": "closest",
        "margin": {"l": 16, "r": 16, "t": 36, "b": 16},
    }

    if height is not None:
        layout_updates["height"] = height

    fig.update_layout(**layout_updates)
    _style_hoverlabels(
        fig,
        fallback_color=THEME["accent"],
        dark_text_color=THEME["canvas_bg"],
        light_text_color=THEME["text_primary"],
    )
    return fig
