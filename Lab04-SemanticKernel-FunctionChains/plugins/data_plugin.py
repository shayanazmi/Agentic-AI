"""Semantic Kernel Plugin 1: Data loading, cleaning, validation, and filtering."""

import json
from pathlib import Path
from typing import Annotated

import pandas as pd
from semantic_kernel.functions import kernel_function

from plugins import parse_json_payload

# Columns required across any retail sales CSV passed into this pipeline
REQUIRED_COLUMNS = [
    "Order ID",
    "Region",
    "Category",
    "Sub-Category",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]


def _apply_case_insensitive_filter(df: pd.DataFrame, column: str, value: str) -> pd.DataFrame:
    """Filter a DataFrame column ignoring case/whitespace, or raise ValueError with valid options."""
    cleaned_val = value.strip()
    if not cleaned_val or cleaned_val.lower() == "all":
        return df

    filtered = df[df[column].astype(str).str.strip().str.lower() == cleaned_val.lower()]
    if filtered.empty:
        valid_options = sorted(df[column].dropna().astype(str).unique().tolist())
        raise ValueError(f"{column} '{value}' not found. Choose from: {valid_options}")
    return filtered


class DataPlugin:
    """Native Semantic Kernel plugin for loading, cleaning, and filtering sales datasets."""

    @kernel_function(
        name="load_and_clean_data",
        description="Load a sales CSV file, validate required columns, clean empty/dirty rows, impute missing values, and return a JSON envelope.",
    )
    def load_and_clean_data(
        self,
        file_path: Annotated[str, "Path to the raw sales CSV dataset"],
        output_dir: Annotated[str, "Directory where cleaned intermediate CSV will be saved"] = "outputs",
    ) -> Annotated[str, "JSON string containing cleaning report and path to cleaned CSV"]:
        # Step 1: Validate that the file exists and is readable
        csv_path = Path(file_path)
        if not csv_path.exists() or not csv_path.is_file():
            raise FileNotFoundError(f"Dataset file not found: '{file_path}'")

        raw_df = pd.read_csv(csv_path)
        if raw_df.empty:
            raise ValueError(f"Dataset '{file_path}' contains 0 rows.")

        # Step 2: Check that all required business columns are present
        missing_cols = [col for col in REQUIRED_COLUMNS if col not in raw_df.columns]
        if missing_cols:
            raise ValueError(f"Dataset is missing required columns: {missing_cols}")

        raw_rows = len(raw_df)

        # Step 3: Safely convert numeric columns (bad strings like 'bad_num' become NaN)
        cleaned = raw_df.copy()
        for col in ["Sales", "Quantity", "Discount", "Profit"]:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")
        if "Postal Code" in cleaned.columns:
            cleaned["Postal Code"] = pd.to_numeric(cleaned["Postal Code"], errors="coerce")

        # Step 4: Drop placeholder/corrupt rows where core transaction values are missing
        cleaned = cleaned.dropna(subset=["Sales", "Discount", "Profit"]).copy()
        if cleaned.empty:
            raise ValueError("No valid transaction rows remained after dropping empty/corrupt rows.")
        dropped_rows = raw_rows - len(cleaned)

        # Step 5: Impute any remaining partial missing values (median for numbers, mode for text)
        imputed_count = 0
        for col in cleaned.columns:
            missing = int(cleaned[col].isna().sum())
            if missing == 0:
                continue
            if pd.api.types.is_numeric_dtype(cleaned[col]):
                cleaned[col] = cleaned[col].fillna(cleaned[col].median())
            else:
                modes = cleaned[col].mode(dropna=True)
                cleaned[col] = cleaned[col].fillna(modes.iloc[0] if not modes.empty else "Unknown")
            imputed_count += missing

        # Step 6: Trim accidental extra whitespace around text labels
        for col in ["Region", "Category", "Sub-Category"]:
            cleaned[col] = cleaned[col].astype(str).str.strip()

        # Step 7: Save intermediate cleaned dataset to disk for downstream functions
        inter_dir = Path(output_dir) / "intermediates"
        inter_dir.mkdir(parents=True, exist_ok=True)
        cleaned_csv_path = inter_dir / f"cleaned_{csv_path.stem}.csv"
        cleaned.to_csv(cleaned_csv_path, index=False)

        envelope = {
            "status": "ok",
            "stage": "load_and_clean_data",
            "source_file": csv_path.name,
            "cleaned_csv_path": str(cleaned_csv_path),
            "working_csv_path": str(cleaned_csv_path),
            "cleaning_report": {
                "raw_rows": raw_rows,
                "dropped_rows": dropped_rows,
                "imputed_values": imputed_count,
                "clean_rows": len(cleaned),
            },
        }
        return json.dumps(envelope, indent=2)

    @kernel_function(
        name="filter_sales_data",
        description="Filter cleaned sales data by optional region and category, returning an updated JSON envelope.",
    )
    def filter_sales_data(
        self,
        data_json: Annotated[str, "JSON string returned by load_and_clean_data"],
        region: Annotated[str, "Region filter (e.g., West, East) or 'All'"] = "All",
        category: Annotated[str, "Category filter (e.g., Furniture, Technology) or 'All'"] = "All",
        output_dir: Annotated[str, "Directory for filtered intermediate CSV"] = "outputs",
    ) -> Annotated[str, "JSON string with filter summary and path to filtered CSV"]:
        envelope = parse_json_payload(data_json, required_keys=["cleaned_csv_path"])
        cleaned_path = Path(envelope["cleaned_csv_path"])
        if not cleaned_path.exists():
            raise FileNotFoundError(f"Cleaned CSV not found at '{cleaned_path}'")

        df = pd.read_csv(cleaned_path)

        # Apply region and category filters sequentially with strict validation
        filtered = _apply_case_insensitive_filter(df, "Region", region)
        filtered = _apply_case_insensitive_filter(filtered, "Category", category)

        inter_dir = Path(output_dir) / "intermediates"
        inter_dir.mkdir(parents=True, exist_ok=True)
        filtered_csv_path = inter_dir / f"filtered_{Path(envelope.get('source_file', 'data')).stem}.csv"
        filtered.to_csv(filtered_csv_path, index=False)

        envelope["stage"] = "filter_sales_data"
        envelope["working_csv_path"] = str(filtered_csv_path)
        envelope["filter_summary"] = {
            "region": region.strip() if region.strip() else "All",
            "category": category.strip() if category.strip() else "All",
            "matched_rows": int(len(filtered)),
        }
        return json.dumps(envelope, indent=2)
