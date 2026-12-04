# Built-in tool to build safe file paths (works on Mac, Windows, and Linux)
from pathlib import Path

# Pandas is our data table library (like Excel inside Python)
import pandas as pd

# FastAPI creates our web API; HTTPException lets us send clean error messages (like 404)
from fastapi import FastAPI, HTTPException

# BaseModel and Field from Pydantic check that user inputs are the right type and range
from pydantic import BaseModel, Field

# Build the path to our CSV file: <this folder>/data/superstore.csv
DATA_PATH = Path(__file__).parent / "data" / "superstore.csv"

# Create the main FastAPI app object (this is what Uvicorn runs)
app = FastAPI(
    title="Discount Bleed Profit Auditor API",
    description="A simple sales & revenue analysis API that detects profit loss from excessive discounts.",
    version="1.0.0",
)


def preprocess_data(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean empty rows, fill missing values, and tidy up text columns."""
    # Count how many rows were in the raw CSV file before cleaning
    raw_rows = len(raw_df)

    # Drop rows where Sales, Discount, or Profit are missing (those 806 rows have no order data)
    # .copy() gives us a fresh table so we do not accidentally change raw_df
    cleaned = raw_df.dropna(subset=["Sales", "Discount", "Profit"]).copy()
    dropped_empty_rows = raw_rows - len(cleaned)

    # Loop through every column and fill any leftover missing (NaN) values
    imputed_count = 0
    for col in cleaned.columns:
        missing = int(cleaned[col].isna().sum())
        if missing == 0:
            continue  # Skip this column if nothing is missing

        # If the column holds numbers (like Postal Code), fill blanks with the middle value (median)
        if pd.api.types.is_numeric_dtype(cleaned[col]):
            cleaned[col] = cleaned[col].fillna(cleaned[col].median())
        else:
            # If the column holds text, fill blanks with the most common value (mode)
            mode_vals = cleaned[col].mode(dropna=True)
            fill_val = mode_vals.iloc[0] if not mode_vals.empty else "Unknown"
            cleaned[col] = cleaned[col].fillna(fill_val)

        imputed_count += missing

    # Remove extra spaces at the start/end of text in these key columns
    for col in ["Region", "Category", "Sub-Category"]:
        cleaned[col] = cleaned[col].astype(str).str.strip()

    # Save a small summary dictionary showing what our cleaning step did
    report = {
        "raw_rows": raw_rows,
        "dropped_empty_rows": dropped_empty_rows,
        "imputed_values": imputed_count,
        "clean_rows": len(cleaned),
    }
    return cleaned, report


# Read the CSV file once when the server starts, clean it, and store the table in 'df'
df, cleaning_report = preprocess_data(pd.read_csv(DATA_PATH))


def filter_by_column(data: pd.DataFrame, column: str, value: str | None) -> pd.DataFrame:
    """Filter a table by a column value (ignoring uppercase/lowercase), or send a 404 error."""
    # If the user did not pass a filter value (None), return the whole table as-is
    if value is None:
        return data

    # Compare both sides in lowercase so "east", "East", and "EAST" all match
    filtered = data[data[column].str.lower() == value.strip().lower()]

    # If zero rows matched, stop and send a polite 404 message listing valid options
    if filtered.empty:
        valid_values = sorted(data[column].dropna().unique().tolist())
        raise HTTPException(
            status_code=404,
            detail=f"{column} '{value}' not found. Choose from: {valid_values}",
        )
    return filtered


# GET "/" is the home/welcome route (runs when someone opens http://127.0.0.1:8000/)
@app.get("/", tags=["General"])
def welcome():
    """Welcome endpoint with basic dataset metadata and preprocessing summary."""
    # FastAPI automatically turns this Python dictionary into JSON for the browser
    return {
        "message": "Welcome to the Discount Bleed Profit Auditor API!",
        "data_cleaning_report": cleaning_report,
        "columns": list(df.columns),
        "docs_url": "/docs",
    }


# GET "/sales/summary" reads data; 'region' is an optional URL parameter (?region=East)
@app.get("/sales/summary", tags=["Sales Analysis"])
def sales_summary(region: str | None = None):
    """Returns overall sales, profit, and category breakdown (optionally filtered by region)."""
    # Filter the table by region if the user provided one (otherwise keep all rows)
    data = filter_by_column(df, "Region", region)

    # Group rows by Category, add up Sales and Profit, round to 2 decimals, and convert to a dict
    by_category = (
        data.groupby("Category")[["Sales", "Profit"]]
        .sum()
        .round(2)
        .to_dict(orient="index")
    )

    # Convert numpy numbers to normal Python int/float so FastAPI can turn them into JSON cleanly
    return {
        "region_filter": region if region else "All",
        "total_orders": int(len(data)),
        "total_sales": round(float(data["Sales"].sum()), 2),
        "total_profit": round(float(data["Profit"].sum()), 2),
        "avg_discount_pct": round(float(data["Discount"].mean() * 100), 2),
        "by_category": by_category,
    }


# This class defines what JSON body the user must send to /actions/discount-bleed
class DiscountBleedRequest(BaseModel):
    # ge=0.0, le=1.0 means the number must be between 0.0 (0%) and 1.0 (100%)
    min_discount: float = Field(default=0.2, ge=0.0, le=1.0, description="Minimum discount threshold (0.2 = 20%)")
    # ge=1, le=20 means the user can ask for between 1 and 20 sub-categories
    top_n: int = Field(default=5, ge=1, le=20, description="Number of worst sub-categories to return")


# POST "/actions/discount-bleed" receives JSON input in 'payload' and runs our loss analysis
@app.post("/actions/discount-bleed", tags=["Custom Actions"])
def detect_discount_bleed(payload: DiscountBleedRequest):
    """Finds orders with high discounts that lost money and ranks the worst sub-categories."""
    # Keep only rows where Discount >= user's threshold AND Profit is negative (< 0)
    bleed_orders = df[(df["Discount"] >= payload.min_discount) & (df["Profit"] < 0)]

    # If no orders lost money at that discount level, return zeros and an empty list
    if bleed_orders.empty:
        return {
            "min_discount_pct": round(payload.min_discount * 100, 1),
            "loss_making_orders": 0,
            "total_profit_lost": 0.0,
            "worst_subcategories": [],
        }

    # Group loss-making orders by Sub-Category, count orders, sum sales/profit, sort worst-first
    worst = (
        bleed_orders.groupby("Sub-Category")
        .agg(
            loss_orders=("Order ID", "count"),
            total_sales=("Sales", "sum"),
            total_profit_lost=("Profit", "sum"),
            avg_discount=("Discount", "mean"),
        )
        .sort_values("total_profit_lost", ascending=True)  # Most negative profit goes to the top
        .head(payload.top_n)  # Keep only the top N worst sub-categories
        .round(2)
        .reset_index()  # Turn Sub-Category from index back into a normal column
        .to_dict(orient="records")  # Convert rows into a list of dictionaries for JSON
    )

    return {
        "min_discount_pct": round(payload.min_discount * 100, 1),
        "loss_making_orders": int(len(bleed_orders)),
        "total_profit_lost": round(float(bleed_orders["Profit"].sum()), 2),
        "worst_subcategories": worst,
    }


# This class defines the JSON body for our "what-if" discount cap simulator
class DiscountCapRequest(BaseModel):
    max_discount: float = Field(default=0.15, ge=0.0, le=0.9, description="Maximum allowed discount (0.15 = 15%)")
    category: str | None = Field(default=None, description="Optional category filter (e.g., Furniture)")


# POST "/actions/simulate-discount-cap" calculates how much profit is saved by capping discounts
@app.post("/actions/simulate-discount-cap", tags=["Custom Actions"])
def simulate_discount_cap(payload: DiscountCapRequest):
    """Simulates how much profit would be recovered if discounts were capped at max_discount."""
    # Filter by category if provided (or use all rows if category is None)
    data = filter_by_column(df, "Category", payload.category)

    # Find only the rows where the given discount was higher than the new cap (and < 100% to avoid divide-by-zero)
    capped_mask = (data["Discount"] > payload.max_discount) & (data["Discount"] < 1.0)
    affected_orders = int(capped_mask.sum())

    # Step 1: Undo the old discount to get the original full price
    original_price = data.loc[capped_mask, "Sales"] / (1.0 - data.loc[capped_mask, "Discount"])
    # Step 2: Apply the new smaller capped discount to get new higher sales
    new_sales = original_price * (1.0 - payload.max_discount)
    # Step 3: The extra money collected goes straight to profit
    extra_profit = float((new_sales - data.loc[capped_mask, "Sales"]).sum())

    current_profit = float(data["Profit"].sum())
    projected_profit = current_profit + extra_profit

    return {
        "category_filter": payload.category if payload.category else "All",
        "max_discount_cap_pct": round(payload.max_discount * 100, 1),
        "orders_affected": affected_orders,
        "current_profit": round(current_profit, 2),
        "projected_profit": round(projected_profit, 2),
        "profit_recovered": round(extra_profit, 2),
    }


# This block only runs when you press Run / 'python main.py' directly, starting the local web server
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
