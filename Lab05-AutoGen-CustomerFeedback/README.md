# Lab 05: AutoGen Multi-Agent Customer Feedback Analysis System

**Student Name:** Shayan Azmi  
**Registration Number:** 24215224  

A modular multi-agent system built with **Microsoft AutoGen (`autogen-agentchat` v0.7.5)** and **NVIDIA NIM** (with a deterministic local fallback engine) that transforms raw, unstructured customer reviews into verified sentiment classifications, grounded complaint root causes, and prioritized corrective actions.

---

## Multi-Agent Architecture & Behavioral Diagrams

### 1. System Architecture
![Multi-Agent Architecture Diagram](./outputs/architecture_diagram.png)

```mermaid
flowchart LR
    Input["Raw Feedback (Single / Batch)"] --> Val["InputValidator (Empty / Spam / Length / ASCII)"]
    Val -- "INVALID_INPUT" --> Rej["REJECTED_INPUT (0 LLM Calls)"]
    Val -- "VALID" --> GC["AutoGen RoundRobinGroupChat (max_round=10, token_budget=12000)"]
    subgraph GC_Team["Bounded 3-Agent Team"]
        S["Sentiment_Analyst"] --> C["Complaint_Analyst"] --> R["Recommendation_Agent"]
    end
    GC --> Comp["QualityComparator & TerminationGuard"]
    Comp -- "Gap Detected (<= 2 Refinements)" --> C
    Comp -- "FINAL_SYNTHESIS_COMPLETE / max_messages" --> Rep["ConsolidatedReport (.json / .md)"]
    Comp --> Log["Masked ExecutionLog (.json / .txt)"]
    NIM["NVIDIA NIM (nemotron-3.5-bolt-e4b) + 2x Backoff"] -. "429 / Timeout / No Key" .-> FB["LocalFallbackEngine"]
    FB --> Rep
```

### 2. Multi-Agent Collaboration, Verification & Refinement Sequence
![Sequence and Cybernetic Refinement Diagram](./outputs/sequence_and_refinement_diagram.png)

### 3. Session State Lifecycle & Termination Paths
![Session State Lifecycle Diagram](./outputs/state_lifecycle_diagram.png)

```mermaid
stateDiagram-v2
    [*] --> Validating
    Validating --> RejectedInput : empty_or_spam
    Validating --> Analyzing : valid_input
    Analyzing --> Refining : coverage_gap [refinements < 2]
    Refining --> Analyzing : revised
    Analyzing --> DegradedFallback : api_retries_exhausted_or_no_key
    Analyzing --> PartialSynthesis : max_messages_or_token_budget
    Analyzing --> Synthesizing : TextOnlyMentionTermination
    Refining --> Synthesizing : aligned
    DegradedFallback --> Completed : save_reports_and_logs
    PartialSynthesis --> Completed : fill_missing_and_save
    Synthesizing --> Completed : save_reports_and_logs
    RejectedInput --> Completed : log_rejection
    Completed --> [*]
```

---

## Key Engineering Contributions & Coding Techniques

Beyond basic AutoGen group-chat wiring, this implementation introduces ten targeted engineering safeguards derived from empirical testing against NVIDIA NIM and public AutoGen issue analyses (`BLUEPRINT.md`):

1. **Custom `TextOnlyMentionTermination` Ignoring `ThoughtEvent` (`agents.py`):**
   - Standard `TextMentionTermination` evaluates `BaseAgentEvent` messages too, causing reasoning models that quote `"FINAL_SYNTHESIS_COMPLETE"` inside internal `ThoughtEvent` blocks to terminate prematurely (and initial prompt echoes to exit on turn 1). Subclassing `TerminationCondition` in `TextOnlyMentionTermination` restricts termination checks strictly to `TextMessage` payloads emitted by `sources={"Recommendation_Agent"}`.
2. **Empirical Reasoning-Model Audit & Latency Optimization (`config.py`):**
   - Initial live benchmarks with `nvidia/nemotron-3.5-lightning-30b-a3b` showed 1,500–2,000 `<think>` tokens per turn, truncating `TextMessage` JSON outputs (`96.5 s`, `13,428` tokens on Test 1). Auditing the live NIM catalog and switching to `nvidia/nemotron-3.5-bolt-e4b` reduced Test 1 to `3.46 s` and `1,078` tokens with zero schema failures.
3. **Explicit `ModelInfo` Configuration for OpenAI-Compatible Endpoints (`config.py`):**
   - `create_nim_model_client()` passes an explicit `ModelInfo(vision=False, function_calling=True, json_output=True, family=ModelFamily.UNKNOWN, structured_output=True)` and `base_url` so `autogen-ext`'s `OpenAIChatCompletionClient` accepts non-OpenAI NIM model IDs without raising `ValueError`.
