import React, { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  Activity,
  CheckSquare,
  Eye,
  FileDown,
  ShieldAlert,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../lib/api';
import type { CaseRecord, EvidenceRef, Finding, Severity } from '../types/api';
import { AppShell } from '../components/ui/AppShell';
import { DisclaimerBar } from '../components/report/DisclaimerBar';
import { ScoreDial } from '../components/result/ScoreDial';
import { VerdictBanner } from '../components/result/VerdictBanner';
import { FindingCard } from '../components/result/FindingCard';
import { EvidenceLens } from '../components/evidence/EvidenceLens';
import { OwnershipTimeline } from '../components/evidence/OwnershipTimeline';
import { TraceDrawer } from '../components/analysis/TraceDrawer';
import { Button, Card, Sheet, Skeleton } from '../components/ui/Primitives';

export const ResultPage: React.FC = () => {
  const { caseId = '' } = useParams();
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const navigate = useNavigate();

  const [caseData, setCaseData] = useState<CaseRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [filter, setFilter] = useState<'all' | Severity>('all');
  const [activeFinding, setActiveFinding] = useState<Finding | null>(null);
  const [activeEvidence, setActiveEvidence] = useState<EvidenceRef | null>(null);
  const [mobileEvidenceOpen, setMobileEvidenceOpen] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError('');
    api
      .getCase(caseId)
      .then((c) => {
        setCaseData(c);
        const firstWithEv =
          c.findings.find((f) => f.severity !== 'pass' && f.evidence.length > 0) ||
          c.findings[0] ||
          null;
        setActiveFinding(firstWithEv);
        setActiveEvidence(firstWithEv?.evidence?.[0] || null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Case not found'))
      .finally(() => setLoading(false));
  }, [caseId]);

  const filteredFindings = useMemo(() => {
    if (!caseData) return [];
    if (filter === 'all') return caseData.findings;
    return caseData.findings.filter((f) => f.severity === filter);
  }, [caseData, filter]);

  const handleSelectFinding = (f: Finding) => {
    setActiveFinding(f);
    setActiveEvidence(f.evidence[0] || null);
    if (window.innerWidth < 1024) {
      setMobileEvidenceOpen(true);
    }
  };

  const handleInspectEvidenceRef = (ref: EvidenceRef) => {
    setActiveEvidence(ref);
    if (window.innerWidth < 1024) {
      setMobileEvidenceOpen(true);
    }
  };

  if (loading) {
    return (
      <AppShell activeCaseId={caseId}>
        <div className="space-y-4">
          <Skeleton className="h-12" />
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <Skeleton className="h-96 lg:col-span-4" />
            <Skeleton className="h-96 lg:col-span-5" />
            <Skeleton className="h-96 lg:col-span-3" />
          </div>
        </div>
      </AppShell>
    );
  }

  if (error || !caseData) {
    return (
      <AppShell>
        <Card className="max-w-lg mx-auto text-center space-y-3 py-8">
          <p className="text-critical font-semibold">{error || 'Case not found'}</p>
          <Button onClick={() => navigate('/')}>{t('nav.cases')}</Button>
        </Card>
      </AppShell>
    );
  }

  const verdict = caseData.verdict || 'proceed_with_conditions';
  const score = caseData.score ?? 0;
  const summary = lang === 'ur' ? caseData.summary_ur : caseData.summary_en;
  const nextSteps = lang === 'ur' ? caseData.next_steps_ur : caseData.next_steps_en;
  const critCount = caseData.findings.filter((f) => f.severity === 'critical').length;
  const majCount = caseData.findings.filter((f) => f.severity === 'major').length;
  const minCount = caseData.findings.filter((f) => f.severity === 'minor').length;

  return (
    <AppShell activeCaseId={caseId} onOpenTrace={() => setTraceOpen(true)}>
      <div className="space-y-5">
        <DisclaimerBar />

        {/* Case Header & Quick Actions */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl sm:text-2xl font-bold text-ink">
                {lang === 'ur' ? caseData.title_ur || caseData.title : caseData.title}
              </h1>
              <span className="mono text-xs px-2 py-0.5 rounded bg-surface border border-border text-muted">
                {caseData.case_id}
              </span>
            </div>
            <p className="text-xs sm:text-sm text-muted mt-1">
              {caseData.plot.district} · {caseData.plot.mauza} · Khewat{' '}
              <span className="mono text-ink font-medium">{caseData.plot.khewat}</span> · Khasra{' '}
              <span className="mono text-ink font-medium">{caseData.plot.khasra}</span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              className="lg:hidden"
              onClick={() => setMobileEvidenceOpen(true)}
            >
              <Eye className="w-4 h-4" />
              {t('result.seeEvidence')}
            </Button>
            <Button variant="secondary" size="sm" onClick={() => setTraceOpen(true)}>
              <Activity className="w-4 h-4 text-primary" />
              {t('result.showTrace')}
            </Button>
            <Link
              to={`/cases/${caseId}/report`}
              className="inline-flex items-center justify-center gap-2 min-h-[40px] px-4 rounded-md bg-primary text-primary-on hover:bg-primary-strong text-sm font-semibold shadow-sm"
            >
              <FileDown className="w-4 h-4" />
              {t('result.downloadReport')}
            </Link>
          </div>
        </div>

        {/* Mobile Score + Verdict summary above fold */}
        <div className="lg:hidden space-y-4">
          <Card className="flex flex-col items-center py-5">
            <ScoreDial score={score} verdict={verdict} breakdown={caseData.score_breakdown} />
          </Card>
          <VerdictBanner
            verdict={verdict}
            criticalCount={critCount}
            majorCount={majCount}
            minorCount={minCount}
            summary={summary}
          />
        </div>

        {/* 3-Column Desktop Split Layout (UI Plan Page 8: Findings | Evidence Lens | Score & Timeline) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          {/* Column 1: Findings & Skeptical Fraud Review */}
          <section className="lg:col-span-4 space-y-4">
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-lg font-semibold text-ink">{t('result.findingsHeading')}</h2>
              </div>
              <p className="text-xs text-muted">{t('result.evidenceHint')}</p>

              {/* Severity filter pills */}
              <div className="flex flex-wrap gap-1.5 pt-1" role="group" aria-label="Filter findings">
                {(['all', 'critical', 'major', 'minor', 'pass'] as const).map((sev) => (
                  <button
                    key={sev}
                    type="button"
                    onClick={() => setFilter(sev)}
                    aria-pressed={filter === sev}
                    className={`min-h-[34px] px-2.5 rounded-full text-xs font-medium border transition-colors ${
                      filter === sev
                        ? 'bg-primary text-primary-on border-primary'
                        : 'bg-surface text-muted border-border hover:text-ink'
                    }`}
                  >
                    {sev === 'all' ? t('result.filterAll') : t(`result.severity.${sev}`)}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-2.5">
              {filteredFindings.map((f) => (
                <FindingCard
                  key={f.id}
                  finding={f}
                  active={activeFinding?.id === f.id}
                  onSelect={handleSelectFinding}
                />
              ))}
            </div>

            {/* Skeptical Fraud Review Agent Hypotheses */}
            {caseData.fraud_hypotheses.length > 0 && (
              <Card className="space-y-3 border-major/40 bg-major/5">
                <div className="flex items-start gap-2">
                  <ShieldAlert className="w-5 h-5 text-major shrink-0 mt-0.5" />
                  <div>
                    <h3 className="text-sm font-bold text-ink">{t('result.skepticHeading')}</h3>
                    <p className="text-xs text-muted mt-0.5">{t('result.skepticSub')}</p>
                  </div>
                </div>
                <div className="space-y-2.5">
                  {caseData.fraud_hypotheses.map((hyp) => (
                    <div
                      key={hyp.id}
                      className="rounded-md bg-surface border border-border p-3 space-y-1.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-ink text-sm">
                          {lang === 'ur' ? hyp.title_ur : hyp.title}
                        </span>
                        <span className="mono uppercase text-[10px] px-1.5 py-0.5 rounded bg-major/15 text-major font-semibold shrink-0">
                          {hyp.confidence}
                        </span>
                      </div>
                      <p className="text-muted leading-relaxed">
                        {lang === 'ur' ? hyp.hypothesis_ur : hyp.hypothesis}
                      </p>
                      <p className="text-ink pt-1 border-t border-border">
                        <strong>{t('result.lawyerCheck')}</strong>{' '}
                        {lang === 'ur' ? hyp.lawyer_check_ur : hyp.lawyer_check}
                      </p>
                      {hyp.evidence[0] && (
                        <button
                          type="button"
                          onClick={() => handleInspectEvidenceRef(hyp.evidence[0])}
                          className="inline-flex items-center gap-1 text-primary font-semibold hover:underline pt-0.5"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          {t('result.viewEvidence')}
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </Card>
            )}
          </section>

          {/* Column 2: Desktop Hero Evidence Lens */}
          <section className="hidden lg:block lg:col-span-5 lg:sticky lg:top-20 space-y-4">
            <EvidenceLens
              caseId={caseId}
              documents={caseData.documents}
              findings={caseData.findings}
              activeFinding={activeFinding}
              activeEvidence={activeEvidence}
              onSelectFinding={handleSelectFinding}
            />
          </section>

          {/* Column 3: Score Dial, Verdict, Ownership Timeline & Lawyer Checklist */}
          <aside className="lg:col-span-3 space-y-4">
            <Card className="hidden lg:flex flex-col items-center py-5">
              <ScoreDial score={score} verdict={verdict} breakdown={caseData.score_breakdown} />
            </Card>

            <div className="hidden lg:block">
              <VerdictBanner
                verdict={verdict}
                criticalCount={critCount}
                majorCount={majCount}
                minorCount={minCount}
                summary={summary}
              />
            </div>

            <Card>
              <OwnershipTimeline
                events={caseData.timeline}
                onInspectSource={handleInspectEvidenceRef}
              />
            </Card>

            {nextSteps.length > 0 && (
              <Card className="space-y-2.5">
                <h3 className="text-sm font-semibold text-ink flex items-center gap-1.5">
                  <CheckSquare className="w-4 h-4 text-primary" />
                  {t('result.nextStepsHeading')}
                </h3>
                <ul className="space-y-2 text-xs sm:text-sm text-muted list-disc ps-5">
                  {nextSteps.map((step, idx) => (
                    <li key={idx} className="leading-relaxed text-ink">
                      {step}
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </aside>
        </div>
      </div>

      {/* Mobile Full-Screen Evidence Lens Sheet */}
      <Sheet
        open={mobileEvidenceOpen}
        onClose={() => setMobileEvidenceOpen(false)}
        title={t('evidence.title')}
        wide
      >
        <EvidenceLens
          caseId={caseId}
          documents={caseData.documents}
          findings={caseData.findings}
          activeFinding={activeFinding}
          activeEvidence={activeEvidence}
          onSelectFinding={(f) => {
            setActiveFinding(f);
            setActiveEvidence(f.evidence[0] || null);
          }}
        />
      </Sheet>

      <TraceDrawer open={traceOpen} onClose={() => setTraceOpen(false)} caseId={caseId} />
    </AppShell>
  );
};
