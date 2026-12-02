import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Activity,
  CheckCircle2,
  Circle,
  Loader2,
  RefreshCw,
  ShieldAlert,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { TraceStep } from '../types/api';
import { AppShell } from '../components/ui/AppShell';
import { DisclaimerBar } from '../components/report/DisclaimerBar';
import { TraceDrawer } from '../components/analysis/TraceDrawer';
import { Button, Card } from '../components/ui/Primitives';

const STEPS = [
  'reading_documents',
  'matching_record',
  'checking_rules',
  'skeptic_review',
  'preparing_report',
] as const;

type StepKey = (typeof STEPS)[number];
type StepState = 'pending' | 'active' | 'done' | 'failed';

export const ProgressPage: React.FC = () => {
  const { caseId = '' } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();

  const [stepStates, setStepStates] = useState<Record<StepKey, { status: StepState; ms: number }>>({
    reading_documents: { status: 'active', ms: 0 },
    matching_record: { status: 'pending', ms: 0 },
    checking_rules: { status: 'pending', ms: 0 },
    skeptic_review: { status: 'pending', ms: 0 },
    preparing_report: { status: 'pending', ms: 0 },
  });
  const [liveSteps, setLiveSteps] = useState<TraceStep[]>([]);
  const [done, setDone] = useState(false);
  const [error, setError] = useState('');
  const [traceOpen, setTraceOpen] = useState(false);
  const [runNonce, setRunNonce] = useState(0);

  useEffect(() => {
    if (!caseId) return;
    setDone(false);
    setError('');
    setLiveSteps([]);
    setStepStates({
      reading_documents: { status: 'active', ms: 0 },
      matching_record: { status: 'pending', ms: 0 },
      checking_rules: { status: 'pending', ms: 0 },
      skeptic_review: { status: 'pending', ms: 0 },
      preparing_report: { status: 'pending', ms: 0 },
    });

    const es = new EventSource(`/api/cases/${caseId}/analyze/stream`);

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.step === 'complete') {
          es.close();
          setDone(true);
          setTimeout(() => {
            navigate(`/cases/${caseId}/result`, { replace: true });
          }, 550);
          return;
        }
        if (data.step === 'error') {
          es.close();
          setError(data.message || 'Analysis failed');
          return;
        }
        if (STEPS.includes(data.step)) {
          const key = data.step as StepKey;
          setStepStates((prev) => ({
            ...prev,
            [key]: { status: data.status as StepState, ms: data.ms || 0 },
          }));
          if (data.trace_step) {
            setLiveSteps((prev) => [...prev, data.trace_step as TraceStep]);
          }
        }
      } catch {
        // ignore malformed chunk
      }
    };

    es.onerror = () => {
      es.close();
      setError('Connection interrupted while analysing. Please retry.');
    };

    return () => {
      es.close();
    };
  }, [caseId, runNonce, navigate]);

  const completedCount = STEPS.filter((s) => stepStates[s].status === 'done').length;
  const pct = Math.round((completedCount / STEPS.length) * 100);

  return (
    <AppShell activeCaseId={caseId} onOpenTrace={() => setTraceOpen(true)}>
      <div className="max-w-xl mx-auto space-y-5">
        <DisclaimerBar compact />

        <div className="space-y-1">
          <h1 className="text-2xl font-bold text-ink">{t('progress.title')}</h1>
          <p className="text-sm text-muted">{t('progress.subtitle')}</p>
        </div>

        <Card className="space-y-5">
          {/* Progress bar */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs font-medium text-muted">
              <span>
                {t('progress.stepCount', {
                  current: Math.min(STEPS.length, completedCount + (done ? 0 : 1)),
                  total: STEPS.length,
                })}
              </span>
              <span className="mono">{pct}%</span>
            </div>
            <div className="h-2 w-full rounded-full bg-bg border border-border overflow-hidden">
              <div
                className="h-full bg-primary transition-all duration-300"
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>

          {/* Live Stepper */}
          <ol className="space-y-3" aria-live="polite">
            {STEPS.map((key) => {
              const info = stepStates[key];
              const isSkeptic = key === 'skeptic_review';

              return (
                <li
                  key={key}
                  className={`flex items-center justify-between gap-3 rounded-md border px-3.5 py-3 transition-colors ${
                    info.status === 'active'
                      ? isSkeptic
                        ? 'border-major bg-major/10'
                        : 'border-primary bg-primary-tint/50'
                      : info.status === 'done'
                      ? 'border-border bg-bg/50'
                      : 'border-transparent bg-transparent opacity-65'
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    {info.status === 'done' ? (
                      <CheckCircle2 className="w-5 h-5 text-ok shrink-0" />
                    ) : info.status === 'active' ? (
                      isSkeptic ? (
                        <ShieldAlert className="w-5 h-5 text-major animate-pulse shrink-0" />
                      ) : (
                        <Loader2 className="w-5 h-5 text-primary animate-spin shrink-0" />
                      )
                    ) : (
                      <Circle className="w-5 h-5 text-border shrink-0" />
                    )}
                    <span
                      className={`text-sm ${
                        info.status === 'active' ? 'font-semibold text-ink' : 'text-ink'
                      }`}
                    >
                      {t(`progress.steps.${key}`)}
                    </span>
                  </div>

                  {info.status === 'done' && info.ms > 0 && (
                    <span className="mono text-xs text-muted shrink-0">{info.ms} ms</span>
                  )}
                </li>
              );
            })}
          </ol>

          {error && (
            <div className="rounded-md border border-critical/40 bg-critical/10 p-3 flex flex-wrap items-center justify-between gap-3">
              <span className="text-sm text-critical font-medium">{error}</span>
              <Button variant="secondary" size="sm" onClick={() => setRunNonce((n) => n + 1)}>
                <RefreshCw className="w-4 h-4" />
                {t('progress.retry')}
              </Button>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-border">
            <Button variant="ghost" size="sm" onClick={() => setTraceOpen(true)}>
              <Activity className="w-4 h-4" />
              {t('progress.showTrace')}
            </Button>
            {done && (
              <Button size="sm" onClick={() => navigate(`/cases/${caseId}/result`)}>
                {t('progress.viewResult')}
              </Button>
            )}
          </div>
        </Card>
      </div>

      <TraceDrawer
        open={traceOpen}
        onClose={() => setTraceOpen(false)}
        caseId={caseId}
        initialTrace={{ case_id: caseId, steps: liveSteps }}
      />
    </AppShell>
  );
};
