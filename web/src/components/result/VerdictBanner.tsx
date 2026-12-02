import React from 'react';
import { AlertOctagon, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { Verdict } from '../../types/api';

interface VerdictBannerProps {
  verdict: Verdict;
  criticalCount: number;
  majorCount: number;
  minorCount: number;
  summary: string;
}

export const VerdictBanner: React.FC<VerdictBannerProps> = ({
  verdict,
  criticalCount,
  majorCount,
  minorCount,
  summary,
}) => {
  const { t } = useTranslation();

  const config = {
    do_not_pay: {
      icon: AlertOctagon,
      border: 'border-critical/40',
      bg: 'bg-critical/10',
      text: 'text-critical',
    },
    proceed_with_conditions: {
      icon: AlertTriangle,
      border: 'border-major/40',
      bg: 'bg-major/10',
      text: 'text-major',
    },
    proceed: {
      icon: CheckCircle2,
      border: 'border-ok/40',
      bg: 'bg-ok/10',
      text: 'text-ok',
    },
  }[verdict];

  const Icon = config.icon;

  return (
    <div
      role="status"
      className={`rounded-md border ${config.border} ${config.bg} p-4 animate-reveal`}
    >
      <div className="flex items-start gap-3">
        <Icon className={`w-6 h-6 shrink-0 mt-0.5 ${config.text}`} aria-hidden="true" />
        <div className="space-y-1.5 flex-1">
          <h2 className={`text-base sm:text-lg font-bold ${config.text}`}>
            {t(`result.verdicts.${verdict}`)}
          </h2>
          <p className="text-sm text-ink leading-relaxed">{summary}</p>
          <div className="flex flex-wrap gap-2 pt-1 text-xs font-medium">
            {criticalCount > 0 && (
              <span className="px-2 py-0.5 rounded bg-surface border border-critical/40 text-critical">
                {criticalCount} {t('result.severity.critical')}
              </span>
            )}
            {majorCount > 0 && (
              <span className="px-2 py-0.5 rounded bg-surface border border-major/40 text-major">
                {majorCount} {t('result.severity.major')}
              </span>
            )}
            {minorCount > 0 && (
              <span className="px-2 py-0.5 rounded bg-surface border border-minor/40 text-minor">
                {minorCount} {t('result.severity.minor')}
              </span>
            )}
            {criticalCount === 0 && majorCount === 0 && minorCount === 0 && (
              <span className="px-2 py-0.5 rounded bg-surface border border-ok/40 text-ok">
                {t('result.noFindings')}
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