4. **Incremental `JSONDecoder.raw_decode` + Reasoning/Fence Stripping (`orchestrator.py`):**
   - `extract_json_object()` strips `<think>...</think>` blocks and markdown code fences, then uses `json.JSONDecoder().raw_decode()` starting at the first `{` so trailing stop tokens (`FINAL_SYNTHESIS_COMPLETE`) on the next line never break JSON parsing.
5. **Verbatim Substring Anti-Hallucination Guard (`schemas.py`, `orchestrator.py`):**
   - `ComplaintItem.verify_evidence()` normalizes whitespace and checks case-insensitive substring containment against `FeedbackItem.clean_text`; `QualityComparator.filter_grounded_complaints()` drops any fabricated complaint whose `evidence_quote` is absent from the source feedback.
6. **Cybernetic `QualityComparator`, Bounded Refinement & `PARTIAL_SYNTHESIS` (`orchestrator.py`):**
   - `QualityComparator.detect_refinement_gaps()` detects polarity-complaint conflicts and `severity >= 4` complaints lacking `P1`/`P2` actions, triggering up to `max_refinements=2` targeted cycles. When `max_messages` halts execution mid-round (Test 5), `partial_completed` tracking invokes `_complete_partial_state()` so a schema-valid `ConsolidatedReport` (`status="PARTIAL_SYNTHESIS"`) is still returned.
7. **Tool-Free Prompt-Injection Defense & Sliding Context Window (`agents.py`):**
   - All analysis agents run with `tools=None` (preventing untrusted customer text from triggering shell/file execution) and `BufferedChatCompletionContext(buffer_size=6)` to cap context growth.
8. **Dual-Environment Secret Resolution, Log Redaction & Circuit-Breaker Fallback (`config.py`, `fallback.py`):**
   - `load_nvidia_api_key()` checks `google.colab.userdata` first and falls back to local/parent `.env`; `mask_secrets()` redacts `nvapi-` / `sk-` tokens across all error messages and logs; `LocalFallbackEngine` produces deterministic, byte-identical JSON when API keys are absent or bounded backoff retries (`max_retries=2`) exhaust.
9. **Offline Deterministic Contract Suite via `ReplayChatCompletionClient` (`tests/test_scenarios.py`):**
   - Scripts multi-turn agent responses (including injected hallucinations, missed severe complaints, `<think>` stop-word leaks, and simulated `HTTP 429` exhaustion) so all 5 scenarios verify offline in `0.53 s` without API spend.
10. **Automatic `.venv` Self-Re-Execution Guard (`main.py`):**
    - Checks `sys.prefix` against `.venv` and safely `os.execv`s into `Lab05-AutoGen-CustomerFeedback/.venv/bin/python` (guarded by `_LAB05_REEXEC`) so running `python3 main.py` or clicking IDE Run works out of the box.

---

## Agent Personas & System Instructions

| Agent Name | Role | Input & Output Contract | Key Guardrails |
| :--- | :--- | :--- | :--- |
| **`Sentiment_Analyst`** | Customer Sentiment & Emotion Specialist | Outputs `SentimentResult` JSON (`polarity`, `emotion`, `confidence`, `evidence_quote`). | Uses `mixed` for combined praise/complaints; copies verbatim substring quote; `tools=None`. |
| **`Complaint_Analyst`** | Root-Cause & Severity Triage Specialist | Outputs `ComplaintList` JSON (`complaint_id`, `category`, `root_cause`, `severity 1..5`, `evidence_quote`). | Prohibited from inventing issues; every `evidence_quote` is verified as a substring of normalized input text. |
| **`Recommendation_Agent`** | Prioritized Remediation & Synthesis Strategist | Outputs `RecommendationPlan` JSON (`action_id`, `linked_complaint_id`, `priority P1..P3`, `owner_team`, `action_text`, `rationale`) + `FINAL_SYNTHESIS_COMPLETE`. | Every severe complaint (`severity >= 4`) must map to `P1`/`P2`; sole source authorized to trigger termination token. |

Full verbatim prompts and schema contracts are documented in [`docs/AGENT_PERSONAS.md`](./docs/AGENT_PERSONAS.md) and [`agents.py`](./agents.py).

---

## Repository Structure

