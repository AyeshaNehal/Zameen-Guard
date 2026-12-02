import React, { useEffect, useState } from 'react';
import { Check, CheckCircle2, Clock, Copy, Cpu, ShieldAlert } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../../lib/api';
import type { CaseTrace } from '../../types/api';
import { Button, Sheet } from '../ui/Primitives';

interface TraceDrawerProps {
  open: boolean;
  onClose: () => void;
  caseId: string;
  initialTrace?: CaseTrace | null;
}

export const TraceDrawer: React.FC<TraceDrawerProps> = ({
  open,
  onClose,
  caseId,
  initialTrace,
}) => {
  const { t } = useTranslation();
  const [trace, setTrace] = useState<CaseTrace | null>(initialTrace || null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!open || !caseId) return;
    api
      .getTrace(caseId)
      .then((data) => setTrace(data))
      .catch(() => {});
  }, [open, caseId]);

  const handleCopy = async () => {
    if (!trace) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(trace, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // ignore
    }
  };

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title={t('trace.title')}
      subtitle={t('trace.subtitle')}
      wide
    >
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-2">
          <span className="mono text-xs text-muted px-2.5 py-1 rounded bg-bg border border-border">
            {caseId}
          </span>
          <Button variant="secondary" size="sm" onClick={handleCopy} disabled={!trace?.steps?.length}>
            {copied ? <Check className="w-4 h-4 text-ok" /> : <Copy className="w-4 h-4" />}
            {copied ? t('trace.copied') : t('trace.copyJson')}
          </Button>
        </div>

        {!trace || !trace.steps?.length ? (
          <p className="text-sm text-muted py-6 text-center">{t('trace.idle')}</p>
        ) : (
          <ol className="space-y-3">
            {trace.steps.map((step, idx) => {
              const isSkeptic = step.step === 'skeptic_review';
              return (
                <li
                  key={`${step.step}-${idx}`}
                  className={`rounded-md border p-3.5 ${
                    isSkeptic
                      ? 'border-major/50 bg-major/5'
                      : 'border-border bg-bg/60'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {isSkeptic ? (
                        <ShieldAlert className="w-4 h-4 text-major shrink-0" />
                      ) : (
                        <CheckCircle2 className="w-4 h-4 text-ok shrink-0" />
                      )}
                      <span className="font-semibold text-sm text-ink">{step.agent}</span>
                      <span className="mono text-xs px-2 py-0.5 rounded bg-surface border border-border text-muted">
                        {step.tool}
                      </span>
                    </div>
                    <span className="inline-flex items-center gap-1 mono text-xs text-muted">
                      <Clock className="w-3.5 h-3.5" />
                      {step.ms} ms
                    </span>
                  </div>

                  <div className="mt-2.5 grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                    <div className="rounded bg-surface border border-border p-2.5 overflow-x-auto">
                      <div className="font-semibold text-muted mb-1 flex items-center gap-1">
                        <Cpu className="w-3 h-3" /> {t('trace.input')}
                      </div>
                      <pre className="mono text-[11px] leading-relaxed text-ink whitespace-pre-wrap">
                        {JSON.stringify(step.input_summary, null, 2)}
                      </pre>
                    </div>
                    <div className="rounded bg-surface border border-border p-2.5 overflow-x-auto">
                      <div className="font-semibold text-muted mb-1">{t('trace.output')}</div>
                      <pre className="mono text-[11px] leading-relaxed text-ink whitespace-pre-wrap">
                        {JSON.stringify(step.output_summary, null, 2)}
                      </pre>
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>
        )}
      </div>
    </Sheet>
  );
};
