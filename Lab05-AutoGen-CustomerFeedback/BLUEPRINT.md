# Software Process & Requirements Blueprint: Customer Feedback Analysis Multi-Agent System

**Document Version:** 1.0  
**Date:** 2026-12-08  
**Process Posture:** Calibrated Hybrid (Incremental V-Model + Concurrent Module States)  
**Project Champion:** Lead AI Systems Architect (Lab 05 Owner)  
**Target Workspace Folder:** `Lab05-AutoGen-CustomerFeedback/`

---

## 1. Executive Summary & Mental-Model Architecture Verdict

### Product Vision Summary
`Lab05-AutoGen-CustomerFeedback` is a multi-agent Python system that converts raw, unstructured customer reviews into verified sentiment classifications, grounded complaint root causes, and prioritized action plans. Three specialized AI agents (`Sentiment_Analyst`, `Complaint_Analyst`, and `Recommendation_Agent`) collaborate inside a bounded AutoGen group chat backed by NVIDIA NIM (OpenAI-compatible API) and an automatic deterministic local fallback engine. The system enforces strict schema validation, bounded refinement loops, error handling, and full execution logging across five mandatory test scenarios.

### Core Constraint (Theory of Constraints)
The single active constraint governing architecture and reliability is **multi-agent turn coordination under external API rate limits (`HTTP 429`) and non-deterministic LLM outputs**. Improving single-agent prompt wording does not make the system reliable if speaker selection triggers excessive API calls, if malformed JSON breaks downstream agents, or if conversation termination fails. Every design decision protects this constraint first.

### First-Principles Decomposition
At the primitive level, the system consists of four irreducible components:
1. **Input Validator:** Normalizes raw single or batch text, rejects empty or spam inputs, and flags incomplete or non-English inputs before invoking any LLM.
2. **Specialized Agent Roles:** Three single-purpose agents operating on a shared state contract:
   - `Sentiment_Analyst`: Outputs polarity, emotion, confidence, and source quote.
   - `Complaint_Analyst`: Outputs categorized complaints, severity (`1..5`), root cause, and exact verbatim evidence substrings.
   - `Recommendation_Agent`: Outputs prioritized actions (`P1..P3`) mapped to extracted complaint IDs.
3. **Bounded Orchestrator & Comparator:** Controls speaker turns, validates Pydantic JSON schemas after each turn, allows at most `2` targeted refinement cycles, and halts on an explicit completion token or hard turn/token limits.
4. **Dual Backend & Report Synthesizer:** Calls NVIDIA NIM with bounded exponential backoff retries, switches to a deterministic local fallback engine on missing keys or persistent errors, and writes a consolidated JSON/Markdown report plus masked execution logs.

### Top Failure Vectors & Inversions (Inversion Thinking)
1. **Infinite Group Chat Loops or Premature Stop:** Models repeat polite confirmations or emit reasoning `<think>` tokens containing stop words, or a prompt repeats the stop word on turn 1.
   - *Structural Guarantee:* Combine a unique stop token (`FINAL_SYNTHESIS_COMPLETE`) restricted to the final synthesis turn with a hard turn cap (`max_messages=10` / `max_round=10`), strip `<think>...</think>` blocks before termination checks, and omit the stop token from user inputs.
2. **External API Rate Limits (`HTTP 429`) or Missing Credentials:** Live grading or offline runs fail when `NVIDIA_API_KEY` is absent or rate-limited.
   - *Structural Guarantee:* Load keys strictly from `.env` or Google Colab Secrets, retry transient errors up to `3` times with exponential backoff (`1s, 2s, 4s`), and fall back automatically to `LocalFallbackEngine`.
3. **JSON Schema Drift and Hallucinated Complaints:** Agents output free-form prose instead of valid JSON or invent complaints not present in the source text.
   - *Structural Guarantee:* Validate every turn output with Pydantic v2, issue at most `1` schema repair prompt before deterministic fallback, and verify every complaint `evidence_quote` exists as a substring of the normalized input text.
4. **Credential Leakage via Git or Indirect Prompt Injection:** Hardcoded keys leak to version control, or malicious text inside a customer review tricks tool-enabled agents into reading `.env`.
   - *Structural Guarantee:* Block `.env` and `OAI_CONFIG_LIST` in `.gitignore`, mask keys (`***`) in logs, and disable code execution and shell/file tools (`code_execution_config=False`) on all analysis agents.
5. **Untestable Non-Ergodic Runs in CI/CD:** Relying solely on live LLM responses makes `pytest` slow, costly, and flaky.
   - *Structural Guarantee:* Use deterministic replay clients (`ReplayChatCompletionClient` or `ag2.testing`) and `LocalFallbackEngine` so all five scenarios execute reliably offline and online.

### Second-Order Implications
- Choosing `RoundRobinGroupChat` (or deterministic `round_robin` / constrained transition routing) as the primary orchestrator cuts LLM calls per turn in half compared to LLM-based speaker selection, reducing `HTTP 429` risk and eliminating speaker starvation.
- Isolating the AutoGen framework adapter and NVIDIA NIM client behind a typed domain core allows switching between `autogen-agentchat` (v0.4+) and `ag2` (classic `GroupChat`) without rewriting validation, fallback, or reporting modules.
- Delivering both modular Python source files with `pytest` and a self-contained Jupyter/Colab `.ipynb` notebook prevents code duplication because the notebook imports the tested modules directly.

---

## 2. Software Definition, Domain & Layered Technology (Unit 1)

### 2.1 Tri-Partite Software Scope
| Component | Software-Level Specification |
| :--- | :--- |
| **Instructions (Programs)** | Pre-flight input validator, NVIDIA NIM OpenAI-compatible client wrapper with backoff, `LocalFallbackEngine`, AutoGen 3-agent definitions and `GroupChat` orchestrator, Pydantic schema/evidence validator, report synthesizer, CLI runner, `.ipynb` notebook, and `pytest` suite. |
| **Data Structures** | Typed Pydantic v2 models (`FeedbackItem`, `ValidationResult`, `SentimentResult`, `ComplaintItem`, `ActionItem`, `GroupChatSession`, `ConsolidatedReport`, `ExecutionLog`) and single-writer in-memory session state dictionaries. |
| **Documentation** | `BLUEPRINT.md` (this specification), `README.md`, `requirements.txt`, architecture and process Mermaid diagrams, agent persona definitions, saved chat logs, 5-scenario test reports, and `reflection.md`. |

### 2.2 Dual Role, Application Domain & Modern Challenges
- **Dual Role:**
  - *Software as a Product:* Transforms raw customer feedback text into structured sentiment metrics, evidence-backed complaint lists, and prioritized corrective actions.
  - *Software as a Vehicle:* Provides a reusable multi-agent execution, logging, fallback, and testing harness usable from CLI, `pytest`, and Google Colab notebooks.
- **Application Domain(s):**
  - *Primary:* **Artificial Intelligence Software** (multi-agent LLM reasoning, prompt orchestration, deterministic rule-based fallback).
  - *Secondary:* **Application Software** (business feedback triage, structured JSON/Markdown reporting).
- **Modern Challenge Controls:**
  - *Open-World Computing:* Handle unpredictable inputs (empty text, whitespace, spam, short fragments, non-English strings) across local macOS virtual environments and Google Colab runtimes.
  - *Netsourcing (Cloud/SaaS):* External calls to `https://integrate.api.nvidia.com/v1` face latency spikes, timeouts, and `HTTP 429` limits; control via `30s` turn timeout, `3` bounded retries, and automatic offline fallback.
  - *Open Source:* Rapid ecosystem split between `ag2` and Microsoft `autogen-agentchat` v0.4+; control by pinning exact package versions in `requirements.txt` and isolating framework calls behind an adapter layer.
  - *AI-Assisted Coding Quality:* Prevent deprecated v0.2/v0.4 mixed imports, missing `model_info` fields, and hardcoded API keys via strict static checks, `pytest` contract tests, and technical reviews.

### 2.3 Evolution & Anti-Deterioration Plan
| Evolution Vector | Trigger | Architectural Hook Built Now |
| :--- | :--- | :--- |
| **Adapt** | Switching between local `.venv` and Google Colab, or changing NIM model IDs / providers (Groq, Gemini, Ollama). | Single `config.py` adapter resolving `.env` or `google.colab.userdata` and centralizing `base_url`, `model_id`, and `model_info`. |
| **Enhance** | Adding a fourth specialist role (such as `Compliance_Reviewer` or `Billing_Specialist`) or new feedback categories. | Declarative agent persona registry and enum-driven Pydantic schemas separated from orchestration loop logic. |
| **Extend** | Connecting to FastAPI endpoints (as in Lab 03) or exporting CSV/CRM tickets. | Pure Python `analyze_feedback()` entry point returning serialized `ConsolidatedReport` JSON independent of CLI or notebook I/O. |
| **Re-architect** | Migrating from `ag2` classic `GroupChat` to `autogen-agentchat` v0.4+ (or vice versa) or scaling to async batch queues. | Clean separation between domain schemas/validators/fallback (`core/`) and framework orchestration (`orchestrator/`). |

