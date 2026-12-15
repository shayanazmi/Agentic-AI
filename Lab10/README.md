# Lab 10: Systematic Prompt Engineering with Evaluation Rubrics

**Course:** BDA403-6N Agentic AI | **Class:** 6BDA | **Total Marks:** 10 | **Mode:** Individual  
**Scenario:** CampusBot Quiz Generator (`openai` SDK + `pandas` + `.env` API key)

---

## Folder Contents
- `lab10_prompts.py` — Generates 75 quizzes (`5 × 5 × 3`), runs automatic JSON/field checks, runs LLM-as-Judge on 25 Run-1 outputs, and plots `scores_chart.png`
- `prompts/v1.txt` … `prompts/v5.txt` — Five iterative prompt versions
- `results.csv` — All 75 raw outputs and automated pass/fail check columns
- `human_scores.csv` & `judge_scores.csv` — Rubric scores for the 25 Run-1 outputs
- `scores_chart.png` — Bar chart comparing Human vs LLM-Judge average scores across versions

---

## Task 1 — Test Set & Evaluation Rubric

### 5 Syllabus Topics
1. `CrewAI processes (sequential vs hierarchical)`
2. `Behavior trees (selectors, sequences, decorators)`
3. `Retrieval-Augmented Generation (RAG)`
4. `PEAS framework for intelligent agents`
5. `Reactive vs deliberative agents`

### 5-Criterion Rubric (1–5 Scale)
| Criterion | Score 1 | Score 3 | Score 5 |
| :--- | :--- | :--- | :--- |
| **Correctness** | Multiple factual errors or wrong answers | Mostly accurate with minor imprecision | All 5 questions and explanations 100% accurate |
| **Single Correct & Distractors** | Ambiguous, multiple right answers, or weak distractors | Correct option clear, some distractors weak | Exactly 1 unambiguous answer + 3 plausible distractors |
| **Clarity** | Confusing or grammatically broken | Understandable but wordy/awkward | Crisp, unambiguous academic phrasing |
| **Difficulty Match** | Missing labels or labels contradict complexity | Most labels roughly match complexity | Every label (`Easy`/`Medium`/`Hard`) matches demand |
| **Format** | Plain text/markdown (not valid JSON) | Valid JSON but missing fields or wrong count | Strict valid JSON, 5 questions, all required fields |

---

## Task 2 — Prompt Versions & Change Log

| Version | Technique Added | What Changed & Why | File |
| :--- | :--- | :--- | :--- |
| **v1** | Baseline (Zero-shot) | Single plain sentence asking for a 5-question MCQ | [`prompts/v1.txt`](prompts/v1.txt) |
| **v2** | + Role & Audience | Added university examiner persona for 6th-semester students + difficulty/explanation request | [`prompts/v2.txt`](prompts/v2.txt) |
| **v3** | + Constraints & JSON Schema | Enforced strict JSON-only output and exact field schema | [`prompts/v3.txt`](prompts/v3.txt) |
| **v4** | + Few-Shot Example | Added 1 complete sample question in the exact JSON schema | [`prompts/v4.txt`](prompts/v4.txt) |
| **v5** | + Self-Check Step | Added 5-point silent verification checklist before outputting JSON | [`prompts/v5.txt`](prompts/v5.txt) |

---

## Task 4 — Human vs LLM-Judge Comparison
- **Outputs differing by `> 1.0` point:** **10 / 25** (all 5 `v1` outputs with `abs_diff` 1.8–2.2, and all 5 `v2` outputs with `abs_diff` 1.2).
- **Example where the Judge was wrong:** On `v1` (`Behavior trees`), the model returned plain markdown text with no JSON, no explanations, and no difficulty labels—yet the LLM-as-Judge scored it `5.0 / 5.0` across every criterion, including `Format`. This demonstrates strong positivity/leniency bias in LLM judges when strict deterministic checks are absent.

---

## Task 5 — Results, Chart & Analysis

| Version | Auto-Check Pass Rate | Avg Human Score | Avg Judge Score | Consistency (3 Runs) |
| :--- | :---: | :---: | :---: | :---: |
| **v1** (Baseline) | `0.0%` (0/15) | `2.88` | `5.00` | `100.0%` |
| **v2** (+ Role & Audience) | `0.0%` (0/15) | `3.80` | `5.00` | `100.0%` |
| **v3** (+ JSON Schema) | `80.0%` (12/15) | `4.48` | `5.00` | `60.0%` |
| **v4** (+ Few-Shot) | `93.3%` (14/15) | `4.84` | `5.00` | `80.0%` |
| **v5** (+ Self-Check) | `100.0%` (15/15) | `5.00` | `5.00` | `100.0%` |

![Average Rubric Score per Version](scores_chart.png)

### Analysis (221 words)
Adding **clear constraints and an explicit JSON schema (`v3`)** produced the single largest jump in objective performance, raising the automated pass rate from **0.0%** (`v1`, `v2`) to **80.0%** and lifting the average human score from **3.80** to **4.48**. By contrast, **role and audience framing (`v2`)** gave **0.0%** improvement on automated structural checks because, without an explicit schema, the model still defaulted to human-readable markdown prose—even though human scores rose (`2.88 → 3.80`) thanks to better explanations and difficulty labels.

Two recurring failure modes appeared in `results.csv`: (1) **syntax/serialization errors**, such as `v3` (`CrewAI`, Runs 1 and 3) producing invalid JSON that failed `json.loads()`, and (2) **answer-option mismatches**, such as `v4` (`Behavior trees`, Run 1) where the JSON was valid and all fields were present, but the `"answer"` string did not match any entry in `"options"` verbatim. Adding the **few-shot example (`v4`)** reduced failures to 1/15 (`93.3%`), and the **self-check step (`v5`)** eliminated both failure modes completely.

I recommend **`v5` (`+ Self-Check`)** as the final production prompt: it achieved a **100.0%** auto-check pass rate, **5.00** average human score, and **100.0%** consistency across all three runs per topic, proving that explicit schema constraints paired with self-verification reliably prevents structural regressions at `temperature=0.7`.
