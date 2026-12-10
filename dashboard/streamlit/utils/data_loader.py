from __future__ import annotations
from pathlib import Path
import pandas as pd
import streamlit as st

REQUIRED_COLUMNS: set[str] = {
    "country_code",
    "country_name",
    "current_region",
    "current_income_group",
    "year",
    "population",
    "prev_year_population",
    "yoy_growth_percentage",
}


@st.cache_data(show_spinner="Loading curated Gold layer dataset...")
def load_population_data() -> pd.DataFrame:
    """Loads and validates the curated Gold Parquet file from local storage."""
    repo_root = Path(__file__).resolve().parents[3]
    path = Path("data") / "gold" / "population_analytics.parquet"
    parquet_path = repo_root / path

    if not parquet_path.exists():
        st.error(
            f"Curated Gold dataset not found at `{path}`. "
            "Place `population_analytics.parquet` under `data/gold/` before running."
        )
        st.stop()

    df = pd.read_parquet(parquet_path)

    missing_cols = REQUIRED_COLUMNS - set(df.columns)
    if missing_cols:
        st.error(f"Dataset schema mismatch. Missing columns: {sorted(missing_cols)}")
        st.stop()

    df["year"] = df["year"].astype(int)
    df["population"] = pd.to_numeric(df["population"], errors="coerce")
    df["prev_year_population"] = pd.to_numeric(
        df["prev_year_population"], errors="coerce"
    )
    df["yoy_growth_percentage"] = pd.to_numeric(
        df["yoy_growth_percentage"], errors="coerce"
    )
    df["population_added_yoy"] = df["population"] - df["prev_year_population"]

    return df