### 2.4 Layered Software Engineering Stack
| Layer | Concrete Selection for `Lab05-AutoGen-CustomerFeedback` |
| :--- | :--- |
| **Tools** | Python `3.10+`, AutoGen (`autogen-agentchat` / `autogen-ext` or `ag2`), Pydantic v2, `openai` client, `python-dotenv`, `pytest`, Jupyter / Google Colab, VS Code, Git (user-managed). |
| **Methods** | Unit 1–3 modeling, Mermaid architecture/state/flow diagrams, modular Python design, Pydantic contract enforcement, replay-mock unit testing, and 5-scenario acceptance testing. |
| **Process** | Incremental V-Model with Concurrent module states across 4 milestones (`M1` Contracts -> `M2` Offline Core -> `M3` 5 Scenarios -> `M4` Colab & Docs). |
| **Quality Focus (Bedrock)** | Zero hardcoded secrets, 100% bounded termination, deterministic local fallback parity, evidence-substring verification, and passing `pytest` suites before release. |

---

## 3. Generic Process Framework, Umbrella Activities & Practice (Unit 1)

### 3.1 Process Hierarchy: Activity -> Action -> Task Set
| Framework Activity | SE Actions | Work Products | QA Points & Milestones |
| :--- | :--- | :--- | :--- |
| **1. Communication** | Elicit lab constraints, define agent roles, compare AutoGen ecosystems, and lock scope boundaries. | Locked Product Vision Brief, stakeholder table, 100-point priority list, `BLUEPRINT.md`. | **M0:** Stakeholder sign-off on domain (`Customer Feedback Analysis`), NVIDIA NIM + fallback, and framework comparison gate. |
| **2. Planning** | Define increment plan, estimate turn/token budgets, identify risk vectors, and assign task sets. | Increment schedule, risk register, `requirements.txt` candidate pins, scenario test matrix. | **M1:** Dependency pins and token/turn limits (`max_round=10`, `token_budget=6000`) reviewed. |
| **3. Modeling** | Specify data schemas, agent system instructions, speaker routing rules, state machines, and 4-view diagrams. | Pydantic schema contracts, 4-view Mermaid models, 10-field use cases, agent persona definitions. | **M2:** 11-point requirements validation audit passed; zero prompt stop-word collisions. |
| **4. Construction** | Implement config/secret loader, input validator, fallback engine, NIM client, AutoGen orchestrator, and `pytest` suite. | `config.py`, `schemas.py`, `validator.py`, `fallback.py`, `agents.py`, `orchestrator.py`, `tests/test_scenarios.py`. | **M3:** 100% offline replay tests pass; all 5 scenarios pass in fallback and live/mock NIM modes. |
| **5. Deployment** | Build `.ipynb` notebook, execute end-to-end runs, capture chat logs and screenshots, and write `README.md` + `reflection.md`. | `lab05_customer_feedback.ipynb`, `docs/`, `outputs/`, `logs/`, `screenshots/`, `README.md`, `reflection.md`. | **M4:** Complete — clean run verified in dedicated `.venv`, diagrams & screenshots integrated, zero leaked secrets, and submission docs ready for GitHub. |

### 3.2 All 8 Umbrella Activities
| Umbrella Activity | Exact Software-Level Implementation | Cadence / Trigger |
| :--- | :--- | :--- |
| **1. Project Tracking & Control** | Track task completion against milestones `M1`–`M4` and verify all 5 mandatory test scenarios pass. | Every milestone transition |
| **2. Risk Management** | Monitor top risks (API key leak, `HTTP 429` exhaustion, infinite loops, hallucinated complaints, framework mismatch) with pre-built mitigations. | Every increment & pre-release |
| **3. Software Quality Assurance (SQA)** | Run `pytest`, verify 100% valid `ConsolidatedReport` JSON, enforce zero `code_execution_config` on agents, and audit secret masking. | Every module edit & pre-release |
| **4. Technical Reviews** | Review agent system prompts, termination predicates, and `BLUEPRINT.md` checklists before writing orchestration loops and before packaging. | End of Modeling & Construction |
| **5. Measurement** | Log turn count, latency (`ms`), prompt/completion tokens, schema repair count, and execution mode (`nim` vs `fallback`) per run. | Every test & notebook run |
| **6. Software Configuration Management (SCM)** | Pin package versions in `requirements.txt`, enforce `.gitignore` rules for `.env` and `OAI_CONFIG_LIST`, and version schemas (`schema_version="1.0"`). | Every file change |
| **7. Reusability Management** | Reuse `.env` discovery pattern from Lab 04 and isolate shared schemas, prompts, and validators so CLI, `pytest`, and `.ipynb` import one core package. | Modeling & Construction |
| **8. Work Product Preparation** | Produce `BLUEPRINT.md`, `README.md`, architecture diagram, persona specifications, saved group chat logs, test results, and `reflection.md`. | Per framework activity |

### 3.3 Process Adaptation Profile (8 Axes)
1. **Flow of Activities:** Incremental and iterative across two primary build increments (`Offline Core + Fallback` followed by `Live NIM + Notebook Packaging`) with parallel module development.
2. **Action & Task Detail:** Moderate-to-high detail around agent contracts, error recovery, and the 5 graded scenarios; low ceremony on bureaucratic paperwork.
3. **Required Work Products:** Executable Python package, `.ipynb` notebook, `BLUEPRINT.md`, `README.md`, `requirements.txt`, saved logs, screenshots, and `reflection.md`.
4. **QA Rigor:** Strict automated `pytest` verification on schemas, termination bounds, invalid inputs, and fallback parity.
5. **Tracking Rigor:** Milestone checklist (`M1`–`M4`) and V-Model scenario traceability matrix.
6. **Overall Process Rigor:** Balanced academic and engineering hybrid; rigorous on reliability and verification without enterprise bloat.
7. **Stakeholder Involvement:** Interactive Phase 1 alignment (`ask_question`), explicit framework choice checkpoint before coding, and user-executed final submission.
8. **Team Autonomy:** Single developer/agent execution with high autonomy inside locked requirements and GitHub-off-limits safety rules.

### 3.4 Essence of Practice (Polya) & Hooker's 7 Principles
- **Polya's 4 Steps Applied:**
  1. *Understand the problem:* Decompose raw customer reviews into sentiment, verifiable complaint root causes, and prioritized actions while guarding against invalid inputs and API failures.
  2. *Plan a solution:* Isolate input validation, deterministic fallback, AutoGen group chat, and report synthesis into separate typed modules; compare `autogen-agentchat` vs `ag2` before writing framework glue.
  3. *Carry out the plan:* Build schemas and fallback first, verify with deterministic replay tests, then wire live NVIDIA NIM and the `.ipynb` notebook.
  4. *Examine the result:* Run all 5 scenarios, inspect actual agent transcripts, verify bounded turns and secret masking, and document observed failures.
- **Hooker's 7 Principles Audit:**
  1. *The Reason It All Exists:* Deliver accurate, evidence-backed customer triage actions; reject useless agent chatter.
  2. *KISS:* Use deterministic speaker rotation (`round_robin` / constrained transitions) instead of unneeded dynamic tool graphs or vector databases.
  3. *Maintain the Vision:* Keep every component focused on sentiment, complaints, recommendations, and reliable termination.
  4. *What You Produce, Others Will Consume:* Provide clear `README.md` instructions, `.env.example`, Colab Secrets fallback, and readable Markdown reports.
  5. *Be Open to the Future:* Keep NIM config and AutoGen adapters isolated so switching providers or framework versions touches one module.
  6. *Plan Ahead for Reuse:* Share core modules across CLI, `pytest`, and Jupyter/Colab.
  7. *Think!:* Validate inputs and schemas before calling LLMs, and verify termination tokens against prompt leakage before running group chats.

### 3.5 Software Myth Countermeasures
| Myth Category | Specific Risk in This Project | Enforced Countermeasure |
| :--- | :--- | :--- |
| **Management** | Adding extra agents or complex frameworks will automatically improve accuracy; heavy process docs become shelfware. | Keep exactly 3 core specialist agents (`Sentiment_Analyst`, `Complaint_Analyst`, `Recommendation_Agent`) per Pareto 80/20; maintain concise, code-linked docs. |
| **Customer** | A vague problem statement is enough because LLM agents can resolve ambiguity at runtime; late prompt changes are free. | Lock enums, JSON schemas, and termination bounds in Modeling to avoid the 1 -> 4 -> 10 -> 25 -> 100 late change cost curve. |
| **Practitioner** | A single happy-path notebook execution means the lab is complete; tests and error handling can be added at the end. | Budget 60–80% resilience effort for validation, edge cases, fallback, and `pytest` across all 5 scenarios; deliver full configuration (code + data + schemas + docs + logs). |

---

## 4. Software Process Model, Patterns & Improvement (Unit 2)

