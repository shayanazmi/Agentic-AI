# Testing & Evaluation Report — Lab 05

This document records the verification strategy, offline `pytest` contract suite, live NVIDIA NIM scenario results, actual group chat transcript excerpts, and framework comparison observations for `Lab05-AutoGen-CustomerFeedback`.

---

## 1. Automated Offline Contract Suite (`pytest`)

- **Command:** `.venv/bin/pytest -v tests/test_scenarios.py`
- **Result:** **5 passed in 0.53 s** using `ReplayChatCompletionClient` and `LocalFallbackEngine`.

| Test Function | Scenario Covered | Assertions Verified |
| :--- | :--- | :--- |
| `test_scenario_1_simple_task_collaboration` | Test 1: Simple Collaboration | 3-agent sequential `RoundRobinGroupChat`, `FINAL_SYNTHESIS_COMPLETE` termination, 4 turns, saved JSON/log artifacts. |
| `test_scenario_2_complex_multi_issue_and_anti_hallucination` | Test 2: Complex Multi-Issue | `mixed` sentiment, multiple complaints, and **anti-hallucination substring guard** dropping fabricated `C3`. |
| `test_scenario_3_feedback_and_refinement_loop` | Test 3: Feedback & Refinement | `QualityComparator` detects omitted severe complaint `C1` and triggers `Refinement cycle 1`, repairing action coverage. |
| `test_scenario_4_invalid_and_incomplete_inputs` | Test 4: Invalid / Incomplete | Empty (`""`, whitespace), `None`, and spam URLs exit pre-flight (`REJECTED_INPUT`, 0 turns); short fragment `"broken?"` completes safely with warning. |
| `test_scenario_5_termination_fallback_and_security_guards` | Test 5: Termination & Error Recovery | Early `max_round=1` triggers `PARTIAL_SYNTHESIS`; 4 simulated `HTTP 429` failures fall back to `DEGRADED_FALLBACK`; `<think>` blocks stripped; `nvapi-*` keys masked. |

---

## 2. Live NVIDIA NIM Execution Summary (`nvidia/nemotron-3.5-bolt-e4b`)

Values below match [`outputs/all_scenarios_summary.json`](../outputs/all_scenarios_summary.json) and the captured terminal screenshots.

| Scenario ID | Status | Mode | Turns | Tokens | Latency (ms) | Observations |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `test_1_simple` | `COMPLETED` | `nim_round_robin` | 4 | 1078 | 3458.25 | Clean 4-turn run (`user -> Sentiment -> Complaint -> Recommendation`); stopped via `FINAL_SYNTHESIS_COMPLETE`. |
| `test_2_complex` | `COMPLETED` | `nim_round_robin` | 4 | 1525 | 5929.01 | Extracted `mixed` sentiment (`0.95`), 3 distinct issues (`Delivery/Damage`, `Billing`, `Support`), and 3 `P1/P2/P3` actions. |
| `test_3_refinement` | `COMPLETED` | `nim_round_robin` | 4 | 1297 | 8796.00 | Live NIM covered both `severity=4` defects with `P1` actions on first pass; refinement loop verified deterministically via `pytest`. |
| `test_4a_invalid_empty` | `REJECTED_INPUT` | `rejected` | 0 | 0 | 0.04 | Stopped at `InputValidator` (`ERR_EMPTY_INPUT`); 0 tokens spent. |
| `test_4b_invalid_spam` | `REJECTED_INPUT` | `rejected` | 0 | 0 | 0.05 | Stopped at `InputValidator` (`ERR_SPAM_INPUT`); 0 tokens spent. |
| `test_4c_incomplete` | `COMPLETED` | `nim_round_robin` | 4 | 1035 | 3117.63 | Flagged `INCOMPLETE_OR_NON_ENGLISH` (`"broken?"`); demonstrates over-inference risk on 1-word fragments. |
| `test_5_termination` | `PARTIAL_SYNTHESIS` | `nim_round_robin` | 3 | 671 | 2354.92 | Halted cleanly at `max_messages=3` after `Complaint_Analyst`; `LocalFallbackEngine` synthesized final actions. |
| `comparison_selector_test_1` | `COMPLETED` | `nim_selector` | 4 | 1081 | 4040.50 | `SelectorGroupChat` took `4040.50 ms` vs `3458.25 ms` for `RoundRobinGroupChat` due to extra selector LLM calls. |
| `test_5b_http429_fallback` | `DEGRADED_FALLBACK` | `fallback` | 3 | 0 | 108.08 | Caught 3 simulated `HTTP 429` errors with backoff and recovered cleanly via `LocalFallbackEngine`. |

