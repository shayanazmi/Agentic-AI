"""Lab 10: Systematic Prompt Engineering with Evaluation Rubrics.

Course: BDA403-6N Agentic AI | Class: 6BDA
Generates 75 MCQ quizzes (5 prompt versions x 5 topics x 3 runs), runs
automated structural JSON checks, evaluates 25 Run-1 outputs with an
LLM-as-Judge rubric, and plots version-by-version performance.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI, RateLimitError

load_dotenv()

BASE_DIR = Path(__file__).parent
PROMPTS_DIR = BASE_DIR / "prompts"
RESULTS_CSV = BASE_DIR / "results.csv"
JUDGE_CSV = BASE_DIR / "judge_scores.csv"
HUMAN_CSV = BASE_DIR / "human_scores.csv"
CHART_PATH = BASE_DIR / "scores_chart.png"

TOPICS = [
    "CrewAI processes (sequential vs hierarchical)",
    "Behavior trees (selectors, sequences, decorators)",
    "Retrieval-Augmented Generation (RAG)",
    "PEAS framework for intelligent agents",
    "Reactive vs deliberative agents",
]

VERSIONS = ["v1", "v2", "v3", "v4", "v5"]
RUNS_PER_TOPIC = 3

RUBRIC_TEXT = """
Evaluation Rubric (score each criterion 1 to 5):
1. Correctness:
   - 1: Multiple factual errors or nonsensical answers.
   - 3: Mostly accurate, with minor imprecision.
   - 5: All 5 questions and explanations are 100% factually accurate.
2. Single_Correct_And_Distractors:
   - 1: Ambiguous answers, multiple correct options, or trivial distractors.
   - 3: Correct answer is clear, though some distractors are weak.
   - 5: Exactly one unambiguously correct option and 3 plausible distractors per question.
3. Clarity:
   - 1: Confusing, wordy, or grammatically broken phrasing.
   - 3: Understandable but slightly awkward or verbose.
   - 5: Crisp, unambiguous academic phrasing suited for 6th-semester students.
4. Difficulty_Match:
   - 1: Missing difficulty labels or labels contradict question complexity.
   - 3: Most labels roughly match question complexity.
   - 5: Every difficulty label (Easy/Medium/Hard) accurately matches cognitive demand.
5. Format:
   - 1: Not valid JSON (e.g., plain text or markdown prose).
   - 3: Valid JSON (or fenced JSON) but missing required fields or wrong count.
   - 5: Strict valid JSON with no extra prose, 5 questions, 4 options, answer, explanation, difficulty.