### 4.1 Prescriptive Process Model Evaluation & Selection
| Model | Flow | Fit Score & Rationale for `Lab05-AutoGen-CustomerFeedback` | Main Limitation & Guardrail |
| :--- | :--- | :--- | :--- |
| **Waterfall** | Linear | **Low Fit.** Discovering NVIDIA NIM `model_info` errors or termination loop bugs late forces full rework. | *Limitation:* Blocking stages and late working build. *Guardrail:* Use linear order only inside single validation pipelines. |
| **V-Model** | Linear + Test Mapping | **High Fit.** Directly links each architectural component (schemas, routing, error handling, termination) to one of the 5 required scenarios. | *Limitation:* Rigid test specs lag if prompts change. *Guardrail:* Update `ReplayChatCompletionClient` fixtures whenever prompts change. |
| **Incremental** | Linear + Parallel | **High Fit.** Delivers deterministic core + fallback in Increment 1, then live GroupChat + refinement + notebook in Increment 2. | *Limitation:* Requires sound upfront schema architecture. *Guardrail:* Lock Pydantic schemas in `M1` before coding modules. |
| **Prototyping** | Evolutionary | **Medium Fit.** Useful for a short spike verifying NVIDIA NIM compatibility with the chosen AutoGen version. | *Limitation:* Throwaway spike code leaks into final submission as technical debt. *Guardrail:* Time-box NIM spike and rewrite into typed modules before `M2`. |
| **Spiral (Boehm)** | Evolutionary, Risk-Driven | **Medium Fit.** Helpful for managing `HTTP 429`, infinite-loop, and credential-leak risks, but full spiral ceremony is heavy for a single-lab scope. | *Limitation:* Risk-analysis overhead slows delivery. *Guardrail:* Limit formal risk checkpoints to 2 gates (`M1` and `M3`). |
| **Concurrent** | Parallel State Network | **High Fit.** Allows `FallbackEngine`, `NIMClient`, `AgentPersonas`, and `TestHarness` to advance concurrently once schemas are frozen. | *Limitation:* Tracking drift across parallel modules. *Guardrail:* Freeze shared Pydantic contracts before concurrent work starts. |

- **Selected Process Model & Hybrid Composition:** **Incremental V-Model with Concurrent Module States** (backed by a time-boxed Prototyping spike to verify NVIDIA NIM connectivity).
  - *Increment 1:* Domain schemas, pre-flight `InputValidator`, `LocalFallbackEngine`, and offline deterministic `pytest` replay tests.
  - *Increment 2:* AutoGen `GroupChat` orchestrator, NVIDIA NIM client with retry/backoff, cybernetic refinement loop, `.ipynb` notebook, and 5-scenario execution logs.

### 4.2 Process Flow & Concurrent Activity State Diagram

#### Hybrid Incremental V-Model Flow
```mermaid
flowchart LR
    C["Communication (Lock Scope & Framework Comparison)"] --> P["Planning (Milestones & Token/Turn Budgets)"]
    P --> M["Modeling (Schemas, Prompts, 4-View Diagrams)"]
    M --> SP["Time-Boxed Spike (Verify NIM + AutoGen Client)"]
    SP --> INC1["Increment 1: Validator + Schemas + Fallback + Offline Replay Tests"]
    INC1 --> INC2["Increment 2: GroupChat + NIM Retries + Refinement + Notebook"]
    INC2 --> V["V-Model Verification (5 Mandatory Scenarios)"]
    V --> D["Deployment (Logs, README, Reflection, Submission Bundle)"]
```

#### Concurrent Module Development State Machine
```mermaid
stateDiagram-v2
    [*] --> Inactive
    Inactive --> UnderDevelopment : assignModuleTask
    UnderDevelopment --> UnderReview : submitForQA
    UnderReview --> AwaitingChanges : defectOrSchemaMismatch
    AwaitingChanges --> UnderRevision : applyFix
    UnderRevision --> UnderReview : resubmitForQA
    UnderReview --> Baselined : offlineReplayTestsPass
    Baselined --> Done : fiveScenariosVerified
    Done --> [*]
```

#### V-Model Verification Mapping
| Left Side (Specification & Design) | Right Side (Verification & Validation) | Mapped Lab 05 Scenario |
| :--- | :--- | :--- |
| System Requirements (3 specialist roles + consolidated output) | Acceptance Testing (Consolidated report & log validation) | **Scenario 5:** Termination & Final Synthesis |
| Multi-Agent Orchestration (Turn routing + cybernetic refinement loop) | System Testing (Multi-turn handoff, critique, and revision count `<= 2`) | **Scenario 2 & 3:** Complex Input + Feedback & Refinement |
| Module Design (`InputValidator`, retry/backoff, `LocalFallbackEngine`) | Integration Testing (Malformed input rejection & simulated `HTTP 429` recovery) | **Scenario 4:** Invalid / Incomplete Input |
| Component Design (Individual agent prompts & Pydantic JSON schemas) | Unit Testing (Offline deterministic replay & schema/quote checks) | **Scenario 1:** Simple Task |

### 4.3 Task Sets by Complexity
`Lab05-AutoGen-CustomerFeedback` uses a medium-rigor academic and engineering task set adapted to two increments:
- **Increment 1 Task Set (Core & Offline Verification):**
  1. Write `schemas.py` (`FeedbackItem`, `SentimentResult`, `ComplaintItem`, `ActionItem`, `ConsolidatedReport`, `ExecutionLog`).
  2. Write `validator.py` (length, whitespace, spam repetition, language ratio checks).
  3. Write `fallback.py` (deterministic keyword/rule sentiment, complaint extraction with exact span matching, prioritized actions).
  4. Write `tests/test_scenarios.py` using replay/mock clients covering all 5 scenarios.
  5. *QA Gate:* `pytest` passes 100% offline in `< 2s`.
- **Increment 2 Task Set (AutoGen GroupChat, NVIDIA NIM & Packaging):**
  1. Write `config.py` (`.env` + Colab Secrets loader, key masking, NIM endpoint config).
  2. Write `agents.py` (system instructions for `Sentiment_Analyst`, `Complaint_Analyst`, `Recommendation_Agent`) and `orchestrator.py` (GroupChat, schema repair, refinement comparator, termination guard, `429` fallback).
  3. Execute all 5 scenarios and export JSON/Markdown reports and chat logs to `outputs/` and `logs/`.
  4. Build `lab05_customer_feedback.ipynb`, capture screenshots, and finalize `README.md` and `reflection.md`.
  5. *QA Gate:* Clean execution from fresh environment; zero leaked keys; all 5 scenarios verified.

### 4.4 Process Patterns (9-Part Template)
| Field | Stage Pattern: `BoundedMultiAgentDesign` | Task Pattern: `DeterministicAgentContractTest` | Phase Pattern: `DualBackendResilientDeployment` |
| :--- | :--- | :--- | :--- |
| **1. Pattern Name** | `BoundedMultiAgentDesign` | `DeterministicAgentContractTest` | `DualBackendResilientDeployment` |
| **2. Forces** | Multi-agent chats need iterative refinement, yet unbounded turns cause infinite loops, speaker starvation, and `HTTP 429` bursts. | Live LLM calls are slow, non-ergodic, and rate-limited in CI/CD, yet skipping tests hides routing and schema regressions. | External endpoints (`integrate.api.nvidia.com/v1`) throttle or lack keys in offline environments, while grading requires runnable outputs. |
| **3. Type** | Stage (Modeling & Construction) | Task (Verification) | Phase (Construction & Deployment) |
| **4. Initial Context** | Three specialist agents (`Sentiment_Analyst`, `Complaint_Analyst`, `Recommendation_Agent`) require shared orchestration rules before execution. | Agent prompts, schemas, and termination conditions are implemented and need automated `pytest` validation. | Core multi-agent workflow passes mock tests and needs live NVIDIA NIM integration and reproducible local/Colab delivery. |
| **5. Problem** | How to design a group chat stage that completes multi-step analysis and refinement without infinite loops or skipped agents? | How to verify turn order, invalid-input guards, and termination rules deterministically without live API dependency? | How to deploy an AutoGen system that uses NVIDIA NIM when available and still completes all scenarios cleanly when API calls fail? |
| **6. Solution** | Use deterministic speaker rotation (`RoundRobinGroupChat` or constrained transitions), pair `TextMentionTermination("FINAL_SYNTHESIS_COMPLETE")` with `MaxMessageTermination(10)`, and strip `<think>` blocks before checking stop tokens. | Swap the live model client with `ReplayChatCompletionClient` (in `autogen-agentchat`) or `ag2.testing` (`TestConfig`/`TrackingConfig`) using scripted turns for all 5 scenarios. | Load secrets from `.env` or Colab Secrets, configure `base_url` + explicit `model_info` with bounded backoff retries (`3`), and switch automatically to `LocalFallbackEngine` on missing keys or persistent errors. |
| **7. Resulting Context** | Every conversation has a strict upper bound on turns and API calls, and all three roles execute predictably. | Full 5-scenario test suite runs offline in milliseconds and catches prompt or routing regressions immediately. | System runs cleanly in local terminals, CI pipelines, and Google Colab regardless of live API availability. |
| **8. Related Patterns** | `DeterministicAgentContractTest`, `DualBackendResilientDeployment` | `BoundedMultiAgentDesign` | `BoundedMultiAgentDesign`, `DeterministicAgentContractTest` |
| **9. Known Uses / Examples** | Microsoft AutoGen composable termination (`github.io`) and `ag2` `max_round` wrappers (`github.io`). | AutoGen `ReplayChatCompletionClient` suites (`github.com`) and `ag2.testing` (`ag2.ai`). | NVIDIA NIM OpenAI-compatible client pattern (`github.com`) and `Lab04-SemanticKernel-FunctionChains` fallback design in this repository. |

### 4.5 Process Assessment & Improvement Plan
- **ISO 9001 PDCA Loop:**
  - *Plan:* Lock 3 agent roles, Pydantic schemas, `max_round=10`, and 5 scenario pass criteria.
  - *Do:* Build modules incrementally (validator -> fallback -> replay tests -> NIM GroupChat).
  - *Check:* Run `pytest`, inspect `ExecutionLog` turn sequences and token totals, and verify simulated `429` fallback.
  - *Act:* Adjust prompts, repair limits, or fallback keyword rules based on observed test logs before final packaging.
