"""Simulated Land-Record Service (clearly labelled SAMPLE).

Designed as a clean adapter seam: replacing this module with an official PLRA /
provincial land-record API changes configuration, not agent or rule logic.
All names, CNICs, plot numbers, and mutations are 100% synthetic.
"""

from __future__ import annotations

from typing import Any, Optional

from app.models import (
    DocumentRecord,
    LandRecordMutation,
    LandRecordOwner,
    SimulatedLandRecord,
    normalize_plot_key,
)


def _seed_records() -> dict[str, SimulatedLandRecord]:
    records = [
        # Case 1: Clean transfer (Green verdict)
        SimulatedLandRecord(
            plot_key=normalize_plot_key("Lahore", "Chak Shahzad", "104", "412/1"),
            district="Lahore",
            mauza="Chak Shahzad",
            khewat="104",
            khasra="412/1",
            area_kanal=0,
            area_marla=10,
            marlas_per_kanal=20,
            owners=[
                LandRecordOwner(
                    name="Tariq Mahmood",
                    father_name="Abdul Rasheed",
                    cnic_masked="35201-*******-1",
                    share="1/1",
                    status="active",
                )
            ],
            mutations=[
                LandRecordMutation(
                    no="INT-2015-0881",
                    date="2015-04-12",
                    type="allotment",
                    from_party="Housing Authority Sample Scheme",
                    to_party="Sajjad Hussain",
                    area_kanal=0,
                    area_marla=10,
                    notes="Initial synthetic allotment",
                ),
                LandRecordMutation(
                    no="INT-2019-3104",
                    date="2019-11-18",
                    type="sale",
                    from_party="Sajjad Hussain",
                    to_party="Tariq Mahmood",
                    area_kanal=0,
                    area_marla=10,
                    notes="Registered sale deed #4412",
                ),
            ],
            flags=[],
        ),
        # Case 2: Double sale + area mismatch + cross-case seller reuse (Red verdict)
        SimulatedLandRecord(
            plot_key=normalize_plot_key("Lahore", "Mauza Kahna Nau", "142", "1187/2"),
            district="Lahore",
            mauza="Mauza Kahna Nau",
            khewat="142",
            khasra="1187/2",
            area_kanal=0,
            area_marla=8,
            marlas_per_kanal=20,
            owners=[
                LandRecordOwner(
                    name="Nadeem Aslam",
                    father_name="Muhammad Aslam",
                    cnic_masked="35202-*******-5",
                    share="1/1",
                    status="active",
                )
            ],
            mutations=[
                LandRecordMutation(
                    no="INT-2009-0210",
                    date="2009-06-14",
                    type="inheritance",
                    from_party="Haji Abdul Rafiq (Late)",
                    to_party="Muhammad Rafiq",
                    area_kanal=0,
                    area_marla=8,
                    notes="Inheritance mutation",
                ),
                LandRecordMutation(
                    no="INT-2016-1445",
                    date="2016-03-22",
                    type="sale",
                    from_party="Muhammad Rafiq",
                    to_party="Haji Saeed Ahmad",
                    area_kanal=0,
                    area_marla=8,
                    notes="Sale to Haji Saeed Ahmad",
                ),
                LandRecordMutation(
                    no="INT-2022-5902",
                    date="2022-08-19",
                    type="sale",
                    from_party="Haji Saeed Ahmad",
                    to_party="Nadeem Aslam",
                    area_kanal=0,
                    area_marla=8,
                    notes="Transferred to Nadeem Aslam",
                ),
                LandRecordMutation(
                    no="INT-2024-7741",
                    date="2024-02-10",
                    type="sale",
                    from_party="Haji Saeed Ahmad",
                    to_party="Kamran Qureshi",
                    area_kanal=0,
                    area_marla=8,
                    notes="Disputed second sale attempt by earlier owner Haji Saeed Ahmad",
                ),
            ],
            flags=["double_sale_conflict", "mutation_contested"],
        ),
        # Case 3: Sale after death (Dead seller, R4 critical)
        SimulatedLandRecord(
            plot_key=normalize_plot_key("Rawalpindi", "Mauza Chaklala", "88", "654/3"),
            district="Rawalpindi",
            mauza="Mauza Chaklala",
            khewat="88",
            khasra="654/3",
            area_kanal=1,
            area_marla=0,
            marlas_per_kanal=20,
            owners=[
                LandRecordOwner(
                    name="Bashir Ahmad",
                    father_name="Ghulam Nabi",
                    cnic_masked="37405-*******-9",
                    share="1/1",
                    status="deceased",
                    death_date="2021-05-03",
                )
            ],
            mutations=[
                LandRecordMutation(
                    no="INT-2011-0501",
                    date="2011-09-10",
                    type="sale",
                    from_party="Zafar Iqbal",
                    to_party="Bashir Ahmad",
                    area_kanal=1,
                    area_marla=0,
                    notes="Original purchase by Bashir Ahmad",
                ),
                LandRecordMutation(
                    no="DEATH-2021-0503",
                    date="2021-05-03",
                    type="death",
                    from_party="Bashir Ahmad",
                    to_party="Pending Legal Heirs (No Intiqal-e-Wirasat)",
                    area_kanal=1,
                    area_marla=0,
                    notes="Owner recorded deceased; inheritance mutation not yet attested",
                ),
            ],
            flags=["owner_deceased_no_heir_mutation"],
        ),
        # Auxiliary prior case plot (used in cross-case memory so seller reuse fires cleanly)
        SimulatedLandRecord(
            plot_key=normalize_plot_key("Lahore", "Mauza Raiwind", "209", "905/1"),
            district="Lahore",
            mauza="Mauza Raiwind",
            khewat="209",
            khasra="905/1",
            area_kanal=0,
            area_marla=10,
            marlas_per_kanal=20,
            owners=[
                LandRecordOwner(
                    name="Bilal Farooq",
                    father_name="Farooq Ahmed",
                    cnic_masked="35202-*******-7",
                    share="1/1",
                    status="active",
                )
            ],
            mutations=[],
            flags=["prior_open_inquiry"],
        ),
    ]
    return {r.plot_key: r for r in records}