""".strip()


def create_client() -> tuple[OpenAI, str, float]:
    """Return (OpenAI client, model_name, recommended_delay_s)."""
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        return (
            OpenAI(
                api_key=gemini_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            ),
            os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            10.0,
        )

    nvidia_key = os.getenv("NVIDIA_API_KEY")
    if nvidia_key:
        return (
            OpenAI(
                api_key=nvidia_key,
                base_url="https://integrate.api.nvidia.com/v1",
            ),
            os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"),
            0.0,
        )

    raise RuntimeError("Set GEMINI_API_KEY or NVIDIA_API_KEY in .env.")


def call_llm(
    client: OpenAI,
    model: str,
    prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    max_retries: int = 4,
) -> str:
    """Call chat completions with retry on 429 rate limits."""
    extra: dict[str, Any] = {}
    if "integrate.api.nvidia.com" in str(client.base_url):
        extra["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}

    for attempt in range(max_retries):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **extra,
            )
            return (resp.choices[0].message.content or "").strip()
        except RateLimitError:
            wait_s = 10 * (attempt + 1)
            print(f"[429 RateLimit] Sleeping {wait_s}s...")
            time.sleep(wait_s)
    return ""


# ---------------------------------------------------------------------------
# Task 3: Automatic Structural Checks
# ---------------------------------------------------------------------------


def check_quiz_output(raw_output: str) -> dict[str, Any]:
    """Automatically verify strict JSON, 5 questions, 4 options, matching answer, all fields."""
    text = raw_output.strip()
    valid_json = False
    data = None
    try:
        data = json.loads(text)
        valid_json = isinstance(data, dict)
    except json.JSONDecodeError:
        valid_json = False

    if not valid_json or not isinstance(data, dict):
        return {
            "valid_json": False,
            "has_5_questions": False,
            "has_4_options": False,
            "valid_answer": False,
            "all_fields_present": False,
            "auto_pass": False,
        }

    questions = data.get("questions")
    has_5 = isinstance(questions, list) and len(questions) == 5
    has_4_opts = False
    valid_ans = False
    all_fields = False

    if isinstance(questions, list) and len(questions) > 0:
        req_keys = {"question", "options", "answer", "explanation", "difficulty"}
        all_fields = all(isinstance(q, dict) and req_keys.issubset(q.keys()) for q in questions)
        has_4_opts = all(
            isinstance(q, dict) and isinstance(q.get("options"), list) and len(q["options"]) == 4
            for q in questions
        )
        valid_ans = all(
            isinstance(q, dict)
            and isinstance(q.get("options"), list)
            and q.get("answer") in q["options"]
            and len(set(q["options"])) == 4
            for q in questions
        )

    auto_pass = bool(valid_json and has_5 and has_4_opts and valid_ans and all_fields)
    return {
        "valid_json": valid_json,
        "has_5_questions": has_5,
        "has_4_options": has_4_opts,
        "valid_answer": valid_ans,
        "all_fields_present": all_fields,
        "auto_pass": auto_pass,
    }


def run_generations() -> pd.DataFrame:
    """Run all 5 versions x 5 topics x 3 runs = 75 generations and save results.csv."""
    client, model, delay = create_client()
    print(f"Generating 75 outputs using {model} (delay={delay}s)...")

    prompts = {v: (PROMPTS_DIR / f"{v}.txt").read_text(encoding="utf-8") for v in VERSIONS}
    jobs = [
        (v, topic, run_idx)
        for v in VERSIONS
        for topic in TOPICS
        for run_idx in range(1, RUNS_PER_TOPIC + 1)
    ]

    def _run_one(job: tuple[str, str, int]) -> dict[str, Any]:
        v, topic, run_idx = job
        prompt = prompts[v].format(topic=topic)
        raw = call_llm(client, model, prompt, temperature=0.7)
        if delay > 0:
            time.sleep(delay)
        checks = check_quiz_output(raw)
        return {"version": v, "topic": topic, "run": run_idx, "output": raw, **checks}

    rows: list[dict[str, Any]] = []
    workers = 1 if delay > 0 else 5
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_run_one, j): j for j in jobs}
        for i, fut in enumerate(as_completed(futures), 1):
            res = fut.result()
            rows.append(res)
            print(f"  [{i:02d}/75] {res['version']} | {res['topic'][:24]:24s} | run {res['run']} | pass={res['auto_pass']}")

    df = pd.DataFrame(rows).sort_values(["version", "topic", "run"]).reset_index(drop=True)
    df.to_csv(RESULTS_CSV, index=False)
    print(f"\nSaved {len(df)} rows -> {RESULTS_CSV}")
    return df


# ---------------------------------------------------------------------------
# Task 4: LLM-as-Judge Scoring (25 Run-1 Outputs)
# ---------------------------------------------------------------------------


def _extract_json_block(text: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE)
    return json.loads(cleaned)


def run_judge() -> pd.DataFrame:
    """Score the 25 Run-1 outputs using an LLM-as-Judge prompt."""
    df = pd.read_csv(RESULTS_CSV)
    run1 = df[df["run"] == 1].copy().reset_index(drop=True)
    client, model, delay = create_client()
    print(f"Running LLM-as-Judge on {len(run1)} outputs using {model}...")

    def _judge_one(row: pd.Series) -> dict[str, Any]:
        judge_prompt = f"""You are a strict academic evaluator. Score the following quiz output on topic "{row['topic']}" using the rubric below.
Return ONLY valid JSON with keys "scores" and "reasons" for the 5 criteria:
Correctness, Single_Correct_And_Distractors, Clarity, Difficulty_Match, Format.

{RUBRIC_TEXT}

Quiz output to evaluate:
\"\"\"
{row['output']}
\"\"\"

