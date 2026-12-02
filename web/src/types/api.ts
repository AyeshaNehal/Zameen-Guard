export type DocType = 'fard' | 'registry' | 'cnic';
export type DocStatus = 'waiting' | 'reading' | 'read' | 'needs_check' | 'error';
export type Severity = 'critical' | 'major' | 'minor' | 'pass';
export type Verdict = 'proceed' | 'proceed_with_conditions' | 'do_not_pay';
export type CaseStatus = 'draft' | 'extracting' | 'analysing' | 'done' | 'error';

export interface PlotDetails {
  district: string;
  mauza: string;
  khewat: string;
  khasra: string;
}

export interface ExtractedField {
  value: string | null;
  confidence: number;
  page: number;
  bbox: [number, number, number, number] | null;
}

export interface DocumentRecord {
  doc_id: string;
  case_id: string;
  type: DocType;
  filename: string;
  storage_path: string;
  status: DocStatus;
  extracted: Record<string, ExtractedField>;
  confirmed_fields: Record<string, string>;
  low_confidence_fields: string[];
  error_message?: string | null;
  uploaded_at: string;
}

export interface EvidenceRef {
  doc_id: string;
  doc_type: string;
  field: string;
  page: number;
  bbox: [number, number, number, number] | null;
  label?: string | null;
  excerpt?: string | null;
  confidence?: number | null;
}

export interface Finding {
  id: string;
  rule: string;
  severity: Severity;
  title: string;
  title_ur: string;
  message: string;
  message_ur: string;
  evidence: EvidenceRef[];
  source: 'rule' | 'fraud_review' | 'reconciliation';
  recommendation?: string | null;
  recommendation_ur?: string | null;
  confidence?: 'low' | 'medium' | 'high' | null;
}

export interface TimelineEvent {
  id: string;
  date: string;
  event_type: string;
  from_party?: string | null;
  to_party?: string | null;
  area_kanal: number;
  area_marla: number;
  area_display: string;
  mutation_no?: string | null;
  source_label: string;
  source_ref?: EvidenceRef | null;
  conflict: boolean;
  conflict_reason?: string | null;
  conflict_reason_ur?: string | null;
}

export interface FraudHypothesis {
  id: string;
  title: string;
  title_ur: string;
  hypothesis: string;
  hypothesis_ur: string;
  confidence: 'low' | 'medium' | 'high';
  evidence: EvidenceRef[];
  lawyer_check: string;
  lawyer_check_ur: string;
}

export interface ScoreBreakdown {
  base_score: number;
  critical_count: number;
  critical_weight: number;
  critical_penalty: number;
  major_count: number;
  major_weight: number;
  major_penalty: number;
  minor_count: number;
  minor_weight: number;
  minor_penalty: number;
  low_confidence_count: number;
  low_confidence_weight: number;
  low_confidence_cap: number;
  low_confidence_penalty: number;
  final_score: number;
  verdict: Verdict;
  verdict_label_en: string;
  verdict_label_ur: string;
}

export interface TraceStep {
  step: string;
  agent: string;
  tool: string;
  status: 'pending' | 'active' | 'done' | 'failed';
  input_summary: Record<string, unknown>;
  output_summary: Record<string, unknown>;
  ms: number;
  timestamp: string;
}

export interface CaseTrace {
  case_id: string;
  steps: TraceStep[];
  created_at?: string;
  updated_at?: string;
}

export interface CaseRecord {
  case_id: string;
  title: string;
  title_ur: string;
  buyer_id: string;
  status: CaseStatus;
  is_sample: boolean;
  sample_slug?: string | null;
  plot: PlotDetails;
  language: 'en' | 'ur';
  documents: DocumentRecord[];
  findings: Finding[];
  timeline: TimelineEvent[];
  fraud_hypotheses: FraudHypothesis[];
  score: number | null;
  score_breakdown: ScoreBreakdown | null;
  verdict: Verdict | null;
  summary_en: string;
  summary_ur: string;
  next_steps_en: string[];
  next_steps_ur: string[];
  disclaimer_en: string;
  disclaimer_ur: string;
  created_at: string;
  updated_at: string;
}
