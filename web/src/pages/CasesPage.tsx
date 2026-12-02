import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileSearch,
  PlusCircle,
  RefreshCw,
  Trash2,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../hooks/useLanguage';
import { api } from '../lib/api';
import type { CaseRecord, Verdict } from '../types/api';
import { AppShell } from '../components/ui/AppShell';
import { DisclaimerBar } from '../components/report/DisclaimerBar';
import { Button, Card, EmptyState, Skeleton } from '../components/ui/Primitives';

const verdictBadge = (verdict: Verdict | null, t: (k: string) => string) => {
  if (verdict === 'do_not_pay') {
    return {
      icon: AlertOctagon,
      cls: 'bg-critical/15 text-critical border-critical/35',
      label: t('result.verdicts.do_not_pay'),
    };
  }
  if (verdict === 'proceed_with_conditions') {
    return {
      icon: AlertTriangle,
      cls: 'bg-major/15 text-major border-major/35',
      label: t('result.verdicts.proceed_with_conditions'),
    };
  }
  return {
    icon: CheckCircle2,
    cls: 'bg-ok/15 text-ok border-ok/35',
    label: t('result.verdicts.proceed'),
  };
};

export const CasesPage: React.FC = () => {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const navigate = useNavigate();

  const [cases, setCases] = useState<CaseRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [resetting, setResetting] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const list = await api.listCases();
      setCases(list);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleDelete = async (caseId: string) => {
    await api.deleteCase(caseId);
    setCases((prev) => prev.filter((c) => c.case_id !== caseId));
  };

  const handleReset = async () => {
    setResetting(true);
    try {
      await api.resetDemo();
      await load();
    } finally {
      setResetting(false);
    }
  };

  const samples = cases.filter((c) => c.is_sample);
  const customCases = cases.filter((c) => !c.is_sample);

  const renderCaseCard = (c: CaseRecord) => {
    const vb = verdictBadge(c.verdict, t);
    const Icon = vb.icon;
    const isDone = c.status === 'done';
    const targetPath = isDone ? `/cases/${c.case_id}/result` : `/cases/${c.case_id}/upload`;

    return (
      <Card key={c.case_id} className="flex flex-col justify-between gap-4 hover:border-primary/60 transition-colors">
        <div className="space-y-2.5">
          <div className="flex items-start justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              {c.is_sample && (
                <span className="px-2 py-0.5 rounded bg-evidence text-[#14201B] text-[11px] font-bold">
                  {t('cases.sampleTag')}
                </span>
              )}
              <span className="mono text-xs text-muted">{c.case_id}</span>
            </div>
            {c.score !== null && (
              <div className="text-end shrink-0">
                <span
                  className={`mono text-xl font-bold ${
                    c.verdict === 'do_not_pay'
                      ? 'text-critical'
                      : c.verdict === 'proceed_with_conditions'
                      ? 'text-major'
                      : 'text-ok'
                  }`}
                >
                  {c.score}
                </span>
                <span className="mono text-xs text-muted">/100</span>
              </div>
            )}
          </div>

          <div>
            <h3 className="text-base font-semibold text-ink leading-snug">
              {lang === 'ur' ? c.title_ur || c.title : c.title}
            </h3>
            <p className="text-xs text-muted mt-1">
              {c.plot.district} · {c.plot.mauza} · {t('cases.khewat')}{' '}
              <span className="mono font-medium text-ink">{c.plot.khewat}</span> · {t('cases.khasra')}{' '}
              <span className="mono font-medium text-ink">{c.plot.khasra}</span>
            </p>
          </div>

          {c.verdict && (
            <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded border text-xs font-semibold ${vb.cls}`}>
              <Icon className="w-3.5 h-3.5 shrink-0" />
              <span className="line-clamp-1">{vb.label}</span>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between gap-2 pt-2 border-t border-border">
          <Button
            variant={c.is_sample ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => navigate(targetPath)}
          >
            {isDone ? t('cases.openResult') : t('cases.continueUpload')}
            <ArrowRight className="w-4 h-4 rtl:rotate-180" />
          </Button>
          {!c.is_sample && (
            <button
              type="button"
              onClick={() => handleDelete(c.case_id)}
              aria-label={t('cases.deleteCase')}
              className="min-w-[40px] min-h-[40px] inline-flex items-center justify-center rounded-md text-muted hover:text-critical hover:bg-critical/10"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      </Card>
    );
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <DisclaimerBar />

        {/* Calm Hero Section */}
        <section className="rounded-lg bg-primary text-primary-on p-6 sm:p-8 shadow-card">
          <div className="max-w-3xl space-y-3">
            <h1 className="text-2xl sm:text-[32px] sm:leading-[40px] font-bold tracking-tight">
              {t('cases.heroTitle')}
            </h1>
            <p className="text-sm sm:text-base opacity-90 leading-relaxed">
              {t('cases.heroSubtitle')}
            </p>
            <div className="pt-2 flex flex-wrap items-center gap-3">
              <Link
                to="/new"
                className="inline-flex items-center justify-center gap-2 min-h-[48px] px-5 rounded-md bg-white text-[#075239] font-semibold text-sm sm:text-base hover:bg-[#DDF1E9] transition-colors shadow-sm"
              >
                <PlusCircle className="w-5 h-5" />
                {t('cases.startNew')}
              </Link>
              <button
                type="button"
                onClick={handleReset}
                disabled={resetting}
                className="inline-flex items-center justify-center gap-2 min-h-[48px] px-4 rounded-md border border-white/35 text-primary-on hover:bg-white/10 text-sm font-medium transition-colors"
              >
                <RefreshCw className={`w-4 h-4 ${resetting ? 'animate-spin' : ''}`} />
                {resetting ? t('cases.resetting') : t('cases.resetDemo')}
              </button>
            </div>
          </div>
        </section>

        {/* Seeded Demo Cases */}
        <section className="space-y-3">
          <div>
            <h2 className="text-lg font-semibold text-ink">{t('cases.seededHeading')}</h2>
            <p className="text-sm text-muted">{t('cases.seededSub')}</p>
          </div>

          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Skeleton className="h-48" />
              <Skeleton className="h-48" />
              <Skeleton className="h-48" />
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {samples.map(renderCaseCard)}
            </div>
          )}
        </section>

        {/* User Cases */}
        <section className="space-y-3">
          <h2 className="text-lg font-semibold text-ink">{t('cases.yourCasesHeading')}</h2>
          {!loading && customCases.length === 0 ? (
            <EmptyState
              icon={<FileSearch className="w-9 h-9" />}
              title={t('cases.emptyTitle')}
              description={t('cases.emptyDesc')}
              action={
                <Button onClick={() => navigate('/new')}>
                  <PlusCircle className="w-4 h-4" />
                  {t('cases.startNew')}
                </Button>
              }
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {customCases.map(renderCaseCard)}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
};
