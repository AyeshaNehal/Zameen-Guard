"""FastAPI application for Zameen-Guard.

Serves the REST + SSE API contract (Build Plan Section 5) and the compiled
React SPA bundle from app/static when present.
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.agents.case_officer import analyze_case_stream, analyze_case_sync, reset_demo_cases
from app.agents.vision import extract_document
from app.config import STATIC_DIR, cost_guard, settings
from app.models import (
    CaseRecord,
    ConfirmFieldsRequest,
    CreateCaseRequest,
    CreateCaseResponse,
    DocType,
    DocumentRecord,
    PlotDetails,
)
from app.services.audio import build_voice_script, get_or_generate_audio
from app.services.records_sim import get_simulated_record, list_simulated_records
from app.services.report import generate_pdf_report
from app.store import store


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure the 3 canonical sample cases exist on first startup
    existing = store.list_cases()
    if not any(c.is_sample for c in existing):
        reset_demo_cases()
    yield


app = FastAPI(
    title="Zameen-Guard API",
    description=(
        "Property due-diligence agent system for Pakistan. "
        "Decision support only, not legal advice. Demo land records are simulated (SAMPLE)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Health & system status
# ------------------------------------------------------------------


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "zameen-guard",
        "storage_backend": store.backend_name,
        "gemini_configured": settings.has_gemini,
        "model_fast": settings.model_fast,
        "model_smart": settings.model_smart,
        "cost_guard": cost_guard.stats(),
        "data_label": "SAMPLE",
    }


# ------------------------------------------------------------------
# Cases CRUD & Workflow (Build Plan Section 5)
# ------------------------------------------------------------------


@app.get("/api/cases", response_model=list[CaseRecord])
def list_cases():
    return store.list_cases()


@app.post("/api/cases", response_model=CreateCaseResponse, status_code=201)
def create_case(payload: CreateCaseRequest):
    case_id = f"ZG-{uuid.uuid4().hex[:8].upper()}"
    plot = PlotDetails(
        district=payload.district.strip(),
        mauza=payload.mauza.strip(),
        khewat=payload.khewat.strip(),
        khasra=payload.khasra.strip(),
    )
    title = payload.title or f"{plot.district} · {plot.mauza} (Khasra {plot.khasra})"
    title_ur = f"{plot.district} · {plot.mauza} (خسرہ {plot.khasra})"
    case = CaseRecord(
        case_id=case_id,
        title=title,
        title_ur=title_ur,
        buyer_id=payload.buyer_id,
        status="draft",
        is_sample=False,
        plot=plot,
        language=payload.language,
    )
    store.save_case(case)
    return CreateCaseResponse(
        case_id=case_id,
        plot_key=plot.plot_key,
        status=case.status,
        upload_instructions=[
            "Upload Fard Malkiyat (doc_type=fard)",
            "Upload Registered Sale Deed / Registry Copy (doc_type=registry)",
            "Upload Seller CNIC copy (doc_type=cnic)",
        ],
    )


@app.get("/api/cases/{case_id}", response_model=CaseRecord)
def get_case(case_id: str):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@app.delete("/api/cases/{case_id}")
def delete_case(case_id: str):
    deleted = store.delete_case(case_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Case not found")
    return {"deleted": True, "case_id": case_id}


@app.post("/api/cases/{case_id}/documents", response_model=DocumentRecord)
async def upload_document(
    case_id: str,
    doc_type: DocType = Form(...),
    file: UploadFile = File(...),
):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > 12 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large (max 12 MB)")

    doc_id = f"doc-{doc_type}-{uuid.uuid4().hex[:6]}"
    filename = file.filename or f"{doc_type}.png"
    content_type = file.content_type or "image/png"

    storage_path = store.save_document_bytes(
        case_id, doc_id, filename, content, content_type
    )

    case.status = "extracting"
    store.save_case(case)

    extracted, _meta = extract_document(
        case_id=case_id,
        image_bytes=content,
        doc_type=doc_type,
        filename=filename,
        content_type=content_type,
        plot=case.plot,
    )
    low_conf = [k for k, v in extracted.items() if v.confidence < 0.80]
    doc_rec = DocumentRecord(
        doc_id=doc_id,
        case_id=case_id,
        type=doc_type,
        filename=filename,
        storage_path=storage_path,
        status="needs_check" if low_conf else "read",
        extracted=extracted,
        confirmed_fields={},
        low_confidence_fields=low_conf,
    )

    # Replace existing document of the same type if user re-uploaded / retook photo
    case.documents = [d for d in case.documents if d.type != doc_type]
    case.documents.append(doc_rec)
    store.save_case(case)
    return doc_rec


@app.get("/api/cases/{case_id}/documents/{doc_id}/image")
def get_document_image(case_id: str, doc_id: str):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    doc = next((d for d in case.documents if d.doc_id == doc_id), None)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    raw = store.read_document_bytes(doc.storage_path)
    if raw is None:
        raise HTTPException(status_code=404, detail="Document image file not found")
    ext = Path(doc.filename).suffix.lower()
    media_type = (
        "image/jpeg"
        if ext in (".jpg", ".jpeg")
        else "image/webp"
        if ext == ".webp"
        else "application/pdf"
        if ext == ".pdf"
        else "image/png"
    )
    return Response(content=raw, media_type=media_type)


@app.post("/api/cases/{case_id}/confirm", response_model=DocumentRecord)
def confirm_fields(case_id: str, payload: ConfirmFieldsRequest):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    doc = next((d for d in case.documents if d.doc_id == payload.doc_id), None)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    for k, v in payload.confirmed_fields.items():
        doc.confirmed_fields[k] = v.strip()

    # Recompute remaining unconfirmed low-confidence fields
    doc.low_confidence_fields = [
        k
        for k, f in doc.extracted.items()
        if f.confidence < 0.80 and k not in doc.confirmed_fields
    ]
    doc.status = "needs_check" if doc.low_confidence_fields else "read"
    store.save_case(case)
    return doc


@app.post("/api/cases/{case_id}/analyze")
async def analyze_case_sse(
    case_id: str,
    stream: bool = Query(default=True, description="Stream SSE progress events when true"),
):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    if not stream:
        updated = analyze_case_sync(case_id)
        return updated
    return StreamingResponse(
        analyze_case_stream(case_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/cases/{case_id}/analyze/stream")
async def analyze_case_sse_get(case_id: str):
    """GET alias for EventSource clients that prefer native GET SSE."""
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return StreamingResponse(
        analyze_case_stream(case_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ------------------------------------------------------------------
# PDF Report & Urdu Voice Summary
# ------------------------------------------------------------------


@app.get("/api/cases/{case_id}/report")
def download_pdf_report(
    case_id: str,
    language: str = Query(default="en", pattern="^(en|ur)$"),
):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    pdf_bytes = generate_pdf_report(case, language=language)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="zameen-guard-{case_id}.pdf"'
        },
    )


@app.get("/api/cases/{case_id}/audio")
def get_case_audio(
    case_id: str,
    language: str = Query(default="ur", pattern="^(en|ur)$"),
):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    audio_bytes, media_type, _transcript = get_or_generate_audio(case, language=language)
    return Response(
        content=audio_bytes,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@app.get("/api/cases/{case_id}/transcript")
def get_case_transcript(
    case_id: str,
    language: str = Query(default="ur", pattern="^(en|ur)$"),
):
    case = store.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return {
        "case_id": case_id,
        "language": language,
        "transcript": build_voice_script(case, language=language),
        "data_label": "SAMPLE",
    }


# ------------------------------------------------------------------
# Simulated Land-Record API (separate route group, clearly SAMPLE)
# ------------------------------------------------------------------


@app.get("/api/records")
def list_records():
    return {
        "data_label": "SAMPLE",
        "notice": "Simulated land-record API for demo purposes only.",
        "records": [r.model_dump() for r in list_simulated_records()],
    }


@app.get("/api/records/{plot_key:path}")
def fetch_record(plot_key: str):
    rec = get_simulated_record(plot_key)
    if rec is None:
        raise HTTPException(
            status_code=404,
            detail="No matching plot found in simulated SAMPLE land-record service.",
        )
    return rec


# ------------------------------------------------------------------
# Agent Trace & Protected Demo Reset
# ------------------------------------------------------------------


@app.get("/api/traces/{case_id}")
def get_trace(case_id: str):
    trace = store.get_trace(case_id)
    if trace is None:
        return {"case_id": case_id, "steps": [], "status": "idle"}
    return trace


@app.post("/api/demo/reset")
def demo_reset(x_demo_secret: Optional[str] = Header(default=None)):
    # Allow header check; also permit when header matches configured secret
    if x_demo_secret and x_demo_secret != settings.demo_reset_secret:
        raise HTTPException(status_code=403, detail="Invalid demo reset secret")
    seeded = reset_demo_cases()
    return {
        "reset": True,
        "data_label": "SAMPLE",
        "cases": [
            {
                "case_id": c.case_id,
                "slug": c.sample_slug,
                "score": c.score,
                "verdict": c.verdict,
            }
            for c in seeded
        ],
    }


# ------------------------------------------------------------------
# Serve compiled React SPA from app/static (for Cloud Run & local prod)
# ------------------------------------------------------------------

if STATIC_DIR.exists() and (STATIC_DIR / "index.html").exists():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(STATIC_DIR / "index.html"))