---

## 3. Observed Group Chat Transcripts

### Excerpt A: `logs/test_1_simple_chat_log.txt` (Clean Termination)
```text
[Turn 1] user (TextMessage, schema_valid=True, tokens=0+0):
Analyze customer feedback ID=test_1_simple (validation_status=VALID).
Customer Feedback:
"""The mobile app crashed twice during checkout and failed to complete my order."""

[Turn 2] Sentiment_Analyst (TextMessage, schema_valid=True, tokens=191+37):
{"polarity": "negative", "emotion": "frustration", "confidence": 0.95, "evidence_quote": "The mobile app crashed twice during checkout"}

[Turn 3] Complaint_Analyst (TextMessage, schema_valid=True, tokens=304+57):
{"complaints": [{"complaint_id": "C1", "category": "App Functionality", "root_cause": "Mobile app crashing during checkout process", "severity": 4, "evidence_quote": "The mobile app crashed twice during checkout"}]}

[Turn 4] Recommendation_Agent (TextMessage, schema_valid=True, tokens=363+126):
{"actions": [{"action_id": "A1", "linked_complaint_id": "C1", "priority": "P1", "owner_team": "Mobile Development", "action_text": "Investigate and patch the mobile app to prevent crashes specifically during the checkout sequence.", "rationale": "Severity 4 requires immediate P1/P2 action to resolve critical checkout failure."}], "summary": "The customer experienced critical app crashes during checkout, preventing order completion. The Mobile Development team must prioritize a fix for this checkout functionality bug."}
FINAL_SYNTHESIS_COMPLETE
```

### Excerpt B: `logs/test_5_termination_chat_log.txt` (Max-Message Cutoff + Partial Synthesis)
```text
=== GroupChat Transcript: test_5_termination (sess-10076f60) ===
Mode: nim_round_robin | Termination: Maximum number of messages 3 reached, current message count: 3 | Turns: 3 | Refinements: 0 | Tokens: 671 | Latency: 2354.92 ms

[Turn 2] Sentiment_Analyst (TextMessage, schema_valid=True, tokens=195+33):
{"polarity": "negative", "emotion": "frustration", "confidence": 0.95, "evidence_quote": "Checkout froze repeatedly"}

[Turn 3] Complaint_Analyst (TextMessage, schema_valid=True, tokens=304+139):
{"complaints": [{"complaint_id": "C1", "category": "Technical Issue", "root_cause": "Checkout process failure", "severity": 4, "evidence_quote": "Checkout froze repeatedly"}, {"complaint_id": "C2", "category": "Logistics", "root_cause": "Shipping delay", "severity": 4, "evidence_quote": "delivery was delayed by a week"}, {"complaint_id": "C3", "category": "Customer Support", "root_cause": "Unresponsive support", "severity": 3, "evidence_quote": "customer support ignored my ticket"}]}
```
*Observation:* Because `max_messages=3` stopped the session before `Recommendation_Agent` spoke, `MultiAgentFeedbackOrchestrator` detected `plan is None`, marked `status="PARTIAL_SYNTHESIS"`, and generated `A1`–`A3` via `LocalFallbackEngine` so the caller still received a valid `ConsolidatedReport`.