- **SCAMPI IDEAL Cycle:**
  - *Initiating:* Lock Phase 1 brief and secret-hygiene rules.
  - *Diagnosing:* Catalog observed GitHub/Reddit failure modes (`#7071`, `#6826`, `#6384`, `429` limits, `model_info` crashes).
  - *Establishing:* Adopt Incremental V-Model and mandatory offline replay test policy.
  - *Acting:* Implement code, run 5 scenarios, and collect telemetry.
  - *Learning:* Document framework comparison findings and defect root causes in `reflection.md`.
- **SPICE (ISO/IEC 15504) & CBA IPI Alignment:** Target SPICE Capability **Level 2 (Managed)** for verification artifacts (every requirement tied to logged scenario tests) and **Level 3 (Established)** for reusable `.env`/Colab secret loading and dual-backend fallback patterns across Labs 04 and 05.
- **CMMI Maturity Trajectory:**
  - *Baseline Level:* **Level 1 (Initial)** — unguarded prototype scripts with zero automated tests and unmeasured loop behavior.
  - *Target Level:* **Level 3 (Defined)** (with Level 4 telemetry logging as a stretch target).
  - *Required Telemetry & Controls:* `5/5` scenario pass rate, `0` hardcoded secrets, `100%` bounded termination (`<= 10` turns), `100%` offline `pytest` pass rate, `100%` fallback recovery on simulated `429`, plus per-run latency (`ms`), turn count, and token totals recorded in `logs/`.

### 4.6 Multi-Agent Framework Process Comparison (`autogen-agentchat` v0.4+ vs `ag2`)
Because the lab prompt specifies AutoGen group chat concepts (`GroupChat`, termination conditions, max interaction limits) while the AutoGen ecosystem split into two active branches, both options are evaluated below prior to implementation lock.

| Evaluation Dimension | `autogen-agentchat` (v0.4+ Microsoft Rewrite) | `ag2` (Community Fork / Classic AutoGen v0.2 API) |
| :--- | :--- | :--- |
| **Package Installation** | `pip install "autogen-agentchat" "autogen-ext[openai]"` | `pip install ag2` |
| **Orchestration Primitives** | Async event-driven actor runtime (`autogen-core`): `RoundRobinGroupChat`, `SelectorGroupChat`, `Swarm`. | Synchronous conversational loop: `GroupChat`, `GroupChatManager`, `UserProxyAgent`, `AssistantAgent`. |
| **Turn Selection Process** | `RoundRobinGroupChat` (fixed deterministic cycle); `SelectorGroupChat` (LLM picks next speaker per turn, `allow_repeated_speaker=False`); `Swarm` (agent handoff tool calls). | `speaker_selection_method`: `"round_robin"`, `"auto"` (LLM manager), `"random"`, `"manual"`, or custom Python selector + `allowed_speaker_transitions_dict`. |
| **Termination Process** | Composable `TerminationCondition` objects joined with `\|` or `&`: `TextMentionTermination`, `MaxMessageTermination`, `TokenUsageTermination`, `TimeoutTermination`. | Integer `max_round` on `GroupChat` combined with `is_termination_msg` callable on agents/manager. |
| **NVIDIA NIM Integration** | `OpenAIChatCompletionClient` with `base_url="https://integrate.api.nvidia.com/v1"` and **mandatory explicit `model_info` dict** (`vision`, `function_calling`, `json_output`, `family`, `structured_output`); otherwise raises `ValueError`. | `llm_config` `config_list` with `base_url`, `api_key`, `api_type="openai"`, plus built-in `api_rate_limit`, `max_retries`, and `timeout`. |
| **Observed Failure Modes (GitHub/Reddit)** | Issue `#7071` (`SelectorGroupChat` stream ignores termination), `#6826` (turn-1 exit if stop word is in prompt), `#6384` (`<think>` tag leaks trigger stop), `#5831` (`Swarm` missing handoff loop), `#7677` (`RoundRobinGroupChat` skip edge case); extra selector LLM calls increase `HTTP 429` errors. | Synchronous blocking; strict `is_termination_msg` crashes if content is `None`; `termcolor` stdout crash in headless WSGI; `"auto"` selection adds 1 extra LLM call per turn. |
| **Deterministic Testing** | Built-in `autogen_ext.models.replay.ReplayChatCompletionClient` for async `pytest` replay. | Built-in `ag2.testing` (`TestConfig`, `TrackingConfig`) or standard `pytest` monkeypatching. |
| **Assignment Alignment** | Implements modern Microsoft AutoGen team presets and explicit composable termination objects. | Matches classic AutoGen assignment terminology (`GroupChat`, `GroupChatManager`, `max_round`, `UserProxyAgent`) directly. |

- **Blueprint Framework Recommendation:**
  - **Primary Recommendation (`autogen-agentchat` v0.4+ with `RoundRobinGroupChat`):** Under **Theory of Constraints** and **Inversion**, `RoundRobinGroupChat` eliminates the extra per-turn LLM selector call used by `SelectorGroupChat`, cuts `HTTP 429` rate-limit exposure in half, prevents speaker starvation, and pairs cleanly with `ReplayChatCompletionClient` for offline `pytest` verification.
  - **Alternative Option (`ag2` Classic `GroupChat` + `GroupChatManager` with `speaker_selection_method="round_robin"` or custom transition dict):** Recommended if the course grading rubric strictly inspects classic `GroupChat` and `GroupChatManager` class names.
  - **Decision Gate:** Confirm choice between Option A (`autogen-agentchat` v0.4+) and Option B (`ag2` classic) in Section 7 before generating implementation files.

---

## 5. Requirements Engineering & Analysis (Unit 3)

### 5.1 Seven RE Tasks & Elicitation Risk Controls
- **7 RE Tasks Execution:**
  1. *Inception:* Establish core problem (multi-agent customer feedback triage), 3 specialist roles, NIM + fallback requirement, and deliverable set.
  2. *Elicitation:* Run collaborative 6-step gathering and Phase 1 alignment interview to capture single/batch inputs, edge cases, and test scenarios.
  3. *Elaboration:* Construct the 4-View Requirements Model (scenarios, classes, state machines, data flows) and `BMA-CR` analysis pattern.
  4. *Negotiation:* Reconcile latency, depth, and reliability trade-offs using Boehm's Win-Win method and 100-point priority allocation.
  5. *Specification:* Document bounded, numbered requirements (`FR-01`..`FR-12`, `NFR-01`..`NFR-08`) and 10-field Use Cases (`UC-01`..`UC-04`).
  6. *Validation:* Verify all requirements against the 11-point checklist and map every requirement to Scenarios 1–5.
  7. *Requirements Management:* Maintain traceability IDs (`FR-*`, `NFR-*`, `UC-*`, `Scenario-*`) across `BLUEPRINT.md` and `tests/test_scenarios.py`.
- **Christel & Kang Elicitation Controls:**
  - *Scope:* Restrict runtime to Python CLI, `pytest`, and `.ipynb` notebook with file-based JSON/Markdown outputs; exclude web UIs, live CRM webhooks, external databases, and live translation APIs.
  - *Understanding:* Lock exact enum domains (`polarity`, `severity 1..5`, `priority P1..P3`) and explicit numeric bounds (`max_round=10`, `refinement_limit=2`).
  - *Volatility:* Isolate `NVIDIA_API_KEY`, endpoint URL, and model ID inside `config.py`, and keep `LocalFallbackEngine` independent of external APIs.

### 5.2 Groundwork: Stakeholders, Viewpoints, Priority Points & Context-Free Record
| Stakeholder Role | Type (Primary / Secondary / Indirect) | Viewpoint & Win Condition | Potential Conflict & Resolution |
| :--- | :--- | :--- | :--- |
| **Analyst User (Support Lead / PM / Student)** | Primary | Accurate sentiment, grounded complaint root causes, and clear `P1..P3` actions in Markdown/JSON. | Deep refinement adds latency -> Cap refinement turns at `2` and separate noisy raw logs from clean reports. |
| **Automated Test Runner / Lab Evaluator** | Primary | Deterministic execution of all 5 scenarios without crashes, infinite loops, or leaked keys. | Live NIM rate limits cause flaky tests -> Add `LocalFallbackEngine` + deterministic replay mocks. |
| **ML / Platform Engineer (Student Developer)** | Primary | Clean modular Python + `.ipynb` compatibility with Lab 04 `.env` and Colab Secrets setup. | Framework split (`ag2` vs `autogen-agentchat`) creates import drift -> Pin versions and isolate adapter layer. |
| **NVIDIA NIM API Service** | Secondary | Bounded request rates, valid OpenAI-compatible payloads, explicit timeouts. | Extra selector calls trigger `HTTP 429` -> Default to deterministic turn rotation + backoff retries. |
| **Compliance / Security Reviewer** | Indirect | Zero secrets committed to Git or printed in logs; zero remote code execution on raw review text. | Agents with tools could be prompt-injected -> Disable code/shell execution (`code_execution_config=False`) and mask keys. |

- **100-Point Priority Allocation Table:**

