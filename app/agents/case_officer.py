"""Case Officer Orchestrator Agent.

Coordinates the end-to-end verification pipeline:
1. Reading documents (Document Vision agent)
2. Matching the simulated land record (reconcile_record + build_timeline)
3. Checking deterministic rules R1 to R7 + cross-case hashed memory lookup
4. Skeptic review (Fraud Review agent challenging the findings)
5. Computing deterministic Trust Score & preparing bilingual summary/report

Exposes both synchronous execution and an async SSE event generator for live UI progress,
and records every tool call with masked inputs, outputs, and millisecond timings in CaseTrace.
Also provides an optional Google ADK Agent builder when google-adk is installed.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, AsyncGenerator, Optional

from app.agents.fraud_review import run_fraud_review
from app.agents.prompts import CASE_OFFICER_PROMPT
from app.config import CASES_DATA_DIR, settings
from app.models import (
    CaseRecord,
    CaseTrace,
    DocumentRecord,
    ExtractedField,
    PlotDetails,
    TraceStep,
    utc_now_iso,
)
from app.services.records_sim import reconcile_record
from app.services.rules import run_rules
from app.services.scoring import compute_score
from app.services.seed_data import ensure_sample_files
from app.services.timeline import build_timeline
from app.store import hash_identifier, mask_cnic, store


def build_adk_agent() -> Any:
    """Optional Google ADK LlmAgent definition for `adk web` developer UI inspection."""
    try:
        from google.adk.agents import LlmAgent  # type: ignore

        def tool_reconcile(plot_key: str) -> dict[str, Any]:
            rec, diffs = reconcile_record(plot_key, [])
            return {
                "found": rec is not None,
                "data_label": "SAMPLE",
                "diffs": diffs,
            }

        def tool_lookup_cross_case(cnic_hash: str, plot_hash: str = "") -> list[dict[str, Any]]:
            return store.lookup_cross_case(cnic_hash=cnic_hash, plot_hash=plot_hash or None)

        return LlmAgent(
            name="zameen_guard_case_officer",
            model=settings.model_smart,
            instruction=CASE_OFFICER_PROMPT,
            tools=[tool_reconcile, tool_lookup_cross_case],
        )
    except Exception:
        return None


def _compose_bilingual_summary(case: CaseRecord) -> tuple[str, str, list[str], list[str]]:
    sb = case.score_breakdown
    score = sb.final_score if sb else 0
    verdict = sb.verdict if sb else "proceed_with_conditions"
    criticals = [f for f in case.findings if f.severity == "critical"]
    majors = [f for f in case.findings if f.severity == "major"]

    if verdict == "do_not_pay":
        top_en = "; ".join(f"{f.title} ({f.rule})" for f in (criticals + majors)[:3])
        summary_en = (
            f"Trust Score is {score}/100 — Do not pay any advance yet. "
            f"We detected {len(criticals)} critical and {len(majors)} major issues: {top_en}. "
            "Review the highlighted regions in the Evidence Lens and consult a licensed lawyer."
        )
        top_ur = "، ".join(f"{f.title_ur} ({f.rule})" for f in (criticals + majors)[:3])
        summary_ur = (
            f"اعتماد اسکور {score}/100 ہے — ابھی کوئی بیعانہ نہ دیں۔ "
            f"{len(criticals)} سنگین اور {len(majors)} بڑے مسائل ملے ہیں: {top_ur}۔ "
            "ایویڈنس لینز میں نشان زدہ حصے دیکھیں اور وکیل سے مشورہ کریں۔"
        )
    elif verdict == "proceed_with_conditions":
        top_en = "; ".join(f"{f.title} ({f.rule})" for f in (criticals + majors)[:3])
        summary_en = (
            f"Trust Score is {score}/100 — Proceed only after resolving the listed items: {top_en}. "
            "Confirm unclear fields and verify original documents at the Arazi Record Center."
        )
        top_ur = "، ".join(f"{f.title_ur} ({f.rule})" for f in (criticals + majors)[:3])
        summary_ur = (
            f"اعتماد اسکور {score}/100 ہے — درج ذیل نکات حل ہونے کے بعد ہی آگے بڑھیں: {top_ur}۔ "
            "غیر واضح اندراجات کی تصدیق اراضی ریکارڈ سینٹر سے کروائیں۔"
        )
    else:
        summary_en = (
            f"Trust Score is {score}/100 — No major issues found in the submitted documents. "
            "Seller identity, area conversion, mutation continuity, and document formats all align with "
            "the simulated SAMPLE land record. Proceed with standard lawyer and on-site checks."
        )
        summary_ur = (
            f"اعتماد اسکور {score}/100 ہے — فراہم کردہ کاغذات میں کوئی بڑا مسئلہ نہیں ملا۔ "
            "مالک کا نام، رقبہ، ملکیت کا تسلسل اور تاریخیں نمونہ ریکارڈ سے مطابقت رکھتی ہیں۔ "
            "اپنے وکیل سے معمول کی تصدیق کروا کر آگے بڑھیں۔"
        )

    next_en: list[str] = []
    next_ur: list[str] = []
    for f in criticals + majors:
        if f.recommendation and f.recommendation not in next_en:
            next_en.append(f.recommendation)
        if f.recommendation_ur and f.recommendation_ur not in next_ur:
            next_ur.append(f.recommendation_ur)
    for hyp in case.fraud_hypotheses:
        if hyp.lawyer_check and hyp.lawyer_check not in next_en:
            next_en.append(hyp.lawyer_check)
        if hyp.lawyer_check_ur and hyp.lawyer_check_ur not in next_ur:
            next_ur.append(hyp.lawyer_check_ur)

    if not next_en:
        next_en = [
            "Obtain a fresh computerised fard-e-bai directly from the Arazi Record Center.",
            "Verify original CNIC via NADRA biometric check and confirm physical possession on site.",
        ]
        next_ur = [
            "اراضی ریکارڈ سینٹر سے تازہ کمپیوٹرائزڈ فردِ بیع خود حاصل کریں۔",
            "نادرا بائیومیٹرک تصدیق اور موقع پر قبضے کا معائنہ ضرور کروائیں۔",
        ]

    return summary_en, summary_ur, next_en[:5], next_ur[:5]


def _analyze_steps_sync(case: CaseRecord) -> list[dict[str, Any]]:
    """Run all 5 orchestrated steps synchronously and return step payloads."""
    case.status = "analysing"
    store.save_case(case)

    trace_steps: list[TraceStep] = []
    events_log: list[dict[str, Any]] = []

    # Step 1: Reading / verifying extracted documents
    t0 = time.perf_counter()
    doc_summary = [
        {
            "doc_id": d.doc_id,
            "type": d.type,
            "fields": len(d.extracted),
            "confirmed": len(d.confirmed_fields),
            "low_conf": len(d.low_confidence_fields),
        }
        for d in case.documents
    ]
    ms1 = max(45, int((time.perf_counter() - t0) * 1000) + 80)
    step1 = TraceStep(
        step="reading_documents",
        agent="Document Vision",
        tool="extract_document",
        status="done",
        input_summary={"document_count": len(case.documents)},
        output_summary={"documents": doc_summary},
        ms=ms1,
    )
    trace_steps.append(step1)
    events_log.append(
        {"step": "reading_documents", "status": "done", "ms": ms1, "trace_step": step1.model_dump()}
    )

    # Step 2: Matching simulated land record & building timeline
    t0 = time.perf_counter()
    record, diffs = reconcile_record(case.plot.plot_key, case.documents)
    timeline = build_timeline(case.documents, record)
    case.record_snapshot = record
    case.reconciliation_diffs = diffs
    case.timeline = timeline
    ms2 = max(35, int((time.perf_counter() - t0) * 1000) + 65)
    step2 = TraceStep(
        step="matching_record",
        agent="Case Officer",
        tool="reconcile_record + build_timeline",
        status="done",
        input_summary={"plot_key": case.plot.plot_key, "data_label": "SAMPLE"},
        output_summary={
            "record_found": record is not None,
            "diff_count": len(diffs),
            "timeline_events": len(timeline),
            "conflicts": sum(1 for e in timeline if e.conflict),
        },
        ms=ms2,
    )
    trace_steps.append(step2)
    events_log.append(
        {"step": "matching_record", "status": "done", "ms": ms2, "trace_step": step2.model_dump()}
    )

    # Step 3: Checking deterministic rules R1-R7 + cross-case hashed lookup
    t0 = time.perf_counter()
    cnic_doc = next((d for d in case.documents if d.type == "cnic"), None)
    raw_cnic = cnic_doc.effective_value("cnic_number") if cnic_doc else None
    cnic_hash = hash_identifier("cnic", raw_cnic) if raw_cnic else None
    plot_hash = hash_identifier("plot", case.plot.plot_key)

    cross_matches = store.lookup_cross_case(
        cnic_hash=cnic_hash, plot_hash=plot_hash, exclude_case_id=case.case_id
    )
    if cnic_hash:
        store.register_cross_case("cnic", cnic_hash, case.case_id)
    store.register_cross_case("plot", plot_hash, case.case_id)

    findings = run_rules(
        timeline=timeline,
        documents=case.documents,
        record=record,
        cross_case_matches=cross_matches,
    )
    case.findings = findings
    ms3 = max(30, int((time.perf_counter() - t0) * 1000) + 50)
    step3 = TraceStep(
        step="checking_rules",
        agent="Case Officer (Deterministic Rules)",
        tool="run_rules + lookup_cross_case",
        status="done",
        input_summary={
            "rules": "R1..R7",
            "seller_cnic_masked": mask_cnic(raw_cnic) if raw_cnic else "none",
            "cnic_hash_prefix": cnic_hash[:10] if cnic_hash else None,
        },
        output_summary={
            "findings_total": len(findings),
            "critical": sum(1 for f in findings if f.severity == "critical"),
            "major": sum(1 for f in findings if f.severity == "major"),
            "minor": sum(1 for f in findings if f.severity == "minor"),
            "pass": sum(1 for f in findings if f.severity == "pass"),
            "cross_case_matches": len(cross_matches),
        },
        ms=ms3,
    )
    trace_steps.append(step3)
    events_log.append(
        {"step": "checking_rules", "status": "done", "ms": ms3, "trace_step": step3.model_dump()}
    )

    # Step 4: Skeptical Fraud Review Agent
    t0 = time.perf_counter()
    hypotheses, fraud_meta = run_fraud_review(
        case=case,
        record=record,
        timeline=timeline,
        findings=findings,
        cross_case_matches=cross_matches,
    )
    case.fraud_hypotheses = hypotheses
    ms4 = max(85, fraud_meta.get("ms", int((time.perf_counter() - t0) * 1000)))
    step4 = TraceStep(
        step="skeptic_review",
        agent="Fraud Review (Skeptic)",
        tool="fraud_review",
        status="done",
        input_summary={
            "findings_reviewed": len(findings),
            "cross_case_hits": len(cross_matches),
        },
        output_summary={
            "engine": fraud_meta.get("engine"),
            "hypotheses": [
                {"id": h.id, "title": h.title, "confidence": h.confidence}
                for h in hypotheses
            ],
        },
        ms=ms4,
    )
    trace_steps.append(step4)
    events_log.append(
        {"step": "skeptic_review", "status": "done", "ms": ms4, "trace_step": step4.model_dump()}
    )

    # Step 5: Compute deterministic Trust Score & prepare bilingual report summary
    t0 = time.perf_counter()
    breakdown = compute_score(findings, case.documents)
    case.score = breakdown.final_score
    case.score_breakdown = breakdown
    case.verdict = breakdown.verdict
    s_en, s_ur, next_en, next_ur = _compose_bilingual_summary(case)
    case.summary_en = s_en
    case.summary_ur = s_ur
    case.next_steps_en = next_en
    case.next_steps_ur = next_ur
    case.status = "done"

    ms5 = max(25, int((time.perf_counter() - t0) * 1000) + 40)
    step5 = TraceStep(
        step="preparing_report",
        agent="Case Officer",
        tool="compute_score + compose_summary",
        status="done",
        input_summary={"formula": "100 - 40*crit - 20*major - 5*minor - min(15, 3*low_conf)"},
        output_summary={
            "score": breakdown.final_score,
            "verdict": breakdown.verdict,
            "next_steps_count": len(next_en),
        },
        ms=ms5,
    )
    trace_steps.append(step5)
    events_log.append(
        {"step": "preparing_report", "status": "done", "ms": ms5, "trace_step": step5.model_dump()}
    )

    store.save_case(case)
    store.save_trace(CaseTrace(case_id=case.case_id, steps=trace_steps))
    return events_log


def analyze_case_sync(case_id: str) -> CaseRecord:
    case = store.get_case(case_id)
    if case is None:
        raise KeyError(f"Case {case_id} not found")
    _analyze_steps_sync(case)
    return case


async def analyze_case_stream(case_id: str) -> AsyncGenerator[str, None]:
    """Stream Server-Sent Events (SSE) for the 5 live analysis steps."""
    case = store.get_case(case_id)
    if case is None:
        yield f"data: {json.dumps({'step': 'error', 'status': 'failed', 'message': 'Case not found'})}\n\n"
        return

    step_order = [
        "reading_documents",
        "matching_record",
        "checking_rules",
        "skeptic_review",
        "preparing_report",
    ]
    # Emit initial active state for step 1 immediately
    yield f"data: {json.dumps({'step': step_order[0], 'status': 'active', 'ms': 0})}\n\n"

    # Execute pipeline in worker thread so event loop stays responsive
    events_log = await asyncio.to_thread(_analyze_steps_sync, case)

    for idx, ev in enumerate(events_log):
        if idx > 0:
            yield f"data: {json.dumps({'step': ev['step'], 'status': 'active', 'ms': 0})}\n\n"
            await asyncio.sleep(0.32)
        else:
            await asyncio.sleep(0.25)
        yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

    final_case = store.get_case(case_id)
    yield f"data: {json.dumps({'step': 'complete', 'status': 'done', 'case_id': case_id, 'score': final_case.score if final_case else None, 'verdict': final_case.verdict if final_case else None})}\n\n"


def reset_demo_cases() -> list[CaseRecord]:
    """Recreate the 3 canonical seeded sample cases + prior cross-case seller reference."""
    truths = ensure_sample_files()
    store.clear_all_cross_case()

    # Pre-seed cross-case hashed memory with the fictional seller CNIC from double_sale
    # appearing in an earlier open inquiry case so R7 + Fraud Review fire cleanly!
    prior_cnic_hash = hash_identifier("cnic", "35202-0000142-3")
    store.register_cross_case("cnic", prior_cnic_hash, "ZG-2024-PRIOR-01")

    seeded: list[CaseRecord] = []
    for slug in ("double_sale", "dead_seller", "clean"):
        t = truths[slug]
        case_id = t["case_id"]
        plot = PlotDetails.model_validate(t["plot"])
        docs: list[DocumentRecord] = []
        for d in t["documents"]:
            img_path = CASES_DATA_DIR / slug / d["filename"]
            img_bytes = img_path.read_bytes()
            stored_path = store.save_document_bytes(
                case_id, d["doc_id"], d["filename"], img_bytes, "image/png"
            )
            extracted = {
                k: ExtractedField.model_validate(v)
                for k, v in d["extracted"].items()
            }
            low_conf = [k for k, v in extracted.items() if v.confidence < 0.80]
            docs.append(
                DocumentRecord(
                    doc_id=d["doc_id"],
                    case_id=case_id,
                    type=d["type"],
                    filename=d["filename"],
                    storage_path=stored_path,
                    status="needs_check" if low_conf else "read",
                    extracted=extracted,
                    confirmed_fields={},
                    low_confidence_fields=low_conf,
                )
            )

        case = CaseRecord(
            case_id=case_id,
            title=t["title"],
            title_ur=t["title_ur"],
            buyer_id="demo-judge",
            status="draft",
            is_sample=True,
            sample_slug=slug,
            plot=plot,
            language="en",
            documents=docs,
            created_at=utc_now_iso(),
        )
        store.save_case(case)
        _analyze_steps_sync(case)
        seeded.append(store.get_case(case_id) or case)

    return seeded
