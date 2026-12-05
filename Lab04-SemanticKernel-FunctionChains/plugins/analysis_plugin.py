"""Semantic Kernel Plugin 2: Revenue KPIs, discount bleed detection, and cap simulation."""

import json
from pathlib import Path
from typing import Annotated

import pandas as pd
from semantic_kernel.functions import kernel_function

from plugins import parse_json_payload


def _validate_range(value: float, name: str, min_val: float, max_val: float) -> None:
    """Ensure numeric parameters stay within safe business bounds."""
    if not (min_val <= value <= max_val):
        raise ValueError(f"Parameter '{name}' must be between {min_val} and {max_val} (got {value}).")


class AnalysisPlugin:
    """Native Semantic Kernel plugin for discount bleed auditing and profit-recovery simulation."""

    @kernel_function(
        name="analyze_discount_bleed",
        description="Compute revenue KPIs, category breakdown, worst bleed sub-categories, and discount-cap profit recovery.",
    )
    def analyze_discount_bleed(
        self,
        data_json: Annotated[str, "JSON envelope from DataPlugin"],
        min_discount: Annotated[float, "Discount threshold (0.0 to 1.0) to flag bleed orders"] = 0.20,
        max_discount: Annotated[float, "Proposed discount cap (0.0 to 0.9) for what-if simulation"] = 0.15,
        top_n: Annotated[int, "Number of worst sub-categories to rank (1 to 20)"] = 5,
    ) -> Annotated[str, "JSON string containing KPIs, category breakdown, bleed ranking, and cap simulation"]:
        # Step 1: Parse upstream envelope and validate numeric inputs
        envelope = parse_json_payload(data_json)
        csv_key = "working_csv_path" if "working_csv_path" in envelope else "cleaned_csv_path"
        if csv_key not in envelope:
            raise ValueError("Missing 'working_csv_path' or 'cleaned_csv_path' in upstream JSON.")

        _validate_range(float(min_discount), "min_discount", 0.0, 1.0)
        _validate_range(float(max_discount), "max_discount", 0.0, 0.9)
        _validate_range(int(top_n), "top_n", 1, 20)

        csv_path = Path(envelope[csv_key])
        if not csv_path.exists():
            raise FileNotFoundError(f"Working CSV not found at '{csv_path}'")

        df = pd.read_csv(csv_path)
        if df.empty:
            raise ValueError("Working dataset is empty; cannot compute sales metrics.")

        # Step 2: Overall KPIs
        kpis = {
            "total_orders": int(len(df)),
            "total_sales": round(float(df["Sales"].sum()), 2),
            "total_profit": round(float(df["Profit"].sum()), 2),
            "avg_discount_pct": round(float(df["Discount"].mean() * 100), 2),
        }

        # Step 3: Disaggregated Category Breakdown (avoids hiding category losses in global averages)
        by_category_df = (
            df.groupby("Category")
            .agg(orders=("Order ID", "count"), sales=("Sales", "sum"), profit=("Profit", "sum"))
            .round(2)
        )
        category_breakdown = {
            cat: {
                "orders": int(row["orders"]),
                "sales": float(row["sales"]),
                "profit": float(row["profit"]),
            }
            for cat, row in by_category_df.iterrows()
        }

        # Step 4: Discount Bleed Detection (high discount + negative profit)
        bleed_orders = df[(df["Discount"] >= min_discount) & (df["Profit"] < 0)]
        if bleed_orders.empty:
            worst_subcategories = []
            loss_orders_count = 0
            total_profit_lost = 0.0
        else:
            worst_df = (
                bleed_orders.groupby("Sub-Category")
                .agg(
                    loss_orders=("Order ID", "count"),
                    total_sales=("Sales", "sum"),
                    total_profit_lost=("Profit", "sum"),
                    avg_discount=("Discount", "mean"),
                )
                .sort_values("total_profit_lost", ascending=True)
                .head(int(top_n))
                .round(2)
                .reset_index()
            )
            worst_subcategories = worst_df.to_dict(orient="records")
            loss_orders_count = int(len(bleed_orders))
            total_profit_lost = round(float(bleed_orders["Profit"].sum()), 2)

        # Step 5: Discount Cap Simulation (explicitly guard Discount < 1.0 to avoid divide-by-zero)
        full_discount_skipped = int((df["Discount"] >= 1.0).sum())
        capped_mask = (df["Discount"] > max_discount) & (df["Discount"] < 1.0)
        affected_orders = int(capped_mask.sum())

        if affected_orders > 0:
            original_price = df.loc[capped_mask, "Sales"] / (1.0 - df.loc[capped_mask, "Discount"])
            new_sales = original_price * (1.0 - max_discount)
            extra_profit = float((new_sales - df.loc[capped_mask, "Sales"]).sum())
        else:
            extra_profit = 0.0

        current_profit = float(df["Profit"].sum())
        projected_profit = current_profit + extra_profit

        # Step 6: Package enriched envelope for ReportPlugin
        envelope["stage"] = "analyze_discount_bleed"
        envelope["kpis"] = kpis
        envelope["category_breakdown"] = category_breakdown
        envelope["discount_bleed"] = {
            "min_discount_pct": round(min_discount * 100, 1),
            "loss_making_orders": loss_orders_count,
            "total_profit_lost": total_profit_lost,
            "worst_subcategories": worst_subcategories,
        }
        envelope["cap_simulation"] = {
            "max_discount_cap_pct": round(max_discount * 100, 1),
            "orders_affected": affected_orders,
            "skipped_full_discount_orders": full_discount_skipped,
            "current_profit": round(current_profit, 2),
            "projected_profit": round(projected_profit, 2),
            "profit_recovered": round(extra_profit, 2),
        }
        return json.dumps(envelope, indent=2)
