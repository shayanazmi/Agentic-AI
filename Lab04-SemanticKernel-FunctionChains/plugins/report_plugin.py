"""Semantic Kernel Plugin 3: Structured report generation with optional NVIDIA NIM narrative."""

import json
from pathlib import Path
from typing import Annotated

from semantic_kernel.contents import ChatHistory
from semantic_kernel.functions import kernel_function

from plugins import parse_json_payload


def _build_fallback_narrative(envelope: dict) -> list[str]:
    """Deterministic 3-bullet executive commentary used when no LLM service is configured or reachable."""
    bleed = envelope["discount_bleed"]
    sim = envelope["cap_simulation"]
    worst = bleed.get("worst_subcategories", [])
    top_culprit = worst[0]["Sub-Category"] if worst else "None"
    top_loss = worst[0]["total_profit_lost"] if worst else 0.0

    return [
        f"Audit flagged {bleed['loss_making_orders']} loss-making orders at >= {bleed['min_discount_pct']}% discount, costing ${abs(bleed['total_profit_lost']):,.2f} in profit.",
        f"Primary margin leak comes from '{top_culprit}' (${top_loss:,.2f} net loss across discounted orders).",
        f"Capping discounts at {sim['max_discount_cap_pct']}% across {sim['orders_affected']} orders projects +${sim['profit_recovered']:,.2f} in recovered profit.",
    ]


