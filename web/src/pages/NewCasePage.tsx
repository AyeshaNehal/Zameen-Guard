import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../lib/api';
import { AppShell } from '../components/ui/AppShell';
import { DisclaimerBar } from '../components/report/DisclaimerBar';
import { Button, Card, Input } from '../components/ui/Primitives';

export const NewCasePage: React.FC = () => {
  const { t } = useTranslation();
  const { lang, setLang } = useLanguage();
  const navigate = useNavigate();

  const [district, setDistrict] = useState('');
  const [mauza, setMauza] = useState('');
  const [khewat, setKhewat] = useState('');
  const [khasra, setKhasra] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const quickFill = (preset: 'clean' | 'double' | 'dead') => {
    setError('');
    if (preset === 'clean') {
      setDistrict('Lahore');
      setMauza('Chak Shahzad');
      setKhewat('104');
      setKhasra('412/1');
    } else if (preset === 'double') {
      setDistrict('Lahore');
      setMauza('Mauza Kahna Nau');
      setKhewat('142');
      setKhasra('1187/2');
    } else {
      setDistrict('Rawalpindi');
      setMauza('Mauza Chaklala');
      setKhewat('88');
      setKhasra('654/3');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!district.trim() || !mauza.trim() || !khewat.trim() || !khasra.trim()) {
      setError(t('newCase.validationError'));
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await api.createCase({
        district: district.trim(),
        mauza: mauza.trim(),
        khewat: khewat.trim(),
        khasra: khasra.trim(),
        language: lang,
      });
      navigate(`/cases/${res.case_id}/upload`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create case');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-xl mx-auto space-y-5">
        <DisclaimerBar compact />

        <div className="space-y-1.5">
          <h1 className="text-2xl font-bold text-ink">{t('newCase.title')}</h1>
          <p className="text-sm sm:text-base text-muted">{t('newCase.subtitle')}</p>
        </div>

        {/* Quick-fill simulated plots for easy judge testing */}
        <Card className="bg-primary-tint/35 border-primary/25 space-y-2.5">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-primary">
            <Sparkles className="w-4 h-4" />
            {t('newCase.quickFillTitle')}
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => quickFill('double')}
              className="min-h-[38px] px-3 rounded-md bg-surface border border-border text-xs font-medium text-ink hover:border-primary"
            >
              {t('newCase.fillDouble')}
            </button>
            <button
              type="button"
              onClick={() => quickFill('clean')}
              className="min-h-[38px] px-3 rounded-md bg-surface border border-border text-xs font-medium text-ink hover:border-primary"
            >
              {t('newCase.fillClean')}
            </button>
            <button
              type="button"
              onClick={() => quickFill('dead')}
              className="min-h-[38px] px-3 rounded-md bg-surface border border-border text-xs font-medium text-ink hover:border-primary"
            >
              {t('newCase.fillDead')}
            </button>
          </div>
        </Card>

        <Card>
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label={t('newCase.district')}
              placeholder={t('newCase.districtPlaceholder')}
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              required
            />
            <Input
              label={t('newCase.mauza')}
              placeholder={t('newCase.mauzaPlaceholder')}
              value={mauza}
              onChange={(e) => setMauza(e.target.value)}
              required
            />
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label={t('newCase.khewat')}
                placeholder={t('newCase.khewatPlaceholder')}
                value={khewat}
                onChange={(e) => setKhewat(e.target.value)}
                className="mono"
                required
              />
              <Input
                label={t('newCase.khasra')}
                placeholder={t('newCase.khasraPlaceholder')}
                value={khasra}
                onChange={(e) => setKhasra(e.target.value)}
                className="mono"
                required
              />
            </div>

            <div className="space-y-1.5">
              <span className="block text-sm font-medium text-ink">{t('newCase.language')}</span>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setLang('ur')}
                  className={`min-h-[44px] px-4 rounded-md border text-sm font-medium ${
                    lang === 'ur'
                      ? 'bg-primary text-primary-on border-primary'
                      : 'bg-surface text-ink border-border'
                  }`}
                >
                  اردو (Urdu)
                </button>
                <button
                  type="button"
                  onClick={() => setLang('en')}
                  className={`min-h-[44px] px-4 rounded-md border text-sm font-medium ${
                    lang === 'en'
                      ? 'bg-primary text-primary-on border-primary'
                      : 'bg-surface text-ink border-border'
                  }`}
                >
                  English
                </button>
              </div>
            </div>

            {error && (
              <p className="text-sm text-critical font-medium" role="alert">
                {error}
              </p>
            )}

            <Button type="submit" size="lg" fullWidth loading={submitting}>
              {submitting ? t('newCase.creating') : t('newCase.submit')}
              <ArrowRight className="w-5 h-5 rtl:rotate-180" />
            </Button>
          </form>
        </Card>
      </div>
    </AppShell>
  );
};