SIMULATED_RECORDS: dict[str, SimulatedLandRecord] = _seed_records()


def get_simulated_record(plot_key: str) -> Optional[SimulatedLandRecord]:
    """Fetch a simulated land record by normalized plot_key."""
    key = plot_key.strip().lower()
    if key in SIMULATED_RECORDS:
        return SIMULATED_RECORDS[key].model_copy(deep=True)
    # Fallback loose match on khasra + khewat for user convenience in demos
    parts = key.split(":")
    if len(parts) == 4:
        _, _, khewat, khasra = parts
        for rec in SIMULATED_RECORDS.values():
            if rec.khewat.lower() == khewat and rec.khasra.lower() == khasra:
                return rec.model_copy(deep=True)
    return None


def list_simulated_records() -> list[SimulatedLandRecord]:
    return [r.model_copy(deep=True) for r in SIMULATED_RECORDS.values()]


def parse_area_to_marlas(
    area_text: Optional[str], marlas_per_kanal: int = 20
) -> Optional[float]:
    """Parse Pakistani area strings like '10 marla', '1 kanal 4 marla', '0K-10M' into total marlas."""
    if not area_text:
        return None
    import re

    text = area_text.lower().strip()
    total = 0.0
    matched = False

    kanal_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:kanal|kanals|k\b)", text)
    if kanal_match:
        total += float(kanal_match.group(1)) * marlas_per_kanal
        matched = True

    marla_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:marla|marlas|m\b)", text)
    if marla_match:
        total += float(marla_match.group(1))
        matched = True

    if not matched:
        # Handle bare numeric fallback if user typed e.g. "10"
        bare = re.fullmatch(r"\d+(?:\.\d+)?", text)
        if bare:
            return float(text)
        return None
    return round(total, 2)


def format_area(kanal: float, marla: float) -> str:
    parts: list[str] = []
    if kanal:
        k_str = str(int(kanal)) if float(kanal).is_integer() else f"{kanal:.1f}"
        parts.append(f"{k_str} kanal")
    if marla or not parts:
        m_str = str(int(marla)) if float(marla).is_integer() else f"{marla:.1f}"
        parts.append(f"{m_str} marla")
    return " ".join(parts)


def reconcile_record(
    plot_key: str, documents: list[DocumentRecord]
) -> tuple[Optional[SimulatedLandRecord], list[dict[str, Any]]]:
    """Compare extracted document fields against the simulated land record."""
    record = get_simulated_record(plot_key)
    diffs: list[dict[str, Any]] = []
    if record is None:
        diffs.append(
            {
                "field": "plot_key",
                "status": "not_found",
                "record_value": None,
                "document_value": plot_key,
                "note": "No matching record found in simulated SAMPLE land-record registry.",
            }
        )
        return None, diffs

    fard = next((d for d in documents if d.type == "fard"), None)
    cnic = next((d for d in documents if d.type == "cnic"), None)

    record_owners = [o.name for o in record.owners]
    record_owner_str = ", ".join(record_owners)
    doc_seller = (
        (fard.effective_value("owner_name") if fard else None)
        or (cnic.effective_value("full_name") if cnic else None)
    )
    diffs.append(
        {
            "field": "owner_name",
            "status": "match"
            if doc_seller and any(doc_seller.lower() == o.lower() for o in record_owners)
            else "mismatch",
            "record_value": record_owner_str,
            "document_value": doc_seller,
        }
    )

    rec_marlas = record.area_kanal * record.marlas_per_kanal + record.area_marla
    doc_area_raw = fard.effective_value("area") if fard else None
    doc_marlas = parse_area_to_marlas(doc_area_raw, record.marlas_per_kanal)
    diffs.append(
        {
            "field": "area",
            "status": "match"
            if doc_marlas is not None and abs(doc_marlas - rec_marlas) <= 0.25
            else "mismatch",
            "record_value": format_area(record.area_kanal, record.area_marla),
            "record_marlas": rec_marlas,
            "document_value": doc_area_raw,
            "document_marlas": doc_marlas,
            "conversion_rule": f"1 kanal = {record.marlas_per_kanal} marla",
        }
    )

    return record, diffs