```text
Lab05-AutoGen-CustomerFeedback/
├── BLUEPRINT.md                              # Pressman Units 1–3 engineering blueprint & research
├── README.md                                 # Lab documentation, diagrams, contributions & results
├── reflection.md                             # Reflective learning answers
├── docs/
│   ├── AGENT_PERSONAS.md                     # Verbatim agent personas, instructions & schema rules
│   └── TESTING_AND_EVALUATION.md             # Full 5-scenario test report & transcript excerpts
├── requirements.txt                          # Pinned AutoGen, Pydantic, pytest & plotting deps
├── .gitignore                                # Blocks .env, OAI_CONFIG_LIST, .venv, caches
├── config.py                                 # .env / Colab Secrets loader, key masking & NIM factory
├── schemas.py                                # Pydantic v2 contracts for reports, turns & logs
├── validator.py                              # Pre-flight input validator (empty, spam, length, ASCII)
├── fallback.py                               # Deterministic LocalFallbackEngine
├── agents.py                                 # 3 specialist personas, TextOnlyMentionTermination & teams
├── orchestrator.py                           # GroupChat execution, comparator, refinement & export
├── generate_diagram.py                       # Generates architecture, sequence & state PNG diagrams
├── main.py                                   # CLI runner executing all scenarios + comparison
├── lab05_customer_feedback.ipynb             # Executed Google Colab / Jupyter notebook
├── data/sample_feedback.json                 # Test cases for Scenarios 1–5
├── outputs/
│   ├── architecture_diagram.png
│   ├── sequence_and_refinement_diagram.png
│   ├── state_lifecycle_diagram.png
│   ├── scenario_metrics_chart.png
│   ├── all_scenarios_summary.json
│   └── *_report.{json,md}
├── logs/                                     # Masked group chat transcripts (.json & .txt)
├── screenshots/
│   ├── 01_tests_1_to_4a_live_execution.jpg
│   └── 02_tests_4a_to_5_selector_and_fallback.jpg
└── tests/test_scenarios.py                   # Offline pytest suite using ReplayChatCompletionClient
```

---

## Quick Setup & Execution

