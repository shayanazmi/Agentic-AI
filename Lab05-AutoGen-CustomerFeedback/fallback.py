"""Deterministic LocalFallbackEngine for offline, rate-limited, or repaired runs (NFR-06)."""

from __future__ import annotations

import re

from schemas import ActionItem, ComplaintItem, FeedbackItem, RecommendationPlan, SentimentResult

_POSITIVE_WORDS = {
    "great",
    "good",
    "love",
    "loved",
    "fast",
    "helpful",
    "clean",
    "intuitive",
    "smooth",
    "excellent",
    "amazing",
    "nice",
}
_NEGATIVE_WORDS = {
    "crash",
    "crashed",
    "crashes",
    "broken",
    "bug",
    "error",
    "slow",
    "delayed",
    "late",
    "damaged",
    "rude",
    "charged",
    "overcharged",
    "refund",
    "failed",
    "terrible",
    "worst",
    "awful",
    "freeze",
    "unresponsive",
    "missing",
}

_COMPLAINT_RULES: tuple[tuple[str, tuple[str, ...], int, str, str], ...] = (
    (
        "App Reliability / Crash",
        ("crash", "crashed", "crashes", "freeze", "bug", "error", "failed"),
        5,
        "Mobile Engineering",
        "Investigate crash logs and patch failing execution path.",
    ),
    (
        "Billing / Payment",
        ("charged", "overcharged", "billing", "refund", "payment", "checkout", "invoice"),
        5,
        "Payments & Billing",
        "Audit checkout payment state and issue automated duplicate-charge refunds.",
    ),
    (
        "Delivery / Fulfillment",
        ("delayed", "late", "shipping", "delivery", "damaged", "missing", "package"),
        4,
        "Logistics & Fulfillment",
        "Review carrier packaging standards and add automated delay alerts.",
    ),
    (
        "Customer Support",
        ("rude", "unhelpful", "ignored", "support", "agent", "ticket"),
        3,
        "Customer Support Operations",
        "Coach support staff on escalation etiquette and enforce SLA response checks.",
    ),
    (
        "Performance / Latency",
        ("slow", "lag", "unresponsive", "timeout", "loading"),
        3,
        "Platform Performance",
        "Profile slow endpoints and reduce client blocking operations.",
    ),
)


def _split_clauses(text: str) -> list[str]:
    """Split text into sentence or clause fragments for exact evidence quotes."""
    parts = [p.strip() for p in re.split(r"[.!?;]+|\bbut\b|\bhowever\b", text, flags=re.I) if p.strip()]
    return parts or [text.strip()]


class LocalFallbackEngine:
    """Zero-network deterministic analyzer producing byte-identical JSON outputs."""

    def analyze_sentiment(self, item: FeedbackItem) -> SentimentResult:
        text = item.clean_text
        tokens = re.findall(r"[a-zA-Z]+", text.lower())
        pos_hits = [t for t in tokens if t in _POSITIVE_WORDS]
        neg_hits = [t for t in tokens if t in _NEGATIVE_WORDS]

        if pos_hits and neg_hits:
            polarity = "mixed"
            emotion = "frustrated_but_appreciative"
            confidence = 0.82
        elif neg_hits:
            polarity = "negative"
            emotion = "frustrated"
            confidence = min(0.95, 0.72 + 0.05 * len(neg_hits))
        elif pos_hits:
            polarity = "positive"
            emotion = "satisfied"
            confidence = min(0.95, 0.72 + 0.05 * len(pos_hits))
        else:
            polarity = "neutral"
            emotion = "neutral"
            confidence = 0.60

        clauses = _split_clauses(text)
        quote = clauses[0][:240]
        return SentimentResult(
            polarity=polarity,
            emotion=emotion,
            confidence=round(confidence, 2),
            evidence_quote=quote,
        )

    def extract_complaints(self, item: FeedbackItem) -> list[ComplaintItem]:
        clauses = _split_clauses(item.clean_text)
        complaints: list[ComplaintItem] = []
        seen_categories: set[str] = set()

        for clause in clauses:
            lower_clause = clause.lower()
            for category, keywords, severity, _team, _action in _COMPLAINT_RULES:
                if category in seen_categories:
                    continue
                matched = [kw for kw in keywords if re.search(rf"\b{re.escape(kw)}\b", lower_clause)]
                if matched:
                    seen_categories.add(category)
                    complaints.append(
                        ComplaintItem(
                            complaint_id=f"C{len(complaints) + 1}",
                            category=category,
                            root_cause=f"Customer reported issue matching keywords: {', '.join(matched)}.",
                            severity=severity,
                            evidence_quote=clause[:240],
                        )
                    )
                    if len(complaints) >= 10:
                        return complaints
        return complaints

    def generate_actions(self, complaints: list[ComplaintItem], sentiment: SentimentResult) -> RecommendationPlan:
        if not complaints:
            return RecommendationPlan(
                actions=[
                    ActionItem(
                        action_id="A1",
                        linked_complaint_id="general_improvement",
                        priority="P3",
                        owner_team="Product Experience",
                        action_text="Archive positive or neutral feedback for product trend tracking.",
                        rationale=f"No explicit defects found (polarity={sentiment.polarity}).",
                    )
                ],
                summary="No critical complaints identified; monitor feedback trends.",
            )

        sorted_complaints = sorted(complaints, key=lambda c: c.severity, reverse=True)[:5]
        actions: list[ActionItem] = []
        rule_lookup = {cat: (team, act) for cat, _kw, _sev, team, act in _COMPLAINT_RULES}

        for idx, comp in enumerate(sorted_complaints, 1):
            priority = "P1" if comp.severity >= 4 else ("P2" if comp.severity == 3 else "P3")
            label = comp.category.lower()
            fallback_msg = (
                f"Investigate and resolve {label}."
                if label.endswith("issue")
                else f"Investigate and resolve {label} issue."
            )
            owner_team, default_action = rule_lookup.get(
                comp.category,
                ("Product Operations", fallback_msg),
            )
            actions.append(
                ActionItem(
                    action_id=f"A{idx}",
                    linked_complaint_id=comp.complaint_id,
                    priority=priority,
                    owner_team=owner_team,
                    action_text=default_action,
                    rationale=f"Mapped from {comp.complaint_id} (severity {comp.severity}/5): {comp.category}.",
                )
            )

        p1_count = sum(1 for a in actions if a.priority == "P1")
        summary = (
            f"Generated {len(actions)} prioritized action(s) across {len(complaints)} extracted complaint(s) "
            f"({p1_count} P1 urgent)."
        )
        return RecommendationPlan(actions=actions, summary=summary)
