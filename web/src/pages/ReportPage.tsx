import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Check, FileDown, Share2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../lib/api';
import type { CaseRecord } from '../types/api';
import { AppShell } from '../components/ui/AppShell';
import { DisclaimerBar } from '../components/report/DisclaimerBar';
import { AudioPlayer } from '../components/report/AudioPlayer';
import { TraceDrawer } from '../components/analysis/TraceDrawer';
import { Button, Card, Skeleton } from '../components/ui/Primitives';

export const ReportPage: React.FC = () => {
  const { caseId = '' } = useParams();
  const { t } = useTranslation();
  const { lang } = useLanguage();

  const [caseData, setCaseData] = useState<CaseRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);

  useEffect(() => {
    api
      .getCase(caseId)
      .then(setCaseData)
      .finally(() => setLoading(false));
  }, [caseId]);

  const handleShare = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      // ignore
    }
  };

  return (
    <AppShell activeCaseId={caseId} onOpenTrace={() => setTraceOpen(true)}>
      <div className="max-w-2xl mx-auto space-y-5">
        <div className="flex items-center justify-between gap-2">
          <Link
            to={`/cases/${caseId}/result`}
            className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline min-h-[40px]"
          >
            <ArrowLeft className="w-4 h-4 rtl:rotate-180" />
            {t('report.backToResult')}
          </Link>
        </div>

        <h1 className="text-2xl font-bold text-ink">{t('report.title')}</h1>

        {loading || !caseData ? (
          <div className="space-y-4">
            <Skeleton className="h-44" />
            <Skeleton className="h-48" />
          </div>
        ) : (
          <>
            {/* Urdu Voice Briefing Player (always available in Urdu, or switchable with app language) */}
            <AudioPlayer caseId={caseId} language="ur" />

            {/* Case Summary Table */}
            <Card className="space-y-4">
              <h2 className="text-base font-semibold text-ink">{t('report.summaryTable')}</h2>
              <dl className="divide-y divide-border text-sm">
                <div className="py-2.5 flex items-center justify-between gap-4">
                  <dt className="text-muted">{t('report.caseId')}</dt>
                  <dd className="mono font-semibold text-ink">
                    {caseData.case_id} {caseData.is_sample ? '(sample)' : ''}
                  </dd>
                </div>
                <div className="py-2.5 flex items-center justify-between gap-4">
                  <dt className="text-muted">{t('result.trustScore')}</dt>
                  <dd className="mono font-bold text-ink">{caseData.score ?? 0} / 100</dd>
                </div>
                <div className="py-2.5 flex items-center justify-between gap-4">
                  <dt className="text-muted">{t('report.verdict')}</dt>
                  <dd
                    className={`font-semibold ${
                      caseData.verdict === 'do_not_pay'
                        ? 'text-critical'
                        : caseData.verdict === 'proceed_with_conditions'
                        ? 'text-major'
                        : 'text-ok'
                    }`}
                  >
                    {lang === 'ur'
                      ? caseData.score_breakdown?.verdict_label_ur
                      : caseData.score_breakdown?.verdict_label_en}
                  </dd>
                </div>
                <div className="py-2.5 flex items-center justify-between gap-4">
                  <dt className="text-muted">{t('report.plot')}</dt>
                  <dd className="text-ink text-end">
                    {caseData.plot.district}, {caseData.plot.mauza} ·{' '}
                    <span className="mono">
                      {caseData.plot.khewat} / {caseData.plot.khasra}
                    </span>
                  </dd>
                </div>
                <div className="py-2.5 flex items-center justify-between gap-4">
                  <dt className="text-muted">{t('report.language')}</dt>
                  <dd className="text-ink">Urdu and English</dd>
                </div>
              </dl>

              <DisclaimerBar compact />

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                <a
                  href={api.reportPdfUrl(caseId, lang)}
                  download={`zameen-guard-${caseId}.pdf`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2 min-h-[48px] px-5 rounded-md bg-primary text-primary-on hover:bg-primary-strong font-semibold text-sm shadow-sm"
                >
                  <FileDown className="w-4 h-4" />
                  {t('report.downloadPdf')}
                </a>
                <Button variant="secondary" size="md" onClick={handleShare}>
                  {copied ? <Check className="w-4 h-4 text-ok" /> : <Share2 className="w-4 h-4" />}
                  {copied ? t('report.linkCopied') : t('report.shareLink')}
                </Button>
              </div>
            </Card>
          </>
        )}
      </div>

      <TraceDrawer open={traceOpen} onClose={() => setTraceOpen(false)} caseId={caseId} />
    </AppShell>
  );
};
