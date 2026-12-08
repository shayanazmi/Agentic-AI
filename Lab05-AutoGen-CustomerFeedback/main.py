"""Main CLI runner executing all 5 mandatory Lab 05 scenarios and generating outputs."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_PYTHON = BASE_DIR / ".venv" / "bin" / "python"

# Ensure running directly with system python or VS Code Run button uses Lab05 .venv
if (
    __name__ == "__main__"
    and VENV_PYTHON.exists()
    and Path(sys.prefix).resolve() != VENV_PYTHON.parent.parent.resolve()
    and os.environ.get("_LAB05_REEXEC") != "1"
):
    os.environ["_LAB05_REEXEC"] = "1"
    os.execv(str(VENV_PYTHON), [str(VENV_PYTHON), __file__, *sys.argv[1:]])

from agents import AGENT_PERSONAS
from config import DEFAULT_LOG_DIR, DEFAULT_OUTPUT_DIR, load_settings
from generate_diagram import generate_architecture_diagram
from orchestrator import MultiAgentFeedbackOrchestrator


def _banner(title: str) -> None:
    print("\n" + "=" * 74)
    print(title)
    print("=" * 74)


async def run_all_scenarios() -> list[dict]:
    """Run all 5 mandatory Lab 05 scenarios and save reports, logs, and summary."""
    settings = load_settings(enable_ai=True)
    orchestrator = MultiAgentFeedbackOrchestrator(settings=settings)
    samples_path = BASE_DIR / "data" / "sample_feedback.json"
    scenarios = json.loads(samples_path.read_text(encoding="utf-8"))["scenarios"]

    _banner("LAB 05: AUTOGEN MULTI-AGENT CUSTOMER FEEDBACK ANALYSIS SYSTEM")
    print(f"Framework: autogen-agentchat (RoundRobinGroupChat + SelectorGroupChat)")
    print(f"LLM Backend: {'NVIDIA NIM (' + settings.model + ')' if settings.has_live_api else 'LocalFallbackEngine (No API key)'}")
    print("Registered Agent Roles:")
    for name, spec in AGENT_PERSONAS.items():
        print(f"  - {name}: {spec['role']}")

    diagram_path = generate_architecture_diagram(DEFAULT_OUTPUT_DIR / "architecture_diagram.png")
    print(f"Architecture Diagram: {diagram_path}")

    summary_rows: list[dict] = []

    for entry in scenarios:
        sid = entry["id"]
        sname = entry["name"]
        text = entry["text"]
        _banner(f"RUNNING {sname.upper()} ({sid})")

        kwargs: dict = {
            "scenario_name": sid,
            "feedback_id": sid,
            "output_dir": DEFAULT_OUTPUT_DIR,
            "log_dir": DEFAULT_LOG_DIR,
            "save_artifacts": True,
        }
        # For Test 5, demonstrate bounded max_round=2 partial synthesis guard or normal live termination
        if sid == "test_5_termination":
            kwargs["max_round_override"] = 2
            kwargs["max_messages_override"] = 3

        report, exec_log = await orchestrator.analyze_feedback(text, **kwargs)

        print(f"Status: {report.status} | Mode: {report.execution_mode} | Termination: {report.termination_reason}")
        print(f"Turns: {exec_log.round_count} | Refinements: {exec_log.refinement_count} | Tokens: {exec_log.total_tokens} | Latency: {exec_log.total_latency_ms} ms")
        if report.sentiment:
            print(f"Sentiment: {report.sentiment.polarity} ({report.sentiment.emotion}, conf={report.sentiment.confidence})")
        print(f"Complaints Extracted: {len(report.complaints)}")
        for comp in report.complaints:
            print(f"  - {comp.complaint_id} [{comp.category}, sev={comp.severity}]: {comp.root_cause}")
        if report.recommendations:
            print(f"Recommendations ({len(report.recommendations.actions)}):")
            for act in report.recommendations.actions:
                print(f"  - {act.action_id} [{act.priority}] -> {act.linked_complaint_id} ({act.owner_team}): {act.action_text}")
        if report.refinement_notes:
            print("Guard / Refinement Notes:", "; ".join(report.refinement_notes))

        summary_rows.append(
            {
                "scenario_id": sid,
                "scenario_name": sname,
                "status": report.status,
                "execution_mode": report.execution_mode,
                "validation_status": report.feedback.validation_status,
                "turns": exec_log.round_count,
                "refinements": exec_log.refinement_count,
                "tokens": exec_log.total_tokens,
                "latency_ms": exec_log.total_latency_ms,
                "termination_reason": report.termination_reason,
                "complaints_count": len(report.complaints),
                "actions_count": len(report.recommendations.actions) if report.recommendations else 0,
            }
        )

    # Also demonstrate SelectorGroupChat vs RoundRobinGroupChat comparison on Test 1 if live API is available
    if settings.has_live_api:
        _banner("FRAMEWORK COMPARISON: SelectorGroupChat ON TEST 1")
        sel_report, sel_log = await orchestrator.analyze_feedback(
            scenarios[0]["text"],
            scenario_name="comparison_selector_test_1",
            feedback_id="cmp-sel-1",
            team_type="selector",
            output_dir=DEFAULT_OUTPUT_DIR,
            log_dir=DEFAULT_LOG_DIR,
            save_artifacts=True,
        )
        print(
            f"SelectorGroupChat -> Status: {sel_report.status} | Turns: {sel_log.round_count} | "
            f"Tokens: {sel_log.total_tokens} | Latency: {sel_log.total_latency_ms} ms | Reason: {sel_report.termination_reason}"
        )
        summary_rows.append(
            {
                "scenario_id": "comparison_selector_test_1",
                "scenario_name": "Comparison: SelectorGroupChat (Test 1)",
                "status": sel_report.status,
                "execution_mode": sel_report.execution_mode,
                "validation_status": sel_report.feedback.validation_status,
                "turns": sel_log.round_count,
                "refinements": sel_log.refinement_count,
                "tokens": sel_log.total_tokens,
                "latency_ms": sel_log.total_latency_ms,
                "termination_reason": sel_report.termination_reason,
                "complaints_count": len(sel_report.complaints),
                "actions_count": len(sel_report.recommendations.actions) if sel_report.recommendations else 0,
            }
        )

    # Demonstrate simulated HTTP 429 error recovery -> LocalFallbackEngine
    _banner("ERROR HANDLING TEST: SIMULATED HTTP 429 -> DETERMINISTIC FALLBACK")
    err_report, err_log = await orchestrator.analyze_feedback(
        scenarios[-1]["text"],
        scenario_name="test_5b_http429_fallback",
        feedback_id="test-5b-429",
        simulate_rate_limit_failures=3,
        output_dir=DEFAULT_OUTPUT_DIR,
        log_dir=DEFAULT_LOG_DIR,
        save_artifacts=True,
    )
    print(
        f"429 Recovery -> Status: {err_report.status} | Mode: {err_report.execution_mode} | "
        f"Errors Caught: {len(err_log.errors)} | Reason: {err_report.termination_reason}"
    )
    summary_rows.append(
        {
            "scenario_id": "test_5b_http429_fallback",
            "scenario_name": "Test 5b: Simulated HTTP 429 Recovery",
            "status": err_report.status,
            "execution_mode": err_report.execution_mode,
            "validation_status": err_report.feedback.validation_status,
            "turns": err_log.round_count,
            "refinements": err_log.refinement_count,
            "tokens": err_log.total_tokens,
            "latency_ms": err_log.total_latency_ms,
            "termination_reason": err_report.termination_reason,
            "complaints_count": len(err_report.complaints),
            "actions_count": len(err_report.recommendations.actions) if err_report.recommendations else 0,
        }
    )

    summary_path = DEFAULT_OUTPUT_DIR / "all_scenarios_summary.json"
    summary_path.write_text(json.dumps(summary_rows, indent=2), encoding="utf-8")
    _banner("EXECUTION COMPLETE")
    print(f"Summary saved to: {summary_path}")
    return summary_rows


if __name__ == "__main__":
    asyncio.run(run_all_scenarios())
