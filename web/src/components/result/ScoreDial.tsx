import React, { useEffect, useState } from 'react';
import { HelpCircle } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../../hooks/useLanguage';
import type { ScoreBreakdown, Verdict } from '../../types/api';
import { Sheet } from '../ui/Primitives';

interface ScoreDialProps {
  score: number;
  verdict: Verdict;
  breakdown?: ScoreBreakdown | null;
}

export const ScoreDial: React.FC<ScoreDialProps> = ({ score, verdict, breakdown }) => {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const [displayScore, setDisplayScore] = useState(0);
  const [sheetOpen, setSheetOpen] = useState(false);

  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const radius = 58;
  const circumference = 2 * Math.PI * radius;

  useEffect(() => {
    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) {
      setDisplayScore(clamped);
      return;
    }
    const duration = 900;
    const start = performance.now();
    let frame = 0;

    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      // ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplayScore(Math.round(clamped * eased));
      if (progress < 1) {
        frame = requestAnimationFrame(tick);
      }
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [clamped]);

  const strokeColor =
    verdict === 'do_not_pay'
      ? 'var(--critical)'
      : verdict === 'proceed_with_conditions'
      ? 'var(--major)'
      : 'var(--ok)';

  const textColorClass =
    verdict === 'do_not_pay'
      ? 'text-critical'
      : verdict === 'proceed_with_conditions'
      ? 'text-major'
      : 'text-ok';

  const offset = circumference - (displayScore / 100) * circumference;
  const verdictLabel =
    lang === 'ur'
      ? breakdown?.verdict_label_ur || t(`result.verdicts.${verdict}`)
      : breakdown?.verdict_label_en || t(`result.verdicts.${verdict}`);

  return (
    <div className="flex flex-col items-center text-center">
      <div
        role="img"
        aria-label={`${t('result.trustScore')}: ${clamped} out of 100. ${verdictLabel}`}
        className="relative w-36 h-36 flex items-center justify-center"
      >
        <svg className="w-36 h-36 -rotate-90" viewBox="0 0 140 140" aria-hidden="true">
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke="var(--border)"
            strokeWidth="12"
          />
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-[32px] leading-10 font-bold text-ink mono">{displayScore}</span>
          <span className="text-xs font-medium text-muted mono">/ 100</span>
        </div>
      </div>

      <p className={`mt-2 text-base font-bold ${textColorClass}`}>{verdictLabel}</p>

      <button
        type="button"
        onClick={() => setSheetOpen(true)}
        className="mt-1.5 inline-flex items-center gap-1.5 text-xs font-medium text-primary hover:underline min-h-[36px] px-2 rounded"
      >
        <HelpCircle className="w-3.5 h-3.5" aria-hidden="true" />
        {t('result.howCalculated')}
      </button>

      <Sheet
        open={sheetOpen}
        onClose={() => setSheetOpen(false)}
        title={t('result.scoreSheetTitle')}
      >
        <div className="space-y-4">
          <p className="text-sm text-muted leading-relaxed">{t('result.scoreFormula')}</p>
          {breakdown && (
            <div className="rounded-md border border-border overflow-hidden">
              <table className="w-full text-sm">
                <thead className="bg-bg text-muted text-xs">
                  <tr>
                    <th className="text-start px-3 py-2 font-medium">Factor</th>
                    <th className="text-end px-3 py-2 font-medium">Count</th>
                    <th className="text-end px-3 py-2 font-medium">Impact</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  <tr>
                    <td className="px-3 py-2 text-ink">Base score</td>
                    <td className="px-3 py-2 text-end mono text-muted">—</td>
                    <td className="px-3 py-2 text-end mono font-semibold text-ink">
                      {breakdown.base_score}
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2 text-critical font-medium">
                      Critical (-{breakdown.critical_weight} each)
                    </td>
                    <td className="px-3 py-2 text-end mono">{breakdown.critical_count}</td>
                    <td className="px-3 py-2 text-end mono text-critical">
                      -{breakdown.critical_penalty}
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2 text-major font-medium">
                      Major (-{breakdown.major_weight} each)
                    </td>
                    <td className="px-3 py-2 text-end mono">{breakdown.major_count}</td>
                    <td className="px-3 py-2 text-end mono text-major">
                      -{breakdown.major_penalty}
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2 text-minor font-medium">
                      Minor (-{breakdown.minor_weight} each)
                    </td>
                    <td className="px-3 py-2 text-end mono">{breakdown.minor_count}</td>
                    <td className="px-3 py-2 text-end mono text-minor">
                      -{breakdown.minor_penalty}
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2 text-muted">
                      Low-confidence fields (-{breakdown.low_confidence_weight}, cap{' '}
                      {breakdown.low_confidence_cap})
                    </td>
                    <td className="px-3 py-2 text-end mono">{breakdown.low_confidence_count}</td>
                    <td className="px-3 py-2 text-end mono text-muted">
                      -{breakdown.low_confidence_penalty}
                    </td>
                  </tr>
                  <tr className="bg-primary-tint/50 font-semibold">
                    <td className="px-3 py-2.5 text-ink">Final clamped score</td>
                    <td className="px-3 py-2.5 text-end mono">—</td>
                    <td className="px-3 py-2.5 text-end mono text-ink">
                      {breakdown.final_score} / 100
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}
        </div>
      </Sheet>
    </div>
  );
};