1. **Create virtual environment and install dependencies:**
   ```bash
   python3.10 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Configure credentials (zero hardcoded keys):**
   - Local: set `NVIDIA_API_KEY` in the repository root `.env` (see `../.env.example`).
   - Google Colab: add `NVIDIA_API_KEY` under **Colab Secrets** (`userdata.get("NVIDIA_API_KEY")`).
   - If no key is set, the system automatically executes in deterministic `LocalFallbackEngine` mode.
3. **Run offline deterministic test suite (`pytest`):**
   ```bash
   .venv/bin/pytest -v tests/test_scenarios.py
   ```
4. **Run all 5 live/hybrid scenarios & framework comparison:**
   ```bash
   .venv/bin/python main.py
   ```
5. **Regenerate architecture/sequence/state PNG diagrams:**
   ```bash
   .venv/bin/python generate_diagram.py
   ```
6. **Run notebook:** Open [`lab05_customer_feedback.ipynb`](./lab05_customer_feedback.ipynb) in Jupyter or Google Colab.

---

## Observed Testing & Evaluation Results

### 1. Offline Contract Suite (`pytest`)
- `tests/test_scenarios.py`: **5 passed in 0.53 s** using `ReplayChatCompletionClient` and `LocalFallbackEngine` (covering simple collaboration, anti-hallucination quote filtering, cybernetic refinement loop, invalid/incomplete inputs, partial synthesis, simulated `HTTP 429` recovery, `<think>` stripping, and secret masking).

### 2. Live NVIDIA NIM Execution (`nvidia/nemotron-3.5-bolt-e4b`)

| Scenario ID | Status | Mode | Turns | Tokens | Latency (ms) | Termination / Guard Outcome |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `test_1_simple` | `COMPLETED` | `nim_round_robin` | 4 | 1078 | 3458.25 | `Text 'FINAL_SYNTHESIS_COMPLETE' mentioned in TextMessage by Recommendation_Agent` |
| `test_2_complex` | `COMPLETED` | `nim_round_robin` | 4 | 1525 | 5929.01 | Mixed sentiment + 3 complaints (`sev=4,5,3`) + 3 prioritized `P1/P2/P3` actions |
| `test_3_refinement` | `COMPLETED` | `nim_round_robin` | 4 | 1297 | 8796.00 | Both severe bugs (`sev=4`) mapped to `P1` actions (refinement loop verified via `pytest`) |
| `test_4a_invalid_empty` | `REJECTED_INPUT` | `rejected` | 0 | 0 | 0.04 | Blocked pre-flight (`ERR_EMPTY_INPUT`), zero LLM calls |
| `test_4b_invalid_spam` | `REJECTED_INPUT` | `rejected` | 0 | 0 | 0.05 | Blocked pre-flight (`ERR_SPAM_INPUT`), zero LLM calls |
| `test_4c_incomplete` | `COMPLETED` | `nim_round_robin` | 4 | 1035 | 3117.63 | Flagged `INCOMPLETE_OR_NON_ENGLISH` warning; completed safely |
| `test_5_termination` | `PARTIAL_SYNTHESIS` | `nim_round_robin` | 3 | 671 | 2354.92 | Stopped at `max_messages=3`; missing `RecommendationPlan` completed deterministically |
| `comparison_selector_test_1` | `COMPLETED` | `nim_selector` | 4 | 1081 | 4040.50 | `SelectorGroupChat` (`4.04 s`) vs `RoundRobinGroupChat` (`3.46 s`) |
| `test_5b_http429_fallback` | `DEGRADED_FALLBACK` | `fallback` | 3 | 0 | 108.08 | Caught 3 simulated `HTTP 429` errors; recovered via `LocalFallbackEngine` |

Detailed transcript excerpts and evaluation notes are in [`docs/TESTING_AND_EVALUATION.md`](./docs/TESTING_AND_EVALUATION.md), with raw logs under [`logs/`](./logs/) and reports under [`outputs/`](./outputs/).

### 3. Metrics Comparison & Output Screenshots

![Scenario Latency and Token Metrics](./outputs/scenario_metrics_chart.png)

- [Live Execution Part 1 — Tests 1 to 4a (`RoundRobinGroupChat` & Pre-Flight Guard)](./screenshots/01_tests_1_to_4a_live_execution.jpg)
- [Live Execution Part 2 — Tests 4a to 5, `SelectorGroupChat` Comparison & HTTP 429 Fallback](./screenshots/02_tests_4a_to_5_selector_and_fallback.jpg)

![Terminal Output Part 1 (Tests 1–4a)](./screenshots/01_tests_1_to_4a_live_execution.jpg)
![Terminal Output Part 2 (Tests 4a–5, Selector Comparison & 429 Fallback)](./screenshots/02_tests_4a_to_5_selector_and_fallback.jpg)

---

## GitHub Submission Checklist & Credential Hygiene

| Lab Deliverable | Local Artifact Path | Status |
| :--- | :--- | :---: |
| **Python Source Code & Colab Notebook** | [`main.py`](./main.py), [`agents.py`](./agents.py), [`orchestrator.py`](./orchestrator.py), [`lab05_customer_feedback.ipynb`](./lab05_customer_feedback.ipynb) | Ready |
| **Documentation (`README.md`)** | [`README.md`](./README.md) & [`BLUEPRINT.md`](./BLUEPRINT.md) | Ready |
| **Pinned Dependencies (`requirements.txt`)** | [`requirements.txt`](./requirements.txt) | Ready |
| **Multi-Agent Architecture Diagrams** | [`outputs/architecture_diagram.png`](./outputs/architecture_diagram.png), [`outputs/sequence_and_refinement_diagram.png`](./outputs/sequence_and_refinement_diagram.png), [`outputs/state_lifecycle_diagram.png`](./outputs/state_lifecycle_diagram.png) | Ready |
| **Agent Personas & System Instructions** | [`docs/AGENT_PERSONAS.md`](./docs/AGENT_PERSONAS.md) | Ready |
| **Group Chat Conversation Logs** | [`logs/`](./logs/) (`*_chat_log.json`, `*_chat_log.txt`) | Ready |
| **Actual Output Screenshots** | [`screenshots/01_tests_1_to_4a_live_execution.jpg`](./screenshots/01_tests_1_to_4a_live_execution.jpg), [`screenshots/02_tests_4a_to_5_selector_and_fallback.jpg`](./screenshots/02_tests_4a_to_5_selector_and_fallback.jpg) | Ready |
| **Testing Results & Reflective Learning** | [`docs/TESTING_AND_EVALUATION.md`](./docs/TESTING_AND_EVALUATION.md), [`tests/test_scenarios.py`](./tests/test_scenarios.py), [`reflection.md`](./reflection.md) | Ready |
| **Secret & Credential Exclusion** | [`.gitignore`](./.gitignore) & [`../.gitignore`](../.gitignore) block `.env`, `.env.*`, `OAI_CONFIG_LIST`, `.venv/`, caches | Verified |

### Pre-Push Safety Check (User-Executed)
1. Confirm `.env` and `.venv/` remain untracked via `git status --short`.
2. Ensure no API keys (`nvapi-`, `sk-`) exist in any committed `.py`, `.md`, `.json`, or `.ipynb` file (credentials resolve exclusively from `.env` or Google Colab Secrets).
3. Stage, commit, and push `Lab05-AutoGen-CustomerFeedback/` and root `README.md` to your GitHub repository.
