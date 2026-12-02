"""Unit tests for the deterministic Ownership Timeline builder."""

from app.models import (
    DocumentRecord,
    ExtractedField,
    LandRecordMutation,
    LandRecordOwner,
    SimulatedLandRecord,
)
from app.services.timeline import build_timeline


def test_double_sale_marks_conflict_in_timeline():
    rec = SimulatedLandRecord(
        plot_key="lahore:mauza:1:1",
        district="Lahore",
        mauza="Mauza",
        khewat="1",
        khasra="1",
        area_kanal=0,
        area_marla=8,
        owners=[LandRecordOwner(name="Nadeem Aslam", status="active")],
        mutations=[
            LandRecordMutation(
                no="M1", date="2016-01-01", type="sale", from_party="A", to_party="Haji Saeed", area_marla=8
            ),
            LandRecordMutation(
                no="M2", date="2022-01-01", type="sale", from_party="Haji Saeed", to_party="Nadeem Aslam", area_marla=8
            ),
            LandRecordMutation(
                no="M3", date="2024-02-01", type="sale", from_party="Haji Saeed", to_party="Kamran", area_marla=8
            ),
        ],
    )
    events = build_timeline([], rec)
    assert len(events) == 3
    assert not events[0].conflict
    assert not events[1].conflict
    assert events[2].conflict
    assert "Double sale" in (events[2].conflict_reason or "")


def test_sale_after_death_marks_conflict_on_registry_event():
    rec = SimulatedLandRecord(
        plot_key="rwp:chaklala:88:654/3",
        district="Rawalpindi",
        mauza="Chaklala",
        khewat="88",
        khasra="654/3",
        area_kanal=1,
        area_marla=0,
        owners=[
            LandRecordOwner(
                name="Bashir Ahmad", status="deceased", death_date="2021-05-03"
            )
        ],
        mutations=[
            LandRecordMutation(
                no="M1", date="2011-09-10", type="sale", from_party="Zafar", to_party="Bashir Ahmad", area_kanal=1
            ),
            LandRecordMutation(
                no="D1", date="2021-05-03", type="death", from_party="Bashir Ahmad", to_party="Pending Heirs", area_kanal=1
            ),
        ],
    )
    reg = DocumentRecord(
        doc_id="reg-1",
        case_id="c-1",
        type="registry",
        filename="reg.png",
        storage_path="x",
        extracted={
            "registry_date": ExtractedField(value="2024-01-20", confidence=0.95),
            "seller_name": ExtractedField(value="Bashir Ahmad", confidence=0.95),
            "buyer_name": ExtractedField(value="Imran Malik", confidence=0.95),
            "area": ExtractedField(value="1 kanal", confidence=0.95),
        },
    )
    events = build_timeline([reg], rec)
    proposed = [e for e in events if e.event_type == "proposed_sale"]
    assert len(proposed) == 1
    assert proposed[0].conflict
    assert "deceased" in (proposed[0].conflict_reason or "").lower()
