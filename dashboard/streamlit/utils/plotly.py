from __future__ import annotations
import math
import re
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
from .metrics import format_human_number

_HOVER_LABELS = {
    "country_name": "Economy",
    "country_code": "ISO-3",
    "current_region": "Current Region",
    "current_income_group": "Income Group",
    "population": "Population",
    "population_added_yoy": "Net Population Change YoY",
    "yoy_growth_percentage": "YoY Growth (%)",
    "population_index_1960": "Population Index (1960 = 100)",
    "year": "Year",
    "region_label": "Current Region",
}


def _hover_label(column: str) -> str:
    if column in _HOVER_LABELS:
        return _HOVER_LABELS[column]
    label = column.replace("_", " ")
    return re.sub(r"\bcountry\b", "Economy", label, flags=re.IGNORECASE).title()


def _prepare_hover_data(
    df: pd.DataFrame,
    *,
    number_fields: tuple[str, ...] = (),
    percentage_fields: tuple[str, ...] = (),
) -> tuple[pd.DataFrame, dict[str, bool], dict[str, str]]:
    data = df.copy()
    hover_data: dict[str, bool] = {}
    labels: dict[str, str] = {}

    for field in number_fields:
        display_field = f"_{field}_hover"
        data[display_field] = data[field].map(format_human_number)
        hover_data[field] = False
        hover_data[display_field] = True
        labels[field] = _hover_label(field)
        labels[display_field] = _hover_label(field)

    for field in percentage_fields:
        display_field = f"_{field}_hover"
        data[display_field] = data[field].map(
            lambda value: f"{value:.2f}%" if pd.notna(value) else "N/A"
        )
        hover_data[field] = False
        hover_data[display_field] = True
        labels[field] = _hover_label(field)
        labels[display_field] = _hover_label(field)

    return data, hover_data, labels


def _bold_hover_labels(hovertemplate: str) -> str:
    return re.sub(
        r"([^\s<>][^<>:]*:)(\s*)(%{[^}]+})",
        r"<b>\1</b>\2\3",
        hovertemplate,
    )


def _trace_hover_colors(
    fig: go.Figure,
    trace: object,
    fallback_color: str,
) -> str | list[str] | None:
    line = getattr(trace, "line", None)
    marker = getattr(trace, "marker", None)
    for value in (
        getattr(line, "color", None),
        getattr(marker, "color", None),
        getattr(marker, "colors", None),
    ):
        if isinstance(value, str):
            return value
        if isinstance(value, (list, tuple)):
            colors = [color for color in value if isinstance(color, str)]
            if colors and len(colors) == len(value):
                return colors

    if getattr(trace, "type", None) != "choropleth":
        return None

    z_values = getattr(trace, "z", None)
    if z_values is None:
        return None

    coloraxis_name = getattr(trace, "coloraxis", None)
    coloraxis = getattr(fig.layout, coloraxis_name, None) if coloraxis_name else None
    colorscale = getattr(coloraxis, "colorscale", None) or getattr(
        trace, "colorscale", None
    )
    if colorscale is None:
        return None
    if not isinstance(colorscale, str):
        colorscale = [list(stop) for stop in colorscale]

    numeric_values: list[float | None] = []
    for value in z_values:
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            numeric_values.append(None)
            continue
        numeric_values.append(numeric_value if math.isfinite(numeric_value) else None)

    valid_values = [value for value in numeric_values if value is not None]
    if not valid_values:
        return None

    color_min = getattr(coloraxis, "cmin", None)
    if color_min is None:
        color_min = getattr(trace, "zmin", None)
    color_max = getattr(coloraxis, "cmax", None)
    if color_max is None:
        color_max = getattr(trace, "zmax", None)
    color_min = float(color_min) if color_min is not None else min(valid_values)
    color_max = float(color_max) if color_max is not None else max(valid_values)
    reverse_scale = getattr(coloraxis, "reversescale", False) or getattr(
        trace, "reversescale", False
    )

    positions: list[float | None] = []
    for value in numeric_values:
        if value is None:
            positions.append(None)
            continue
        position = (
            0.5
            if color_min == color_max
            else (value - color_min) / (color_max - color_min)
        )
        if reverse_scale:
            position = 1 - position
        positions.append(min(1.0, max(0.0, position)))

    samples = iter(
        sample_colorscale(
            colorscale,
            [position for position in positions if position is not None],
        )
    )
    return [
        fallback_color if position is None else next(samples) for position in positions
    ]


def _rgb_components(color: str) -> tuple[float, float, float] | None:
    if color.startswith("#"):
        value = color[1:]
        if len(value) == 3:
            value = "".join(component * 2 for component in value)
        if len(value) != 6:
            return None
        try:
            return tuple(
                float(int(value[index : index + 2], 16)) for index in (0, 2, 4)
            )
        except ValueError:
            return None

    if color.startswith(("rgb(", "rgba(")):
        components = color[color.index("(") + 1 : color.index(")")].split(",")
        if len(components) < 3:
            return None
        try:
            return tuple(float(component.strip()) for component in components[:3])
        except ValueError:
            return None

    return None


def _hover_font_color(
    background_color: str,
    dark_text_color: str,
    light_text_color: str,
) -> str:
    background = _rgb_components(background_color)
    dark_text = _rgb_components(dark_text_color)
    light_text = _rgb_components(light_text_color)
    if background is None or dark_text is None or light_text is None:
        return light_text_color

    def luminance(rgb: tuple[float, float, float]) -> float:
        channels = []
        for channel in rgb:
            normalized = channel / 255
            channels.append(
                normalized / 12.92
                if normalized <= 0.04045
                else ((normalized + 0.055) / 1.055) ** 2.4
            )
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    background_luminance = luminance(background)

    def contrast(text_color: tuple[float, float, float]) -> float:
        text_luminance = luminance(text_color)
        lighter = max(background_luminance, text_luminance)
        darker = min(background_luminance, text_luminance)
        return (lighter + 0.05) / (darker + 0.05)

    return (
        dark_text_color
        if contrast(dark_text) >= contrast(light_text)
        else light_text_color
    )


def _style_hoverlabels(
    fig: go.Figure,
    *,
    fallback_color: str,
    dark_text_color: str,
    light_text_color: str,
) -> None:
    for trace in fig.data:
        hovertemplate = getattr(trace, "hovertemplate", None)
        if isinstance(hovertemplate, str):
            trace.hovertemplate = _bold_hover_labels(hovertemplate)

        colors = _trace_hover_colors(fig, trace, fallback_color)
        if colors is None:
            continue

        font_colors = (
            _hover_font_color(colors, dark_text_color, light_text_color)
            if isinstance(colors, str)
            else [
                _hover_font_color(color, dark_text_color, light_text_color)
                for color in colors
            ]
        )
        trace.hoverlabel.bgcolor = colors
        trace.hoverlabel.bordercolor = colors
        trace.hoverlabel.font.color = font_colors
