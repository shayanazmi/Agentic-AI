"""Main execution script demonstrating individual SK functions, function chains, and error handling."""

import asyncio
import json
import os
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_PYTHON = BASE_DIR / ".venv" / "bin" / "python"

# Ensure VS Code's Run button works even if a different Python interpreter is selected
if (
    VENV_PYTHON.exists()
    and Path(sys.prefix).resolve() != VENV_PYTHON.parent.parent.resolve()
    and os.environ.get("_LAB04_REEXEC") != "1"
):
    os.environ["_LAB04_REEXEC"] = "1"
    os.execv(str(VENV_PYTHON), [str(VENV_PYTHON), __file__, *sys.argv[1:]])

from service_wrapper import SemanticKernelServiceWrapper

DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"


def _print_banner(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


async def main() -> None:
    _print_banner("LAB 4: SEMANTIC KERNEL SERVICE WRAPPER & FUNCTION CHAINS")

    # Initialize wrapper (automatically checks .env for optional NVIDIA NIM key)
    wrapper = SemanticKernelServiceWrapper(enable_ai=True)
    print("Registered Plugins & Functions:")
    for plugin_name, funcs in wrapper.list_plugins().items():
        print(f"  - {plugin_name}: {funcs}")
    print(f"AI Narrative Service: {wrapper.ai_service_id or 'Offline / Deterministic Fallback'}")

    # ------------------------------------------------------------------
    # 1. Individual Function Execution (Standalone Testing)
    # ------------------------------------------------------------------
    _print_banner("1. INDIVIDUAL FUNCTION EXECUTION")
    clean_json = await wrapper.run_function(
        "DataPlugin",
        "load_and_clean_data",
        file_path=str(DATA_DIR / "superstore.csv"),
        output_dir=str(OUTPUT_DIR),
    )
    clean_data = json.loads(clean_json)
    print("DataPlugin.load_and_clean_data ->", json.dumps(clean_data["cleaning_report"]))

    bleed_json = await wrapper.run_function(
        "AnalysisPlugin",
        "analyze_discount_bleed",
        data_json=clean_json,
        min_discount=0.20,
        max_discount=0.15,
        top_n=3,
    )
    bleed_data = json.loads(bleed_json)
    print("AnalysisPlugin.analyze_discount_bleed (Top 3):", json.dumps(bleed_data["discount_bleed"]["worst_subcategories"], indent=2))

    # ------------------------------------------------------------------
    # 2. Complete 4-Step Function Chain on Primary Dataset (superstore.csv)
    # ------------------------------------------------------------------
    _print_banner("2. COMPLETE FUNCTION CHAIN — SUPERSTORE (ALL REGIONS)")
    full_run = await wrapper.run_sales_audit_chain(
        file_path=str(DATA_DIR / "superstore.csv"),
        region="All",
        category="All",
        min_discount=0.20,
        max_discount=0.15,
        top_n=5,
        output_dir=str(OUTPUT_DIR),
        run_name="superstore_all",
    )
    for s in full_run["steps"]:
        print(f"  Step {s['step']}: {s['plugin']}.{s['function']} ({s['duration_ms']} ms)")
    final = full_run["final_output"]
    print(f"Total Duration: {full_run['total_duration_ms']} ms | Narrative Source: {final['narrative_source']}")
    print("KPIs:", json.dumps(final["kpis"]))
    print("Cap Simulation:", json.dumps(final["cap_simulation"]))
    print("Saved Files:", json.dumps(final["saved_files"]))

    # Filtered run: West + Furniture
    _print_banner("3. COMPLETE FUNCTION CHAIN — SUPERSTORE (WEST / FURNITURE)")
    west_run = await wrapper.run_sales_audit_chain(
        file_path=str(DATA_DIR / "superstore.csv"),
        region="West",
        category="Furniture",
        min_discount=0.20,
        max_discount=0.15,
        top_n=3,
        output_dir=str(OUTPUT_DIR),
        run_name="superstore_west_furniture",
    )
    print("Filtered KPIs:", json.dumps(west_run["final_output"]["kpis"]))
    print("Filtered Cap Simulation:", json.dumps(west_run["final_output"]["cap_simulation"]))

    # ------------------------------------------------------------------
    # 3. Secondary Dirty Dataset Experiment (sample_regional_sales.csv)
    # ------------------------------------------------------------------
    _print_banner("4. SECONDARY DATASET EXPERIMENT — SAMPLE REGIONAL SALES")
    sample_run = await wrapper.run_sales_audit_chain(
        file_path=str(DATA_DIR / "sample_regional_sales.csv"),
        region="All",
        category="All",
        min_discount=0.20,
        max_discount=0.15,
        top_n=3,
        output_dir=str(OUTPUT_DIR),
        run_name="sample_regional",
    )
    sample_final = sample_run["final_output"]
    print("Cleaning Report (Dirty CSV):", json.dumps(sample_final["cleaning_report"]))
    print("Cap Simulation (100% Discount Guard):", json.dumps(sample_final["cap_simulation"]))

    # ------------------------------------------------------------------
    # 4. Input Validation & Error Handling Verification
    # ------------------------------------------------------------------
    _print_banner("5. INPUT VALIDATION & ERROR HANDLING TESTS")
    error_cases = [
        ("Missing file", wrapper.run_function("DataPlugin", "load_and_clean_data", file_path="data/does_not_exist.csv")),
        ("Invalid category", wrapper.run_function("DataPlugin", "filter_sales_data", data_json=clean_json, category="Electronics")),
        ("Out-of-range discount", wrapper.run_function("AnalysisPlugin", "analyze_discount_bleed", data_json=clean_json, min_discount=1.5)),
        ("Malformed JSON", wrapper.run_function("ReportPlugin", "generate_report", analysis_json="{bad-json")),
    ]
    for label, coro in error_cases:
        try:
            await coro
        except Exception as exc:
            print(f"  [PASS] {label} caught cleanly -> {type(exc).__name__}: {exc}")

    # ------------------------------------------------------------------
    # 5. Manual Execution vs. Automated Chain Comparison (deterministic timing)
    # ------------------------------------------------------------------
    _print_banner("6. MANUAL VS. AUTOMATED CHAIN COMPARISON")
    local_wrapper = SemanticKernelServiceWrapper(enable_ai=False)
    t0 = time.perf_counter()
    s1 = await local_wrapper.run_function("DataPlugin", "load_and_clean_data", file_path=str(DATA_DIR / "sample_regional_sales.csv"), output_dir=str(OUTPUT_DIR))
    s2 = await local_wrapper.run_function("DataPlugin", "filter_sales_data", data_json=s1, region="West", category="All", output_dir=str(OUTPUT_DIR))
    s3 = await local_wrapper.run_function("AnalysisPlugin", "analyze_discount_bleed", data_json=s2)
    s4 = await local_wrapper.run_function("ReportPlugin", "generate_report", analysis_json=s3, output_dir=str(OUTPUT_DIR), run_name="manual_compare")
    manual_ms = round((time.perf_counter() - t0) * 1000, 2)

    auto_run = await local_wrapper.run_sales_audit_chain(
        file_path=str(DATA_DIR / "sample_regional_sales.csv"),
        region="West",
        category="All",
        output_dir=str(OUTPUT_DIR),
        run_name="auto_compare",
    )
    print(f"  Manual Sequential Calls : {manual_ms} ms (4 manual wiring calls, no auto trace/intermediates)")
    print(f"  Automated run_chain()   : {auto_run['total_duration_ms']} ms (1 call, auto step timing + intermediate JSON snapshots)")
    assert json.loads(s4)["kpis"] == auto_run["final_output"]["kpis"], "Manual and automated outputs must match!"
    print("  [PASS] Manual and automated chain KPIs match identically.")


if __name__ == "__main__":
    asyncio.run(main())
