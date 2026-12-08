# Learning Reflection – Lab 05: AutoGen Multi-Agent Customer Feedback System

### 1. Why did you select this application domain?
I chose a **Customer Feedback Analysis System** because raw customer reviews combine emotional tone, multiple unrelated defects (mobile crashes, billing double-charges, shipping damage, support friction), and noisy edge cases (empty text, promotional spam, short fragments) in a single unstructured string. A single monolithic prompt often blends sentiment labeling with vague recommendations or hallucinates issues not present in the review. Splitting the problem across three dedicated agents with schema and quote verification creates an auditable triage pipeline.

### 2. How did you design the three agent personas and their group chat workflow?
I implemented three distinct `AssistantAgent` roles in `agents.py`, each equipped with a bounded `BufferedChatCompletionContext(buffer_size=6)` and `tools=None` (preventing prompt-injection shell or code execution):
1. **`Sentiment_Analyst`:** Classifies overall polarity (`positive`, `neutral`, `negative`, `mixed`), emotion label, confidence (`0.0..1.0`), and a verbatim quote.
2. **`Complaint_Analyst`:** Extracts up to 10 structured complaints (`complaint_id`, `category`, `root_cause`, `severity 1..5`, `evidence_quote`), enforced by a substring check verifying every quote exists in the normalized input text.
3. **`Recommendation_Agent`:** Maps extracted complaints into prioritized `P1`/`P2`/`P3` actions with owner teams and emits `FINAL_SYNTHESIS_COMPLETE` only after synthesis.

For orchestration, I used **`autogen-agentchat` v0.7.5** with **`RoundRobinGroupChat`** as the primary orchestrator and benchmarked **`SelectorGroupChat`** alongside it.

### 3. How did you enforce termination conditions, error handling, and credential security?
- **Termination Guards:** Combined a custom `TextOnlyMentionTermination("FINAL_SYNTHESIS_COMPLETE", sources=["Recommendation_Agent"])` with `MaxMessageTermination(max_messages=12, include_agent_event=False)` and `TokenUsageTermination(max_total_token=12000)`.
- **Pre-Flight Input Validation (`validator.py`):** Blocks empty, whitespace-only, over-length (`> 5,000` chars), and repetitive spam strings before any LLM call occurs (`0 ms` API spend), while flagging short or non-English fragments (`< 10` chars or `< 50%` ASCII).
- **Rate-Limit & Outage Recovery:** Wrapped group chat execution in bounded exponential backoff retries (`max_retries=2`), switching automatically to the deterministic `LocalFallbackEngine` (`fallback.py`) when `NVIDIA_API_KEY` is missing or retries exhaust (`DEGRADED_FALLBACK`). If `max_messages` stops the conversation mid-round (Test 5), missing outputs are completed deterministically (`PARTIAL_SYNTHESIS`).
- **Secret Management:** Loaded `NVIDIA_API_KEY` exclusively from `.env` or Google Colab Secrets (`google.colab.userdata`), blocked `.env` and `OAI_CONFIG_LIST` in `.gitignore`, and applied `mask_secrets()` across all error messages and saved chat logs.

### 4. What real-world challenges did you encounter during implementation, and how did you resolve them?
- **Reasoning-Model Token Truncation & `ThoughtEvent` Premature Stop (`nemotron-3.5-lightning-30b-a3b`):** During early live runs, `nvidia/nemotron-3.5-lightning-30b-a3b` spent up to `1,500–2,000` tokens inside `ThoughtEvent` reasoning blocks before emitting JSON, causing `max_tokens` truncation (empty `TextMessage` responses) and `96 s` runtimes—and its internal `ThoughtEvent` literally quoted `FINAL_SYNTHESIS_COMPLETE` while thinking about the prompt, triggering `TextMentionTermination` prematurely. I resolved this in two steps:
  1. Built `TextOnlyMentionTermination` in `agents.py` so only `TextMessage` payloads from `Recommendation_Agent` can trigger termination (ignoring `ThoughtEvent`).
  2. Audited available NVIDIA NIM endpoints and switched the default Lab 05 model to `nvidia/nemotron-3.5-bolt-e4b`, reducing Test 1 latency from `96.5 s` (`13,428` tokens) to `3.46 s` (`3,458.25 ms`, `1,078` tokens) with zero schema failures.
- **`RoundRobinGroupChat` vs `SelectorGroupChat` Latency Overhead:** On the identical Test 1 input, `SelectorGroupChat` took `4,040.50 ms` (`1,081` tokens) compared to `3,458.25 ms` (`1,078` tokens) for `RoundRobinGroupChat` (and `~2x` slower on complex/reasoning models) due to internal LLM speaker-selection calls. This empirically validated choosing `RoundRobinGroupChat` for fixed-sequence pipelines to protect against `HTTP 429` limits.
- **Over-Inference on Incomplete Fragments (`"broken?"`):** In `test_4c_incomplete`, even though `evidence_quote` matched `"broken?"`, the LLM inferred `"Item arrived damaged or defective"` from a single word. In future iterations, `INCOMPLETE_OR_NON_ENGLISH` inputs should trigger a clarification request rather than full complaint categorization.
- **Partial Synthesis Status Tracking:** When `max_messages=3` stopped Test 5 before `Recommendation_Agent` spoke, filling the missing `RecommendationPlan` deterministically initially left the status as `COMPLETED`. Adding explicit `partial_completed` tracking in `orchestrator.py` fixed the status to `PARTIAL_SYNTHESIS` for transparent auditing.

### 5. What did you observe from testing all five scenarios?
- **Scenario 1 (Simple):** Clean 4-turn collaboration (`user -> Sentiment -> Complaint -> Recommendation`) terminated via `FINAL_SYNTHESIS_COMPLETE` in `3,458.25 ms` (`3.46 s`, `1,078` tokens).
- **Scenario 2 (Complex):** Correctly captured `mixed` sentiment and disaggregated 3 distinct issues (`Delivery/Damage` sev 4, `Billing` sev 5, `Support Quality` sev 3) into `P1/P2/P3` actions (`5,929.01 ms`, `1,525` tokens); offline `pytest` also verified ungrounded complaints are dropped.
- **Scenario 3 (Feedback & Refinement):** Offline `ReplayChatCompletionClient` verified that when `Recommendation_Agent` initially omits a `severity >= 4` complaint, `QualityComparator` triggers `Refinement cycle 1` and repairs action coverage.
- **Scenario 4 (Invalid / Incomplete):** Empty and spam inputs exited in `< 0.1 ms` (`REJECTED_INPUT`) with zero API calls, and short fragments completed safely with an explicit warning (`3,117.63 ms`, `1,035` tokens).
- **Scenario 5 (Termination & Recovery):** Stopping at `max_messages=3` produced `PARTIAL_SYNTHESIS` in `2,354.92 ms` (`671` tokens), and 3 simulated `HTTP 429` errors transitioned cleanly to `DEGRADED_FALLBACK` (`108.08 ms`).

### 6. How would you extend this system for production?
1. **Batch Aggregation & Trend Clustering:** Aggregate `ConsolidatedReport` outputs across 1,000+ reviews to rank recurring root causes by weekly complaint volume and average severity.
2. **Clarification Agent for Incomplete Inputs:** Route `INCOMPLETE_OR_NON_ENGLISH` items to a dedicated follow-up prompt generator instead of speculative categorization.
3. **FastAPI + Webhook Deployment:** Wrap `MultiAgentFeedbackOrchestrator` in an async FastAPI service (extending Lab 03) with a persistent queue and Prometheus token/latency metrics.