| Capability Group | Points | Rationale |
| :--- | :---: | :--- |
| Core 3-Agent Analysis (`Sentiment`, `Complaint`, `Recommendation`) | 25 | Primary functional purpose of the system. |
| Input Validation & Edge-Case Guards (empty, spam, incomplete) | 15 | Inversion: Bad input corrupts all downstream turns. |
| Cybernetic Refinement Loop & Evidence Verification | 15 | Prevents missed severe complaints and ungrounded claims. |
| Termination, `max_round`, & Loop Guards | 15 | Prevents runaway API usage and infinite conversations. |
| NVIDIA NIM Error Recovery (`429`/Timeout) & Local Fallback | 15 | Guarantees 100% completion offline and during API outages. |
| Consolidated Report & Masked Execution Logs | 10 | Required for grading audit and scenario evidence. |
| Batch Throughput & Cost Telemetry | 5 | Secondary convenience once core scenarios pass. |
| **Total** | **100** | **Exact 100-point allocation** |

- **Context-Free Questions Record (Phase 1 Summary):**
  - *Stakeholders & Benefits:* Requested for Agentic AI Lab 05; used by analysts, evaluators, and `pytest`; success requires 3 distinct collaborating roles, valid schemas, bounded termination, and reproducible 5-scenario logs.
  - *Problem, Output & Constraints:* Domain locked to Customer Feedback Analysis (`Sentiment_Analyst`, `Complaint_Analyst`, `Recommendation_Agent`); backend locked to NVIDIA NIM via `.env`/Colab Secrets with deterministic local fallback; strict secret hygiene (GitHub off limits to agent).
  - *Meta-Questions:* Scope, format (modular Python + `pytest` + `.ipynb`), and folder (`Lab05-AutoGen-CustomerFeedback/`) confirmed sufficient to write testable specs, with final `autogen-agentchat` vs `ag2` lock deferred to Section 7.

### 5.3 Collaborative Gathering: 6-Step Protocol & The 4 Lists
1. **Protocol:** (1) Lock 1-page problem scope -> (2) Collect stakeholder Objects/Services/Constraints/Performance -> (3) Merge duplicates -> (4) Add inversion failure guards -> (5) Allocate 100 priority points -> (6) Convert into testable `FR-*`/`NFR-*` mini-specs.

| Objects | Services | Constraints | Performance Criteria |
| :--- | :--- | :--- | :--- |
| `FeedbackBatch`, `FeedbackItem`, `ValidationResult`, `SentimentResult`, `ComplaintItem`, `ActionItem`, `GroupChatSession`, `AgentMessage`, `RefinementRequest`, `TerminationSignal`, `LLMConfig`, `FallbackEngine`, `ConsolidatedReport`, `ExecutionLog` | `ingest_feedback()`, `validate_and_sanitize()`, `analyze_sentiment()`, `extract_complaints()`, `propose_recommendations()`, `request_refinement()`, `validate_json_schema()`, `verify_evidence_quotes()`, `select_next_speaker()`, `check_termination()`, `handle_api_error()`, `run_local_fallback()`, `synthesize_report()`, `write_execution_log()` | Python `3.10+` (local `.venv` + Colab); NVIDIA NIM via `.env`/Colab Secrets; `code_execution_config=False`; strict Pydantic v2 JSON handoffs; `max_round=10`; max refinements `= 2`; zero hardcoded secrets; deterministic fallback mandatory. | Input validation `<= 50 ms`/item; LLM turn timeout `<= 30 s`; max retries `= 3` (`1s, 2s, 4s`); end-to-end single NIM run `<= 45 s`; fallback run `<= 1 s`; token budget `<= 6,000` (single) / `<= 20,000` (batch); `100%` valid final JSON schema. |

### 5.4 Quality Function Deployment (QFD) & Kano Classification
| Requirement ID | Requirement Statement | Kano Class | Function / Info / Task / Value Deployment Notes |
| :--- | :--- | :--- | :--- |
| `FR-02`, `FR-03` | Pre-flight rejection of empty/spam inputs and safe flagging of incomplete/non-English inputs. | **Expected** | *Function:* `InputValidator`; *Info:* `ValidationResult`; *Task:* Step 1 pre-flight; *Value:* 15/100 pts. |
| `FR-10`, `FR-11` | Hard turn/token termination (`max_round=10`) and bounded `429`/timeout retry with local fallback. | **Expected** | *Function:* `TerminationGuard` + `FallbackEngine`; *Info:* `ExecutionLog`; *Task:* Step 3–4 loop control; *Value:* 30/100 pts. |
| `FR-04`, `FR-05`, `FR-06` | Multi-agent sentiment polarity, complaint root-cause extraction, and prioritized `P1..P3` actions. | **Normal** | *Function:* 3 specialist agents; *Info:* `SentimentResult` -> `ComplaintItem` -> `ActionItem`; *Task:* Step 2 core analysis; *Value:* 25/100 pts. |
| `FR-07` | Cybernetic comparator checking complaint coverage and severity-to-priority alignment (`<= 2` refinements). | **Normal** | *Function:* `QualityComparator`; *Info:* `RefinementRequest`; *Task:* Step 2b critique; *Value:* 15/100 pts. |
| `FR-05`, `FR-11` | Verbatim `evidence_quote` substring verification (anti-hallucination) and zero-cost offline fallback parity. | **Exciting** | *Function:* `EvidenceVerifier` + `LocalFallbackEngine`; *Info:* Verified quote spans; *Task:* Turn commit gate; *Value:* Guarantees reliable offline grading. |

### 5.5 Functional & Nonfunctional Requirements Specification
- **Functional Requirements (`FR-*`):**
  - `FR-01`: Accept a single feedback string, structured single review object, or batch list of `1` to `50` items (`Analyst_User`).
  - `FR-02`: Reject empty, whitespace-only, over-length (`> 5,000` chars), or repetitive spam (`> 70%` repeated tokens) inputs prior to starting `GroupChat` with status `INVALID_INPUT` (`InputValidator`).
  - `FR-03`: Flag inputs shorter than `10` characters or containing `< 50%` English/ASCII alphanumeric tokens as `INCOMPLETE_OR_NON_ENGLISH`, log a warning, and route safely without crashing (`InputValidator`).
  - `FR-04`: `Sentiment_Analyst` shall output valid JSON matching `SentimentResult` (`polarity` in `{positive, neutral, negative, mixed}`, `emotion`, `confidence` in `0.0..1.0`, `evidence_quote`).
  - `FR-05`: `Complaint_Analyst` shall output `0..10` items matching `ComplaintItem` (`complaint_id`, `category`, `root_cause`, `severity` in `1..5`, and verbatim `evidence_quote` verified as a case-insensitive substring of normalized source text).
  - `FR-06`: `Recommendation_Agent` shall output `1..5` items matching `ActionItem` (`action_id`, `linked_complaint_id`, `priority` in `{P1, P2, P3}`, `owner_team`, `action_text`, `rationale`).
  - `FR-07`: When severe complaints (`severity >= 4`) lack a `P1`/`P2` action or sentiment contradicts extracted complaints, the orchestrator shall trigger at most `2` refinement turns before locking outputs.
  - `FR-08`: The orchestrator shall enforce deterministic speaker sequence (`Sentiment_Analyst` -> `Complaint_Analyst` -> `Recommendation_Agent` -> optional `Refinement`) and fall back to round-robin if dynamic speaker selection returns an invalid agent name.
  - `FR-09`: Every agent output shall pass Pydantic v2 validation; on failure, issue `1` repair prompt and, if still invalid, invoke `LocalFallbackEngine` for that turn with logged `SCHEMA_ERROR`.
  - `FR-10`: `GroupChat` shall terminate immediately when (a) all schema/coverage checks pass and the final synthesis emits `FINAL_SYNTHESIS_COMPLETE`, (b) `round_count == max_round` (default `10`), or (c) `total_tokens >= token_budget` (`6,000` single / `20,000` batch), always proceeding to final synthesis.
  - `FR-11`: On missing `NVIDIA_API_KEY`, `HTTP 429`, `HTTP 5xx`, or timeout after `3` retries, switch automatically to `LocalFallbackEngine` and set `execution_mode="fallback"`.
  - `FR-12`: Persist `ConsolidatedReport` (`.json` and `.md`) and `ExecutionLog` (`.json`) to `outputs/` and `logs/` after every run.

- **Nonfunctional Requirements (`NFR-*`):**
  - `NFR-01`: Input validation `<= 50 ms`/item; single LLM turn timeout `<= 30 s`; single-review live NIM completion `<= 45 s`; deterministic local fallback completion `<= 1 s`.
  - `NFR-02`: Single-review `GroupChat` session token usage `<= 6,000` tokens using sliding history window (`last_n_turns=6`).
  - `NFR-03`: Transient `HTTP 429` and timeout errors shall use at most `3` retries with bounded exponential backoff (`1 s`, `2 s`, `4 s`) and `<= 0.5 s` jitter.
  - `NFR-04`: `100%` of completed runs (`COMPLETED`, `PARTIAL_SYNTHESIS`, `DEGRADED_FALLBACK`, or `REJECTED_INPUT`) shall emit syntactically valid `ConsolidatedReport` JSON.
  - `NFR-05`: `NVIDIA_API_KEY` shall load exclusively from `.env` or `google.colab.userdata`, never appear in source or `.gitignore`-excluded outputs, and render masked (`***`) in all logs.
  - `NFR-06`: `LocalFallbackEngine` shall produce byte-identical JSON outputs across repeated runs on identical inputs.
  - `NFR-07`: Every `GroupChat` turn log shall record `turn_index`, `agent_name`, `duration_ms`, `prompt_tokens`, `completion_tokens`, `schema_valid`, and `error_code`.
  - `NFR-08`: All 5 mandatory test scenarios (Simple, Complex, Feedback/Refinement, Invalid/Incomplete, Termination & Final Synthesis) shall pass end-to-end in `pytest` without unhandled exceptions.

