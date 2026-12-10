from __future__ import annotations
import numpy as np
import pandas as pd


def format_human_number(num: float | int | None, decimals: int = 2) -> str:
    """
    Formats large numbers using international suffixes (B, M, K) with
    dot decimal separator.
    """
    if num is None or pd.isna(num):
        return "N/A"
    abs_num = abs(num)
    sign = "-" if num < 0 else ""
    if abs_num >= 1e9:
        return f"{sign}{abs_num / 1e9:.{decimals}f}B"
    if abs_num >= 1e6:
        return f"{sign}{abs_num / 1e6:.{decimals}f}M"
    if abs_num >= 1e3:
        return f"{sign}{abs_num / 1e3:.{decimals}f}K"
    return f"{sign}{abs_num:,.0f}"


def _calc_global_yoy(df_subset: pd.DataFrame) -> float | None:
    """Computes aggregated YoY growth rate (%) for a given year slice."""
    valid = df_subset.dropna(subset=["population", "prev_year_population"])
    prev_sum = valid["prev_year_population"].sum()
    if prev_sum <= 0:
        return None
    curr_sum = valid["population"].sum()
    return float(((curr_sum - prev_sum) / prev_sum) * 100)


def compute_overview_kpis(
    df_full: pd.DataFrame,
    df_dim: pd.DataFrame,
    selected_year: int,
) -> dict:
    """Computes Page 1 KPIs mirroring Power BI DAX measures."""
    df_year = df_dim[df_dim["year"] == selected_year]

    total_pop = float(df_year["population"].sum())
    economies_count = int(df_year["country_code"].nunique())

    global_yoy = _calc_global_yoy(df_full[df_full["year"] == selected_year])
    prev_global_yoy = _calc_global_yoy(df_full[df_full["year"] == (selected_year - 1)])

    yoy_delta_pp = (
        (global_yoy - prev_global_yoy)
        if (global_yoy is not None and prev_global_yoy is not None)
        else None
    )

    if total_pop > 0 and not df_year.empty:
        region_sums = df_year.groupby("current_region")["population"].sum()
        largest_region_name = str(region_sums.idxmax())
        largest_region_share = float((region_sums.max() / total_pop) * 100)
    else:
        largest_region_name = "N/A"
        largest_region_share = 0.0

    return {
        "total_population": total_pop,
        "global_yoy_pct": global_yoy,
        "global_yoy_delta_pp": yoy_delta_pp,
        "economies_analyzed": economies_count,
        "largest_region_name": largest_region_name,
        "largest_region_share": largest_region_share,
    }


def compute_growth_kpis(df_dim: pd.DataFrame, selected_year: int) -> dict:
    """
    Computes Page 2 KPIs:
    """
    df_year = df_dim[df_dim["year"] == selected_year]
    df_1960 = df_dim[df_dim["year"] == 1960]

    valid_yoy = df_year.dropna(subset=["population", "prev_year_population"])
    if valid_yoy.empty:
        pop_added_yoy = None
        group_yoy_pct = None
    else:
        pop_added_yoy = float(valid_yoy["population_added_yoy"].sum())
        prev_sum = valid_yoy["prev_year_population"].sum()
        group_yoy_pct = (
            float((pop_added_yoy / prev_sum) * 100) if prev_sum > 0 else None
        )

    avg_economy_yoy = (
        float(df_year["yoy_growth_percentage"].mean())
        if not df_year["yoy_growth_percentage"].dropna().empty
        else None
    )

    n_years = selected_year - 1960
    pop_1960 = float(df_1960["population"].sum())
    pop_curr = float(df_year["population"].sum())

    if n_years > 0 and pop_1960 > 0 and pop_curr > 0:
        cagr_pct = float(((pop_curr / pop_1960) ** (1 / n_years) - 1) * 100)
    else:
        cagr_pct = None

    return {
        "population_added_yoy": pop_added_yoy,
        "group_yoy_pct": group_yoy_pct,
        "avg_economy_yoy_pct": avg_economy_yoy,
        "cagr_1960_pct": cagr_pct,
    }


def compute_population_index(df_ts: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """
    Computes Population Index (1960 = 100) for each category along the time series.
    """
    out = df_ts.copy()
    base_1960 = out[out["year"] == 1960].set_index(group_col)["population"].to_dict()

    def _index_row(row: pd.Series) -> float:
        base_val = base_1960.get(row[group_col], 0)
        if base_val and base_val > 0 and pd.notna(row["population"]):
            return float((row["population"] / base_val) * 100)
        return np.nan

    out["population_index_1960"] = out.apply(_index_row, axis=1)
    return out
