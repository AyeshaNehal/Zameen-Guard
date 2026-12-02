"""Known-answer unit tests for Rules R1 to R7 (Build Plan Section 9)."""

from datetime import date

from app.models import (
    DocumentRecord,
    ExtractedField,
    LandRecordMutation,
    LandRecordOwner,
    SimulatedLandRecord,
)
from app.services.rules import run_rules
from app.services.timeline import build_timeline


def _doc(doc_type: str, fields: dict[str, str]) -> DocumentRecord:
    return DocumentRecord(
        doc_id=f"doc-{doc_type}",
        case_id="test-case",
        type=doc_type,  # type: ignore
        filename=f"{doc_type}.png",
        storage_path="local",
        extracted={
            k: ExtractedField(value=v, confidence=0.95, page=1, bbox=[0.1, 0.1, 0.9, 0.2])
            for k, v in fields.items()
        },
    )


def _clean_record() -> SimulatedLandRecord:
    return SimulatedLandRecord(
        plot_key="lahore:chak:104:412/1",
        district="Lahore",
        mauza="Chak Shahzad",
        khewat="104",
        khasra="412/1",
        area_kanal=0,
        area_marla=10,
        marlas_per_kanal=20,
        owners=[LandRecordOwner(name="Tariq Mahmood", status="active")],
        mutations=[
            LandRecordMutation(
                no="INT-1", date="2019-11-18", type="sale", from_party="Sajjad", to_party="Tariq Mahmood", area_marla=10
            )
        ],
    )


def test_clean_case_passes_all_rules():
    rec = _clean_record()
    docs = [
        _doc("fard", {"owner_name": "Tariq Mahmood", "khasra": "412/1", "area": "10 marla", "issue_date": "2024-11-10", "mutation_no": "INT-1"}),
        _doc("registry", {"seller_name": "Tariq Mahmood", "buyer_name": "Buyer", "khasra": "412/1", "area": "10 marla", "registry_date": "2024-11-14"}),
        _doc("cnic", {"full_name": "Tariq Mahmood", "cnic_number": "35201-0000104-1"}),
    ]
    tl = build_timeline(docs, rec)
    findings = run_rules(tl, docs, rec, cross_case_matches=[], today=date(2026, 12, 2))
    assert all(f.severity == "pass" for f in findings)


def test_r1_seller_mismatch_fires_critical():
    rec = _clean_record()
    docs = [
        _doc("fard", {"owner_name": "Wrong Seller", "khasra": "412/1", "area": "10 marla"}),
        _doc("cnic", {"full_name": "Wrong Seller", "cnic_number": "35201-0000104-1"}),
    ]
    tl = build_timeline(docs, rec)
    findings = run_rules(tl, docs, rec, today=date(2026, 12, 2))
    r1 = [f for f in findings if f.rule == "R1"]
    assert len(r1) == 1 and r1[0].severity == "critical"


def test_r2_area_mismatch_and_kanal_conversion():
    rec = _clean_record()
    rec.area_kanal = 1
    rec.area_marla = 0  # 20 marlas
    docs_ok = [_doc("fard", {"owner_name": "Tariq Mahmood", "area": "20 marla"})]
    f_ok = run_rules([], docs_ok, rec, today=date(2026, 12, 2))
    assert any(f.rule == "R2" and f.severity == "pass" for f in f_ok)

    docs_bad = [_doc("fard", {"owner_name": "Tariq Mahmood", "area": "1 kanal 4 marla"})]
    f_bad = run_rules([], docs_bad, rec, today=date(2026, 12, 2))
    assert any(f.rule == "R2" and f.severity == "major" for f in f_bad)


def test_r4_sale_after_death_fires_critical():
    rec = _clean_record()
    rec.owners = [LandRecordOwner(name="Bashir Ahmad", status="deceased", death_date="2021-05-03")]
    docs = [
        _doc("fard", {"owner_name": "Bashir Ahmad", "area": "10 marla", "issue_date": "2024-01-15"}),
        _doc("registry", {"seller_name": "Bashir Ahmad", "registry_date": "2024-01-20", "area": "10 marla"}),
    ]
    tl = build_timeline(docs, rec)
    findings = run_rules(tl, docs, rec, today=date(2026, 12, 2))
    assert any(f.rule == "R4" and f.severity == "critical" for f in findings)


def test_r5_khasra_conflict_fires_major():
    rec = _clean_record()
    docs = [
        _doc("fard", {"owner_name": "Tariq Mahmood", "khasra": "412/1", "area": "10 marla"}),
        _doc("registry", {"seller_name": "Tariq Mahmood", "khasra": "999/9", "area": "10 marla"}),
    ]
    findings = run_rules([], docs, rec, today=date(2026, 12, 2))
    assert any(f.rule == "R5" and f.severity == "major" for f in findings)


def test_r6_invalid_cnic_and_future_date_fire():
    rec = _clean_record()
    docs = [
        _doc("fard", {"owner_name": "Tariq Mahmood", "area": "10 marla", "issue_date": "2029-01-01"}),
        _doc("cnic", {"full_name": "Tariq Mahmood", "cnic_number": "12345-BAD"}),
    ]
    findings = run_rules([], docs, rec, today=date(2026, 12, 2))
    r6 = [f for f in findings if f.rule == "R6"]
    assert len(r6) == 2
    assert all(f.severity == "major" for f in r6)


def test_r7_cross_case_repetition_fires_major():
    rec = _clean_record()
    docs = [_doc("cnic", {"full_name": "Tariq Mahmood", "cnic_number": "35201-0000104-1"})]
    matches = [{"type": "cnic", "hash_prefix": "abcdef123456", "other_case_ids": ["ZG-PRIOR-1"]}]
    findings = run_rules([], docs, rec, cross_case_matches=matches, today=date(2026, 12, 2))
    assert any(f.rule == "R7" and f.severity == "major" for f in findings)
