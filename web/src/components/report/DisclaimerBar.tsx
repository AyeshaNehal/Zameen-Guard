import React from 'react';
import { ShieldAlert } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export const DisclaimerBar: React.FC<{ compact?: boolean }> = ({ compact = false }) => {
  const { t } = useTranslation();

  return (
    <div
      role="note"
      className={`w-full rounded-md border border-major/35 bg-major/10 px-3.5 ${
        compact ? 'py-2' : 'py-2.5'
      } flex flex-wrap items-center gap-2.5 text-xs sm:text-sm text-ink`}
    >
      <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-evidence text-[#14201B] font-semibold text-xs shrink-0">
        <ShieldAlert className="w-3.5 h-3.5" aria-hidden="true" />
        {t('app.sampleBadge')}
      </span>
      <span className="leading-snug text-ink/90">{t('app.disclaimer')}</span>
    </div>
  );
};
