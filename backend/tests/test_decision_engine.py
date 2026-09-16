from app.services.decision_engine import Detection, evaluate


def test_model_unavailable_never_passes_or_rejects():
    result = evaluate(
        [],
        confidence_threshold=0.4,
        reject_classes=["scratch"],
        review_classes=[],
        reject_min_confidence=0.6,
        model_available=False,
    )
    assert result.decision == "REVIEW"
    assert "unavailable" in result.reason.lower() or "model" in result.reason.lower()


def test_no_detections_passes():
    result = evaluate(
        [],
        confidence_threshold=0.4,
        reject_classes=["scratch"],
        review_classes=[],
        reject_min_confidence=0.6,
        model_available=True,
    )
    assert result.decision == "PASS"


def test_below_threshold_detections_are_ignored():
    result = evaluate(
        [Detection("scratch", 0.2)],
        confidence_threshold=0.4,
        reject_classes=["scratch"],
        review_classes=[],
        reject_min_confidence=0.6,
        model_available=True,
    )
    assert result.decision == "PASS"


def test_reject_class_above_threshold_rejects():
    result = evaluate(
        [Detection("scratch", 0.9)],
        confidence_threshold=0.4,
        reject_classes=["scratch"],
        review_classes=[],
        reject_min_confidence=0.6,
        model_available=True,
    )
    assert result.decision == "REJECT"
    assert "scratch" in result.reason


def test_reject_class_below_reject_confidence_is_review():
    # matches confidence_threshold (visible) but not the stricter reject threshold
    result = evaluate(
        [Detection("scratch", 0.5)],
        confidence_threshold=0.4,
        reject_classes=["scratch"],
        review_classes=[],
        reject_min_confidence=0.6,
        model_available=True,
    )
    assert result.decision == "REVIEW"


def test_review_class_flags_review():
    result = evaluate(
        [Detection("unknown_mark", 0.7)],
        confidence_threshold=0.4,
        reject_classes=["scratch"],
        review_classes=["unknown_mark"],
        reject_min_confidence=0.6,
        model_available=True,
    )
    assert result.decision == "REVIEW"
    assert "unknown_mark" in result.reason


def test_unmapped_class_is_review_not_pass_or_reject():
    result = evaluate(
        [Detection("bottle", 0.8)],
        confidence_threshold=0.4,
        reject_classes=[],
        review_classes=[],
        reject_min_confidence=0.6,
        model_available=True,
    )
    assert result.decision == "REVIEW"


def test_class_name_matching_is_case_insensitive():
    result = evaluate(
        [Detection("Scratch", 0.95)],
        confidence_threshold=0.4,
        reject_classes=["scratch"],
        review_classes=[],
        reject_min_confidence=0.6,
        model_available=True,
    )
    assert result.decision == "REJECT"
