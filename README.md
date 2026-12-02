# Zameen-Guard

> **From "trust the dealer" to "verify with evidence": property due-diligence in Pakistan rebuilt as a council of cooperating AI agents.**

Built for **DevFest Pakistan 2026 Buildathon — Theme: Agents of Change** (GDG Live Pakistan).

> **Important Notice (SAMPLE Data · Decision Support Only):** Zameen-Guard is decision support, not legal advice. All demo documents and land-record lookups use synthetic **SAMPLE** data with visible watermarks and non-official placeholder shapes. Always verify original papers with a licensed property lawyer before paying bayana.

---

## The Problem & Agentic Rebuild

Buying land in Pakistan still relies on trusting dealers, paper copies of *fard* and *registry*, and manual verification that takes days — leaving families and overseas Pakistanis vulnerable to **double sales**, **altered plot areas**, and **sales after an owner's death without Intiqal-e-Wirasat**.

Zameen-Guard replaces that gamble with three cooperating agents backed by deterministic, unit-tested Python rules:

1. **Case Officer (Orchestrator)** — Guides the workflow, invokes extraction, reconciliation, deterministic rules, and skeptical review, streams live Server-Sent Events (SSE) progress, and produces bilingual Urdu & English summaries.
2. **Document Vision Agent** — Uses Gemini Flash multimodal vision to read Pakistani *Fard Malkiyat*, *Registered Sale Deeds*, and *Seller CNIC* copies, returning typed fields with confidence scores and normalized bounding boxes `[x0, y0, x1, y1]`. Low-confidence fields (<80%) surface as amber chips for one-tap confirmation.
3. **Fraud Review Agent (Skeptic)** — Uses Gemini Pro-class reasoning to challenge the rule findings and check **cross-case hashed memory** (SHA-256 CNIC & plot hashes — never storing raw CNICs in logs), reporting evidence-backed hypotheses and concrete checks for a lawyer.

---

## System Architecture

```mermaid
flowchart TD
    UI["Web App (React + Vite + Tailwind · English & Urdu RTL · Dark Mode)"] --> API["FastAPI on Cloud Run"]
    API --> CO["Case Officer Agent (ADK / Orchestrator)"]
    CO --> DV["Document Vision Agent (Gemini Flash)"]
    CO --> REC["Simulated Land-Record Service (SAMPLE Adapter)"]
    CO --> RULES["Deterministic Rules Engine (R1-R7) + Ownership Timeline + Trust Score"]
    CO --> FR["Fraud Review Agent (Gemini Pro Skeptic + Cross-Case Hash Memory)"]
    API --> PDF["ReportLab Lawyer-Ready PDF & Urdu Voice Summary (Google Cloud TTS)"]
    API --> DATA["Firestore + Cloud Storage (Auto local JSON/file fallback for dev)"]
```

---

## Deterministic Rules (R1–R7) & Trust Score

Agents **never** compute dates, kanal/marla conversions, or scores — tested Python code does, keeping verdicts repeatable and auditable:

- **R1 — Seller is Current Active Owner:** Matches seller on Fard & CNIC against active recorded owners (`Critical` / `Major`).
- **R2 — Area Match (Kanal/Marla):** Converts `1 kanal = 20 marla` consistently and flags discrepancies above tolerance (`Major`).
- **R3 — Mutation Continuity & Double Sale:** Rebuilds chronological chain; detects overlapping transfers from the same prior owner (`Critical`) or broken chains (`Major`).
- **R4 — Sale After Death:** Flags sales dated after an owner's recorded death without an attested *Intiqal-e-Wirasat* (`Critical`).
- **R5 — Cross-Document Consistency:** Checks Khasra and seller name consistency across Fard, Registry, and CNIC (`Major` / `Minor`).
- **R6 — Format & Plausibility:** Validates Pakistan's 13-digit `5-7-1` CNIC format and blocks future dates (`Major`).
- **R7 — Cross-Case Repetition:** Checks salted SHA-256 hashes of seller CNIC and plot keys across open cases (`Major`).

**Trust Score Formula:** Start at `100`, subtract `40` per Critical, `20` per Major, `5` per Minor, and `3` per unconfirmed low-confidence field (capped at `15`), clamped `0–100`.
- **80–100:** Proceed with normal checks (*Green*)
- **50–79:** Proceed only after resolving listed items (*Amber*)
- **0–49:** Do not pay any advance yet (*Red*)

---

## Signature Features

- **Evidence Lens:** Click any finding or timeline conflict to smoothly pan, zoom, and pulse-highlight the exact normalized region on the source document (desktop 3-column split view + mobile full-screen sheet + keyboard pan/zoom).
- **Ownership Timeline:** Chronological chain that visually breaks in red where a double sale or post-mortem transfer occurs.
- **Urdu First-Class Accessibility:** Instant English / Urdu (`dir="rtl"`, Noto Naskh Arabic) toggle, WCAG AA verified light & dark color tokens, 44px+ touch targets, and plain-Urdu voice briefing with transcript.
- **Glass-Box Agent Trace Drawer:** Inspect every agent step, tool call, masked input, output, and latency in milliseconds, with one-click Copy JSON.
- **3 Canonical Pre-Seeded Synthetic Cases:**
  1. `case-sample-double-sale` — Double sale + area mismatch (10 vs 8 marla) + repeated seller CNIC hash (**Red verdict**)
  2. `case-sample-dead-seller` — Sale dated after owner's recorded death without heir mutation (**Red verdict**)
  3. `case-sample-clean` — Continuous chain, matching owner & area (**Green verdict**)

---

## Local Development & Running Tests

### 1. Backend Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Optional: add GEMINI_API_KEY or GCP project ID
```

### 2. Run Unit & End-to-End Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
*(All 16 unit & API tests verify R1–R7, Trust Score formula, Timeline conflicts, SSE streaming, PDF reports, Urdu voice transcripts, and all 3 canonical cases.)*

### 3. Build Frontend & Run App
```powershell
cd web
npm install
npm run build
cd ..
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8080 --reload
```
Open **http://localhost:8080** in your browser.

---

## Deploying to Google Cloud Run (with Google Cloud Credits)

Use the included `deploy.ps1` script or run:

```powershell
gcloud config set project YOUR_PROJECT_ID
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com firestore.googleapis.com storage.googleapis.com texttospeech.googleapis.com aiplatform.googleapis.com

gcloud run deploy zameen-guard `
  --source . `
  --region us-central1 `
  --allow-unauthenticated `
  --set-env-vars "GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID,BUCKET=YOUR_PROJECT_ID-docs,GOOGLE_GENAI_USE_VERTEXAI=true,GOOGLE_CLOUD_LOCATION=us-central1,MODEL_FAST=gemini-2.5-flash,MODEL_SMART=gemini-2.5-pro"
```

### Google Cloud Credits Usage
Google Cloud credits claimed for DevFest Pakistan 2026 Buildathon are used for Gemini model calls (document vision, agent reasoning, and skeptical fraud review via Vertex AI / Gemini API), Cloud Run hosting, Firestore case state & traces, Cloud Storage for uploaded documents, and Cloud Text-to-Speech for Urdu voice summaries. Antigravity was used during development. Redemption screenshots are saved in the repository (`2nddeccredits.png`, `credits-claimed-2nddec.png`).

---

## Privacy & Limitations
- **Privacy:** Seller CNICs are masked in logs and traces and hashed with SHA-256 before cross-case lookup. Users can delete any custom case immediately.
- **Limitations:** Land-record lookups use a clearly labelled simulated `SAMPLE` adapter designed so official revenue APIs can plug in later without changing agent or rule logic.