Required JSON format:
{{
  "scores": {{
    "Correctness": 1-5,
    "Single_Correct_And_Distractors": 1-5,
    "Clarity": 1-5,
    "Difficulty_Match": 1-5,
    "Format": 1-5
  }},
  "reasons": {{
    "Correctness": "...",
    "Single_Correct_And_Distractors": "...",
    "Clarity": "...",
    "Difficulty_Match": "...",
    "Format": "..."
  }}
}}"""
        raw = call_llm(client, model, judge_prompt, temperature=0.0, max_tokens=900)
        if delay > 0:
            time.sleep(delay)
        try:
            parsed = _extract_json_block(raw)
            scores = parsed.get("scores", {})
            reasons = parsed.get("reasons", {})
        except Exception:
            scores, reasons = {}, {}

        c1 = int(scores.get("Correctness", 3))
        c2 = int(scores.get("Single_Correct_And_Distractors", 3))
        c3 = int(scores.get("Clarity", 3))
        c4 = int(scores.get("Difficulty_Match", 3))
        c5 = int(scores.get("Format", 3))
        avg = round((c1 + c2 + c3 + c4 + c5) / 5.0, 2)
        return {
            "version": row["version"],
            "topic": row["topic"],
            "judge_correctness": c1,
            "judge_distractors": c2,
            "judge_clarity": c3,
            "judge_difficulty": c4,
            "judge_format": c5,
            "judge_avg": avg,
            "judge_reasons": json.dumps(reasons, ensure_ascii=False),
        }

    judge_rows = []
    workers = 1 if delay > 0 else 5
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_judge_one, row) for _, row in run1.iterrows()]
        for i, fut in enumerate(as_completed(futures), 1):
            r = fut.result()
            judge_rows.append(r)
            print(f"  [Judge {i:02d}/25] {r['version']} | {r['topic'][:24]:24s} | avg={r['judge_avg']}")

    jdf = pd.DataFrame(judge_rows).sort_values(["version", "topic"]).reset_index(drop=True)
    jdf.to_csv(JUDGE_CSV, index=False)
    print(f"Saved judge scores -> {JUDGE_CSV}")
    return jdf


# ---------------------------------------------------------------------------
# Task 5: Summary Table & Bar Chart
# ---------------------------------------------------------------------------


def build_summary_and_chart() -> None:
    """Combine results, human scores, and judge scores; print summary and plot chart."""
    df = pd.read_csv(RESULTS_CSV)
    jdf = pd.read_csv(JUDGE_CSV)
    hdf = pd.read_csv(HUMAN_CSV)

    # Auto-check pass rate & consistency across 3 runs per topic
    auto_rates = df.groupby("version")["auto_pass"].mean() * 100.0

    # Consistency = % of topics where all 3 runs had identical auto_pass outcome
    consistency_rows = (
        df.groupby(["version", "topic"])["auto_pass"]
        .nunique()
        .eq(1)
        .groupby("version")
        .mean()
        * 100.0
    )

    human_avgs = hdf.groupby("version")["human_avg"].mean()
    judge_avgs = jdf.groupby("version")["judge_avg"].mean()

    summary = pd.DataFrame({
        "Version": VERSIONS,
        "Auto_Pass_Pct": [round(auto_rates[v], 1) for v in VERSIONS],
        "Avg_Human_Score": [round(human_avgs[v], 2) for v in VERSIONS],
        "Avg_Judge_Score": [round(judge_avgs[v], 2) for v in VERSIONS],
        "Consistency_Pct": [round(consistency_rows[v], 1) for v in VERSIONS],
    })
    print("\n=== SUMMARY TABLE ===")
    print(summary.to_string(index=False))

    # Compare Human vs Judge (> 1.0 point difference)
    merged = hdf.merge(jdf, on=["version", "topic"])
    merged["abs_diff"] = (merged["human_avg"] - merged["judge_avg"]).abs().round(2)
    gt1 = merged[merged["abs_diff"] > 1.0]
    print(f"\nOutputs where |Human - Judge| > 1.0: {len(gt1)} / {len(merged)}")
    if not gt1.empty:
        print(gt1[["version", "topic", "human_avg", "judge_avg", "abs_diff"]].to_string(index=False))

    # Plot clean bar chart (Task 5)
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    })
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    x = range(len(VERSIONS))
    w = 0.28
    b1 = ax.bar([i - w / 2 for i in x], summary["Avg_Human_Score"], width=w, color="#2563EB", label="Avg Human Score (1–5)")
    b2 = ax.bar([i + w / 2 for i in x], summary["Avg_Judge_Score"], width=w, color="#059669", label="Avg LLM-Judge Score (1–5)")

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.08, f"{h:.2f}", ha="center", va="bottom", fontsize=8.5, color="#1E293B")

    ax.set_title("Lab 10: Prompt Engineering Versions — Human vs LLM-Judge Rubric Scores", fontsize=12.5, fontweight="bold", color="#0F172A", pad=12)
    ax.set_xlabel("Prompt Version", fontsize=11, color="#334155")
    ax.set_ylabel("Average Rubric Score (1–5)", fontsize=11, color="#334155")
    ax.set_xticks(list(x))
    ax.set_xticklabels(["v1\nBaseline", "v2\n+Role", "v3\n+JSON Schema", "v4\n+Few-Shot", "v5\n+Self-Check"])
    ax.set_ylim(0, 6.3)
    ax.legend(loc="upper left", ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")

    plt.tight_layout()
    fig.savefig(CHART_PATH, dpi=300)
    plt.close(fig)
    print(f"\nSaved bar chart -> {CHART_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lab 10: Prompt Engineering with Rubrics")
    parser.add_argument("--generate", action="store_true", help="Run 75 generations and save results.csv")
    parser.add_argument("--judge", action="store_true", help="Run LLM-as-Judge on 25 Run-1 outputs")
    parser.add_argument("--analyze", action="store_true", help="Print summary table and generate scores_chart.png")
    args = parser.parse_args()

    if args.generate:
        run_generations()
    if args.judge:
        run_judge()
    if args.analyze:
        build_summary_and_chart()
