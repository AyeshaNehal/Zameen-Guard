"""Deterministic Ownership Timeline Builder.

Builds an ordered chronological chain of ownership events from the simulated
land-record mutations and uploaded documents (registry/sale deed and fard),
marking conflicts (double sale, sale after death, broken chain) explicitly.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Optional

from app.models import (
    DocumentRecord,
    EvidenceRef,
    SimulatedLandRecord,
    TimelineEvent,
)
from app.services.records_sim import format_area, parse_area_to_marlas


def _names_similar(a: Optional[str], b: Optional[str], threshold: float = 0.78) -> bool:
    if not a or not b:
        return False
    na = " ".join(a.lower().replace(".", " ").split())
    nb = " ".join(b.lower().replace(".", " ").split())
    if na == nb or na in nb or nb in na:
        return True
    return SequenceMatcher(None, na, nb).ratio() >= threshold


def _doc_evidence(doc: Optional[DocumentRecord], field_name: str, label: str) -> Optional[EvidenceRef]:
    if not doc:
        return None
    f = doc.extracted.get(field_name)
    return EvidenceRef(
        doc_id=doc.doc_id,
        doc_type=doc.type,
        field=field_name,
        page=f.page if f else 1,
        bbox=f.bbox if f else None,
        label=label,
        excerpt=doc.effective_value(field_name),
        confidence=f.confidence if f else None,
    )


def build_timeline(
    documents: list[DocumentRecord],
    record: Optional[SimulatedLandRecord],
) -> list[TimelineEvent]:
    """Construct ordered ownership timeline with conflict flags."""
    events: list[TimelineEvent] = []
    fard = next((d for d in documents if d.type == "fard"), None)
    registry = next((d for d in documents if d.type == "registry"), None)

    deceased_owners: dict[str, str] = {}
    if record:
        for owner in record.owners:
            if owner.status == "deceased" and owner.death_date:
                deceased_owners[owner.name.lower()] = owner.death_date

    # Track prior sales by seller to flag double-sale conflicts
    sold_by_owner: dict[str, tuple[str, str, float]] = {}
    current_owner: Optional[str] = None

    if record:
        sorted_muts = sorted(record.mutations, key=lambda m: m.date or "9999-99-99")
        for idx, mut in enumerate(sorted_muts, start=1):
            area_marlas = mut.area_kanal * record.marlas_per_kanal + mut.area_marla
            conflict = False
            conflict_reason: Optional[str] = None
            conflict_reason_ur: Optional[str] = None

            if mut.type == "sale" and mut.from_party:
                seller_key = mut.from_party.strip().lower()
                if seller_key in sold_by_owner:
                    prev_date, prev_buyer, _ = sold_by_owner[seller_key]
                    conflict = True
                    conflict_reason = (
                        f"Double sale conflict: {mut.from_party} already transferred this plot "
                        f"to {prev_buyer} on {prev_date}."
                    )
                    conflict_reason_ur = (
                        f"دوہری فروخت کا تضاد: {mut.from_party} یہ پلاٹ پہلے ہی {prev_date} "
                        f"کو {prev_buyer} کو فروخت کر چکے تھے۔"
                    )
                elif current_owner and not _names_similar(mut.from_party, current_owner):
                    conflict = True
                    conflict_reason = (
                        f"Broken chain: transfer lists {mut.from_party} as seller, "
                        f"but prior recorded owner was {current_owner}."
                    )
                    conflict_reason_ur = (
                        f"ملکیت کا تسلسل ٹوٹا ہوا ہے: فروخت کنندہ {mut.from_party} درج ہے "
                        f"جبکہ پچھلا مالک {current_owner} تھا۔"
                    )

                # Check sale after death
                for dec_name, death_date in deceased_owners.items():
                    if _names_similar(mut.from_party, dec_name) and mut.date > death_date:
                        conflict = True
                        conflict_reason = (
                            f"Sale after death: owner {mut.from_party} was recorded deceased "
                            f"on {death_date}, before transfer date {mut.date}."
                        )
                        conflict_reason_ur = (
                            f"وفات کے بعد فروخت: مالک {mut.from_party} کی وفات {death_date} "
                            f"کو درج ہوئی تھی، جو اس منتقلی ({mut.date}) سے پہلے ہے۔"
                        )

                if not conflict:
                    sold_by_owner[seller_key] = (
                        mut.date,
                        mut.to_party or "unknown",
                        area_marlas,
                    )

            if mut.type in {"allotment", "inheritance", "sale", "gift"} and mut.to_party and not conflict:
                current_owner = mut.to_party

            # Link conflicting mutation to fard/registry evidence when available
            src_ref = None
            if conflict and fard:
                src_ref = _doc_evidence(fard, "mutation_no", f"Fard ({mut.no})")
            elif mut.type == "death" and fard:
                src_ref = _doc_evidence(fard, "owner_name", "Fard owner entry")

            events.append(
                TimelineEvent(
                    id=f"tl-rec-{idx}",
                    date=mut.date or "unknown",
                    event_type=mut.type,
                    from_party=mut.from_party,
                    to_party=mut.to_party,
                    area_kanal=mut.area_kanal,
                    area_marla=mut.area_marla,
                    area_display=format_area(mut.area_kanal, mut.area_marla),
                    mutation_no=mut.no,
                    source_label=f"Simulated Record (SAMPLE) · {mut.no}",
                    source_ref=src_ref,
                    conflict=conflict,
                    conflict_reason=conflict_reason,
                    conflict_reason_ur=conflict_reason_ur,
                )
            )

    # Append proposed / uploaded registry sale deed event if present
    if registry:
        reg_date = registry.effective_value("registry_date") or "unknown"
        reg_seller = registry.effective_value("seller_name")
        reg_buyer = registry.effective_value("buyer_name") or "Proposed Buyer"
        reg_area_str = registry.effective_value("area") or (
            fard.effective_value("area") if fard else ""
        )
        reg_marlas = parse_area_to_marlas(reg_area_str) or 0.0
        reg_no = registry.effective_value("registry_no")

        # Only append if not already represented identically in mutations
        already_listed = any(
            e.date == reg_date
            and _names_similar(e.from_party, reg_seller)
            and _names_similar(e.to_party, reg_buyer)
            for e in events
        )
        if not already_listed and (reg_seller or reg_date != "unknown"):
            conflict = False
            conflict_reason = None
            conflict_reason_ur = None

            # Check if seller in registry is deceased
            if reg_seller:
                for dec_name, death_date in deceased_owners.items():
                    if _names_similar(reg_seller, dec_name) and (
                        reg_date == "unknown" or reg_date > death_date
                    ):
                        conflict = True
                        conflict_reason = (
                            f"Sale deed dated {reg_date} lists {reg_seller}, who is recorded "
                            f"deceased on {death_date} with no heir mutation."
                        )
                        conflict_reason_ur = (
                            f"رجسٹری بتاریخ {reg_date} میں فروخت کنندہ {reg_seller} درج ہے، "
                            f"جن کی وفات {death_date} کو ہو چکی ہے اور انتقالِ وراثت درج نہیں۔"
                        )

            # Check if seller already sold the plot earlier
            if not conflict and reg_seller:
                skey = reg_seller.strip().lower()
                if skey in sold_by_owner:
                    prev_date, prev_buyer, _ = sold_by_owner[skey]
                    conflict = True
                    conflict_reason = (
                        f"Uploaded deed lists {reg_seller}, who previously sold this plot "
                        f"to {prev_buyer} on {prev_date}."
                    )
                    conflict_reason_ur = (
                        f"اپلوڈ شدہ رجسٹری میں فروخت کنندہ {reg_seller} درج ہے، "
                        f"جنہوں نے یہ پلاٹ پہلے ہی {prev_date} کو {prev_buyer} کو فروخت کر دیا تھا۔"
                    )
                elif current_owner and not _names_similar(reg_seller, current_owner):
                    conflict = True
                    conflict_reason = (
                        f"Uploaded deed seller ({reg_seller}) does not match current "
                        f"recorded owner ({current_owner})."
                    )
                    conflict_reason_ur = (
                        f"رجسٹری کا فروخت کنندہ ({reg_seller}) موجودہ ریکارڈ شدہ مالک "
                        f"({current_owner}) سے مطابقت نہیں رکھتا۔"
                    )

            events.append(
                TimelineEvent(
                    id="tl-doc-registry",
                    date=reg_date,
                    event_type="proposed_sale",
                    from_party=reg_seller or "Unknown seller",
                    to_party=reg_buyer,
                    area_kanal=int(reg_marlas // 20),
                    area_marla=round(reg_marlas % 20, 2),
                    area_display=reg_area_str or "Unknown area",
                    mutation_no=reg_no,
                    source_label=f"Uploaded Registry / Sale Deed ({reg_no or 'document'})",
                    source_ref=_doc_evidence(registry, "seller_name", "Registry seller entry"),
                    conflict=conflict,
                    conflict_reason=conflict_reason,
                    conflict_reason_ur=conflict_reason_ur,
                )
            )

    # Sort known ISO dates chronologically, keeping 'unknown' at end
    events.sort(key=lambda e: (e.date == "unknown", e.date))
    return events
