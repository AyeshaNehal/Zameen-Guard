import React, { createContext, useContext, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

export type AppLang = 'en' | 'ur';

interface LanguageCtx {
  lang: AppLang;
  isRtl: boolean;
  setLang: (next: AppLang) => void;
  toggleLang: () => void;
}

const LanguageContext = createContext<LanguageCtx>({
  lang: 'en',
  isRtl: false,
  setLang: () => {},
  toggleLang: () => {},
});

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { i18n } = useTranslation();
  const [lang, setLangState] = useState<AppLang>(() => {
    const saved = window.localStorage.getItem('zg_lang');
    return saved === 'ur' ? 'ur' : 'en';
  });

  useEffect(() => {
    const dir = lang === 'ur' ? 'rtl' : 'ltr';
    document.documentElement.lang = lang;
    document.documentElement.dir = dir;
    window.localStorage.setItem('zg_lang', lang);
    if (i18n.language !== lang) {
      void i18n.changeLanguage(lang);
    }
  }, [lang, i18n]);

  const setLang = (next: AppLang) => setLangState(next);
  const toggleLang = () => setLangState((prev) => (prev === 'en' ? 'ur' : 'en'));

  return (
    <LanguageContext.Provider value={{ lang, isRtl: lang === 'ur', setLang, toggleLang }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
