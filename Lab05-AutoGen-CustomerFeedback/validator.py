"""Pre-flight input sanitization and validation rules (FR-01, FR-02, FR-03)."""

from __future__ import annotations

import re
import uuid
from collections import Counter

from schemas import FeedbackItem

MIN_CHAR_LENGTH = 10
MAX_CHAR_LENGTH = 5000
MAX_BATCH_SIZE = 50
SPAM_REPEAT_RATIO = 0.70
MIN_ASCII_RATIO = 0.50

_SPAM_URL_RE = re.compile(r"(https?://\S+){2,}|(buy\s+cheap|free\s+followers|click\s+here\s+now)", re.I)


def normalize_text(raw_text: str) -> str:
    """Trim outer whitespace and collapse internal spacing runs."""
    return " ".join(raw_text.strip().split())


def compute_ascii_alpha_ratio(text: str) -> float:
    """Compute share of non-space characters that are ASCII letters, digits, or standard punctuation."""
    chars = [ch for ch in text if not ch.isspace()]
    if not chars:
        return 0.0
    ascii_chars = sum(1 for ch in chars if 32 <= ord(ch) <= 126)
    return round(ascii_chars / len(chars), 4)


def _is_repetitive_spam(text: str) -> bool:
    """Detect repeated-token spam or promo link bursts."""
    if _SPAM_URL_RE.search(text):
        return True
    tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())
    if len(tokens) >= 4:
        most_common_count = Counter(tokens).most_common(1)[0][1]
        if (most_common_count / len(tokens)) > SPAM_REPEAT_RATIO:
            return True
    # Detect single character flooding such as "!!!!!!!!!!"
    stripped = text.replace(" ", "")
    if len(stripped) >= 6 and len(set(stripped)) <= 2:
        return True
    return False


def validate_feedback_text(raw_text: object, feedback_id: str | None = None) -> FeedbackItem:
    """Validate and sanitize a single raw customer feedback string."""
    fid = feedback_id or f"fb-{uuid.uuid4().hex[:8]}"

    if raw_text is None or not isinstance(raw_text, str):
        return FeedbackItem(
            feedback_id=fid,
            raw_text="" if raw_text is None else str(raw_text),
            clean_text="",
            char_count=0,
            ascii_ratio=0.0,
            validation_status="INVALID_INPUT",
            error_code="ERR_INVALID_TYPE_OR_NULL",
            warning="Input must be a non-empty string.",
        )

    clean = normalize_text(raw_text)
    char_count = len(clean)
    ascii_ratio = compute_ascii_alpha_ratio(clean)

    if char_count == 0:
        return FeedbackItem(
            feedback_id=fid,
            raw_text=raw_text,
            clean_text=clean,
            char_count=0,
            ascii_ratio=0.0,
            validation_status="INVALID_INPUT",
            error_code="ERR_EMPTY_INPUT",
            warning="Feedback text is empty or whitespace-only.",
        )

    if char_count > MAX_CHAR_LENGTH:
        return FeedbackItem(
            feedback_id=fid,
            raw_text=raw_text[:200] + "...",
            clean_text=clean[:MAX_CHAR_LENGTH],
            char_count=char_count,
            ascii_ratio=ascii_ratio,
            validation_status="INVALID_INPUT",
            error_code="ERR_MAX_LENGTH_EXCEEDED",
            warning=f"Input exceeds maximum length of {MAX_CHAR_LENGTH} characters.",
        )

    if _is_repetitive_spam(clean):
        return FeedbackItem(
            feedback_id=fid,
            raw_text=raw_text,
            clean_text=clean,
            char_count=char_count,
            ascii_ratio=ascii_ratio,
            validation_status="INVALID_INPUT",
            error_code="ERR_SPAM_INPUT",
            warning="Input flagged as repetitive or promotional spam.",
        )

    if char_count < MIN_CHAR_LENGTH or ascii_ratio < MIN_ASCII_RATIO:
        return FeedbackItem(
            feedback_id=fid,
            raw_text=raw_text,
            clean_text=clean,
            char_count=char_count,
            ascii_ratio=ascii_ratio,
            validation_status="INCOMPLETE_OR_NON_ENGLISH",
            error_code="WARN_INCOMPLETE_OR_NON_ENGLISH",
            warning="Input is too short (< 10 chars) or non-English (< 50% ASCII).",
        )

    return FeedbackItem(
        feedback_id=fid,
        raw_text=raw_text,
        clean_text=clean,
        char_count=char_count,
        ascii_ratio=ascii_ratio,
        validation_status="VALID",
    )


def validate_batch(items: list[object]) -> list[FeedbackItem]:
    """Validate a batch of 1..50 feedback items."""
    if not items or len(items) > MAX_BATCH_SIZE:
        raise ValueError(f"Batch must contain between 1 and {MAX_BATCH_SIZE} items.")
    results: list[FeedbackItem] = []
    for idx, item in enumerate(items, 1):
        if isinstance(item, dict):
            fid = str(item.get("feedback_id") or f"fb-{idx:03d}")
            text = item.get("text", "")
            results.append(validate_feedback_text(text, feedback_id=fid))
        else:
            results.append(validate_feedback_text(item, feedback_id=f"fb-{idx:03d}"))
    return results
