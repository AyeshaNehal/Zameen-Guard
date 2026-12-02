import React from 'react';
import { useLanguage } from '../../hooks/useLanguage';

export const LanguageToggle: React.FC = () => {
  const { lang, setLang } = useLanguage();

  return (
    <div
      className="inline-flex items-center rounded-md border border-border bg-surface p-0.5"
      role="group"
      aria-label="Language toggle / زبان منتخب کریں"
    >
      <button
        type="button"
        onClick={() => setLang('ur')}
        aria-pressed={lang === 'ur'}
        className={`min-h-[38px] px-3 rounded-sm text-sm font-medium transition-colors ${
          lang === 'ur'
            ? 'bg-primary text-primary-on'
            : 'text-muted hover:text-ink'
        }`}
      >
        اردو
      </button>
      <button
        type="button"
        onClick={() => setLang('en')}
        aria-pressed={lang === 'en'}
        className={`min-h-[38px] px-3 rounded-sm text-sm font-medium transition-colors ${
          lang === 'en'
            ? 'bg-primary text-primary-on'
            : 'text-muted hover:text-ink'
        }`}
      >
        English
      </button>
    </div>
  );
};
