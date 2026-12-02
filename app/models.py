"""Pydantic domain schemas matching the Zameen-Guard data model and API contract."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_plot_key(district: str, mauza: str, khewat: str, khasra: str) -> str:
    parts = [district, mauza, khewat, khasra]
    cleaned = [
        "".join(ch for ch in p.strip().lower() if ch.isalnum() or ch in {"/", "-", "_"})
        for p in parts
    ]
    return ":".join(cleaned)


class PlotDetails(BaseModel):
    district: str = Field(..., min_length=1, examples=["Lahore"])
    mauza: str = Field(..., min_length=1, examples=["Chak Shahzad"])
    khewat: str = Field(..., min_length=1, examples=["142"])
    khasra: str = Field(..., min_length=1, examples=["1187/2"])

    @property
    def plot_key(self) -> str:
        return normalize_plot_key(self.district, self.mauza, self.khewat, self.khasra)


class ExtractedField(BaseModel):
    value: Optional[str] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    page: int = Field(default=1, ge=1)
    bbox: Optional[list[float]] = Field(
        default=None,
        description="Normalized [x0, y0, x1, y1] coordinates from 0 to 1",
    )


DocType = Literal["fard", "registry", "cnic"]
DocStatus = Literal["waiting", "reading", "read", "needs_check", "error"]
Severity = Literal["critical", "major", "minor", "pass"]
Verdict = Literal["proceed", "proceed_with_conditions", "do_not_pay"]
CaseStatus = Literal["draft", "extracting", "analysing", "done", "error"]


class DocumentRecord(BaseModel):
    doc_id: str
    case_id: str
    type: DocType
    filename: str
    storage_path: str
    status: DocStatus = "waiting"
    extracted: dict[str, ExtractedField] = Field(default_factory=dict)
    confirmed_fields: dict[str, str] = Field(default_factory=dict)
    low_confidence_fields: list[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    uploaded_at: str = Field(default_factory=utc_now_iso)

    def effective_value(self, field_name: str) -> Optional[str]:
        if field_name in self.confirmed_fields and self.confirmed_fields[field_name] != "":
            return self.confirmed_fields[field_name]
        f = self.extracted.get(field_name)
        return f.value if f else None


class EvidenceRef(BaseModel):
    doc_id: str
    doc_type: str
    field: str
    page: int = 1
    bbox: Optional[list[float]] = None
    label: Optional[str] = None
    excerpt: Optional[str] = None
    confidence: Optional[float] = None


class Finding(BaseModel):
    id: str
    rule: str
    severity: Severity
    title: str
    title_ur: str
    message: str
    message_ur: str
    evidence: list[EvidenceRef] = Field(default_factory=list)
    source: Literal["rule", "fraud_review", "reconciliation"] = "rule"
    recommendation: Optional[str] = None
    recommendation_ur: Optional[str] = None
    confidence: Optional[Literal["low", "medium", "high"]] = None


class TimelineEvent(BaseModel):
    id: str
    date: str
    event_type: Literal[
        "inheritance", "sale", "mutation", "proposed_sale", "death", "gift", "allotment"
    ]
    from_party: Optional[str] = None
    to_party: Optional[str] = None
    area_kanal: float = 0.0
    area_marla: float = 0.0
    area_display: str = ""
    mutation_no: Optional[str] = None
    source_label: str = "Simulated Land Record (SAMPLE)"
    source_ref: Optional[EvidenceRef] = None
    conflict: bool = False
    conflict_reason: Optional[str] = None
    conflict_reason_ur: Optional[str] = None


class LandRecordOwner(BaseModel):
    name: str
    father_name: str = ""
    cnic_masked: str = ""
    share: str = "1/1"
    status: Literal["active", "deceased", "transferred"] = "active"
    death_date: Optional[str] = None


class LandRecordMutation(BaseModel):
    no: str
    date: str
    type: Literal["inheritance", "sale", "mutation", "death", "gift", "allotment"]
    from_party: Optional[str] = None
    to_party: Optional[str] = None
    area_kanal: float = 0.0
    area_marla: float = 0.0
    notes: Optional[str] = None


class SimulatedLandRecord(BaseModel):
    plot_key: str
    district: str
    mauza: str
    khewat: str
    khasra: str
    data_label: str = "SAMPLE"
    source_notice: str = (
        "Simulated land-record service (SAMPLE data only — not an official revenue lookup)."
    )
    owners: list[LandRecordOwner] = Field(default_factory=list)
    area_kanal: float = 0.0
    area_marla: float = 0.0
    marlas_per_kanal: int = 20
    mutations: list[LandRecordMutation] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)


class FraudHypothesis(BaseModel):
    id: str
    title: str
    title_ur: str
    hypothesis: str
    hypothesis_ur: str
    confidence: Literal["low", "medium", "high"] = "medium"
    evidence: list[EvidenceRef] = Field(default_factory=list)
    lawyer_check: str
    lawyer_check_ur: str


class ScoreBreakdown(BaseModel):
    base_score: int = 100
    critical_count: int = 0
    critical_weight: int = 40
    critical_penalty: int = 0
    major_count: int = 0
    major_weight: int = 20
    major_penalty: int = 0
    minor_count: int = 0
    minor_weight: int = 5
    minor_penalty: int = 0
    low_confidence_count: int = 0
    low_confidence_weight: int = 3
    low_confidence_cap: int = 15
    low_confidence_penalty: int = 0
    final_score: int = 100
    verdict: Verdict = "proceed"
    verdict_label_en: str = "Proceed with normal checks"
    verdict_label_ur: str = "معمول کی تصدیق کے ساتھ آگے بڑھیں"


class TraceStep(BaseModel):
    step: str
    agent: str
    tool: str
    status: Literal["pending", "active", "done", "failed"] = "done"
    input_summary: dict[str, Any] = Field(default_factory=dict)
    output_summary: dict[str, Any] = Field(default_factory=dict)
    ms: int = 0
    timestamp: str = Field(default_factory=utc_now_iso)


class CaseTrace(BaseModel):
    case_id: str
    steps: list[TraceStep] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class CaseRecord(BaseModel):
    case_id: str
    title: str = ""
    title_ur: str = ""
    buyer_id: str = "demo-buyer"
    status: CaseStatus = "draft"
    is_sample: bool = False
    sample_slug: Optional[str] = None
    plot: PlotDetails
    language: Literal["en", "ur"] = "en"
    documents: list[DocumentRecord] = Field(default_factory=list)
    record_snapshot: Optional[SimulatedLandRecord] = None
    reconciliation_diffs: list[dict[str, Any]] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    fraud_hypotheses: list[FraudHypothesis] = Field(default_factory=list)
    score: Optional[int] = None
    score_breakdown: Optional[ScoreBreakdown] = None
    verdict: Optional[Verdict] = None
    summary_en: str = ""
    summary_ur: str = ""
    next_steps_en: list[str] = Field(default_factory=list)
    next_steps_ur: list[str] = Field(default_factory=list)
    disclaimer_en: str = (
        "SAMPLE data. This is decision support, not legal advice. "
        "Confirm all findings with a licensed property lawyer before paying bayana."
    )
    disclaimer_ur: str = (
        "نمونہ ڈیٹا۔ یہ فیصلہ سازی میں مدد ہے، قانونی مشورہ نہیں۔ "
        "بیعانہ دینے سے پہلے تمام نکات کی تصدیق مستند وکیل سے کروائیں۔"
    )
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


# --- Request / Response DTOs ---


class CreateCaseRequest(BaseModel):
    buyer_id: str = "buyer-web"
    district: str
    mauza: str
    khewat: str
    khasra: str
    language: Literal["en", "ur"] = "en"
    title: Optional[str] = None


class CreateCaseResponse(BaseModel):
    case_id: str
    plot_key: str
    status: CaseStatus
    upload_instructions: list[str]


class ConfirmFieldsRequest(BaseModel):
    doc_id: str
    confirmed_fields: dict[str, str]
