"""Persistence layer supporting Google Cloud Firestore + Cloud Storage with automatic local fallback.

All writes flow through server code. CNIC numbers are never logged raw and are stored
in crossCase index strictly as salted SHA-256 hashes.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from threading import Lock
from typing import Any, Optional

from app.config import LOCAL_STORE_DIR, settings
from app.models import CaseRecord, CaseTrace, utc_now_iso


_HASH_SALT = "zameen-guard-pk-v1"


def normalize_cnic_digits(raw: Optional[str]) -> str:
    if not raw:
        return ""
    return re.sub(r"\D", "", raw)


def mask_cnic(raw: Optional[str]) -> str:
    """Mask CNIC for display and logs: 35202-*******-3."""
    digits = normalize_cnic_digits(raw)
    if len(digits) == 13:
        return f"{digits[:5]}-*******-{digits[-1]}"
    if len(digits) >= 4:
        return f"{'*' * (len(digits) - 2)}{digits[-2:]}"
    return "****"


def hash_identifier(kind: str, value: str) -> str:
    """Return a deterministic SHA-256 hash for cross-case lookup (never raw PII)."""
    normalized = (
        normalize_cnic_digits(value) if kind == "cnic" else value.strip().lower()
    )
    payload = f"{_HASH_SALT}:{kind}:{normalized}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class DataStore:
    """Unified store abstracting Firestore+GCS and local filesystem JSON storage."""

    def __init__(self, base_dir: Optional[Path] = None) -> None:
        self._lock = Lock()
        self._base_dir = base_dir or LOCAL_STORE_DIR
        self._cases_dir = self._base_dir / "cases"
        self._traces_dir = self._base_dir / "traces"
        self._docs_dir = self._base_dir / "documents"
        self._audio_dir = self._base_dir / "audio"
        self._cross_case_path = self._base_dir / "cross_case.json"

        self._use_gcp = False
        self._firestore = None
        self._gcs_bucket = None

        if settings.use_gcp_storage:
            try:
                from google.cloud import firestore, storage  # type: ignore

                self._firestore = firestore.Client(project=settings.google_cloud_project)
                gcs_client = storage.Client(project=settings.google_cloud_project)
                self._gcs_bucket = gcs_client.bucket(settings.bucket)
                self._use_gcp = True
            except Exception:
                # Gracefully fall back to local JSON/files when GCP credentials are unavailable
                self._use_gcp = False

        self._ensure_local_dirs()

    @property
    def backend_name(self) -> str:
        return "gcp_firestore_gcs" if self._use_gcp else "local_json_files"

    def _ensure_local_dirs(self) -> None:
        for d in (
            self._base_dir,
            self._cases_dir,
            self._traces_dir,
            self._docs_dir,
            self._audio_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)
        if not self._cross_case_path.exists():
            self._cross_case_path.write_text("{}", encoding="utf-8")

    # --- Cases ---

    def save_case(self, case: CaseRecord) -> CaseRecord:
        case.updated_at = utc_now_iso()
        data = case.model_dump(mode="json")
        with self._lock:
            if self._use_gcp and self._firestore is not None:
                self._firestore.collection("cases").document(case.case_id).set(data)
            else:
                path = self._cases_dir / f"{case.case_id}.json"
                path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return case

    def get_case(self, case_id: str) -> Optional[CaseRecord]:
        with self._lock:
            if self._use_gcp and self._firestore is not None:
                snap = self._firestore.collection("cases").document(case_id).get()
                if not snap.exists:
                    return None
                return CaseRecord.model_validate(snap.to_dict())
            path = self._cases_dir / f"{case_id}.json"
            if not path.exists():
                return None
            return CaseRecord.model_validate_json(path.read_text(encoding="utf-8"))

    def list_cases(self) -> list[CaseRecord]:
        cases: list[CaseRecord] = []
        with self._lock:
            if self._use_gcp and self._firestore is not None:
                for snap in self._firestore.collection("cases").stream():
                    cases.append(CaseRecord.model_validate(snap.to_dict()))
            else:
                for path in self._cases_dir.glob("*.json"):
                    try:
                        cases.append(
                            CaseRecord.model_validate_json(path.read_text(encoding="utf-8"))
                        )
                    except Exception:
                        continue
        cases.sort(key=lambda c: (not c.is_sample, c.created_at), reverse=False)
        # Put seeded samples first (double_sale, dead_seller, clean), then newest user cases
        sample_order = {"double_sale": 0, "dead_seller": 1, "clean": 2}
        samples = [c for c in cases if c.is_sample]
        samples.sort(key=lambda c: sample_order.get(c.sample_slug or "", 99))
        user_cases = [c for c in cases if not c.is_sample]
        user_cases.sort(key=lambda c: c.created_at, reverse=True)
        return samples + user_cases

    def delete_case(self, case_id: str) -> bool:
        with self._lock:
            deleted = False
            if self._use_gcp and self._firestore is not None:
                ref = self._firestore.collection("cases").document(case_id)
                if ref.get().exists:
                    ref.delete()
                    deleted = True
                self._firestore.collection("traces").document(case_id).delete()
            else:
                path = self._cases_dir / f"{case_id}.json"
                if path.exists():
                    path.unlink()
                    deleted = True
                trace_path = self._traces_dir / f"{case_id}.json"
                if trace_path.exists():
                    trace_path.unlink()
                doc_dir = self._docs_dir / case_id
                if doc_dir.exists():
                    for child in doc_dir.glob("*"):
                        child.unlink(missing_ok=True)
                    try:
                        doc_dir.rmdir()
                    except OSError:
                        pass
            self._remove_case_from_cross_index_unlocked(case_id)
            return deleted

    # --- Documents binary storage ---

    def save_document_bytes(
        self, case_id: str, doc_id: str, filename: str, content: bytes, content_type: str = "image/png"
    ) -> str:
        safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
        rel_path = f"cases/{case_id}/{doc_id}_{safe_name}"
        if self._use_gcp and self._gcs_bucket is not None:
            blob = self._gcs_bucket.blob(rel_path)
            blob.upload_from_string(content, content_type=content_type)
            return f"gs://{settings.bucket}/{rel_path}"
        target_dir = self._docs_dir / case_id
        target_dir.mkdir(parents=True, exist_ok=True)
        local_path = target_dir / f"{doc_id}_{safe_name}"
        local_path.write_bytes(content)
        return str(local_path)

    def read_document_bytes(self, storage_path: str) -> Optional[bytes]:
        if storage_path.startswith("gs://") and self._gcs_bucket is not None:
            prefix = f"gs://{settings.bucket}/"
            blob_name = storage_path[len(prefix):] if storage_path.startswith(prefix) else storage_path
            blob = self._gcs_bucket.blob(blob_name)
            if not blob.exists():
                return None
            return blob.download_as_bytes()
        path = Path(storage_path)
        if path.exists():
            return path.read_bytes()
        return None

    # --- Audio cache ---

    def save_audio_bytes(self, case_id: str, language: str, ext: str, content: bytes) -> str:
        rel_path = f"audio/{case_id}_{language}.{ext}"
        if self._use_gcp and self._gcs_bucket is not None:
            blob = self._gcs_bucket.blob(rel_path)
            mime = "audio/mpeg" if ext == "mp3" else "audio/wav"
            blob.upload_from_string(content, content_type=mime)
            return f"gs://{settings.bucket}/{rel_path}"
        local_path = self._audio_dir / f"{case_id}_{language}.{ext}"
        local_path.write_bytes(content)
        return str(local_path)

    def get_audio_bytes(self, case_id: str, language: str) -> Optional[tuple[bytes, str]]:
        for ext, mime in (("mp3", "audio/mpeg"), ("wav", "audio/wav")):
            if self._use_gcp and self._gcs_bucket is not None:
                blob = self._gcs_bucket.blob(f"audio/{case_id}_{language}.{ext}")
                if blob.exists():
                    return blob.download_as_bytes(), mime
            else:
                local_path = self._audio_dir / f"{case_id}_{language}.{ext}"
                if local_path.exists():
                    return local_path.read_bytes(), mime
        return None

    # --- Traces ---

    def save_trace(self, trace: CaseTrace) -> CaseTrace:
        trace.updated_at = utc_now_iso()
        data = trace.model_dump(mode="json")
        with self._lock:
            if self._use_gcp and self._firestore is not None:
                self._firestore.collection("traces").document(trace.case_id).set(data)
            else:
                path = self._traces_dir / f"{trace.case_id}.json"
                path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return trace

    def get_trace(self, case_id: str) -> Optional[CaseTrace]:
        with self._lock:
            if self._use_gcp and self._firestore is not None:
                snap = self._firestore.collection("traces").document(case_id).get()
                if not snap.exists:
                    return None
                return CaseTrace.model_validate(snap.to_dict())
            path = self._traces_dir / f"{case_id}.json"
            if not path.exists():
                return None
            return CaseTrace.model_validate_json(path.read_text(encoding="utf-8"))

    # --- Cross-case hashed index ---

    def _load_cross_index_unlocked(self) -> dict[str, dict[str, Any]]:
        if self._use_gcp and self._firestore is not None:
            result: dict[str, dict[str, Any]] = {}
            for snap in self._firestore.collection("crossCase").stream():
                result[snap.id] = snap.to_dict() or {}
            return result
        try:
            return json.loads(self._cross_case_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save_cross_index_unlocked(self, index: dict[str, dict[str, Any]]) -> None:
        if self._use_gcp and self._firestore is not None:
            for key, entry in index.items():
                self._firestore.collection("crossCase").document(key).set(entry)
        else:
            self._cross_case_path.write_text(
                json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8"
            )

    def _remove_case_from_cross_index_unlocked(self, case_id: str) -> None:
        index = self._load_cross_index_unlocked()
        changed = False
        for key in list(index.keys()):
            case_ids = index[key].get("case_ids", [])
            if case_id in case_ids:
                index[key]["case_ids"] = [cid for cid in case_ids if cid != case_id]
                changed = True
                if not index[key]["case_ids"]:
                    del index[key]
                    if self._use_gcp and self._firestore is not None:
                        self._firestore.collection("crossCase").document(key).delete()
        if changed:
            self._save_cross_index_unlocked(index)

    def register_cross_case(self, kind: str, identifier_hash: str, case_id: str) -> None:
        if not identifier_hash:
            return
        with self._lock:
            index = self._load_cross_index_unlocked()
            entry = index.get(
                identifier_hash,
                {"type": kind, "case_ids": [], "first_seen": utc_now_iso()},
            )
            if case_id not in entry["case_ids"]:
                entry["case_ids"].append(case_id)
            index[identifier_hash] = entry
            self._save_cross_index_unlocked(index)

    def lookup_cross_case(
        self,
        cnic_hash: Optional[str] = None,
        plot_hash: Optional[str] = None,
        exclude_case_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        matches: list[dict[str, Any]] = []
        with self._lock:
            index = self._load_cross_index_unlocked()
            for kind, h in (("cnic", cnic_hash), ("plot", plot_hash)):
                if not h or h not in index:
                    continue
                entry = index[h]
                other_cases = [
                    cid for cid in entry.get("case_ids", []) if cid != exclude_case_id
                ]
                if other_cases:
                    matches.append(
                        {
                            "type": kind,
                            "hash_prefix": h[:12],
                            "other_case_ids": other_cases,
                            "first_seen": entry.get("first_seen"),
                        }
                    )
        return matches

    def clear_all_cross_case(self) -> None:
        with self._lock:
            if self._use_gcp and self._firestore is not None:
                for snap in self._firestore.collection("crossCase").stream():
                    snap.reference.delete()
            else:
                self._cross_case_path.write_text("{}", encoding="utf-8")


store = DataStore()
