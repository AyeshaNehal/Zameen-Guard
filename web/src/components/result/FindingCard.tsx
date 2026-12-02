import React from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Eye,
  Info,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../../hooks/useLanguage';
import type { Finding, Severity } from '../../types/api';

interface FindingCardProps {
  finding: Finding;
  active?: boolean;
  onSelect: (finding: Finding) => void;
}

const SEV_STYLE: Record<
  Severity,
  { icon: React.ComponentType<{ className?: string }>; badge: string; border: string }
> = {
  critical: {
    icon: AlertOctagon,
    badge: 'bg-critical/15 text-critical border-critical/35',
    border: 'border-s-4 border-s-critical',
  },
  major: {
    icon: AlertTriangle,
    badge: 'bg-major/15 text-major border-major/35',
    border: 'border-s-4 border-s-major',
  },
  minor: {
    icon: Info,
    badge: 'bg-minor/15 text-minor border-minor/35',
    border: 'border-s-4 border-s-minor',
  },
  pass: {
    icon: CheckCircle2,
    badge: 'bg-ok/15 text-ok border-ok/35',
    border: 'border-s-4 border-s-ok',
  },
};

export const FindingCard: React.FC<FindingCardProps> = ({
  finding,
  active = false,
  onSelect,
}) => {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const style = SEV_STYLE[finding.severity];
  const Icon = style.icon;

  const title = lang === 'ur' ? finding.title_ur : finding.title;
  const message = lang === 'ur' ? finding.message_ur : finding.message;

  return (
    <button
      type="button"
      onClick={() => onSelect(finding)}
      aria-pressed={active}
      className={`w-full text-start rounded-md border bg-surface p-3.5 transition-all duration-100 ${
        style.border
      } ${
        active
          ? 'border-primary ring-2 ring-primary/30 shadow-card'
          : 'border-border hover:border-primary/60'
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 flex-wrap">
          <span
            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold border ${style.badge}`}
          >
            <Icon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
            {t(`result.severity.${finding.severity}`)}
          </span>
          <span className="mono text-xs font-medium text-muted px-1.5 py-0.5 rounded bg-bg border border-border">
            {finding.rule}
          </span>
        </div>
        {finding.evidence.length > 0 && (
          <span className="inline-flex items-center gap-1 text-xs font-medium text-primary shrink-0">
            <Eye className="w-3.5 h-3.5" aria-hidden="true" />
            {t('result.viewEvidence')}
          </span>
        )}
      </div>

      <h3 className="mt-2 text-sm sm:text-base font-semibold text-ink leading-snug">{title}</h3>
      <p className="mt-1 text-xs sm:text-sm text-muted leading-relaxed">{message}</p>

      {finding.evidence.length > 0 && (
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {finding.evidence.slice(0, 3).map((ev, idx) => (
            <span
              key={`${ev.doc_id}-${ev.field}-${idx}`}
              className="mono text-[11px] px-2 py-0.5 rounded bg-bg text-muted border border-border"
            >
              {ev.doc_type.toUpperCase()} · {ev.field}
              {ev.confidence != null ? ` (${Math.round(ev.confidence * 100)}%)` : ''}
            </span>
          ))}
        </div>
      )}
    </button>
  );
};
