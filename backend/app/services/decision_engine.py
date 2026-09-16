"""Transparent, rule-based inspection decision engine.

Policy version "v1" (documented in docs/TDD.md):

1. If the model is unavailable / inference failed -> REVIEW (never PASS or
   REJECT with no real inference behind it).
2. Detections below `confidence_threshold` are discarded.
3. If any remaining detection's class is in `reject_classes` AND its
   confidence is >= `reject_min_confidence` -> REJECT.
4. Else if any remaining detection's class is in `review_classes` -> REVIEW.
5. Else if there are no remaining detections -> PASS.
6. Else (detections exist but are not mapped to a reject/review class in the
   active policy - the expected situation while running the demo,
   general-purpose object model) -> REVIEW, since the class isn't part of a
   validated defect taxonomy yet.

These thresholds are demonstration defaults, not certified factory
tolerances. See Settings to change them.
"""
from dataclasses import dataclass, field

POLICY_VERSION = "v1"


@dataclass
class Detection:
    class_name: str
    confidence: float


@dataclass
class DecisionResult:
    decision: str  # PASS | REVIEW | REJECT
    reason: str
    policy_version: str = POLICY_VERSION


def severity_for(confidence: float) -> str:
    if confidence >= 0.85:
        return "high"
    if confidence >= 0.6:
        return "medium"
    return "low"


def evaluate(
    detections: list[Detection],
    *,
    confidence_threshold: float,
    reject_classes: list[str],
    review_classes: list[str],
    reject_min_confidence: float,
    model_available: bool,
) -> DecisionResult:
    if not model_available:
        return DecisionResult(
            decision="REVIEW",
            reason="No inference model is installed/loaded, so no automated decision could be made. Manual review is required.",
        )

    reject_set = {c.strip().lower() for c in reject_classes if c.strip()}
    review_set = {c.strip().lower() for c in review_classes if c.strip()}

    filtered = [d for d in detections if d.confidence >= confidence_threshold]

    if not filtered:
        return DecisionResult(
            decision="PASS",
            reason=f"No detections at or above the configured confidence threshold ({confidence_threshold:.2f}).",
        )

    reject_hits = [d for d in filtered if d.class_name.lower() in reject_set and d.confidence >= reject_min_confidence]
    if reject_hits:
        classes = ", ".join(sorted({d.class_name for d in reject_hits}))
        return DecisionResult(
            decision="REJECT",
            reason=(
                f"{len(reject_hits)} detection(s) matched reject-policy class(es) [{classes}] "
                f"at or above {reject_min_confidence:.2f} confidence."
            ),
        )

    review_hits = [d for d in filtered if d.class_name.lower() in review_set]
    if review_hits:
        classes = ", ".join(sorted({d.class_name for d in review_hits}))
        return DecisionResult(
            decision="REVIEW",
            reason=f"{len(review_hits)} detection(s) matched review-policy class(es) [{classes}]; human review required.",
        )

    unmapped_classes = ", ".join(sorted({d.class_name for d in filtered}))
    return DecisionResult(
        decision="REVIEW",
        reason=(
            f"Detected object class(es) [{unmapped_classes}] are not mapped to the reject/review policy for the "
            "active model. If this is the demo general-purpose model, install a trained defect model and configure "
            "class mappings in Settings."
        ),
    )
