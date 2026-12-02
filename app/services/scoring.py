"""Deterministic Trust Score and verdict calculation.

Formula from Build Plan Section 4:
- Start at 100
- Subtract 40 for each critical finding
- Subtract 20 for each major finding
- Subtract 5 for each minor finding
- Subtract 3 for each low-confidence (< 0.80) unconfirmed field, capped at 15
- Clamp between 0 and 100
Verdicts:
- >= 80: proceed ("Proceed with normal checks")
- 50..79: proceed_with_conditions ("Proceed only after resolving listed items")
- < 50: do_not_pay ("Do not pay any advance yet")
"""

from __future__ import annotations

from app.models import DocumentRecord, Finding, ScoreBreakdown, Verdict


LOW_CONFIDENCE_THRESHOLD = 0.80


def count_low_confidence_fields(documents: list[DocumentRecord]) -> int:
    count = 0
    for doc in documents:
        for field_name, field in doc.extracted.items():
            # If the buyer explicitly confirmed/corrected the field, it is no longer uncertain
            if field_name in doc.confirmed_fields and doc.confirmed_fields[field_name] != "":
                continue
            if field.confidence < LOW_CONFIDENCE_THRESHOLD:
                count += 1
    return count


def compute_score(
    findings: list[Finding],
    documents: list[DocumentRecord] | None = None,
    low_confidence_count_override: int | None = None,
) -> ScoreBreakdown:
    critical_count = sum(1 for f in findings if f.severity == "critical")
    major_count = sum(1 for f in findings if f.severity == "major")
    minor_count = sum(1 for f in findings if f.severity == "minor")

    if low_confidence_count_override is not None:
        low_conf = max(0, low_confidence_count_override)
    else:
        low_conf = count_low_confidence_fields(documents or [])

    critical_penalty = critical_count * 40
    major_penalty = major_count * 20
    minor_penalty = minor_count * 5
    low_conf_penalty = min(15, low_conf * 3)

    raw_score = 100 - critical_penalty - major_penalty - minor_penalty - low_conf_penalty
    final_score = max(0, min(100, raw_score))

    verdict: Verdict
    if final_score >= 80:
        verdict = "proceed"
        label_en = "Proceed with normal checks"
        label_ur = "معمول کی تصدیق کے ساتھ آگے بڑھیں"
    elif final_score >= 50:
        verdict = "proceed_with_conditions"
        label_en = "Proceed only after resolving listed items"
        label_ur = "درج ذیل نکات حل ہونے کے بعد ہی آگے بڑھیں"
    else:
        verdict = "do_not_pay"
        label_en = "Do not pay any advance yet"
        label_ur = "ابھی کوئی بیعانہ نہ دیں"

    return ScoreBreakdown(
        base_score=100,
        critical_count=critical_count,
        critical_weight=40,
        critical_penalty=critical_penalty,
        major_count=major_count,
        major_weight=20,
        major_penalty=major_penalty,
        minor_count=minor_count,
        minor_weight=5,
        minor_penalty=minor_penalty,
        low_confidence_count=low_conf,
        low_confidence_weight=3,
        low_confidence_cap=15,
        low_confidence_penalty=low_conf_penalty,
        final_score=final_score,
        verdict=verdict,
        verdict_label_en=label_en,
        verdict_label_ur=label_ur,
    )
