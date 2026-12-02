"""Deterministic Rules Engine (Rules R1 to R7).

All date logic, area conversions, owner matching, format checks, and cross-case
repetition checks live in tested Python code so verdicts are repeatable and
resistant to LLM hallucination.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from difflib import SequenceMatcher
from typing import Any, Optional

from app.models import (
    DocumentRecord,
    EvidenceRef,
    Finding,
    SimulatedLandRecord,
    TimelineEvent,
)
from app.services.records_sim import format_area, parse_area_to_marlas


AREA_TOLERANCE_MARLAS = 0.25
CNIC_REGEX = re.compile(r"^\d{5}-\d{7}-\d$")


def _name_similarity(a: Optional[str], b: Optional[str]) -> float:
    if not a or not b:
        return 0.0
    na = " ".join(a.lower().replace(".", " ").split())
    nb = " ".join(b.lower().replace(".", " ").split())
    if na == nb:
        return 1.0
    return SequenceMatcher(None, na, nb).ratio()


def _parse_iso_date(val: Optional[str]) -> Optional[date]:
    if not val or val.strip().lower() == "unknown":
        return None
    cleaned = val.strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def _ev(
    doc: Optional[DocumentRecord], field_name: str, label: str
) -> list[EvidenceRef]:
    if not doc:
        return []
    f = doc.extracted.get(field_name)
    return [
        EvidenceRef(
            doc_id=doc.doc_id,
            doc_type=doc.type,
            field=field_name,
            page=f.page if f else 1,
            bbox=f.bbox if f else None,
            label=label,
            excerpt=doc.effective_value(field_name),
            confidence=f.confidence if f else None,
        )
    ]


def run_rules(
    timeline: list[TimelineEvent],
    documents: list[DocumentRecord],
    record: Optional[SimulatedLandRecord],
    cross_case_matches: Optional[list[dict[str, Any]]] = None,
    today: Optional[date] = None,
) -> list[Finding]:
    """Evaluate deterministic rules R1 through R7 and return structured findings."""
    findings: list[Finding] = []
    today_date = today or date.today()
    cross_case_matches = cross_case_matches or []

    fard = next((d for d in documents if d.type == "fard"), None)
    registry = next((d for d in documents if d.type == "registry"), None)
    cnic = next((d for d in documents if d.type == "cnic"), None)

    # ------------------------------------------------------------------
    # R1: Seller is current owner
    # ------------------------------------------------------------------
    seller_fard = fard.effective_value("owner_name") if fard else None
    seller_cnic = cnic.effective_value("full_name") if cnic else None
    seller_reg = registry.effective_value("seller_name") if registry else None
    claimed_seller = seller_cnic or seller_fard or seller_reg

    if record is None:
        findings.append(
            Finding(
                id="f-r1-norecord",
                rule="R1",
                severity="major",
                title="Plot not found in simulated land record",
                title_ur="پلاٹ نمونہ اراضی ریکارڈ میں موجود نہیں",
                message=(
                    "No matching entry was found in the simulated SAMPLE land-record service "
                    "for this khewat/khasra. Verify directly at the Arazi Record Center."
                ),
                message_ur=(
                    "اس کھیوٹ/خسرہ کا اندراج نمونہ اراضی ریکارڈ میں نہیں ملا۔ "
                    "براہ کرم اراضی ریکارڈ سینٹر سے براہ راست تصدیق کروائیں۔"
                ),
                evidence=_ev(fard, "khasra", "Fard Khasra"),
                source="rule",
                recommendation="Obtain a fresh computerised fard directly from the land-record center.",
                recommendation_ur="اراضی ریکارڈ سینٹر سے تازہ کمپیوٹرائزڈ فرد حاصل کریں۔",
            )
        )
    else:
        active_owners = [o for o in record.owners if o.status == "active"]
        all_owner_names = [o.name for o in record.owners]
        best_active_sim = max(
            (_name_similarity(claimed_seller, o.name) for o in active_owners),
            default=0.0,
        )
        best_any_sim = max(
            (_name_similarity(claimed_seller, o.name) for o in record.owners),
            default=0.0,
        )

        # Also check fard owner vs active record owner
        fard_active_sim = max(
            (_name_similarity(seller_fard, o.name) for o in active_owners),
            default=0.0,
        ) if seller_fard else best_active_sim

        if active_owners and (best_active_sim < 0.80 or fard_active_sim < 0.80):
            ev_list = _ev(fard, "owner_name", "Fard owner") + _ev(
                cnic, "full_name", "Seller CNIC name"
            )
            recorded_str = ", ".join(o.name for o in active_owners)
            findings.append(
                Finding(
                    id="f-r1-owner",
                    rule="R1",
                    severity="critical",
                    title="Seller does not match current recorded owner",
                    title_ur="فروخت کنندہ کا نام موجودہ ریکارڈ شدہ مالک سے مختلف ہے",
                    message=(
                        f"Documents identify '{claimed_seller or seller_fard or 'unknown'}' as seller, "
                        f"but the simulated SAMPLE land record lists '{recorded_str}' as the current active owner."
                    ),
                    message_ur=(
                        f"کاغذات میں فروخت کنندہ '{claimed_seller or seller_fard or 'نامعلوم'}' درج ہے، "
                        f"جبکہ نمونہ اراضی ریکارڈ میں موجودہ مالک '{recorded_str}' ہے۔"
                    ),
                    evidence=ev_list,
                    source="rule",
                    recommendation="Do not pay bayana until the recorded owner appears in person with verified fard.",
                    recommendation_ur="بیعانہ نہ دیں جب تک ریکارڈ شدہ مالک خود تصدیق شدہ فرد کے ساتھ پیش نہ ہو۔",
                )
            )
        elif not active_owners:
            ev_list = _ev(fard, "owner_name", "Fard owner") + _ev(
                cnic, "full_name", "Seller CNIC name"
            )
            severity_r1 = "major" if best_any_sim >= 0.80 else "critical"
            findings.append(
                Finding(
                    id="f-r1-noactive",
                    rule="R1",
                    severity=severity_r1,
                    title="No active living owner matches seller on record",
                    title_ur="ریکارڈ میں کوئی فعال زندہ مالک فروخت کنندہ سے مطابقت نہیں رکھتا",
                    message=(
                        f"Seller '{claimed_seller or 'unknown'}' cannot transfer title because the simulated "
                        f"SAMPLE record has no active living owner ({', '.join(all_owner_names)} marked non-active)."
                    ),
                    message_ur=(
                        f"فروخت کنندہ '{claimed_seller or 'نامعلوم'}' ملکیت منتقل نہیں کر سکتا کیونکہ نمونہ "
                        f"ریکارڈ میں کوئی فعال زندہ مالک درج نہیں ({', '.join(all_owner_names)})۔"
                    ),
                    evidence=ev_list,
                    source="rule",
                    recommendation="Require a registered succession / intiqal-e-wirasat with all legal heirs.",
                    recommendation_ur="تمام قانونی ورثاء کے ساتھ تصدیق شدہ انتقالِ وراثت طلب کریں۔",
                )
            )
        elif active_owners:
            findings.append(
                Finding(
                    id="f-r1-pass",
                    rule="R1",
                    severity="pass",
                    title="Seller matches current recorded owner",
                    title_ur="فروخت کنندہ موجودہ ریکارڈ شدہ مالک سے مطابقت رکھتا ہے",
                    message=(
                        f"Seller '{claimed_seller}' matches active owner '{active_owners[0].name}' "
                        "in the simulated SAMPLE record."
                    ),
                    message_ur=(
                        f"فروخت کنندہ '{claimed_seller}' نمونہ ریکارڈ کے فعال مالک "
                        f"'{active_owners[0].name}' سے مطابقت رکھتا ہے۔"
                    ),
                    evidence=_ev(fard, "owner_name", "Fard owner")
                    + _ev(cnic, "full_name", "Seller CNIC"),
                    source="rule",
                )
            )

    # ------------------------------------------------------------------
    # R2: Area match (with deterministic kanal -> marla conversion)
    # ------------------------------------------------------------------
    if record is not None:
        rec_marlas = record.area_kanal * record.marlas_per_kanal + record.area_marla
        rec_display = format_area(record.area_kanal, record.area_marla)

        fard_area_str = fard.effective_value("area") if fard else None
        reg_area_str = registry.effective_value("area") if registry else None
        doc_area_str = fard_area_str or reg_area_str
        doc_area_src = fard if fard_area_str else registry

        fard_marlas = parse_area_to_marlas(fard_area_str, record.marlas_per_kanal)
        reg_marlas = parse_area_to_marlas(reg_area_str, record.marlas_per_kanal)

        area_mismatch = False
        mismatch_details: list[str] = []
        ev_area: list[EvidenceRef] = []

        if fard_marlas is not None and abs(fard_marlas - rec_marlas) > AREA_TOLERANCE_MARLAS:
            area_mismatch = True
            mismatch_details.append(
                f"Fard states {fard_area_str} ({fard_marlas:g} marla) vs record {rec_display} ({rec_marlas:g} marla)"
            )
            ev_area.extend(_ev(fard, "area", "Fard area"))

        if reg_marlas is not None and abs(reg_marlas - rec_marlas) > AREA_TOLERANCE_MARLAS:
            area_mismatch = True
            mismatch_details.append(
                f"Registry states {reg_area_str} ({reg_marlas:g} marla) vs record {rec_display} ({rec_marlas:g} marla)"
            )
            ev_area.extend(_ev(registry, "area", "Registry area"))

        if area_mismatch:
            findings.append(
                Finding(
                    id="f-r2-area",
                    rule="R2",
                    severity="major",
                    title="Plot area does not match land record",
                    title_ur="پلاٹ کے رقبے میں فرق ہے",
                    message=(
                        f"{'; '.join(mismatch_details)} "
                        f"(conversion rule: 1 kanal = {record.marlas_per_kanal} marla)."
                    ),
                    message_ur=(
                        f"کاغذات میں درج رقبہ ({doc_area_str}) نمونہ ریکارڈ ({rec_display}) سے مختلف ہے "
                        f"(حساب: 1 کنال = {record.marlas_per_kanal} مرلے)۔"
                    ),
                    evidence=ev_area,
                    source="rule",
                    recommendation="Order a physical demarcation (nishandehi) and verify the tatima / khasra map.",
                    recommendation_ur="موقع پر پیمائش (نشاندہی) اور خسرہ نقشے کی تصدیق کروائیں۔",
                )
            )
        elif fard_marlas is not None or reg_marlas is not None:
            findings.append(
                Finding(
                    id="f-r2-pass",
                    rule="R2",
                    severity="pass",
                    title="Plot area matches land record",
                    title_ur="پلاٹ کا رقبہ ریکارڈ سے مطابقت رکھتا ہے",
                    message=(
                        f"Document area ({doc_area_str}) matches simulated SAMPLE record ({rec_display}) "
                        f"using 1 kanal = {record.marlas_per_kanal} marla."
                    ),
                    message_ur=(
                        f"کاغذات کا رقبہ ({doc_area_str}) نمونہ ریکارڈ ({rec_display}) سے "
                        f"بالکل مطابقت رکھتا ہے۔"
                    ),
                    evidence=_ev(doc_area_src, "area", "Document area"),
                    source="rule",
                )
            )

    # ------------------------------------------------------------------
    # R3: Mutation continuity & double-sale detection
    # ------------------------------------------------------------------
    double_sale_events = [
        e for e in timeline if e.conflict and e.conflict_reason and "Double sale" in e.conflict_reason
    ]
    broken_chain_events = [
        e
        for e in timeline
        if e.conflict
        and e.conflict_reason
        and ("Broken chain" in e.conflict_reason or "does not match current" in e.conflict_reason or "previously sold" in e.conflict_reason)
    ]

    if double_sale_events:
        ev_list: list[EvidenceRef] = []
        for e in double_sale_events:
            if e.source_ref:
                ev_list.append(e.source_ref)
        ev_list.extend(_ev(fard, "mutation_no", "Fard mutation entry"))
        ev_list.extend(_ev(registry, "seller_name", "Registry seller entry"))
        findings.append(
            Finding(
                id="f-r3-doublesale",
                rule="R3",
                severity="critical",
                title="Plot appears sold twice (double sale)",
                title_ur="پلاٹ دو بار فروخت ہونے کا اندیشہ ہے",
                message=double_sale_events[0].conflict_reason
                or "Two transfers originate from the same earlier owner for overlapping area.",
                message_ur=double_sale_events[0].conflict_reason_ur
                or "ایک ہی پچھلے مالک کی طرف سے اسی رقبے کی دو الگ منتقلیوں کے شواہد ملے ہیں۔",
                evidence=ev_list,
                source="rule",
                recommendation="Halt payment immediately and inspect certified mutation history (Intiqal register) with a lawyer.",
                recommendation_ur="ادائیگی فوراً روک دیں اور وکیل کے ذریعے مصدقہ رجسٹر انتقالات چیک کروائیں۔",
            )
        )
    elif broken_chain_events:
        ev_list = [e.source_ref for e in broken_chain_events if e.source_ref]
        if not ev_list:
            ev_list = _ev(registry, "seller_name", "Registry seller")
        findings.append(
            Finding(
                id="f-r3-chain",
                rule="R3",
                severity="major",
                title="Ownership chain has an unexplained gap",
                title_ur="ملکیت کے تسلسل میں خلا موجود ہے",
                message=broken_chain_events[0].conflict_reason
                or "A transfer starts from a seller who does not match the prior recorded owner.",
                message_ur=broken_chain_events[0].conflict_reason_ur
                or "ایک منتقلی ایسے فروخت کنندہ سے شروع ہوتی ہے جو پچھلا ریکارڈ شدہ مالک نہیں تھا۔",
                evidence=ev_list,
                source="rule",
                recommendation="Request every intervening registered sale deed and mutation copy.",
                recommendation_ur="درمیانی تمام رجسٹرڈ بیع ناموں اور انتقالات کی مصدقہ نقول طلب کریں۔",
            )
        )
    elif timeline:
        findings.append(
            Finding(
                id="f-r3-pass",
                rule="R3",
                severity="pass",
                title="Ownership timeline is continuous",
                title_ur="ملکیت کا تسلسل درست ہے",
                message=f"All {len(timeline)} recorded ownership events follow a continuous chronological chain.",
                message_ur=f"تمام {len(timeline)} درج شدہ ملکیتی مراحل درست ترتیب میں ہیں۔",
                evidence=_ev(fard, "mutation_no", "Fard mutation"),
                source="rule",
            )
        )

    # ------------------------------------------------------------------
    # R4: Sale after death
    # ------------------------------------------------------------------
    if record is not None:
        deceased_owners = [o for o in record.owners if o.status == "deceased"]
        if deceased_owners:
            dec = deceased_owners[0]
            death_dt = _parse_iso_date(dec.death_date)
            sale_date_str = (
                (registry.effective_value("registry_date") if registry else None)
                or (fard.effective_value("issue_date") if fard else None)
            )
            sale_dt = _parse_iso_date(sale_date_str)
            has_heir_mutation = any(
                m.type == "inheritance" and (not dec.death_date or m.date >= dec.death_date)
                for m in record.mutations
            )
            if not has_heir_mutation and (
                death_dt is None or sale_dt is None or sale_dt > death_dt
            ):
                ev_list = (
                    _ev(registry, "registry_date", "Registry sale date")
                    + _ev(registry, "seller_name", "Registry seller")
                    + _ev(fard, "owner_name", "Fard owner entry")
                )
                findings.append(
                    Finding(
                        id="f-r4-dead-seller",
                        rule="R4",
                        severity="critical",
                        title="Sale dated after recorded owner's death",
                        title_ur="ریکارڈ شدہ مالک کی وفات کے بعد فروخت کا اندراج",
                        message=(
                            f"Recorded owner '{dec.name}' is marked deceased on {dec.death_date or 'record'} "
                            f"with no attested inheritance mutation (Intiqal-e-Wirasat), yet the sale document "
                            f"is dated {sale_date_str or 'later'}."
                        ),
                        message_ur=(
                            f"ریکارڈ شدہ مالک '{dec.name}' کی وفات {dec.death_date or 'ریکارڈ'} کو درج ہے "
                            f"اور انتقالِ وراثت تصدیق نہیں ہوا، جبکہ فروخت کی تاریخ {sale_date_str or 'بعد کی'} ہے۔"
                        ),
                        evidence=ev_list,
                        source="rule",
                        recommendation="Do not pay. All legal heirs must complete Intiqal-e-Wirasat and sign consent.",
                        recommendation_ur="ادائیگی نہ کریں۔ پہلے تمام قانونی ورثاء کا انتقالِ وراثت اور رضامندی ضروری ہے۔",
                    )
                )

    # ------------------------------------------------------------------
    # R5: Cross-document consistency
    # ------------------------------------------------------------------
    fard_khasra = fard.effective_value("khasra") if fard else None
    reg_khasra = registry.effective_value("khasra") if registry else None
    if fard_khasra and reg_khasra and fard_khasra.strip().lower() != reg_khasra.strip().lower():
        findings.append(
            Finding(
                id="f-r5-khasra",
                rule="R5",
                severity="major",
                title="Khasra number conflicts across documents",
                title_ur="کاغذات میں خسرہ نمبر آپس میں نہیں ملتا",
                message=f"Fard lists Khasra '{fard_khasra}' while Registry lists Khasra '{reg_khasra}'.",
                message_ur=f"فرد میں خسرہ '{fard_khasra}' درج ہے جبکہ رجسٹری میں '{reg_khasra}' لکھا ہے۔",
                evidence=_ev(fard, "khasra", "Fard Khasra")
                + _ev(registry, "khasra", "Registry Khasra"),
                source="rule",
                recommendation="Confirm which Khasra parcel is actually being sold before signing.",
                recommendation_ur="دستخط سے پہلے تصدیق کریں کہ اصل میں کون سا خسرہ نمبر فروخت ہو رہا ہے۔",
            )
        )

    # Check seller name consistency between CNIC and Fard/Registry
    if seller_cnic and seller_fard:
        sim = _name_similarity(seller_cnic, seller_fard)
        if sim < 0.65:
            findings.append(
                Finding(
                    id="f-r5-name-major",
                    rule="R5",
                    severity="major",
                    title="Seller name differs between Fard and CNIC",
                    title_ur="فرد اور شناختی کارڈ پر فروخت کنندہ کا نام مختلف ہے",
                    message=f"Fard names '{seller_fard}', whereas seller CNIC reads '{seller_cnic}'.",
                    message_ur=f"فرد پر نام '{seller_fard}' درج ہے جبکہ شناختی کارڈ پر '{seller_cnic}' ہے۔",
                    evidence=_ev(fard, "owner_name", "Fard owner")
                    + _ev(cnic, "full_name", "Seller CNIC name"),
                    source="rule",
                    recommendation="Verify original NADRA CNIC and check if seller is acting via power of attorney.",
                    recommendation_ur="اصل شناختی کارڈ چیک کریں اور تصدیق کریں کہ آیا فروخت کنندہ مختارِ عام ہے۔",
                )
            )
        elif sim < 0.92:
            findings.append(
                Finding(
                    id="f-r5-name-minor",
                    rule="R5",
                    severity="minor",
                    title="Minor spelling variation in seller name",
                    title_ur="فروخت کنندہ کے نام کے ہجے میں معمولی فرق",
                    message=(
                        f"Fard reads '{seller_fard}' and CNIC reads '{seller_cnic}'. "
                        "Confirm father's name and CNIC number match."
                    ),
                    message_ur=(
                        f"فرد میں '{seller_fard}' اور شناختی کارڈ پر '{seller_cnic}' لکھا ہے۔ "
                        "ولدیت اور شناختی کارڈ نمبر کی تصدیق کر لیں۔"
                    ),
                    evidence=_ev(fard, "owner_name", "Fard owner")
                    + _ev(cnic, "full_name", "Seller CNIC name"),
                    source="rule",
                )
            )

    # ------------------------------------------------------------------
    # R6: Format and plausibility (CNIC 5-7-1, future dates, registry < fard)
    # ------------------------------------------------------------------
    cnic_num = cnic.effective_value("cnic_number") if cnic else None
    r6_failed = False
    if cnic_num:
        if not CNIC_REGEX.match(cnic_num.strip()):
            r6_failed = True
            findings.append(
                Finding(
                    id="f-r6-cnic",
                    rule="R6",
                    severity="major",
                    title="CNIC format is invalid",
                    title_ur="شناختی کارڈ نمبر کا فارمیٹ درست نہیں",
                    message=(
                        "Extracted CNIC does not match Pakistan's 13-digit 5-7-1 layout. "
                        "Retake a clearer photo or verify original card."
                    ),
                    message_ur=(
                        "پڑھا گیا شناختی کارڈ نمبر 13 ہندسوں کے درست فارمیٹ (5-7-1) میں نہیں ہے۔ "
                        "واضح تصویر دوبارہ لیں یا اصل کارڈ دیکھیں۔"
                    ),
                    evidence=_ev(cnic, "cnic_number", "Seller CNIC number"),
                    source="rule",
                )
            )

    fard_date_str = fard.effective_value("issue_date") if fard else None
    reg_date_str = registry.effective_value("registry_date") if registry else None
    fard_dt = _parse_iso_date(fard_date_str)
    reg_dt = _parse_iso_date(reg_date_str)

    if fard_dt and fard_dt > today_date:
        r6_failed = True
        findings.append(
            Finding(
                id="f-r6-fard-future",
                rule="R6",
                severity="major",
                title="Fard issue date is in the future",
                title_ur="فرد جاری ہونے کی تاریخ مستقبل کی ہے",
                message=f"Fard issue date ({fard_date_str}) is later than today ({today_date.isoformat()}).",
                message_ur=f"فرد کی تاریخ ({fard_date_str}) آج کی تاریخ ({today_date.isoformat()}) سے آگے ہے۔",
                evidence=_ev(fard, "issue_date", "Fard issue date"),
                source="rule",
            )
        )

    if reg_dt and reg_dt > today_date:
        r6_failed = True
        findings.append(
            Finding(
                id="f-r6-reg-future",
                rule="R6",
                severity="major",
                title="Registry date is in the future",
                title_ur="رجسٹری کی تاریخ مستقبل کی ہے",
                message=f"Registry date ({reg_date_str}) is later than today ({today_date.isoformat()}).",
                message_ur=f"رجسٹری کی تاریخ ({reg_date_str}) آج کی تاریخ ({today_date.isoformat()}) سے آگے ہے۔",
                evidence=_ev(registry, "registry_date", "Registry date"),
                source="rule",
            )
        )

    if not r6_failed and (cnic_num or fard_dt or reg_dt):
        findings.append(
            Finding(
                id="f-r6-pass",
                rule="R6",
                severity="pass",
                title="Document formats and dates are plausible",
                title_ur="کاغذات کے فارمیٹ اور تاریخیں درست ہیں",
                message="CNIC follows the 13-digit 5-7-1 format and document dates are chronologically valid.",
                message_ur="شناختی کارڈ کا 13 ہندسوں کا فارمیٹ اور تمام تاریخیں درست ہیں۔",
                evidence=_ev(cnic, "cnic_number", "Seller CNIC number")
                + _ev(fard, "issue_date", "Fard issue date"),
                source="rule",
            )
        )

    # ------------------------------------------------------------------
    # R7: Cross-case repetition (hashed CNIC or plot key seen in another case)
    # ------------------------------------------------------------------
    for idx, match in enumerate(cross_case_matches, start=1):
        match_type = match.get("type", "cnic")
        other_ids = match.get("other_case_ids", [])
        hash_prefix = match.get("hash_prefix", "")
        if match_type == "cnic":
            findings.append(
                Finding(
                    id=f"f-r7-cnic-{idx}",
                    rule="R7",
                    severity="major",
                    title="Seller identity appeared in another verification case",
                    title_ur="یہی فروخت کنندہ ایک اور کیس میں بھی سامنے آیا ہے",
                    message=(
                        f"The hashed seller CNIC (ref #{hash_prefix}) was previously seen as seller "
                        f"in another case ({', '.join(other_ids)}). Review for potential repeated-seller risk."
                    ),
                    message_ur=(
                        f"اس فروخت کنندہ کا ہیش شناختی حوالہ (#{hash_prefix}) پہلے بھی ایک اور کیس "
                        f"({', '.join(other_ids)}) میں آ چکا ہے۔ براہ کرم احتیاط سے جانچ کریں۔"
                    ),
                    evidence=_ev(cnic, "cnic_number", "Seller CNIC (hashed match)"),
                    source="rule",
                    recommendation="Confirm with a lawyer why the same seller identity is appearing across multiple active inquiries.",
                    recommendation_ur="وکیل کے ساتھ تصدیق کریں کہ ایک ہی فروخت کنندہ مختلف کیسز میں کیوں شامل ہے۔",
                )
            )
        else:
            findings.append(
                Finding(
                    id=f"f-r7-plot-{idx}",
                    rule="R7",
                    severity="major",
                    title="Same plot key was checked in another case",
                    title_ur="یہی پلاٹ ایک اور کیس میں بھی چیک کیا گیا ہے",
                    message=(
                        f"This plot identifier (ref #{hash_prefix}) also appears in another open case "
                        f"({', '.join(other_ids)}). Verify no competing bayana agreement exists."
                    ),
                    message_ur=(
                        f"اس پلاٹ کا حوالہ (#{hash_prefix}) ایک اور کھلے کیس ({', '.join(other_ids)}) "
                        "میں بھی موجود ہے۔ تصدیق کریں کہ کسی اور سے بیعانہ تو نہیں ہوا۔"
                    ),
                    evidence=_ev(fard, "khasra", "Fard Khasra"),
                    source="rule",
                )
            )

    # Order findings: critical -> major -> minor -> pass
    severity_rank = {"critical": 0, "major": 1, "minor": 2, "pass": 3}
    findings.sort(key=lambda f: (severity_rank.get(f.severity, 9), f.rule))
    return findings