### 5.6 Seven Elicitation Work Products
1. **Statement of Need & Feasibility:** Manual triage of unstructured customer reviews is slow and inconsistent; an AutoGen 3-agent system over NVIDIA NIM with deterministic local fallback is feasible within Python `3.10+` and free-tier API constraints.
2. **Bounded Scope:**
   - *In-Scope:* Single/batch review text ingestion, pre-flight validation, 3-agent AutoGen `GroupChat`, bounded refinement (`<= 2`), NVIDIA NIM + fallback, JSON/Markdown reporting, execution logging, 5 scenario tests, `.ipynb` notebook.
   - *Out-of-Scope:* Web dashboard, live CRM webhooks, external databases, multi-language translation APIs, autonomous shell/code execution.
3. **Stakeholder Roster:** Analyst User, Automated Test Runner / Evaluator, ML/Platform Engineer, NVIDIA NIM API Service, Compliance Reviewer, Project Champion.
4. **Technical Environment:** Python `3.10+`, macOS local `.venv` and Google Colab, AutoGen (`autogen-agentchat` or `ag2`), Pydantic v2, NVIDIA NIM OpenAI-compatible API, `python-dotenv`, `pytest`.
5. **Requirements & Domain Constraints List:** `FR-01`..`FR-12` and `NFR-01`..`NFR-08` (Section 5.5).
6. **Usage Scenarios:** 5 mandatory scenarios detailed in Section 5.8 (`Scenario-Based View`).
7. **Exploratory Prototypes:** Time-boxed `M1->M2` connectivity spike testing `OpenAIChatCompletionClient` (`model_info`) or `ag2` `llm_config` against `integrate.api.nvidia.com/v1` before full build.

### 5.7 Use Cases & UML/Mermaid Use Case Diagram
```mermaid
flowchart LR
    Analyst["Primary: Analyst User"]
    Runner["Primary: Automated Test Runner"]
    NIM["Secondary: NVIDIA NIM API"]
    Fallback["Secondary: Local Fallback Engine"]
    Storage["Secondary: File Storage"]

    subgraph System["System Boundary: Lab05 Customer Feedback Multi-Agent System"]
        UC1(["UC-01: Ingest and Validate Feedback"])
        UC2(["UC-02: Run 3-Agent GroupChat and Refinement"])
        UC3(["UC-03: Enforce Termination and Error Recovery"])
        UC4(["UC-04: Synthesize Report and Execution Logs"])
    end

    Analyst --> UC1
    Analyst --> UC4
    Runner --> UC1
    Runner --> UC3
    UC1 --> UC2
    UC2 --> NIM
    UC2 --> Fallback
    UC2 --> UC3
    UC3 --> Fallback
    UC3 --> UC4
    UC4 --> Storage
```

| Field | `UC-01`: Ingest & Validate Feedback | `UC-02`: Run 3-Agent GroupChat & Refinement | `UC-03`: Enforce Termination & Recovery | `UC-04`: Synthesize Report & Logs |
| :--- | :--- | :--- | :--- | :--- |
| **1. Use Case** | `UC-01` Ingest and Validate Customer Feedback | `UC-02` Run Multi-Agent GroupChat & Refinement Loop | `UC-03` Enforce Termination, Max Turns & API Fallback | `UC-04` Synthesize Consolidated Report & Logs |
| **2. Primary Actor** | `Analyst_User` / `Automated_Test_Runner` | `Analyst_User` | `Automated_Test_Runner` / `Analyst_User` | `Analyst_User` |
| **3. Goal in Context** | Normalize input and block empty/spam/unsafe text before LLM calls. | Produce verified sentiment, grounded complaints, and prioritized actions. | Stop loops cleanly and recover from `HTTP 429`, timeouts, or bad routing. | Merge outputs into validated JSON/Markdown reports and masked audit logs. |
| **4. Preconditions** | Runtime initialized; length (`10..5000`) and spam rules loaded. | `UC-01` returned `VALID` `FeedbackItem`; `max_round=10`, `token_budget=6000`. | `GroupChatSession` is active. | `UC-01` rejected input OR `UC-03` ended `GroupChatSession`. |
| **5. Trigger** | Caller invokes `analyze_feedback(payload)`. | Orchestrator starts `GroupChatSession`. | Stop token emitted, `max_round`/budget hit, or API exception raised. | State transitions to `SYNTHESIZING` or `REJECTED_INPUT`. |
| **6. Scenario** | 1. Assign `session_id`/`feedback_id`. 2. Strip whitespace & normalize UTF-8. 3. Check length, spam, language ratio. 4. Pass `VALID` item to `UC-02`. | 1. `Sentiment_Analyst` emits `SentimentResult`. 2. `Complaint_Analyst` emits `ComplaintItem` list with verified quotes. 3. `Recommendation_Agent` emits `ActionItem` plan. 4. Comparator checks coverage/alignment -> `UC-03`. | 1. Strip `<think>` blocks; check `FINAL_SYNTHESIS_COMPLETE` + `max_round` + `token_budget`. 2. Transition cleanly to `UC-04`. | 1. Merge latest valid outputs into `ConsolidatedReport`. 2. Build `ExecutionLog` with masked keys (`***`). 3. Validate JSON. 4. Write `.json`/`.md` files to disk. |
| **7. Exceptions** | *Empty/Whitespace/Spam:* Log `INVALID_INPUT`, skip `GroupChat`, go to `UC-04`. *Incomplete/Non-English:* Flag warning, route to minimal fallback. | *Coverage Gap:* Trigger `<= 2` refinement turns. *Hallucinated Quote:* Reject item, request `1` fix. *Bad JSON:* Send `1` repair prompt, else fallback. | *HTTP 429/Timeout:* Retry `3` times (`1s, 2s, 4s`), then invoke `LocalFallbackEngine`. *Max Turns/Budget:* Force synthesis. *Bad Speaker:* Fallback to round-robin. | *Partial State:* Fill missing section via `LocalFallbackEngine` (`PARTIAL_SYNTHESIS`). *Disk Error:* Catch `OSError`, return in-memory report. |
| **8. Priority / Frequency** | High / Every execution | High / Every valid execution | High / Every turn & error | High / Every execution |
| **9. Secondary Actors** | `File_Storage` | `NVIDIA_NIM_API`, `Local_Fallback_Engine` | `NVIDIA_NIM_API`, `Local_Fallback_Engine` | `File_Storage` |
| **10. Open Issues** | Threshold tuning for mixed-language reviews (`50%` ASCII baseline). | Confirm `autogen-agentchat` vs `ag2` adapter choice before `M2`. | Measure actual NIM `nemotron` rate limits during live `M3` testing. | Confirm notebook screenshot targets for final lab rubric. |

### 5.8 Four-View Requirements Model

#### 1. Scenario-Based View (5 Mandatory Scenarios)
```mermaid
flowchart TD
    S1["Test 1: Simple Review -> 3 Agents -> Terminate <= 4 turns"]
    S2["Test 2: Complex Mixed Review -> Multiple Complaints + P1/P2/P3 Actions"]
    S3["Test 3: Gap Detected -> Cybernetic Refinement (<= 2 loops) -> Fixed Plan"]
    S4["Test 4: Empty / Spam / Incomplete Input -> Pre-Flight Guard -> Structured Rejection"]
    S5["Test 5: Loop / Max Rounds / Simulated 429 -> Termination Guard + Fallback -> Valid Report"]
```

- **Test 1 (Simple):** Single clear complaint -> 3-agent linear pass -> `FINAL_SYNTHESIS_COMPLETE` in `<= 4` turns -> valid report.
- **Test 2 (Complex):** Mixed positive + multi-issue review -> `Sentiment_Analyst` (`mixed`) -> `Complaint_Analyst` (`3` grounded issues) -> `Recommendation_Agent` (`P1/P2/P3` plan) -> valid report.
- **Test 3 (Feedback & Refinement):** `Recommendation_Agent` omits a high-severity (`>= 4`) complaint -> Comparator triggers refinement (`refinement_count=1`) -> updated plan covers all complaints -> valid report.
- **Test 4 (Invalid / Incomplete Input):** Empty `""`, spam `"buy now!!!"`, and fragment `"??"` -> `InputValidator` rejects or flags safely without unhandled crash or wasted LLM turns.
- **Test 5 (Termination & Final Synthesis):** Forced `max_round=3` or repeated agreement loop + simulated `HTTP 429` -> `TerminationGuard` and `LocalFallbackEngine` produce a complete `ConsolidatedReport` with explicit `termination_reason`.

