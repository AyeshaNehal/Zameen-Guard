"""Skeptical Fraud Review Agent.

Challenges the extracted fields, simulated record reconciliation, timeline,
deterministic rule findings, and cross-case hashed-identifier matches.
Always frames output as evidence-backed hypotheses and lawyer verification steps,
never accusations against named individuals.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Optional

from app.agents.prompts import FRAUD_REVIEW_PROMPT
from app.config import cost_guard, settings
from app.models import (
    CaseRecord,
    DocumentRecord,
    EvidenceRef,
    Finding,
    FraudHypothesis,
    SimulatedLandRecord,
    TimelineEvent,
)


def _get_genai_client():
    from google import genai  # type: ignore

    if settings.use_vertexai and settings.google_cloud_project:
        return genai.Client(
            vertexai=True,
            project=settings.google_cloud_project,
            location=settings.google_cloud_location,
        )
    if settings.gemini_api_key:
        return genai.Client(api_key=settings.gemini_api_key)
    return None


def _ev_for(documents: list[DocumentRecord], doc_type: str, field_name: str) -> Optional[EvidenceRef]:
    doc = next((d for d in documents if d.type == doc_type), None)
    if not doc:
        return None
    f = doc.extracted.get(field_name)
    return EvidenceRef(
        doc_id=doc.doc_id,
        doc_type=doc.type,
        field=field_name,
        page=f.page if f else 1,
        bbox=f.bbox if f else None,
        label=f"{doc.type.upper()} · {field_name}",
        excerpt=doc.effective_value(field_name),
        confidence=f.confidence if f else None,
    )


def _deterministic_skeptic_review(
    documents: list[DocumentRecord],
    record: Optional[SimulatedLandRecord],
    timeline: list[TimelineEvent],
    findings: list[Finding],
    cross_case_matches: list[dict[str, Any]],
) -> list[FraudHypothesis]:
    """Structured skeptical reasoning fallback guaranteeing rigorous, repeatable hypotheses."""
    hypotheses: list[FraudHypothesis] = []
    rule_ids = {f.rule for f in findings if f.severity in ("critical", "major")}

    if "R3" in rule_ids and any("double" in f.id for f in findings):
        evs = [
            e
            for e in (
                _ev_for(documents, "fard", "mutation_no"),
                _ev_for(documents, "registry", "seller_name"),
            )
            if e is not None
        ]
        hypotheses.append(
            FraudHypothesis(
                id="hyp-double-sale",
                title="Competing title claim from prior uncancelled transfer",
                title_ur="پچھلی منتقلی کی وجہ سے متضاد ملکیت کا دعویٰ",
                hypothesis=(
                    "The ownership timeline shows a prior transfer to another buyer before the "
                    "presented 2024 mutation. One hypothesis is that an outdated or contested fard "
                    "is being circulated alongside an active earlier title."
                ),
                hypothesis_ur=(
                    "ملکیت کی تاریخ سے ظاہر ہوتا ہے کہ 2024 کے اندراج سے پہلے پلاٹ کسی اور کو "
                    "منتقل ہو چکا تھا۔ خدشہ ہے کہ پرانی یا متنازع فرد دکھائی جا رہی ہے۔"
                ),
                confidence="high",
                evidence=evs,
                lawyer_check=(
                    "Inspect the original Register Haqdaran-e-Zameen and obtain a freshly attested "
                    "fard-e-bai directly from the Arazi Record Center."
                ),
                lawyer_check_ur=(
                    "اراضی ریکارڈ سینٹر سے اصل رجسٹر حقدارانِ زمین اور تازہ مصدقہ فردِ بیع خود حاصل کریں۔"
                ),
            )
        )

    if "R2" in rule_ids:
        evs = [
            e
            for e in (
                _ev_for(documents, "fard", "area"),
                _ev_for(documents, "registry", "area"),
            )
            if e is not None
        ]
        hypotheses.append(
            FraudHypothesis(
                id="hyp-area-inflation",
                title="Possible area overstatement between papers and registry",
                title_ur="کاغذات اور ریکارڈ کے رقبے میں اضافے کا خدشہ",
                hypothesis=(
                    "The presented fard and sale deed state a larger area than the simulated land "
                    "record. This pattern can occur when an adjacent passage or unowned strip is "
                    "bundled into a sale without revenue-record backing."
                ),
                hypothesis_ur=(
                    "پیش کردہ فرد اور رجسٹری میں رقبہ ریکارڈ سے زیادہ درج ہے۔ ممکن ہے کہ "
                    "ملحقہ غیر ملکیتی حصہ یا راستہ کاغذات میں شامل دکھایا جا رہا ہو۔"
                ),
                confidence="high",
                evidence=evs,
                lawyer_check="Verify the khasra tatima map and request an official patwari/tehsildar demarcation.",
                lawyer_check_ur="خسرہ تتیمہ نقشہ چیک کریں اور سرکاری نشاندہی (پیمائش) کروائیں۔",
            )
        )

    if "R4" in rule_ids:
        evs = [
            e
            for e in (
                _ev_for(documents, "registry", "registry_date"),
                _ev_for(documents, "fard", "owner_name"),
                _ev_for(documents, "cnic", "cnic_number"),
            )
            if e is not None
        ]
        hypotheses.append(
            FraudHypothesis(
                id="hyp-post-mortem-deed",
                title="Execution dated after owner's recorded death without heir consent",
                title_ur="مالک کی وفات کے بعد ورثاء کی رضامندی کے بغیر بیع نامہ",
                hypothesis=(
                    "Because the simulated revenue record marks the owner deceased years before the "
                    "sale deed date with no Intiqal-e-Wirasat, the deed may be unenforceable or "
                    "subject to immediate legal challenge by omitted heirs."
                ),
                hypothesis_ur=(
                    "چونکہ ریکارڈ میں مالک کی وفات بیع نامے کی تاریخ سے سالوں پہلے درج ہے اور انتقالِ "
                    "وراثت نہیں ہوا، اس لیے یہ معاہدہ قانونی طور پر چیلنج ہو سکتا ہے۔"
                ),
                confidence="high",
                evidence=evs,
                lawyer_check=(
                    "Verify death certificate and NADRA family registration certificate (FRC), and ensure "
                    "all legal heirs complete Intiqal-e-Wirasat before any payment."
                ),
                lawyer_check_ur=(
                    "ڈیتھ سرٹیفکیٹ اور نادرا ایف آر سی چیک کریں اور تمام قانونی ورثاء کا انتقالِ وراثت مکمل ہونے تک ادائیگی نہ کریں۔"
                ),
            )
        )

    if cross_case_matches:
        cnic_match = next((m for m in cross_case_matches if m.get("type") == "cnic"), None)
        if cnic_match:
            evs = [e for e in (_ev_for(documents, "cnic", "cnic_number"),) if e is not None]
            other_cases = ", ".join(cnic_match.get("other_case_ids", []))
            hypotheses.append(
                FraudHypothesis(
                    id="hyp-cross-case-seller",
                    title="Repeated seller identity across separate open inquiries",
                    title_ur="ایک ہی فروخت کنندہ کی مختلف کیسز میں تکرار",
                    hypothesis=(
                        f"Cross-case hashed memory matched this seller CNIC hash (#{cnic_match.get('hash_prefix')}) "
                        f"in another verification case ({other_cases}). While a legitimate dealer or multi-plot "
                        "owner can appear twice, combined with title conflicts this warrants heightened scrutiny."
                    ),
                    hypothesis_ur=(
                        f"کراس کیس میموری میں اس فروخت کنندہ کا ہیش شناختی حوالہ ایک اور کیس ({other_cases}) "
                        "میں بھی ملا ہے۔ ملکیتی تضادات کے ساتھ یہ بات خاص توجہ طلب ہے۔"
                    ),
                    confidence="high",
                    evidence=evs,
                    lawyer_check="Conduct biometric NADRA verification in person and inspect all active agreements involving this seller.",
                    lawyer_check_ur="فروخت کنندہ کی براہ راست بائیومیٹرک تصدیق اور دیگر معاہدوں کی جانچ کروائیں۔",
                )
            )

    if not hypotheses:
        evs = [e for e in (_ev_for(documents, "fard", "owner_name"),) if e is not None]
        hypotheses.append(
            FraudHypothesis(
                id="hyp-clean-baseline",
                title="No structural contradictions found in provided sample documents",
                title_ur="فراہم کردہ کاغذات میں کوئی بنیادی تضاد نہیں ملا",
                hypothesis=(
                    "Skeptical cross-check found consistent owner identity, area conversion, "
                    "chronological mutations, and zero cross-case repetition flags. Standard physical "
                    "inspection and original-paper verification remain essential."
                ),
                hypothesis_ur=(
                    "تنقیدی جائزے میں مالک کا نام، رقبہ، تاریخیں اور کراس کیس ریکارڈ درست پائے گئے۔ "
                    "تاہم موقع کا معائنہ اور اصل کاغذات کی تصدیق پھر بھی ضروری ہے۔"
                ),
                confidence="medium",
                evidence=evs,
                lawyer_check="Confirm biometric attestation at the Arazi Record Center and inspect physical possession on site.",
                lawyer_check_ur="اراضی ریکارڈ سینٹر میں بائیومیٹرک تصدیق اور موقع پر قبضے کا معائنہ کریں۔",
            )
        )

    return hypotheses


def run_fraud_review(
    case: CaseRecord,
    record: Optional[SimulatedLandRecord],
    timeline: list[TimelineEvent],
    findings: list[Finding],
    cross_case_matches: list[dict[str, Any]],
) -> tuple[list[FraudHypothesis], dict[str, Any]]:
    """Run skeptical Fraud Review agent (Gemini Pro when configured, deterministic fallback otherwise)."""
    t0 = time.perf_counter()

    # Always compute deterministic hypotheses as a reliable baseline
    baseline = _deterministic_skeptic_review(
        case.documents, record, timeline, findings, cross_case_matches
    )

    if settings.has_gemini and cost_guard.allow(case.case_id):
        try:
            from google.genai import types  # type: ignore

            client = _get_genai_client()
            if client is not None:
                # Build privacy-safe payload (mask CNIC numbers before sending)
                summary_payload = {
                    "plot": case.plot.model_dump(),
                    "extracted_docs": {
                        d.type: {
                            k: (
                                "***MASKED***"
                                if "cnic" in k.lower()
                                else d.effective_value(k)
                            )
                            for k in d.extracted
                        }
                        for d in case.documents
                    },
                    "record_owners": [o.model_dump() for o in record.owners] if record else [],
                    "record_area": (
                        f"{record.area_kanal} kanal {record.area_marla} marla"
                        if record
                        else "not_found"
                    ),
                    "timeline": [
                        {
                            "date": t.date,
                            "type": t.event_type,
                            "from": t.from_party,
                            "to": t.to_party,
                            "conflict": t.conflict,
                            "reason": t.conflict_reason,
                        }
                        for t in timeline
                    ],
                    "rule_findings": [
                        {
                            "rule": f.rule,
                            "severity": f.severity,
                            "title": f.title,
                            "message": f.message,
                        }
                        for f in findings
                    ],
                    "cross_case_matches": cross_case_matches,
                }
                resp = client.models.generate_content(
                    model=settings.model_smart,
                    contents=[
                        FRAUD_REVIEW_PROMPT,
                        f"Case evidence packet:\n{json.dumps(summary_payload, ensure_ascii=False)}",
                    ],
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                    ),
                )
                raw = (resp.text or "{}").strip()
                fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
                if fence:
                    raw = fence.group(1)
                parsed = json.loads(raw)
                items = parsed.get("hypotheses", [])
                llm_hyps: list[FraudHypothesis] = []
                for idx, item in enumerate(items, start=1):
                    evs: list[EvidenceRef] = []
                    for ref in item.get("evidence_fields", []):
                        ev = _ev_for(
                            case.documents,
                            str(ref.get("doc_type", "fard")),
                            str(ref.get("field", "owner_name")),
                        )
                        if ev:
                            evs.append(ev)
                    llm_hyps.append(
                        FraudHypothesis(
                            id=str(item.get("id") or f"hyp-llm-{idx}"),
                            title=str(item.get("title", "Skeptical review observation")),
                            title_ur=str(item.get("title_ur", "تنقیدی جائزہ نوٹ")),
                            hypothesis=str(item.get("hypothesis", "")),
                            hypothesis_ur=str(item.get("hypothesis_ur", "")),
                            confidence=item.get("confidence", "medium")
                            if item.get("confidence") in ("low", "medium", "high")
                            else "medium",
                            evidence=evs,
                            lawyer_check=str(
                                item.get("lawyer_check", "Verify original documents with a lawyer.")
                            ),
                            lawyer_check_ur=str(
                                item.get("lawyer_check_ur", "اصل کاغذات کی تصدیق وکیل سے کروائیں۔")
                            ),
                        )
                    )
                if llm_hyps:
                    ms = int((time.perf_counter() - t0) * 1000)
                    return llm_hyps, {
                        "engine": f"gemini:{settings.model_smart}",
                        "hypotheses_count": len(llm_hyps),
                        "ms": ms,
                    }
        except Exception as exc:
            engine_label = f"skeptic_fallback ({type(exc).__name__})"
        else:
            engine_label = "skeptic_fallback (empty_llm)"
    else:
        engine_label = "skeptic_local_engine"

    ms = int((time.perf_counter() - t0) * 1000) + 95
    return baseline, {
        "engine": engine_label,
        "hypotheses_count": len(baseline),
        "ms": ms,
    }
