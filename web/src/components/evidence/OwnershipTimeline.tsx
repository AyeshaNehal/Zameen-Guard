import React from 'react';
import { AlertOctagon, ArrowRight, CheckCircle2, Eye } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../../hooks/useLanguage';
import type { EvidenceRef, TimelineEvent } from '../../types/api';

interface OwnershipTimelineProps {
  events: TimelineEvent[];
  onInspectSource?: (ref: EvidenceRef) => void;
}

export const OwnershipTimeline: React.FC<OwnershipTimelineProps> = ({
  events,
  onInspectSource,
}) => {
  const { t } = useTranslation();
  const { lang } = useLanguage();

  if (!events.length) {
    return null;
  }

  return (
    <div className="space-y-3">
      <div>
        <h3 className="text-base font-semibold text-ink">{t('result.timelineHeading')}</h3>
        <p className="text-xs text-muted mt-0.5">{t('result.timelineHint')}</p>
      </div>

      <ol className="relative space-y-0">
        {events.map((ev, idx) => {
          const isLast = idx === events.length - 1;
          const nextConflict = !isLast && events[idx + 1]?.conflict;
          const reason = lang === 'ur' ? ev.conflict_reason_ur : ev.conflict_reason;

          return (
            <li
              key={ev.id}
              className="relative ps-7 pb-5 animate-reveal"
              style={{ animationDelay: `${idx * 80}ms` }}
            >
              {/* Vertical connector line: solid green for normal, dashed red when breaking into conflict */}
              {!isLast && (
                <span
                  aria-hidden="true"
                  className={`absolute start-[9px] top-5 bottom-0 w-0.5 ${
                    ev.conflict || nextConflict
                      ? 'border-s-2 border-dashed border-critical bg-transparent'
                      : 'bg-primary/45'
                  }`}
                />
              )}

              {/* Timeline node dot */}
              <span
                aria-hidden="true"
                className={`absolute start-0 top-1 w-5 h-5 rounded-full flex items-center justify-center ${
                  ev.conflict
                    ? 'bg-critical text-white'
                    : 'bg-primary text-primary-on'
                }`}
              >
                {ev.conflict ? (
                  <AlertOctagon className="w-3 h-3" />
                ) : (
                  <CheckCircle2 className="w-3 h-3" />
                )}
              </span>

              <div
                className={`rounded-md border p-3 transition-colors ${
                  ev.conflict
                    ? 'border-critical/45 bg-critical/10'
                    : 'border-border bg-surface'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="mono text-xs font-semibold text-ink">{ev.date}</span>
                  <span className="text-[11px] font-medium uppercase tracking-wide px-2 py-0.5 rounded bg-bg border border-border text-muted">
                    {ev.event_type.replace('_', ' ')}
                  </span>
                </div>

                <div className="mt-1.5 text-sm font-medium text-ink flex flex-wrap items-center gap-1.5">
                  <span>{ev.from_party || '—'}</span>
                  <ArrowRight className="w-3.5 h-3.5 text-muted rtl:rotate-180 shrink-0" />
                  <span className={ev.conflict ? 'text-critical font-semibold' : ''}>
                    {ev.to_party || '—'}
                  </span>
                </div>

                <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
                  <span>{ev.area_display}</span>
                  <span className="mono text-[11px]">{ev.source_label}</span>
                </div>

                {ev.conflict && reason && (
                  <div className="mt-2 pt-2 border-t border-critical/25 text-xs text-critical font-medium leading-relaxed">
                    <strong>{t('result.conflictLabel')}:</strong> {reason}
                  </div>
                )}

                {ev.source_ref && onInspectSource && (
                  <button
                    type="button"
                    onClick={() => onInspectSource(ev.source_ref!)}
                    className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    {t('result.viewEvidence')}
                  </button>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
};
