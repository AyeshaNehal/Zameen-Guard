import type { CaseRecord, CaseTrace, DocType, DocumentRecord } from '../types/api';

const BASE = '';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listCases: () => request<CaseRecord[]>('/api/cases'),
  getCase: (caseId: string) => request<CaseRecord>(`/api/cases/${caseId}`),
  createCase: (payload: {
    district: string;
    mauza: string;
    khewat: string;
    khasra: string;
    language: 'en' | 'ur';
  }) =>
    request<{ case_id: string; plot_key: string; status: string }>('/api/cases', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteCase: (caseId: string) =>
    request<{ deleted: boolean }>(`/api/cases/${caseId}`, { method: 'DELETE' }),
  uploadDocument: (caseId: string, docType: DocType, file: File) => {
    const fd = new FormData();
    fd.append('doc_type', docType);
    fd.append('file', file, file.name);
    return request<DocumentRecord>(`/api/cases/${caseId}/documents`, {
      method: 'POST',
      body: fd,
    });
  },
  confirmFields: (caseId: string, docId: string, confirmedFields: Record<string, string>) =>
    request<DocumentRecord>(`/api/cases/${caseId}/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ doc_id: docId, confirmed_fields: confirmedFields }),
    }),
  getTrace: (caseId: string) => request<CaseTrace>(`/api/traces/${caseId}`),
  getTranscript: (caseId: string, language: 'en' | 'ur') =>
    request<{ transcript: string }>(`/api/cases/${caseId}/transcript?language=${language}`),
  resetDemo: () =>
    request<{ reset: boolean }>('/api/demo/reset', {
      method: 'POST',
    }),
  documentImageUrl: (caseId: string, docId: string) =>
    `/api/cases/${caseId}/documents/${docId}/image`,
  reportPdfUrl: (caseId: string, language: 'en' | 'ur') =>
    `/api/cases/${caseId}/report?language=${language}`,
  audioUrl: (caseId: string, language: 'en' | 'ur') =>
    `/api/cases/${caseId}/audio?language=${language}`,
};