#### 2. Class-Based View (Nouns & Verbs)
```mermaid
classDiagram
    class FeedbackItem {
        +String feedback_id
        +String raw_text
        +String clean_text
        +String validation_status
        +sanitize()
        +validate()
        +containsQuote(quote) bool
    }
    class SentimentResult {
        +String polarity
        +String emotion
        +float confidence
        +String evidence_quote
    }
    class ComplaintItem {
        +String complaint_id
        +String category
        +String root_cause
        +int severity
        +String evidence_quote
        +verifyEvidence(text) bool
    }
    class ActionItem {
        +String action_id
        +String linked_complaint_id
        +String priority
        +String owner_team
        +String action_text
        +String rationale
    }
    class GroupChatSession {
        +String session_id
        +int round_count
        +int max_round
        +int refinement_count
        +int token_used
        +String state
        +run(item)
        +selectNextSpeaker()
        +checkRefinement()
        +shouldTerminate() bool
    }
    class FallbackEngine {
        +analyzeSentiment(item) SentimentResult
        +extractComplaints(item) List~ComplaintItem~
        +generateActions(complaints) List~ActionItem~
    }
    class ConsolidatedReport {
        +String session_id
        +String status
        +String execution_mode
        +String termination_reason
        +exportJson()
        +exportMarkdown()
    }
    class ExecutionLog {
        +String session_id
        +int total_tokens
        +int total_latency_ms
        +recordTurn()
        +maskSecrets()
        +save()
    }

    GroupChatSession "1" --> "1" FeedbackItem : processes
    GroupChatSession "1" --> "1" SentimentResult : collects
    GroupChatSession "1" --> "0..10" ComplaintItem : collects
    GroupChatSession "1" --> "1..5" ActionItem : collects
    GroupChatSession "1" --> "1" FallbackEngine : recoversWith
    GroupChatSession "1" --> "1" ConsolidatedReport : synthesizes
    GroupChatSession "1" --> "1" ExecutionLog : records
```

#### 3. Behavioural View (States & Events)
```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Validating : submitFeedback
    Validating --> RejectedInput : emptyOrSpam
    Validating --> Analyzing : validInput
    Analyzing --> Refining : coverageGapDetected_refinementsUnder2
    Refining --> Analyzing : revisionSubmitted
    Analyzing --> DegradedFallback : apiRetriesExhausted
    Analyzing --> Synthesizing : completionTokenOrMaxRound
    Refining --> Synthesizing : maxRefinementsReached
    DegradedFallback --> Synthesizing : fallbackComplete
    RejectedInput --> Completed : rejectionLogged
    Synthesizing --> Completed : reportAndLogsSaved
    Completed --> [*]
```

#### 4. Flow-Oriented View (Data Flow Diagram)
```mermaid
flowchart LR
    User["External: Analyst User / Test Runner"] --> T1["T1: Sanitize and Validate"]
    Env["External: .env / Colab Secrets"] --> Cfg["Config Loader (Key Masking)"]
    T1 -- "INVALID_INPUT" --> T6["T6: Synthesize Report and Audit Log"]
    T1 -- "VALID FeedbackItem" --> T2["T2: Sentiment_Analyst"]
    Cfg --> T2
    T2 -- "SentimentResult" --> Store[("In-Memory SessionStateStore")]
    T2 --> T3["T3: Complaint_Analyst + EvidenceVerifier"]
    T3 -- "Verified ComplaintItem List" --> Store
    T3 --> T4["T4: Recommendation_Agent + Comparator"]
    T4 -- "Refinement Needed <= 2" --> T3
    T4 -- "ActionItem Plan" --> Store
    T2 -. "NIM 429 / Timeout / Bad JSON" .-> T5["T5: LocalFallbackEngine"]
    T3 -. "NIM 429 / Timeout / Bad JSON" .-> T5
    T4 -. "NIM 429 / Timeout / Bad JSON" .-> T5
    T5 --> Store
    Store --> T6
    T6 --> OutReports[("outputs/*.json and *.md")]
    T6 --> OutLogs[("logs/execution_logs.json")]
```

### 5.9 Domain Analysis Patterns (9-Part Template)
| Field | Analysis Pattern: `Bounded Multi-Agent Analysis & Cybernetic Refinement (BMA-CR)` |
| :--- | :--- |
| **Pattern name** | `Bounded Multi-Agent Analysis & Cybernetic Refinement (BMA-CR)` |
| **Intent** | Coordinate specialized text-analysis agents over shared state, verify outputs against schemas and source quotes, refine coverage gaps in a bounded loop, and fall back deterministically on failure. |
| **Motivation** | Unbounded multi-agent chats suffer from empty-input crashes, JSON schema drift, hallucinated complaints, polite agreement loops, and `HTTP 429` failures. |
| **Forces and context** | Analysis requires role specialization (`Sentiment`, `Complaint`, `Recommendation`) and iterative checking, while lab constraints enforce strict latency, token, and offline reliability bounds. |
| **Solution** | Insert a pre-flight `InputValidator`, enforce single-writer Pydantic state per agent turn, verify complaint quotes against raw text, apply a `QualityComparator` with `<= 2` refinement turns, enforce `TerminationGuard`, and wire `LocalFallbackEngine` as a circuit-breaker target. |
| **Consequences** | *Benefits:* Eliminates runaway costs, blocks schema crashes, prevents fabricated complaints, and guarantees deterministic test completion. *Liabilities:* Constrains open-ended prose creativity by locking strict JSON structures and turn caps. |
| **Design** | Single-writer state dictionary keyed by `session_id`; `MessageHistoryLimiter` (`last_n_turns=6`); `TextMentionTermination` paired with `MaxMessageTermination` and `<think>` tag stripping. |
| **Known uses** | AutoGen Pydantic `output_content_type` pipelines and bounded `GroupChat` checkpoint architectures observed on GitHub and Reddit. |
| **Related patterns** | Circuit Breaker (API -> Fallback), Blackboard (Single-writer `SessionStateStore`), Pipes and Filters (Validate -> Analyze -> Synthesize). |

### 5.10 Win-Win Negotiation & 11-Point Validation Checklist
- **Win-Win Reconciliation:**
  - *Support Lead vs. Latency:* Grounded complaint evidence quotes and zero missed critical issues are preserved while capping refinement turns at `2`.
  - *Product Manager vs. Raw Logs:* Clean `ConsolidatedReport` (`.md`/`.json`) is separated from raw multi-turn `ExecutionLog` transcripts.
  - *ML Engineer vs. API Limits:* NVIDIA NIM runs with `3` exponential backoff retries and seamless `LocalFallbackEngine` switching so offline/rate-limited environments still complete all scenarios.
  - *QA Engineer vs. LLM Variance:* Deterministic replay tests (`ReplayChatCompletionClient` / `ag2.testing`) and Pydantic validation guarantee repeatable `pytest` passes.

- **11-Point Validation Checklist:**
| # | Validation Question | Status | Evidence / Notes |
| :--- | :--- | :--- | :--- |
| 1 | Consistent with overall objectives? | Pass | All requirements map directly to 3-agent customer feedback analysis, error handling, termination, and 5 test scenarios. |
| 2 | At proper level of abstraction? | Pass | Specifies exact schemas, bounds, interfaces, and states without hardcoding implementation syntax. |
| 3 | Really necessary, not an add-on? | Pass | Excluded web dashboards, CRM webhooks, and translation servers to keep scope tight. |
| 4 | Bounded and unambiguous? | Pass | Exact bounds defined (`10..5000` chars, `<= 50` batch, `max_round=10`, refinements `<= 2`, retries `<= 3`, tokens `<= 6000`). |
| 5 | Has attribution (noted source)? | Pass | Every `FR-*`, `NFR-*`, and `UC-*` traces to stakeholder roles in Section 5.2 and Phase 1 decisions. |
| 6 | Free of conflicts with other requirements? | Pass | `SelectorGroupChat` vs `RoundRobinGroupChat` `429` conflict resolved by choosing deterministic rotation + bounded refinement. |
| 7 | Achievable in the technical environment? | Pass | Uses Python `3.10+`, AutoGen, Pydantic v2, NVIDIA NIM, `pytest`, and Colab/local `.venv`. |
| 8 | **Testable once implemented?** | Pass | Every `FR-*` and `NFR-*` maps to numeric assertions across Scenarios 1–5 and offline replay tests. |
| 9 | Model reflects information, function, and behaviour? | Pass | Class diagram (information), Data Flow + Use Cases (function), and State diagram (behaviour) included in Section 5.8. |
| 10 | Model partitioned for progressive detail? | Pass | Decomposed into Context -> Use Cases -> 4-View Models -> Task Sets. |
| 11 | Requirements/analysis patterns used and validated? | Pass | `BMA-CR` analysis pattern and 3 unit-2 process patterns documented with full 9-part templates. |

---

## 6. Real-World Research Synthesis (GitHub, Reddit, X)

*Note: All URLs below are HTTP redirect URLs observed directly from `search_web` tool results in this session (`vertexaisearch.cloud.google.com`).*

