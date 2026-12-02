"""Unit tests for deterministic Trust Score and verdict formula (Build Plan Section 4)."""

from app.models import DocumentRecord, ExtractedField, Finding
from app.services.scoring import compute_score


def _finding(sev: str, idx: int = 1) -> Finding:
    return Finding(
        id=f"f-{sev}-{idx}",
        rule=f"R{idx}",
        severity=sev,  # type: ignore
        title="Test",
        title_ur="ٹیسٹ",
        message="Msg",
        message_ur="پیغام",
    )


def test_clean_score_is_100_proceed():
    res = compute_score([_finding("pass", 1), _finding("pass", 2)], [])
    assert res.final_score == 100
    assert res.verdict == "proceed"


def test_critical_and_major_deductions():
    res = compute_score([_finding("critical", 1), _finding("major", 2)], [])
    # 100 - 40 - 20 = 40
    assert res.final_score == 40
    assert res.verdict == "do_not_pay"


def test_amber_verdict_range():
    # 100 - 20 (major) - 5 (minor) = 75 -> proceed_with_conditions
    res = compute_score([_finding("major", 1), _finding("minor", 2)], [])
    assert res.final_score == 75
    assert res.verdict == "proceed_with_conditions"


def test_low_confidence_penalty_caps_at_15_and_clears_when_confirmed():
    doc = DocumentRecord(
        doc_id="d1",
        case_id="c1",
        type="fard",
        filename="f.png",
        storage_path="x",
        extracted={
            f"f{i}": ExtractedField(value="v", confidence=0.6) for i in range(8)
        },
        confirmed_fields={},
    )
    res = compute_score([], [doc])
    assert res.low_confidence_count == 8
    assert res.low_confidence_penalty == 15  # capped at 15, not 24
    assert res.final_score == 85
    assert res.verdict == "proceed"

    # Confirming all fields removes the low-confidence penalty
    doc.confirmed_fields = {f"f{i}": "v" for i in range(8)}
    res2 = compute_score([], [doc])
    assert res2.low_confidence_count == 0
    assert res2.low_confidence_penalty == 0
    assert res2.final_score == 100


def test_score_clamps_to_zero():
    res = compute_score(
        [_finding("critical", 1), _finding("critical", 2), _finding("critical", 3)],
        [],
    )
    assert res.final_score == 0
    assert res.verdict == "do_not_pay"
