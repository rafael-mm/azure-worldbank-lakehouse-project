from __future__ import annotations
import re
import pandas as pd
from config.theme import REGION_COLORS, THEME


def _normalize_region_name(region: str) -> str:
    words = re.findall(r"[a-z0-9]+", region.casefold())
    return "".join(word for word in words if word not in {"and", "the"})


def _region_color_map(regions: pd.Series) -> tuple[dict[str, str], list[str]]:
    colors_by_name = {
        _normalize_region_name(region): color for region, color in REGION_COLORS.items()
    }
    colors_by_name[_normalize_region_name("Middle East & North Africa")] = (
        REGION_COLORS["Middle East, North Africa, Afghanistan & Pakistan"]
    )

    color_map: dict[str, str] = {}
    unmapped_regions: list[str] = []
    for region in regions.dropna().unique():
        label = str(region)
        color = colors_by_name.get(_normalize_region_name(label))
        if color is None:
            unmapped_regions.append(label)
            color = THEME["accent"]
        color_map[label] = color

    return color_map, sorted(set(unmapped_regions))


def _short_region_label(region: str) -> str:
    if _normalize_region_name(region).startswith("middleeastnorthafrica"):
        return "Middle East & N. Africa"
    return region
