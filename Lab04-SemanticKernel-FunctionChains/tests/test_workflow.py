"""Automated pytest suite for Semantic Kernel plugins, service wrapper, and function chains."""

import asyncio
import json
import os
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
VENV_PYTHON = LAB_DIR / ".venv" / "bin" / "python"

# Ensure pressing VS Code's Run button inside test_workflow.py uses the project .venv
if (
    __name__ == "__main__"
    and VENV_PYTHON.exists()
    and Path(sys.prefix).resolve() != VENV_PYTHON.parent.parent.resolve()
    and os.environ.get("_LAB04_REEXEC") != "1"
):
    os.environ["_LAB04_REEXEC"] = "1"
    os.execv(str(VENV_PYTHON), [str(VENV_PYTHON), __file__, *sys.argv[1:]])

import pytest

sys.path.insert(0, str(LAB_DIR))

from service_wrapper import SemanticKernelServiceWrapper

DATA_DIR = LAB_DIR / "data"


@pytest.fixture
def wrapper() -> SemanticKernelServiceWrapper:
    """Offline-safe wrapper fixture so unit tests run fast and deterministically."""
    return SemanticKernelServiceWrapper(enable_ai=False)


def test_plugins_registered(wrapper: SemanticKernelServiceWrapper):
    plugins = wrapper.list_plugins()
    assert set(plugins.keys()) == {"DataPlugin", "AnalysisPlugin", "ReportPlugin"}
    assert "load_and_clean_data" in plugins["DataPlugin"]
    assert "filter_sales_data" in plugins["DataPlugin"]
    assert "analyze_discount_bleed" in plugins["AnalysisPlugin"]
    assert "generate_report" in plugins["ReportPlugin"]


def test_load_and_clean_superstore(wrapper: SemanticKernelServiceWrapper, tmp_path: Path):
    out_json = asyncio.run(
        wrapper.run_function(
            "DataPlugin",
            "load_and_clean_data",
            file_path=str(DATA_DIR / "superstore.csv"),
            output_dir=str(tmp_path),
        )
    )
    data = json.loads(out_json)
    assert data["cleaning_report"] == {
        "raw_rows": 10800,
        "dropped_rows": 806,
        "imputed_values": 11,
        "clean_rows": 9994,
    }
    assert Path(data["cleaned_csv_path"]).exists()


def test_full_chain_superstore_all_and_furniture(wrapper: SemanticKernelServiceWrapper, tmp_path: Path):
    # Full Superstore audit
    all_res = asyncio.run(
        wrapper.run_sales_audit_chain(
            file_path=str(DATA_DIR / "superstore.csv"),
            min_discount=0.20,
            max_discount=0.15,
            top_n=3,
            output_dir=str(tmp_path),
            run_name="test_all",
        )
    )
    assert len(all_res["steps"]) == 4
    final_all = all_res["final_output"]
    assert final_all["discount_bleed"]["loss_making_orders"] == 1850
    assert final_all["discount_bleed"]["total_profit_lost"] == -155773.31
    assert final_all["narrative_source"] == "deterministic_fallback"
    assert Path(final_all["saved_files"]["markdown_report"]).exists()
    assert Path(final_all["saved_files"]["json_summary"]).exists()

    # Furniture-only cap simulation (case-insensitive filter check)
    furn_res = asyncio.run(
        wrapper.run_sales_audit_chain(
            file_path=str(DATA_DIR / "superstore.csv"),
            category="furniture",
            max_discount=0.15,
            output_dir=str(tmp_path),
            run_name="test_furniture",
        )
    )
    sim = furn_res["final_output"]["cap_simulation"]
    assert sim["orders_affected"] == 1157
    assert sim["profit_recovered"] == 87148.27


def test_secondary_dirty_dataset_and_full_discount_guard(wrapper: SemanticKernelServiceWrapper, tmp_path: Path):
    res = asyncio.run(
        wrapper.run_sales_audit_chain(
            file_path=str(DATA_DIR / "sample_regional_sales.csv"),
            region="all",
            category="all",
            output_dir=str(tmp_path),
            run_name="test_dirty",
        )
    )
    final = res["final_output"]
    # 18 raw rows: REG-1013 has corrupt 'bad_num' and missing Profit/Discount -> dropped; 2 missing Postal Codes imputed
    assert final["cleaning_report"]["raw_rows"] == 18
    assert final["cleaning_report"]["dropped_rows"] == 1
    assert final["cleaning_report"]["clean_rows"] == 17
    assert final["cleaning_report"]["imputed_values"] == 2
    # REG-1016 has Discount=1.0 -> safely skipped in cap simulation instead of ZeroDivisionError
    assert final["cap_simulation"]["skipped_full_discount_orders"] == 1


def test_validation_and_error_handling(wrapper: SemanticKernelServiceWrapper, tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="not found"):
        asyncio.run(
            wrapper.run_function(
                "DataPlugin",
                "load_and_clean_data",
                file_path=str(DATA_DIR / "missing.csv"),
                output_dir=str(tmp_path),
            )
        )

    clean_json = asyncio.run(
        wrapper.run_function(
            "DataPlugin",
            "load_and_clean_data",
            file_path=str(DATA_DIR / "sample_regional_sales.csv"),
            output_dir=str(tmp_path),
        )
    )

    with pytest.raises(ValueError, match="not found"):
        asyncio.run(
            wrapper.run_function(
                "DataPlugin",
                "filter_sales_data",
                data_json=clean_json,
                category="InvalidCategory",
                output_dir=str(tmp_path),
            )
        )

    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        asyncio.run(
            wrapper.run_function(
                "AnalysisPlugin",
                "analyze_discount_bleed",
                data_json=clean_json,
                min_discount=1.5,
            )
        )

    with pytest.raises(ValueError, match="Malformed JSON"):
        asyncio.run(
            wrapper.run_function(
                "ReportPlugin",
                "generate_report",
                analysis_json="{not-valid-json",
                output_dir=str(tmp_path),
            )
        )


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
