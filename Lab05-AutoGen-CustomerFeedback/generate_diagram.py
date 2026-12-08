"""Generate high-resolution PNG diagrams for Lab 05 (architecture, sequence/refinement, and state lifecycle)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt


def _draw_box(ax, x, y, w, h, title, body, fc="#FFFFFF", ec="#334155", title_color="#0F172A", title_fs=10.5, body_fs=8.5):
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.12,rounding_size=0.15",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.8,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color)
    ax.text(x + w / 2, y + (h - 0.45) / 2, body, ha="center", va="center", fontsize=body_fs, color="#334155")


def _arrow(ax, x1, y1, x2, y2, label="", color="#334155", rad=0.0, ls="-", dy=0.16):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="->,head_width=0.32,head_length=0.32",
            color=color,
            lw=1.7,
            connectionstyle=f"arc3,rad={rad}",
            linestyle=ls,
        ),
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(
            mx,
            my + dy,
            label,
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=color,
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#F8FAFC", edgecolor="none"),
        )


def generate_architecture_diagram(output_path: Path | None = None) -> Path:
    """Render and save the Lab 05 multi-agent architecture diagram as a PNG image."""
    target = output_path or (Path(__file__).resolve().parent / "outputs" / "architecture_diagram.png")
    target.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(14, 8), dpi=180)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(7.0, 7.55, "Lab 05: AutoGen Multi-Agent Customer Feedback Analysis Architecture", ha="center", va="center", fontsize=15, fontweight="bold", color="#0F172A")
    ax.text(7.0, 7.18, "autogen-agentchat (RoundRobinGroupChat + SelectorGroupChat) | NVIDIA NIM + Deterministic Fallback", ha="center", va="center", fontsize=10, color="#475569")

    _draw_box(ax, 0.4, 5.1, 2.3, 1.4, "1. Raw Feedback", "Single / Batch Input\n(.env / Colab Secrets\nfor NVIDIA_API_KEY)", fc="#EFF6FF", ec="#2563EB", title_color="#1D4ED8")
    _draw_box(ax, 3.3, 5.1, 2.5, 1.4, "2. InputValidator", "Normalize UTF-8\nReject Empty / Spam\nFlag <10c / Non-English", fc="#FEF3C7", ec="#D97706", title_color="#B45309")

    gc_box = patches.FancyBboxPatch(
        (6.4, 3.3),
        7.1,
        3.45,
        boxstyle="round,pad=0.15,rounding_size=0.2",
        facecolor="#F1F5F9",
        edgecolor="#0F766E",
        linewidth=2.0,
        linestyle="--",
    )
    ax.add_patch(gc_box)
    ax.text(9.95, 6.52, "3. AutoGen RoundRobinGroupChat (max_round=10, token_budget=12000)", ha="center", va="center", fontsize=10, fontweight="bold", color="#0F766E")

    _draw_box(ax, 6.62, 4.75, 1.95, 1.35, "Sentiment_Analyst", "Polarity & Emotion\nConfidence Score\nVerbatim Quote", fc="#FFFFFF", ec="#0D9488", title_color="#0F766E")
    _draw_box(ax, 8.98, 4.75, 1.95, 1.35, "Complaint_Analyst", "Category & Severity\nRoot Cause (1..5)\nEvidence Check", fc="#FFFFFF", ec="#0D9488", title_color="#0F766E")
    _draw_box(ax, 11.34, 4.75, 1.95, 1.35, "Recommendation", "P1/P2/P3 Actions\nOwner Teams\nStop Token", fc="#FFFFFF", ec="#0D9488", title_color="#0F766E")

    _draw_box(ax, 7.35, 3.5, 5.1, 0.9, "QualityComparator & TerminationGuard", "Pydantic v2 Validation | Substring Quote Guard\n<= 2 Refinements | TextOnlyMention | MaxMessages", fc="#CCFBF1", ec="#0F766E", title_color="#115E59")

    _draw_box(ax, 0.4, 1.0, 2.6, 1.45, "Rejected Report", "Status: REJECTED_INPUT\nZero LLM Calls\nStructured Error Code", fc="#FEE2E2", ec="#DC2626", title_color="#991B1B")
    _draw_box(ax, 3.5, 1.0, 3.0, 1.45, "NVIDIA NIM + Fallback", "OpenAIChatCompletionClient\n2x Backoff (429/Timeout)\n-> LocalFallbackEngine", fc="#F3E8FF", ec="#7C3AED", title_color="#5B21B6")
    _draw_box(ax, 7.1, 1.0, 3.1, 1.45, "ConsolidatedReport", "outputs/*_report.json\noutputs/*_report.md\n100% Schema Valid", fc="#DCFCE7", ec="#16A34A", title_color="#166534")
    _draw_box(ax, 10.7, 1.0, 2.8, 1.45, "Masked ExecutionLog", "logs/*_chat_log.json\nlogs/*_chat_log.txt\nTokens, Latency, Errors", fc="#E2E8F0", ec="#475569", title_color="#1E293B")

    _arrow(ax, 2.7, 5.8, 3.3, 5.8, "Validate")
    _arrow(ax, 5.8, 5.8, 6.65, 5.45, "VALID")
    _arrow(ax, 4.55, 5.1, 1.7, 2.45, "INVALID_INPUT", color="#DC2626")
    _arrow(ax, 8.67, 5.42, 8.9, 5.42)
    _arrow(ax, 11.03, 5.42, 11.26, 5.42)
    _arrow(ax, 12.35, 4.75, 11.6, 4.4, color="#0F766E")
    _arrow(ax, 8.3, 4.4, 9.5, 4.75, "Refine <=2", color="#B45309", ls="--")
    _arrow(ax, 5.0, 2.45, 7.35, 3.9, "NIM / Fallback", color="#7C3AED", ls="--")
    _arrow(ax, 9.8, 3.5, 8.65, 2.45, "Synthesize", color="#16A34A")
    _arrow(ax, 10.6, 3.5, 12.1, 2.45, "Audit Trail", color="#475569")

    fig.tight_layout()
    fig.savefig(target, bbox_inches="tight")
    plt.close(fig)
    return target


def generate_sequence_diagram(output_path: Path | None = None) -> Path:
    """Render and save the multi-agent sequence & cybernetic refinement diagram."""
    target = output_path or (Path(__file__).resolve().parent / "outputs" / "sequence_and_refinement_diagram.png")
    target.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(14, 8.5), dpi=180)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.5)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(7.0, 8.12, "Multi-Agent GroupChat Sequence, Verification & Refinement Flow", ha="center", va="center", fontsize=14.5, fontweight="bold", color="#0F172A")
    ax.text(7.0, 7.78, "Message Exchange, Evidence Substring Guard, Bounded Refinement (<=2) & Circuit-Breaker Fallback", ha="center", va="center", fontsize=9.5, color="#475569")

    lanes = [
        (1.1, "User / Runner", "#EFF6FF", "#2563EB"),
        (3.4, "InputValidator", "#FEF3C7", "#D97706"),
        (5.7, "Sentiment_Analyst", "#ECFDF5", "#0D9488"),
        (8.1, "Complaint_Analyst", "#ECFDF5", "#0D9488"),
        (10.5, "Recommendation", "#ECFDF5", "#0D9488"),
        (12.8, "Comparator & Guard", "#F3E8FF", "#7C3AED"),
    ]
    for lx, title, fc, ec in lanes:
        box = patches.FancyBboxPatch((lx - 0.95, 6.95), 1.9, 0.52, boxstyle="round,pad=0.06,rounding_size=0.1", facecolor=fc, edgecolor=ec, lw=1.6)
        ax.add_patch(box)
        ax.text(lx, 7.21, title, ha="center", va="center", fontsize=9, fontweight="bold", color="#0F172A")
        ax.plot([lx, lx], [0.65, 6.95], linestyle=":", color="#94A3B8", lw=1.3)

    steps = [
        (6.45, 1.1, 3.4, "1. analyze_feedback(raw_text)", "#1D4ED8"),
        (5.90, 3.4, 1.1, "2a. INVALID_INPUT -> REJECTED_INPUT (0 tokens)", "#DC2626"),
        (5.40, 3.4, 5.7, "2b. VALID FeedbackItem -> RoundRobinGroupChat", "#0F766E"),
        (4.85, 5.7, 8.1, "3. SentimentResult JSON (strip <think>, Pydantic check)", "#0F766E"),
        (4.30, 8.1, 10.5, "4. ComplaintList JSON (verify_evidence substring check)", "#0F766E"),
        (3.75, 10.5, 12.8, "5. ActionItem Plan + FINAL_SYNTHESIS_COMPLETE", "#5B21B6"),
        (3.15, 12.8, 5.7, "6. Gap Detected (sev>=4 unmapped) -> Refine Cycle (<=2)", "#B45309"),
        (2.55, 12.8, 10.5, "7. HTTP 429 / Timeout (2x backoff) -> LocalFallbackEngine", "#7C3AED"),
        (1.95, 12.8, 1.1, "8. ConsolidatedReport (.json/.md) + Masked ExecutionLog", "#15803D"),
    ]
    for y, x1, x2, label, color in steps:
        ls = "--" if ("Refine" in label or "429" in label or "INVALID" in label) else "-"
        ax.annotate("", xy=(x2, y), xytext=(x1, y), arrowprops=dict(arrowstyle="->,head_width=0.28,head_length=0.28", color=color, lw=1.7, linestyle=ls))
        mx = (x1 + x2) / 2
        ax.text(mx, y + 0.17, label, ha="center", va="center", fontsize=8.3, fontweight="bold", color=color,
                bbox=dict(boxstyle="round,pad=0.14", facecolor="#F8FAFC", edgecolor="none"))

    # Footer legend
    ax.text(7.0, 0.95, "Solid lines = normal execution flow  |  Dashed lines = pre-flight rejection, bounded refinement, or circuit-breaker fallback", ha="center", va="center", fontsize=8.5, color="#475569")

    fig.tight_layout()
    fig.savefig(target, bbox_inches="tight")
    plt.close(fig)
    return target


def generate_state_lifecycle_diagram(output_path: Path | None = None) -> Path:
    """Render and save the session state lifecycle diagram."""
    target = output_path or (Path(__file__).resolve().parent / "outputs" / "state_lifecycle_diagram.png")
    target.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(13.5, 7.2), dpi=180)
    ax.set_xlim(0, 13.5)
    ax.set_ylim(-0.2, 6.8)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(6.75, 6.38, "Orchestration Session State Lifecycle & Termination Paths", ha="center", va="center", fontsize=14.5, fontweight="bold", color="#0F172A")
    ax.text(6.75, 6.02, "Every input terminates cleanly in a schema-valid ConsolidatedReport state", ha="center", va="center", fontsize=9.5, color="#475569")

    _draw_box(ax, 0.4, 3.6, 2.0, 1.1, "VALIDATING", "InputValidator\nNormalize & Check", fc="#FEF3C7", ec="#D97706", title_color="#B45309")
    _draw_box(ax, 0.4, 1.0, 2.2, 1.1, "REJECTED_INPUT", "Empty / Spam / Null\n0 LLM Tokens", fc="#FEE2E2", ec="#DC2626", title_color="#991B1B")

    _draw_box(ax, 3.6, 3.6, 2.4, 1.1, "ANALYZING", "RoundRobinGroupChat\n3 Agents + Quote Guard", fc="#EFF6FF", ec="#2563EB", title_color="#1D4ED8")
    _draw_box(ax, 3.6, 1.0, 2.4, 1.1, "REFINING", "Coverage Gap Found\nMax 2 Refinement Loops", fc="#FFEDD5", ec="#EA580C", title_color="#C2410C")

    _draw_box(ax, 7.2, 4.4, 2.5, 1.05, "DEGRADED_FALLBACK", "No Key or 429 Retries\nLocalFallbackEngine", fc="#F3E8FF", ec="#7C3AED", title_color="#5B21B6")
    _draw_box(ax, 7.2, 2.7, 2.5, 1.05, "PARTIAL_SYNTHESIS", "max_messages / Budget\nFill Missing Outputs", fc="#E0F2FE", ec="#0284C7", title_color="#0369A1")
    _draw_box(ax, 7.2, 1.0, 2.5, 1.05, "SYNTHESIZING", "TextOnlyMention Hit\nAll Schemas Valid", fc="#CCFBF1", ec="#0F766E", title_color="#115E59")

    _draw_box(ax, 10.7, 2.7, 2.3, 1.15, "COMPLETED", "Save .json / .md Reports\nSave Masked Logs", fc="#DCFCE7", ec="#16A34A", title_color="#166534")

    _arrow(ax, 1.4, 3.6, 1.4, 2.1, "empty/spam", color="#DC2626", dy=0.0)
    _arrow(ax, 2.4, 4.15, 3.6, 4.15, "VALID", color="#0F766E")
    _arrow(ax, 4.45, 3.6, 4.45, 2.1, "gap (r < 2)", color="#EA580C", dy=0.0)
    _arrow(ax, 5.2, 2.1, 5.2, 3.6, "revised", color="#2563EB", dy=0.0)

    _arrow(ax, 6.0, 4.4, 7.2, 4.9, "429 / no key", color="#7C3AED")
    _arrow(ax, 6.0, 4.0, 7.2, 3.22, "turn limit", color="#0284C7")
    _arrow(ax, 6.0, 3.65, 7.2, 1.55, "stop token", color="#0F766E")
    _arrow(ax, 6.0, 1.5, 7.2, 1.5, "aligned", color="#0F766E")

    _arrow(ax, 9.7, 4.9, 10.7, 3.55, "fallback ok", color="#16A34A")
    _arrow(ax, 9.7, 3.25, 10.7, 3.25, "filled", color="#16A34A")
    _arrow(ax, 9.7, 1.55, 10.7, 2.95, "exported", color="#16A34A")
    _arrow(ax, 1.5, 1.0, 11.85, 2.7, "rejection logged (0 LLM turns)", color="#DC2626", rad=0.28, dy=-1.05)

    fig.tight_layout()
    fig.savefig(target, bbox_inches="tight")
    plt.close(fig)
    return target


def generate_all_diagrams() -> list[Path]:
    """Generate all Lab 05 PNG diagrams."""
    return [
        generate_architecture_diagram(),
        generate_sequence_diagram(),
        generate_state_lifecycle_diagram(),
    ]


if __name__ == "__main__":
    for path in generate_all_diagrams():
        print(f"Saved diagram to {path}")
