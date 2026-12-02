import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Camera,
  CheckCircle2,
  FileText,
  Loader2,
  Sparkles,
  Upload,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../lib/api';
import { compressImageIfNeeded } from '../lib/image';
import type { CaseRecord, DocType, DocumentRecord } from '../types/api';
import { AppShell } from '../components/ui/AppShell';
import { DisclaimerBar } from '../components/report/DisclaimerBar';
import { FieldChip } from '../components/capture/FieldChip';
import { Button, Card, Skeleton } from '../components/ui/Primitives';

const DOC_SLOTS: { type: DocType; letter: string }[] = [
  { type: 'fard', letter: 'F' },
  { type: 'registry', letter: 'R' },
  { type: 'cnic', letter: 'S' },
];

export const UploadPage: React.FC = () => {
  const { caseId = '' } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();

  const [caseData, setCaseData] = useState<CaseRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploadingType, setUploadingType] = useState<DocType | null>(null);
  const [error, setError] = useState('');
  const [savingConfirm, setSavingConfirm] = useState(false);

  const fileInputs = useRef<Record<DocType, HTMLInputElement | null>>({
    fard: null,
    registry: null,
    cnic: null,
  });

  const loadCase = async () => {
    try {
      const c = await api.getCase(caseId);
      setCaseData(c);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Case not found');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadCase();
  }, [caseId]);

  const handleFileSelected = async (docType: DocType, rawFile: File) => {
    setError('');
    setUploadingType(docType);
    try {
      const compressed = await compressImageIfNeeded(rawFile);
      await api.uploadDocument(caseId, docType, compressed);
      await loadCase();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploadingType(null);
    }
  };

  /** Quick helper for desktop demo: fetches one of the server's sample document PNGs matching the plot and uploads it through the real upload+vision endpoint. */
  const handleLoadSampleImage = async (docType: DocType) => {
    if (!caseData) return;
    setError('');
    setUploadingType(docType);
    try {
      const slug =
        caseData.plot.khasra === '1187/2'
          ? 'case-sample-double-sale'
          : caseData.plot.khasra === '654/3'
          ? 'case-sample-dead-seller'
          : 'case-sample-clean';
      const sampleCase = await api.getCase(slug);
      const sampleDoc = sampleCase.documents.find((d) => d.type === docType);
      if (!sampleDoc) throw new Error('Sample document not available');
      const imgResp = await fetch(api.documentImageUrl(slug, sampleDoc.doc_id));
      const blob = await imgResp.blob();
      const file = new File([blob], sampleDoc.filename, { type: 'image/png' });
      await api.uploadDocument(caseId, docType, file);
      await loadCase();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load sample image');
    } finally {
      setUploadingType(null);
    }
  };

  const handleFieldConfirm = async (doc: DocumentRecord, fieldKey: string, value: string) => {
    setSavingConfirm(true);
    try {
      await api.confirmFields(caseId, doc.doc_id, { [fieldKey]: value });
      await loadCase();
    } finally {
      setSavingConfirm(false);
    }
  };

  const docsByType = (type: DocType) => caseData?.documents.find((d) => d.type === type);
  const totalLowConf = (caseData?.documents || []).reduce(
    (acc, d) => acc + d.low_confidence_fields.length,
    0
  );

  return (
    <AppShell activeCaseId={caseId}>
      <div className="max-w-3xl mx-auto space-y-5">
        <DisclaimerBar compact />

        <div className="space-y-1">
          <h1 className="text-2xl font-bold text-ink">{t('upload.title')}</h1>
          <p className="text-sm text-muted">{t('upload.subtitle')}</p>
          {caseData && (
            <p className="text-xs text-muted">
              {caseData.plot.district} · {caseData.plot.mauza} · Khewat{' '}
              <span className="mono font-medium text-ink">{caseData.plot.khewat}</span> · Khasra{' '}
              <span className="mono font-medium text-ink">{caseData.plot.khasra}</span>
            </p>
          )}
        </div>

        {/* Edge-guide camera tip card */}
        <div className="rounded-md border border-dashed border-primary/50 bg-primary-tint/30 p-3.5 flex items-center gap-3 text-xs sm:text-sm text-ink">
          <Camera className="w-5 h-5 text-primary shrink-0" aria-hidden="true" />
          <span>{t('upload.captureHint')}</span>
        </div>

        {error && (
          <div role="alert" className="rounded-md border border-critical/40 bg-critical/10 p-3 text-sm text-critical font-medium">
            {error}
          </div>
        )}

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
        ) : (
          <div className="space-y-4">
            {/* Document Upload Rows */}
            {DOC_SLOTS.map(({ type, letter }) => {
              const doc = docsByType(type);
              const isBusy = uploadingType === type;
              const statusLabel = isBusy
                ? t('upload.statusReading')
                : !doc
                ? t('upload.statusWaiting')
                : doc.status === 'needs_check'
                ? t('upload.statusNeedsCheck')
                : t('upload.statusRead');

              const statusColor = isBusy
                ? 'bg-primary-tint text-primary border-primary/30'
                : !doc
                ? 'bg-bg text-muted border-border'
                : doc.status === 'needs_check'
                ? 'bg-major/15 text-major border-major/35'
                : 'bg-ok/15 text-ok border-ok/35';

              return (
                <Card key={type} className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <span className="w-10 h-10 rounded-full bg-primary-tint text-primary font-bold flex items-center justify-center shrink-0">
                        {letter}
                      </span>
                      <div className="min-w-0">
                        <h2 className="text-base font-semibold text-ink">{t(`upload.${type}`)}</h2>
                        <p className="text-xs text-muted">{t(`upload.${type}Desc`)}</p>
                      </div>
                    </div>

                    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-semibold ${statusColor}`}>
                      {isBusy ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : doc?.status === 'needs_check' ? (
                        <AlertTriangle className="w-3.5 h-3.5" />
                      ) : doc ? (
                        <CheckCircle2 className="w-3.5 h-3.5" />
                      ) : (
                        <FileText className="w-3.5 h-3.5" />
                      )}
                      {statusLabel}
                    </span>
                  </div>

                  {/* Upload controls */}
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      ref={(el) => {
                        fileInputs.current[type] = el;
                      }}
                      type="file"
                      accept="image/*,application/pdf"
                      capture="environment"
                      className="hidden"
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) void handleFileSelected(type, f);
                        e.target.value = '';
                      }}
                    />
                    <Button
                      variant={doc ? 'secondary' : 'primary'}
                      size="sm"
                      loading={isBusy}
                      onClick={() => fileInputs.current[type]?.click()}
                    >
                      <Upload className="w-4 h-4" />
                      {doc ? t('upload.retake') : t('upload.uploadPhoto')}
                    </Button>

                    <Button
                      variant="ghost"
                      size="sm"
                      disabled={isBusy}
                      onClick={() => handleLoadSampleImage(type)}
                    >
                      <Sparkles className="w-4 h-4" />
                      {t('upload.loadSample')}
                    </Button>
                  </div>

                  {/* Extracted fields with confidence chips */}
                  {doc && Object.keys(doc.extracted).length > 0 && (
                    <div className="pt-3 border-t border-border space-y-2.5">
                      <div className="flex flex-wrap gap-2">
                        {Object.entries(doc.extracted).map(([key, field]) => (
                          <FieldChip
                            key={key}
                            fieldKey={key}
                            field={field}
                            confirmedValue={doc.confirmed_fields[key]}
                            onConfirm={(k, val) => handleFieldConfirm(doc, k, val)}
                          />
                        ))}
                      </div>
                    </div>
                  )}
                </Card>
              );
            })}

            {/* Confidence Summary & Proceed to Analysis */}
            {caseData && caseData.documents.length > 0 && (
              <Card className="space-y-3 bg-surface">
                {totalLowConf > 0 ? (
                  <div className="flex items-start gap-2.5 text-sm text-major font-medium">
                    <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
                    <span>{t('upload.lowConfBanner', { count: totalLowConf })}</span>
                  </div>
                ) : (
                  <div className="flex items-center gap-2 text-sm text-ok font-medium">
                    <CheckCircle2 className="w-5 h-5 shrink-0" />
                    <span>{t('upload.allHighConf')}</span>
                  </div>
                )}

                <Button
                  size="lg"
                  fullWidth
                  disabled={savingConfirm}
                  onClick={() => navigate(`/cases/${caseId}/progress`)}
                >
                  {t('upload.runAnalysis')}
                  <ArrowRight className="w-5 h-5 rtl:rotate-180" />
                </Button>
              </Card>
            )}

            {caseData && caseData.documents.length === 0 && (
              <p className="text-sm text-muted text-center py-2">{t('upload.needOneDoc')}</p>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
};