class ReportPlugin:
    """Semantic Kernel plugin for generating Markdown & JSON audit reports (with optional AI narrative)."""

    def __init__(self, kernel=None, ai_service_id: str | None = None):
        self.kernel = kernel
        self.ai_service_id = ai_service_id

    async def _generate_narrative(self, envelope: dict) -> tuple[list[str], str]:
        """Try NVIDIA NIM via Semantic Kernel ChatCompletion; gracefully fall back if unavailable."""
        if self.kernel is None or not self.ai_service_id:
            return _build_fallback_narrative(envelope), "deterministic_fallback"

        try:
            chat_service = self.kernel.get_service(self.ai_service_id)
            history = ChatHistory()
            history.add_system_message(
                "You are a concise retail data analyst. Write exactly 3 short bullet points summarizing the financial findings and action plan. Use only numbers provided."
            )
            compact_stats = {
                "scope": envelope.get("filter_summary", {"region": "All", "category": "All"}),
                "kpis": envelope["kpis"],
                "discount_bleed": envelope["discount_bleed"],
                "cap_simulation": envelope["cap_simulation"],
            }
            history.add_user_message(f"Summarize these sales audit metrics:\n{json.dumps(compact_stats)}")

            # Use service's default prompt execution settings
            settings = self.kernel.get_prompt_execution_settings_from_service_id(self.ai_service_id)
            reply = await chat_service.get_chat_message_content(chat_history=history, settings=settings)
            text = str(reply).strip()
            bullets = [line.lstrip("-*• ").strip() for line in text.splitlines() if line.strip()]
            if bullets:
                return bullets[:3], "nvidia_nim"
        except Exception:
            # Never fail the deterministic workflow if external LLM API is offline or rate-limited
            pass

        return _build_fallback_narrative(envelope), "deterministic_fallback"

    @kernel_function(
        name="generate_report",
        description="Format analysis metrics into a Markdown & JSON executive report and save artifacts to outputs/.",
    )
    async def generate_report(
        self,
        analysis_json: Annotated[str, "JSON envelope returned by AnalysisPlugin"],
        output_dir: Annotated[str, "Directory to save report files"] = "outputs",
        run_name: Annotated[str, "Filename prefix for saved report artifacts"] = "sales_audit",
    ) -> Annotated[str, "Final JSON string containing saved file paths, summary, and Markdown report"]:
        envelope = parse_json_payload(
            analysis_json,
            required_keys=["kpis", "category_breakdown", "discount_bleed", "cap_simulation"],
        )

        narrative_bullets, narrative_source = await self._generate_narrative(envelope)
        clean_rep = envelope.get("cleaning_report", {})
        filt = envelope.get("filter_summary", {"region": "All", "category": "All"})
        kpis = envelope["kpis"]
        bleed = envelope["discount_bleed"]
        sim = envelope["cap_simulation"]

        # Build Markdown report cleanly
        lines = [
            f"# Sales & Discount Bleed Executive Report (`{run_name}`)",
            "",
            f"- **Source Dataset:** `{envelope.get('source_file', 'N/A')}`",
            f"- **Scope:** Region = `{filt.get('region', 'All')}` | Category = `{filt.get('category', 'All')}`",
        ]
        if clean_rep:
            lines.append(
                f"- **Data Cleaning:** {clean_rep.get('raw_rows', 0)} raw -> {clean_rep.get('clean_rows', 0)} clean rows "
                f"(dropped {clean_rep.get('dropped_rows', 0)}, imputed {clean_rep.get('imputed_values', 0)})"
            )

        lines.extend(
            [
                "",
                "## Overall KPIs",
                f"- **Total Orders:** {kpis['total_orders']:,}",
                f"- **Total Sales:** ${kpis['total_sales']:,.2f}",
                f"- **Total Profit:** ${kpis['total_profit']:,.2f}",
                f"- **Average Discount:** {kpis['avg_discount_pct']}%",
                "",
                "## Category Breakdown",
                "| Category | Orders | Sales | Profit |",
                "| :--- | ---: | ---: | ---: |",
            ]
        )
        for cat, stats in envelope["category_breakdown"].items():
            lines.append(f"| {cat} | {stats['orders']:,} | ${stats['sales']:,.2f} | ${stats['profit']:,.2f} |")

        lines.extend(
            [
                "",
                f"## Discount Bleed (>= {bleed['min_discount_pct']}% Discount & Negative Profit)",
                f"- **Loss-Making Orders:** {bleed['loss_making_orders']:,}",
                f"- **Total Profit Lost:** ${bleed['total_profit_lost']:,.2f}",
                "",
                "| Sub-Category | Loss Orders | Sales | Profit Lost | Avg Discount |",
                "| :--- | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in bleed.get("worst_subcategories", []):
            lines.append(
                f"| {row['Sub-Category']} | {row['loss_orders']} | ${row['total_sales']:,.2f} | "
                f"${row['total_profit_lost']:,.2f} | {round(row['avg_discount'] * 100, 1)}% |"
            )

        lines.extend(
            [
                "",
                f"## Discount Cap Simulation (Max {sim['max_discount_cap_pct']}%)",
                f"- **Orders Affected:** {sim['orders_affected']:,} (skipped {sim['skipped_full_discount_orders']} at 100% discount)",
                f"- **Current Profit:** ${sim['current_profit']:,.2f}",
                f"- **Projected Profit:** ${sim['projected_profit']:,.2f}",
                f"- **Estimated Profit Recovered:** +${sim['profit_recovered']:,.2f}",
                "",
                f"## Executive Recommendations (`{narrative_source}`)",
            ]
        )
        for bullet in narrative_bullets:
            lines.append(f"- {bullet}")

        report_md = "\n".join(lines) + "\n"

        # Save final Markdown and JSON summary artifacts
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        md_file = out_path / f"{run_name}_report.md"
        json_file = out_path / f"{run_name}_summary.json"

        final_payload = {
            "status": "ok",
            "stage": "generate_report",
            "run_name": run_name,
            "narrative_source": narrative_source,
            "executive_narrative": narrative_bullets,
            "source_file": envelope.get("source_file"),
            "cleaning_report": clean_rep,
            "filter_summary": filt,
            "kpis": kpis,
            "category_breakdown": envelope["category_breakdown"],
            "discount_bleed": bleed,
            "cap_simulation": sim,
            "saved_files": {
                "markdown_report": str(md_file),
                "json_summary": str(json_file),
            },
            "report_markdown": report_md,
        }

        md_file.write_text(report_md, encoding="utf-8")
        json_file.write_text(json.dumps(final_payload, indent=2), encoding="utf-8")
        return json.dumps(final_payload, indent=2)
