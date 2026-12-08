"""Multi-agent GroupChat orchestrator, schema/evidence guards, refinement loop, and fallback."""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

from autogen_agentchat.messages import TextMessage
from autogen_core.models import ChatCompletionClient
from pydantic import ValidationError

from agents import build_round_robin_team, build_selector_team
from config import (
    DEFAULT_LOG_DIR,
    DEFAULT_OUTPUT_DIR,
    RuntimeSettings,
    create_nim_model_client,
    load_settings,
    mask_secrets,
)
from fallback import LocalFallbackEngine
from schemas import (
    ActionItem,
    ComplaintItem,
    ComplaintList,
    ConsolidatedReport,
    ExecutionLog,
    ExecutionMode,
    FeedbackItem,
    RecommendationPlan,
    ReportStatus,
    SentimentResult,
    TurnRecord,
)
from validator import validate_feedback_text

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.S | re.I)


def strip_reasoning_and_fences(raw_text: str) -> str:
    """Remove <think> reasoning tags (#6384) and markdown code fences before parsing."""
    cleaned = _THINK_BLOCK_RE.sub("", raw_text).strip()
    fence_match = _CODE_FENCE_RE.search(cleaned)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract and parse the first JSON object from an agent response string."""
    cleaned = strip_reasoning_and_fences(raw_text)
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(cleaned):
        if ch == "{":
            obj, _ = decoder.raw_decode(cleaned[idx:])
            if isinstance(obj, dict):
                return obj
    raise ValueError("No valid JSON object found in agent output.")


class QualityComparator:
    """Cybernetic comparator verifying grounding, alignment, and severe-complaint coverage."""

    @staticmethod
    def filter_grounded_complaints(
        complaints: list[ComplaintItem],
        source_text: str,
    ) -> tuple[list[ComplaintItem], list[str]]:
        """Drop ungrounded complaints whose evidence_quote is absent from source_text."""
        grounded: list[ComplaintItem] = []
        notes: list[str] = []
        for comp in complaints:
            if comp.verify_evidence(source_text):
                grounded.append(comp)
            else:
                notes.append(
                    f"Dropped ungrounded complaint {comp.complaint_id}: quote not found in source text."
                )
        return grounded, notes

    @staticmethod
    def detect_refinement_gaps(
        sentiment: SentimentResult | None,
        complaints: list[ComplaintItem],
        plan: RecommendationPlan | None,
    ) -> list[str]:
        """Identify coverage or alignment gaps requiring a bounded refinement cycle."""
        gaps: list[str] = []
        if sentiment is None or plan is None:
            gaps.append("Missing SentimentResult or RecommendationPlan output.")
            return gaps

        if complaints and sentiment.polarity == "positive":
            gaps.append("Sentiment polarity 'positive' conflicts with extracted complaints.")

        linked_ids = {action.linked_complaint_id for action in plan.actions}
        for comp in complaints:
            if comp.severity >= 4 and comp.complaint_id not in linked_ids:
                gaps.append(
                    f"Severe complaint {comp.complaint_id} (severity={comp.severity}) lacks a mapped action."
                )
            for action in plan.actions:
                if action.linked_complaint_id == comp.complaint_id and comp.severity >= 4 and action.priority == "P3":
                    gaps.append(
                        f"Action {action.action_id} has priority P3 for severe complaint {comp.complaint_id}."
                    )
        return gaps


class MultiAgentFeedbackOrchestrator:
    """Coordinates validation, AutoGen group chat, error recovery, and report persistence."""

    def __init__(
        self,
        settings: RuntimeSettings | None = None,
        fallback_engine: LocalFallbackEngine | None = None,
    ) -> None:
        self.settings = settings or load_settings(enable_ai=True)
        self.fallback = fallback_engine or LocalFallbackEngine()
        self.comparator = QualityComparator()

    async def analyze_feedback(
        self,
        raw_text: object,
        *,
        scenario_name: str = "ad_hoc",
        feedback_id: str | None = None,
        team_type: str = "round_robin",
        model_client: ChatCompletionClient | None = None,
        force_fallback: bool = False,
        simulate_rate_limit_failures: int = 0,
        max_round_override: int | None = None,
        max_messages_override: int | None = None,
        output_dir: Path | str = DEFAULT_OUTPUT_DIR,
        log_dir: Path | str = DEFAULT_LOG_DIR,
        save_artifacts: bool = True,
    ) -> tuple[ConsolidatedReport, ExecutionLog]:
        """Run end-to-end validation, multi-agent analysis, refinement, and export."""
        t0 = time.perf_counter()
        session_id = f"sess-{uuid.uuid4().hex[:8]}"
        item = validate_feedback_text(raw_text, feedback_id=feedback_id)

        # Pre-flight rejection for invalid/empty/spam input (FR-02)
        if item.validation_status == "INVALID_INPUT":
            total_ms = round((time.perf_counter() - t0) * 1000, 2)
            report = ConsolidatedReport(
                session_id=session_id,
                scenario_name=scenario_name,
                feedback=item,
                status="REJECTED_INPUT",
                execution_mode="rejected",
                termination_reason=f"PREFLIGHT_REJECTED:{item.error_code}",
                refinement_notes=[item.warning or "Rejected at pre-flight validation."],
            )
            exec_log = ExecutionLog(
                session_id=session_id,
                scenario_name=scenario_name,
                execution_mode="rejected",
                round_count=0,
                refinement_count=0,
                total_prompt_tokens=0,
                total_completion_tokens=0,
                total_tokens=0,
                total_latency_ms=total_ms,
                termination_reason=report.termination_reason,
                errors=[item.error_code or "ERR_INVALID_INPUT"],
                turns=[],
            )
            if save_artifacts:
                self._persist_artifacts(report, exec_log, Path(output_dir), Path(log_dir))
            return report, exec_log

        max_round = max_round_override or self.settings.max_round
        max_messages = max_messages_override or self.settings.max_messages
        refinement_notes: list[str] = []
        errors: list[str] = []
        turns: list[TurnRecord] = []
        refinement_count = 0
        termination_reason = "UNSET"

        # Determine whether to run AutoGen group chat or immediate fallback
        owns_client = False
        active_client = model_client
        if force_fallback or (active_client is None and not self.settings.has_live_api):
            execution_mode: ExecutionMode = "fallback"
            reason = "FORCED_FALLBACK" if force_fallback else "MISSING_NVIDIA_API_KEY"
            sentiment, complaints, plan, fb_turns = self._run_fallback_pipeline(item, reason)
            turns.extend(fb_turns)
            termination_reason = reason
            status: ReportStatus = "DEGRADED_FALLBACK"
        else:
            if active_client is None:
                active_client = create_nim_model_client(self.settings)
                owns_client = True

            execution_mode = (
                "replay_mock"
                if type(active_client).__name__ == "ReplayChatCompletionClient"
                else ("nim_selector" if team_type == "selector" else "nim_round_robin")
            )

            try:
                (
                    sentiment,
                    complaints,
                    plan,
                    turns,
                    refinement_count,
                    refinement_notes,
                    termination_reason,
                    errors,
                    fell_back,
                    partial_completed,
                ) = await self._run_autogen_with_recovery(
                    item=item,
                    client=active_client,
                    team_type=team_type,
                    max_round=max_round,
                    max_messages=max_messages,
                    simulate_rate_limit_failures=simulate_rate_limit_failures,
                )

                if fell_back:
                    execution_mode = "fallback"
                    status = "DEGRADED_FALLBACK"
                elif partial_completed or sentiment is None or plan is None:
                    # Partial synthesis guard if max_round / token_budget cut chat early
                    sentiment, complaints, plan = self._complete_partial_state(
                        item, sentiment, complaints, plan, refinement_notes
                    )
                    status = "PARTIAL_SYNTHESIS"
                else:
                    status = "COMPLETED"
            finally:
                if owns_client and active_client is not None:
                    try:
                        await active_client.close()
                    except Exception:
                        pass

        # Grounding verification on final complaints
        complaints, grounding_notes = self.comparator.filter_grounded_complaints(
            complaints, item.clean_text
        )
        refinement_notes.extend(grounding_notes)

        if item.validation_status == "INCOMPLETE_OR_NON_ENGLISH" and item.warning:
            refinement_notes.append(item.warning)

        total_prompt = sum(t.prompt_tokens for t in turns)
        total_completion = sum(t.completion_tokens for t in turns)
        total_ms = round((time.perf_counter() - t0) * 1000, 2)

        report = ConsolidatedReport(
            session_id=session_id,
            scenario_name=scenario_name,
            feedback=item,
            status=status,
            execution_mode=execution_mode,
            termination_reason=termination_reason,
            sentiment=sentiment,
            complaints=complaints,
            recommendations=plan,
            refinement_notes=refinement_notes,
        )
        exec_log = ExecutionLog(
            session_id=session_id,
            scenario_name=scenario_name,
            execution_mode=execution_mode,
            round_count=len(turns),
            refinement_count=refinement_count,
            total_prompt_tokens=total_prompt,
            total_completion_tokens=total_completion,
            total_tokens=total_prompt + total_completion,
            total_latency_ms=total_ms,
            termination_reason=termination_reason,
            errors=[mask_secrets(e, self.settings.api_key) for e in errors],
            turns=turns,
        )

        if save_artifacts:
            self._persist_artifacts(report, exec_log, Path(output_dir), Path(log_dir))
        return report, exec_log

    async def _run_autogen_with_recovery(
        self,
        *,
        item: FeedbackItem,
        client: ChatCompletionClient,
        team_type: str,
        max_round: int,
        max_messages: int,
        simulate_rate_limit_failures: int,
    ) -> tuple[
        SentimentResult | None,
        list[ComplaintItem],
        RecommendationPlan | None,
        list[TurnRecord],
        int,
        list[str],
        str,
        list[str],
        bool,
        bool,
    ]:
        """Execute AutoGen group chat with bounded 429 retries, refinement, and fallback."""
        errors: list[str] = []
        refinement_notes: list[str] = []
        turns: list[TurnRecord] = []
        sentiment: SentimentResult | None = None
        complaints: list[ComplaintItem] = []
        plan: RecommendationPlan | None = None
        termination_reason = "COMPLETED"
        refinement_count = 0

        task_prompt = (
            f"Analyze customer feedback ID={item.feedback_id} "
            f"(validation_status={item.validation_status}).\n"
            f"Customer Feedback:\n\"\"\"{item.clean_text}\"\"\"\n\n"
            "Collaborate in sequence: Sentiment_Analyst -> Complaint_Analyst -> Recommendation_Agent."
        )

        # Retry loop for HTTP 429 / timeouts (NFR-03)
        result = None
        remaining_sim_429 = simulate_rate_limit_failures
        for attempt in range(self.settings.max_retries + 1):
            try:
                if remaining_sim_429 > 0:
                    remaining_sim_429 -= 1
                    raise RuntimeError("Simulated HTTP 429 Too Many Requests from NVIDIA NIM")

                team = (
                    build_selector_team(
                        client,
                        max_messages=max_messages,
                        max_turns=max_round,
                        token_budget=self.settings.token_budget,
                    )
                    if team_type == "selector"
                    else build_round_robin_team(
                        client,
                        max_messages=max_messages,
                        max_turns=max_round,
                        token_budget=self.settings.token_budget,
                    )
                )
                result = await asyncio.wait_for(
                    team.run(task=task_prompt),
                    timeout=self.settings.turn_timeout_sec * max(1, min(max_round, 4)),
                )
                break
            except Exception as exc:
                safe_err = mask_secrets(f"Attempt {attempt + 1} failed: {exc}", self.settings.api_key)
                errors.append(safe_err)
                if attempt < self.settings.max_retries:
                    backoff = 0.05 if remaining_sim_429 >= 0 and simulate_rate_limit_failures > 0 else float(2**attempt)
                    await asyncio.sleep(backoff)
                else:
                    s_fb, c_fb, p_fb, fb_turns = self._run_fallback_pipeline(
                        item, "API_RETRIES_EXHAUSTED"
                    )
                    return (
                        s_fb,
                        c_fb,
                        p_fb,
                        fb_turns,
                        0,
                        ["Switched to LocalFallbackEngine after bounded API retries exhausted."],
                        "API_RETRIES_EXHAUSTED_FALLBACK",
                        errors,
                        True,
                        False,
                    )

        if result is not None:
            termination_reason = str(getattr(result, "stop_reason", "STOPPED"))
            sentiment, complaints, plan, turns, parse_notes = self._parse_team_messages(
                result.messages, item.clean_text
            )
            refinement_notes.extend(parse_notes)

        # Cybernetic refinement loop if outputs have gaps and budget/turns permit (FR-07)
        gaps = self.comparator.detect_refinement_gaps(sentiment, complaints, plan)
        while gaps and refinement_count < self.settings.max_refinements and len(turns) < max_messages:
            refinement_count += 1
            refinement_notes.append(f"Refinement cycle {refinement_count} triggered: {'; '.join(gaps)}")
            if type(client).__name__ == "ReplayChatCompletionClient":
                # Replay client may already contain scripted refinement turns if provided;
                # attempt one more short team run only if remaining scripted responses exist.
                try:
                    refine_team = build_round_robin_team(
                        client,
                        max_messages=4,
                        max_turns=3,
                        token_budget=self.settings.token_budget,
                    )
                    refine_prompt = (
                        f"Refinement {refinement_count}: fix these gaps for feedback "
                        f"'{item.clean_text}': {'; '.join(gaps)}. "
                        f"Current complaints={json.dumps([c.model_dump() for c in complaints])}."
                    )
                    refine_res = await refine_team.run(task=refine_prompt)
                    s2, c2, p2, t2, n2 = self._parse_team_messages(
                        refine_res.messages, item.clean_text, start_index=len(turns) + 1
                    )
                    sentiment = s2 or sentiment
                    complaints = c2 or complaints
                    plan = p2 or plan
                    turns.extend(t2)
                    refinement_notes.extend(n2)
                    termination_reason = str(getattr(refine_res, "stop_reason", termination_reason))
                except Exception as exc:
                    refinement_notes.append(
                        f"Replay refinement ended ({mask_secrets(str(exc), self.settings.api_key)}); "
                        "applying deterministic repair."
                    )
                    plan = self.fallback.generate_actions(
                        complaints, sentiment or self.fallback.analyze_sentiment(item)
                    )
                    break
            else:
                try:
                    refine_team = build_round_robin_team(
                        client,
                        max_messages=4,
                        max_turns=3,
                        token_budget=self.settings.token_budget,
                    )
                    refine_prompt = (
                        f"Refinement {refinement_count} required. Gaps found: {'; '.join(gaps)}. "
                        f"Original feedback: \"{item.clean_text}\". "
                        f"Extracted complaints: {json.dumps([c.model_dump() for c in complaints])}. "
                        "Produce corrected JSON outputs and cover every severe complaint."
                    )
                    refine_res = await asyncio.wait_for(
                        refine_team.run(task=refine_prompt),
                        timeout=self.settings.turn_timeout_sec * 2,
                    )
                    s2, c2, p2, t2, n2 = self._parse_team_messages(
                        refine_res.messages, item.clean_text, start_index=len(turns) + 1
                    )
                    sentiment = s2 or sentiment
                    complaints = c2 or complaints
                    plan = p2 or plan
                    turns.extend(t2)
                    refinement_notes.extend(n2)
                    termination_reason = str(getattr(refine_res, "stop_reason", termination_reason))
                except Exception as exc:
                    errors.append(mask_secrets(f"Refinement failed: {exc}", self.settings.api_key))
                    plan = self.fallback.generate_actions(
                        complaints, sentiment or self.fallback.analyze_sentiment(item)
                    )
                    break
            gaps = self.comparator.detect_refinement_gaps(sentiment, complaints, plan)

        # Final deterministic safety net if refinement/turn budget ran out with remaining gaps
        partial_completed = False
        if gaps and sentiment is not None and complaints:
            if plan is None:
                partial_completed = True
            plan = self.fallback.generate_actions(complaints, sentiment)
            refinement_notes.append("Applied deterministic action alignment after max turns or refinements.")

        return (
            sentiment,
            complaints,
            plan,
            turns,
            refinement_count,
            refinement_notes,
            termination_reason,
            errors,
            False,
            partial_completed,
        )

    def _parse_team_messages(
        self,
        messages: list[Any],
        source_text: str,
        start_index: int = 1,
    ) -> tuple[
        SentimentResult | None,
        list[ComplaintItem],
        RecommendationPlan | None,
        list[TurnRecord],
        list[str],
    ]:
        """Parse TextMessage payloads into typed Pydantic models and TurnRecords."""
        sentiment: SentimentResult | None = None
        complaints: list[ComplaintItem] = []
        plan: RecommendationPlan | None = None
        turns: list[TurnRecord] = []
        notes: list[str] = []

        idx = start_index
        for msg in messages:
            source = str(getattr(msg, "source", "unknown"))
            msg_type = type(msg).__name__
            raw_content = str(getattr(msg, "content", ""))
            masked_content = mask_secrets(raw_content, self.settings.api_key)

            usage = getattr(msg, "models_usage", None)
            p_tok = int(getattr(usage, "prompt_tokens", 0) or 0)
            c_tok = int(getattr(usage, "completion_tokens", 0) or 0)

            schema_valid = True
            error_code: str | None = None

            if isinstance(msg, TextMessage) and source in {
                "Sentiment_Analyst",
                "Complaint_Analyst",
                "Recommendation_Agent",
            }:
                try:
                    payload = extract_json_object(raw_content)
                    if source == "Sentiment_Analyst":
                        sentiment = SentimentResult.model_validate(payload)
                    elif source == "Complaint_Analyst":
                        parsed = ComplaintList.model_validate(payload)
                        grounded, g_notes = self.comparator.filter_grounded_complaints(
                            parsed.complaints, source_text
                        )
                        complaints = grounded
                        notes.extend(g_notes)
                    elif source == "Recommendation_Agent":
                        plan = RecommendationPlan.model_validate(payload)
                except (ValueError, ValidationError) as exc:
                    schema_valid = False
                    error_code = "SCHEMA_ERROR"
                    notes.append(f"{source} schema validation failed: {exc}")

            turns.append(
                TurnRecord(
                    turn_index=idx,
                    agent_name=source,
                    message_type=msg_type,
                    content=masked_content,
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    schema_valid=schema_valid,
                    error_code=error_code,
                )
            )
            idx += 1

        return sentiment, complaints, plan, turns, notes

    def _complete_partial_state(
        self,
        item: FeedbackItem,
        sentiment: SentimentResult | None,
        complaints: list[ComplaintItem],
        plan: RecommendationPlan | None,
        notes: list[str],
    ) -> tuple[SentimentResult, list[ComplaintItem], RecommendationPlan]:
        """Fill missing outputs deterministically if max_round terminated early."""
        if sentiment is None:
            sentiment = self.fallback.analyze_sentiment(item)
            notes.append("Filled missing SentimentResult via LocalFallbackEngine.")
        if not complaints and sentiment.polarity in {"negative", "mixed"}:
            complaints = self.fallback.extract_complaints(item)
            if complaints:
                notes.append("Filled missing ComplaintList via LocalFallbackEngine.")
        if plan is None:
            plan = self.fallback.generate_actions(complaints, sentiment)
            notes.append("Filled missing RecommendationPlan via LocalFallbackEngine.")
        return sentiment, complaints, plan

    def _run_fallback_pipeline(
        self,
        item: FeedbackItem,
        reason: str,
    ) -> tuple[SentimentResult, list[ComplaintItem], RecommendationPlan, list[TurnRecord]]:
        """Execute deterministic 3-step fallback producing valid schema outputs."""
        sentiment = self.fallback.analyze_sentiment(item)
        complaints = self.fallback.extract_complaints(item)
        plan = self.fallback.generate_actions(complaints, sentiment)

        turns = [
            TurnRecord(
                turn_index=1,
                agent_name="Sentiment_Analyst (Fallback)",
                message_type="FallbackTurn",
                content=sentiment.model_dump_json(),
            ),
            TurnRecord(
                turn_index=2,
                agent_name="Complaint_Analyst (Fallback)",
                message_type="FallbackTurn",
                content=json.dumps({"complaints": [c.model_dump() for c in complaints]}),
            ),
            TurnRecord(
                turn_index=3,
                agent_name="Recommendation_Agent (Fallback)",
                message_type="FallbackTurn",
                content=plan.model_dump_json() + f"\n# reason={reason}",
            ),
        ]
        return sentiment, complaints, plan, turns

    def _persist_artifacts(
        self,
        report: ConsolidatedReport,
        exec_log: ExecutionLog,
        output_dir: Path,
        log_dir: Path,
    ) -> None:
        """Write ConsolidatedReport (.json + .md) and masked ExecutionLog (.json + .txt)."""
        output_dir.mkdir(parents=True, exist_ok=True)
        log_dir.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", report.scenario_name).strip("_") or report.session_id

        report_json_path = output_dir / f"{slug}_report.json"
        report_md_path = output_dir / f"{slug}_report.md"
        log_json_path = log_dir / f"{slug}_chat_log.json"
        log_txt_path = log_dir / f"{slug}_chat_log.txt"

        report.saved_files = {
            "report_json": str(report_json_path),
            "report_md": str(report_md_path),
            "log_json": str(log_json_path),
            "log_txt": str(log_txt_path),
        }

        report_json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        report_md_path.write_text(self.render_markdown_report(report, exec_log), encoding="utf-8")
        log_json_path.write_text(exec_log.model_dump_json(indent=2), encoding="utf-8")
        log_txt_path.write_text(self.render_text_log(exec_log), encoding="utf-8")

    @staticmethod
    def render_markdown_report(report: ConsolidatedReport, exec_log: ExecutionLog) -> str:
        """Render human-readable Markdown summary for a completed run."""
        lines = [
            f"# Customer Feedback Report — {report.scenario_name}",
            "",
            f"- **Session ID:** `{report.session_id}`",
            f"- **Status:** `{report.status}` | **Mode:** `{report.execution_mode}`",
            f"- **Termination Reason:** `{report.termination_reason}`",
            f"- **Turns:** `{exec_log.round_count}` | **Refinements:** `{exec_log.refinement_count}` | **Tokens:** `{exec_log.total_tokens}` | **Latency:** `{exec_log.total_latency_ms} ms`",
            f"- **Input Validation:** `{report.feedback.validation_status}` ({report.feedback.error_code or 'OK'})",
            "",
            "## Source Feedback",
            f"> {report.feedback.clean_text or '[EMPTY]'}",
            "",
        ]
        if report.sentiment:
            lines.extend(
                [
                    "## 1. Sentiment Analysis (`Sentiment_Analyst`)",
                    f"- **Polarity:** `{report.sentiment.polarity}` | **Emotion:** `{report.sentiment.emotion}` | **Confidence:** `{report.sentiment.confidence}`",
                    f"- **Evidence Quote:** \"{report.sentiment.evidence_quote}\"",
                    "",
                ]
            )
        lines.append("## 2. Extracted Complaints (`Complaint_Analyst`)")
        if report.complaints:
            for c in report.complaints:
                lines.append(
                    f"- **{c.complaint_id}** [{c.category}, Severity {c.severity}/5]: {c.root_cause} (Quote: \"{c.evidence_quote}\")"
                )
        else:
            lines.append("- None.")
        lines.append("")

        if report.recommendations:
            lines.extend(
                [
                    "## 3. Prioritized Recommendations (`Recommendation_Agent`)",
                    f"**Executive Summary:** {report.recommendations.summary}",
                    "",
                ]
            )
            for a in report.recommendations.actions:
                lines.append(
                    f"- **{a.action_id} [{a.priority}]** (Complaint `{a.linked_complaint_id}`, Owner: {a.owner_team}): {a.action_text} — *{a.rationale}*"
                )
            lines.append("")

        if report.refinement_notes:
            lines.append("## Refinement & Guard Notes")
            for note in report.refinement_notes:
                lines.append(f"- {note}")
            lines.append("")
        return "\n".join(lines)

    @staticmethod
    def render_text_log(exec_log: ExecutionLog) -> str:
        """Render clean chronological transcript of agent interactions."""
        lines = [
            f"=== GroupChat Transcript: {exec_log.scenario_name} ({exec_log.session_id}) ===",
            f"Mode: {exec_log.execution_mode} | Termination: {exec_log.termination_reason} | "
            f"Turns: {exec_log.round_count} | Refinements: {exec_log.refinement_count} | "
            f"Tokens: {exec_log.total_tokens} | Latency: {exec_log.total_latency_ms} ms",
            "",
        ]
        for turn in exec_log.turns:
            lines.append(
                f"[Turn {turn.turn_index}] {turn.agent_name} ({turn.message_type}, "
                f"schema_valid={turn.schema_valid}, tokens={turn.prompt_tokens}+{turn.completion_tokens}):"
            )
            lines.append(turn.content)
            lines.append("-" * 60)
        if exec_log.errors:
            lines.append("Errors:")
            for err in exec_log.errors:
                lines.append(f"  - {err}")
        return "\n".join(lines)
