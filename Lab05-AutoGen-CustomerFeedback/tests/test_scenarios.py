"""Offline deterministic pytest suite covering all 5 mandatory Lab 05 scenarios and error guards."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest
from autogen_ext.models.replay import ReplayChatCompletionClient

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import RuntimeSettings, TERMINATION_TOKEN, mask_secrets
from fallback import LocalFallbackEngine
from orchestrator import MultiAgentFeedbackOrchestrator, extract_json_object
from validator import validate_batch, validate_feedback_text


def _offline_settings() -> RuntimeSettings:
    return RuntimeSettings(api_key=None, max_round=10, max_messages=12, token_budget=6000, max_refinements=2)


def test_scenario_1_simple_task_collaboration(tmp_path):
    """Test 1: Simple task executes all 3 agents in RoundRobinGroupChat and terminates cleanly."""
    review = "The mobile app crashed twice during checkout and failed to complete my order."
    replay = ReplayChatCompletionClient(
        [
            json.dumps(
                {
                    "polarity": "negative",
                    "emotion": "frustrated",
                    "confidence": 0.94,
                    "evidence_quote": "mobile app crashed twice during checkout",
                }
            ),
            json.dumps(
                {
                    "complaints": [
                        {
                            "complaint_id": "C1",
                            "category": "App Reliability / Crash",
                            "root_cause": "Checkout crash blocks order completion.",
                            "severity": 5,
                            "evidence_quote": "crashed twice during checkout",
                        }
                    ]
                }
            ),
            json.dumps(
                {
                    "actions": [
                        {
                            "action_id": "A1",
                            "linked_complaint_id": "C1",
                            "priority": "P1",
                            "owner_team": "Mobile Engineering",
                            "action_text": "Patch checkout crash and add crash telemetry.",
                            "rationale": "Severity 5 crash blocks customer orders.",
                        }
                    ],
                    "summary": "Critical checkout crash identified with immediate P1 engineering action.",
                }
            )
            + f"\n{TERMINATION_TOKEN}",
        ]
    )

    orch = MultiAgentFeedbackOrchestrator(settings=_offline_settings())
    report, log = asyncio.run(
        orch.analyze_feedback(
            review,
            scenario_name="test_1",
            model_client=replay,
            output_dir=tmp_path / "outputs",
            log_dir=tmp_path / "logs",
        )
    )

    assert report.status == "COMPLETED"
    assert report.execution_mode == "replay_mock"
    assert TERMINATION_TOKEN in report.termination_reason
    assert report.sentiment is not None and report.sentiment.polarity == "negative"
    assert len(report.complaints) == 1
    assert report.recommendations is not None and report.recommendations.actions[0].priority == "P1"
    assert log.round_count == 4  # 1 user prompt + 3 agent turns
    assert Path(report.saved_files["report_json"]).exists()
    assert Path(report.saved_files["log_txt"]).exists()


def test_scenario_2_complex_multi_issue_and_anti_hallucination(tmp_path):
    """Test 2: Complex mixed review handles multiple complaints and drops ungrounded hallucinations."""
    review = (
        "I love the clean dashboard design, but my package arrived damaged "
        "and checkout overcharged my card twice."
    )
    replay = ReplayChatCompletionClient(
        [
            json.dumps(
                {
                    "polarity": "mixed",
                    "emotion": "frustrated_but_appreciative",
                    "confidence": 0.88,
                    "evidence_quote": "love the clean dashboard design",
                }
            ),
            json.dumps(
                {
                    "complaints": [
                        {
                            "complaint_id": "C1",
                            "category": "Delivery / Fulfillment",
                            "root_cause": "Package damaged in transit.",
                            "severity": 4,
                            "evidence_quote": "package arrived damaged",
                        },
                        {
                            "complaint_id": "C2",
                            "category": "Billing / Payment",
                            "root_cause": "Duplicate card charge at checkout.",
                            "severity": 5,
                            "evidence_quote": "checkout overcharged my card twice",
                        },
                        {
                            "complaint_id": "C3",
                            "category": "Hallucinated Issue",
                            "root_cause": "Fabricated complaint not in source text.",
                            "severity": 3,
                            "evidence_quote": "nonexistent fabricated quote",
                        },
                    ]
                }
            ),
            json.dumps(
                {
                    "actions": [
                        {
                            "action_id": "A1",
                            "linked_complaint_id": "C2",
                            "priority": "P1",
                            "owner_team": "Payments & Billing",
                            "action_text": "Refund duplicate charge and add idempotency key.",
                            "rationale": "Severity 5 billing defect.",
                        },
                        {
                            "action_id": "A2",
                            "linked_complaint_id": "C1",
                            "priority": "P2",
                            "owner_team": "Logistics",
                            "action_text": "Upgrade protective packaging.",
                            "rationale": "Severity 4 transit damage.",
                        },
                    ],
                    "summary": "Mixed review with two grounded complaints (billing P1, shipping P2).",
                }
            )
            + f"\n{TERMINATION_TOKEN}",
        ]
    )

    orch = MultiAgentFeedbackOrchestrator(settings=_offline_settings())
    report, _ = asyncio.run(
        orch.analyze_feedback(
            review,
            scenario_name="test_2",
            model_client=replay,
            output_dir=tmp_path / "outputs",
            log_dir=tmp_path / "logs",
        )
    )

    assert report.status == "COMPLETED"
    assert report.sentiment is not None and report.sentiment.polarity == "mixed"
    assert [c.complaint_id for c in report.complaints] == ["C1", "C2"]  # C3 dropped
    assert any("Dropped ungrounded complaint C3" in n for n in report.refinement_notes)
    assert report.recommendations is not None and len(report.recommendations.actions) == 2


def test_scenario_3_feedback_and_refinement_loop(tmp_path):
    """Test 3: QualityComparator detects missed severe complaint and triggers bounded refinement."""
    review = "App crashes on invoice screen and package arrived damaged."
    # First 3 turns omit C1 from recommendations; next 3 turns in refinement fix it
    replay = ReplayChatCompletionClient(
        [
            json.dumps(
                {
                    "polarity": "negative",
                    "emotion": "annoyed",
                    "confidence": 0.90,
                    "evidence_quote": "App crashes on invoice screen",
                }
            ),
            json.dumps(
                {
                    "complaints": [
                        {
                            "complaint_id": "C1",
                            "category": "App Reliability",
                            "root_cause": "Invoice screen crashes.",
                            "severity": 5,
                            "evidence_quote": "App crashes on invoice screen",
                        },
                        {
                            "complaint_id": "C2",
                            "category": "Delivery",
                            "root_cause": "Damaged package.",
                            "severity": 4,
                            "evidence_quote": "package arrived damaged",
                        },
                    ]
                }
            ),
            # Initial Recommendation_Agent omits C1 -> comparator triggers refinement!
            json.dumps(
                {
                    "actions": [
                        {
                            "action_id": "A1",
                            "linked_complaint_id": "C2",
                            "priority": "P2",
                            "owner_team": "Logistics",
                            "action_text": "Replace damaged item.",
                            "rationale": "Transit damage.",
                        }
                    ],
                    "summary": "Initial draft covering delivery only.",
                }
            )
            + f"\n{TERMINATION_TOKEN}",
            # Refinement cycle turns:
            json.dumps(
                {
                    "polarity": "negative",
                    "emotion": "annoyed",
                    "confidence": 0.91,
                    "evidence_quote": "App crashes on invoice screen",
                }
            ),
            json.dumps(
                {
                    "complaints": [
                        {
                            "complaint_id": "C1",
                            "category": "App Reliability",
                            "root_cause": "Invoice screen crashes.",
                            "severity": 5,
                            "evidence_quote": "App crashes on invoice screen",
                        },
                        {
                            "complaint_id": "C2",
                            "category": "Delivery",
                            "root_cause": "Damaged package.",
                            "severity": 4,
                            "evidence_quote": "package arrived damaged",
                        },
                    ]
                }
            ),
            json.dumps(
                {
                    "actions": [
                        {
                            "action_id": "A1",
                            "linked_complaint_id": "C1",
                            "priority": "P1",
                            "owner_team": "Mobile Engineering",
                            "action_text": "Fix invoice screen crash.",
                            "rationale": "Severity 5 crash covered after refinement.",
                        },
                        {
                            "action_id": "A2",
                            "linked_complaint_id": "C2",
                            "priority": "P1",
                            "owner_team": "Logistics",
                            "action_text": "Replace damaged package.",
                            "rationale": "Severity 4 delivery defect.",
                        },
                    ],
                    "summary": "Refined plan covering both C1 and C2.",
                }
            )
            + f"\n{TERMINATION_TOKEN}",
        ]
    )

    orch = MultiAgentFeedbackOrchestrator(settings=_offline_settings())
    report, log = asyncio.run(
        orch.analyze_feedback(
            review,
            scenario_name="test_3",
            model_client=replay,
            output_dir=tmp_path / "outputs",
            log_dir=tmp_path / "logs",
        )
    )

    assert report.status == "COMPLETED"
    assert log.refinement_count == 1
    assert any("Refinement cycle 1 triggered" in n for n in report.refinement_notes)
    linked = {a.linked_complaint_id for a in report.recommendations.actions}
    assert {"C1", "C2"} <= linked


def test_scenario_4_invalid_and_incomplete_inputs(tmp_path):
    """Test 4: Empty, whitespace, spam, null, and short fragments never crash the system."""
    orch = MultiAgentFeedbackOrchestrator(settings=_offline_settings())

    for bad_input, expected_code in [
        ("", "ERR_EMPTY_INPUT"),
        ("   \n\t  ", "ERR_EMPTY_INPUT"),
        (None, "ERR_INVALID_TYPE_OR_NULL"),
        ("buy cheap followers now!!! https://a.com https://b.com", "ERR_SPAM_INPUT"),
    ]:
        report, log = asyncio.run(
            orch.analyze_feedback(
                bad_input,
                scenario_name=f"test_4_{expected_code}",
                output_dir=tmp_path / "outputs",
                log_dir=tmp_path / "logs",
            )
        )
        assert report.status == "REJECTED_INPUT"
        assert report.feedback.error_code == expected_code
        assert log.round_count == 0

    # Short incomplete fragment flags warning and finishes safely via fallback
    short_report, _ = asyncio.run(
        orch.analyze_feedback(
            "broken?",
            scenario_name="test_4_short",
            output_dir=tmp_path / "outputs",
            log_dir=tmp_path / "logs",
        )
    )
    assert short_report.feedback.validation_status == "INCOMPLETE_OR_NON_ENGLISH"
    assert short_report.status == "DEGRADED_FALLBACK"
    assert short_report.recommendations is not None


def test_scenario_5_termination_fallback_and_security_guards(tmp_path):
    """Test 5: Early max_round partial synthesis, simulated 429 fallback, <think> strip, and secret mask."""
    review = "Checkout froze repeatedly and delivery was delayed by a week."

    # 5A: Early max_round=1 stops after Sentiment_Analyst and completes via PARTIAL_SYNTHESIS
    partial_replay = ReplayChatCompletionClient(
        [
            "<think>Internal reasoning mentioning FINAL_SYNTHESIS_COMPLETE should be stripped.</think>\n"
            + json.dumps(
                {
                    "polarity": "negative",
                    "emotion": "frustrated",
                    "confidence": 0.9,
                    "evidence_quote": "Checkout froze repeatedly",
                }
            )
        ]
    )
    orch = MultiAgentFeedbackOrchestrator(settings=_offline_settings())
    partial_report, _ = asyncio.run(
        orch.analyze_feedback(
            review,
            scenario_name="test_5_partial",
            model_client=partial_replay,
            max_round_override=1,
            max_messages_override=2,
            output_dir=tmp_path / "outputs",
            log_dir=tmp_path / "logs",
        )
    )
    assert partial_report.status == "PARTIAL_SYNTHESIS"
    assert partial_report.sentiment is not None
    assert len(partial_report.complaints) >= 1
    assert partial_report.recommendations is not None

    # 5B: Simulated HTTP 429 retries (3 retries = 4 attempts) trigger deterministic fallback
    settings_with_key = RuntimeSettings(api_key="nvapi-dummysecret1234567890", max_retries=3)
    orch_429 = MultiAgentFeedbackOrchestrator(settings=settings_with_key)
    dummy_replay = ReplayChatCompletionClient(["{}"])
    fb_report, fb_log = asyncio.run(
        orch_429.analyze_feedback(
            review,
            scenario_name="test_5_429_fallback",
            model_client=dummy_replay,
            simulate_rate_limit_failures=4,
            output_dir=tmp_path / "outputs",
            log_dir=tmp_path / "logs",
        )
    )
    assert fb_report.status == "DEGRADED_FALLBACK"
    assert fb_report.execution_mode == "fallback"
    assert fb_report.termination_reason == "API_RETRIES_EXHAUSTED_FALLBACK"
    assert len(fb_log.errors) == 4
    assert "nvapi-dummysecret" not in json.dumps(fb_log.model_dump())

    # 5C: Helper & deterministic fallback checks
    parsed = extract_json_object("<think>ignore FINAL_SYNTHESIS_COMPLETE</think>\n```json\n{\"ok\": 1}\n```")
    assert parsed == {"ok": 1}
    assert "***MASKED_API_KEY***" in mask_secrets("Key failed: nvapi-abcdef1234567890")

    engine = LocalFallbackEngine()
    item = validate_feedback_text(review)
    assert engine.analyze_sentiment(item) == engine.analyze_sentiment(item)
    assert len(validate_batch(["Great fast app!", ""])) == 2