| Topic / Component | Observed Pattern or Failure Mode | Action Taken in This Blueprint | Observed Source URL |
| :--- | :--- | :--- | :--- |
| **AutoGen vs `ag2` Ecosystem Split** | Core AutoGen split into `ag2` (classic `GroupChat` / `GroupChatManager`) and Microsoft `autogen-agentchat` v0.4+ (async actor rewrite). | Added side-by-side framework process comparison (Section 4.6) and isolated orchestration behind an adapter layer. | `reddit.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEKkmZfSU3TANVi-xJS0KmQF9-zMerpjkmr-utxKMu7TJJ-E27M8lcqtaayJUNJfpc7B8Uf9t4R6WSy4RZ-4XfG6tyv759DT9-sgzXfXF3RN9iyaiFwWr2KQhpUmXbXoSqnDADhFXlM0i3aGRf7oZw-su3TTMpQDO8xKvOFs5vakL29MHimqD9z46tBWva1 ; `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEcP1LDnZUT-sqnbm3abKz6Bera0duZVzuQxy7_nsDlgI3KIm97fVULT5cq7wrF2-iNCIzzFz2jKwHqvznMqxRJ7vE_VHIZBVDthHWiaP4Qy-4= |
| **NVIDIA NIM `model_info` Error (`v0.4+`)** | `OpenAIChatCompletionClient` raises `ValueError` for non-OpenAI model IDs unless an explicit `model_info` dict (`vision`, `function_calling`, `json_output`, `family`) and `base_url` are provided. | Mandated explicit `model_info` and `base_url="https://integrate.api.nvidia.com/v1"` in `config.py` and spike gate (`M1->M2`). | `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEgdg342Vx46pGASp99APP0gJwF2S43gXz7jG0-3jormayxkp-p-Apz1_y-uec344qQRDR4Y2fSv8u0TGtXVNuxpqRfYTjUsCAeGCNJYlpzNYsAzCbyYKpj4iqcufdZ99Wi09BsaZLIAb16tM9Wz014Fw== |
| **Termination Bugs (`#7071`, `#6826`, `#6384`)** | `SelectorGroupChat` continued streaming past termination (`#7071`), turn-1 stop triggered when stop word appeared in prompt (`#6826`), and `<think>` tags leaked stop tokens (`#6384`). | Replaced `"TERMINATE"` with `"FINAL_SYNTHESIS_COMPLETE"` omitted from user prompts, stripped `<think>` tags, and paired with `MaxMessageTermination(10)`. | `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQED-r_oHIY7cJ2QpVioxudpfoZKCqQ7gFGIU4NAbwDUa2OA-GUxmxc9i0Uk26kS_eKr4NiKcguKL4wC2Gi0Al8xnDtmKptXhBUy7NWV6PXoYcIO2FY9LBGrhWlCrGrVeNsZ0fwHrwY= ; `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGdItKkgEV_u8-NW8LjEexx-zp0h6DPdMoggL67zbvlQYekBU_jpUn2Fc-lMW_P5AEkfNG6eprX2mTqryQDrQ08e0yQUn4DnyNzEgm9VUg-ev0LYbygf_Qk8RwD8qw1Wz_m-lcZYv8= ; `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHXiTFJndtACA7vqbjnobm6K8vKBieM2GvPoZpVUNb-VfjMV6HocRgutx__ZCxgZAe3moWS__ai2QFMYRvLc6CU4ZaAmMdoswHR6F3lFVaV9cdZ5X4hQo7kdefKYKnkrebYYWJjvVU= |
| **Selector `HTTP 429` & Speaker Starvation** | `SelectorGroupChat` / `"auto"` mode makes an extra LLM call per turn, multiplying `429` errors and starving agents when descriptions overlap. | Defaulted to deterministic rotation (`RoundRobinGroupChat` / `round_robin`) with bounded backoff retries (`3`) and `LocalFallbackEngine`. | `reddit.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGYacD5OhWMp3tU1L167jl0B3rLP2Umi2GZGEhAyamedcrl3G8N-1ZKGZl-Z7hFtQRm0VnotexNC9CW9C7zOptntNDmZCtcz7oHxP3SUkYMGfXtPvqe6VmPZSkRpj4XH28Ow9ra75_ahAVHNyijF_ysVIJa6SpYJy3hzU-GJwZNpf5vdyD5b-pHbv-8wzpNoiHtbwksUyIulbpV-w== |
| **Customer Feedback Schemas & Polite Loops** | Multi-agent feedback systems enforce strict Pydantic schemas (`sentiment`, `is_complaint`, `urgency_score`, `suggested_action`), trim history (`MessageHistoryLimiter`), and guard against empty JSON and polite loops. | Added `FR-04`..`FR-09`, `evidence_quote` substring verification, sliding history window (`last_n_turns=6`), and `1` repair prompt before fallback. | `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGYwg9MDxrUvxk2FiDqXwfs-CYyhpzHbJHMGCYGbwr_onOe-GTOpe_ju7hbNNYof3Emz_iRxTCrLu5HjVaSE1HNHyfDKij2taiZKW2FMFzYWMNK0HTA7IveXldQkwFUDy7ugcdbY03WmOnIEg== ; `reddit.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEpqJroMtFxnmIziDVAB8DMtlGtvTEhLXKO8DtTrYyk7UQzbV-mdgTxma8Da_qmqOK6CuT2zyBkNVrV9m5X46MzuI0afDiYyEih8UafglNprZ_bWXU0Qrhq9ZGJBf3hICEeSeywQQAmyj-uqogjQENiKlGFcgXrWsdGDhvQK_7CyS5hwO5gBDXKCF4XVOIdLyQjL89F2UuRCWgO |
| **Customer Feedback Agent Role Topology** | Open-source agentic feedback systems separate Ingestion/Reader, Classifier/Sentiment, Bug/Complaint Extraction, Action Creator, and Quality Critic. | Structured the 3 required core roles (`Sentiment_Analyst`, `Complaint_Analyst`, `Recommendation_Agent`) plus pre-flight validator and comparator. | `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFliRYTqIo9zVtYk8Mvuzpmmu8cLuMxQf7ODCgWRT2fpXIiR0fb3OTa8zeTdXlBVx1lDf8I5yDSQemfWSwTG85xAN5skcOCFKHWRM7mYvAfFbC7TEW7Z-AMc6QGPG744qvrKBCBwK-zMTXk3ru0AUXnSg4wvYtokI8KfI31d-SyB60z |
| **Credential Leakage & Prompt Injection** | Committing `OAI_CONFIG_LIST` or enabling shell/code tools on untrusted review text leaks `.env` API keys. | Disabled `code_execution_config=False`, blocked `.env`/`OAI_CONFIG_LIST` in `.gitignore`, and masked keys (`***`) in logs. | `gitguardian.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGsvyqWxuyaywiLggZ1ayn7P-m_Ab7yUnCidJc6w0K2GUj1_DPY1GZt26LWI57xA0Ioe_isGHXQQg-6Gk9tvCKLYtD4T-Aj6R0ZnPAcDxj8P7Zmt_w-cCz6oc06gOjuFAREkdPJZaog ; `github.io`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHlFNgzzu_HbmIMvV8Gk2tbQJerjwcCoakV1_4XTo9--O22jvpUPSIO9xtSRs7FSm45w54VX58qvw35rZvypS9Mbvb--FHFEn09J2N74fTfehv304kZPL0Tz8MeQfylspFFKCMHBoFsexybjpF3ruCgQ-SyRHqbpbGdncQ7 |
| **Deterministic Offline CI/CD Testing** | Teams test multi-agent turn routing offline using `ReplayChatCompletionClient` (`autogen-agentchat`) or `ag2.testing` (`TestConfig`, `TrackingConfig`). | Mandated deterministic replay tests (`M2`) covering all 5 scenarios prior to live NIM execution (`M3`). | `github.com`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF2U9nrvydeITdmRT7VxOyiCyhb_yzl4p0030AlGAvz0C5j3LE6lhO4HBTXesQlZxYqfr9SApOk0-HEMvsifZqfh-pf7LkDr69jwUbUUAoIw8rQIRNqTaIN_8oFxIb1zoHi3Ef-LR0= ; `ag2.ai`: https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHbTff4n6CTOhqDY2ux8JW3m_oi7SG2eR18tFzYe7DCqlOb6Hgyf3Dfp_gK2kv4MwXlvfwHHQHhb6fMnd6zV0ZBGduLZvfesqmodLJyAMcxnhFyHYlPWSWdgUIP7vE4N32Ixg== |

---

## 7. Resolved Implementation Decisions & Submission Status

1. **Framework Lock (Resolved — Option A):** Implemented with `autogen-agentchat` v0.7.5 using `RoundRobinGroupChat` as the primary orchestrator, custom `TextOnlyMentionTermination` paired with `MaxMessageTermination` and `TokenUsageTermination`, offline `ReplayChatCompletionClient` contract tests, and a `SelectorGroupChat` latency benchmark (`4040.50 ms` vs `3458.25 ms` on Test 1).
2. **NVIDIA NIM Model & `ThoughtEvent` Resolution (Resolved):** Live NIM testing showed `nvidia/nemotron-3.5-lightning-30b-a3b` exhausted `max_tokens` inside `<think>` / `ThoughtEvent` blocks and triggered premature stop-token matches. Switched the default model in `config.py` to `nvidia/nemotron-3.5-bolt-e4b` (`60s` turn timeout, `2` bounded retries, `12,000` token budget) and restricted `TextOnlyMentionTermination` to `TextMessage` payloads from `Recommendation_Agent`.
3. **Mixed-Language Threshold Handling (Resolved):** Short or `< 50%` ASCII inputs (Test 4c) trigger `INCOMPLETE_OR_NON_ENGLISH` warnings and route safely without crashing, while empty and repetitive spam inputs (Tests 4a–4b) fail pre-flight with `REJECTED_INPUT` and zero LLM calls.
4. **Submission Packaging (Verified Locally):** All `Lab05-AutoGen-CustomerFeedback/` artifacts (`main.py`, `lab05_customer_feedback.ipynb`, `README.md`, `requirements.txt`, `BLUEPRINT.md`, `docs/AGENT_PERSONAS.md`, `docs/TESTING_AND_EVALUATION.md`, architecture/sequence/state/metrics PNGs, `logs/`, `screenshots/`, `tests/test_scenarios.py`, and `reflection.md`) are complete, secret-scanned, and ready for user GitHub repository upload.
