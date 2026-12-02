import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  FolderOpen,
  Moon,
  PlusCircle,
  RefreshCw,
  ShieldCheck,
  Sun,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useTheme } from '../../hooks/useTheme';
import { api } from '../../lib/api';
import { LanguageToggle } from '../ui/LanguageToggle';
import { Button, Sheet } from '../ui/Primitives';

interface AppShellProps {
  children: React.ReactNode;
  activeCaseId?: string;
  onOpenTrace?: () => void;
}

export const AppShell: React.FC<AppShellProps> = ({
  children,
  activeCaseId,
  onOpenTrace,
}) => {
  const { t } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();

  const [adminOpen, setAdminOpen] = useState(false);
  const [resetting, setResetting] = useState(false);

  const handleResetDemo = async () => {
    setResetting(true);
    try {
      await api.resetDemo();
      setAdminOpen(false);
      navigate('/', { state: { refreshed: Date.now() } });
      window.location.reload();
    } finally {
      setResetting(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-bg text-ink">
      {/* Sticky top bar */}
      <header className="sticky top-0 z-30 bg-surface/95 backdrop-blur border-b border-border">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2.5 min-w-0">
            <span className="w-9 h-9 rounded-md bg-primary text-primary-on flex items-center justify-center shrink-0">
              <ShieldCheck className="w-5 h-5" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <span className="block text-base font-bold tracking-tight text-ink truncate">
                {t('app.name')}
              </span>
              <span className="hidden sm:block text-[11px] text-muted truncate">
                {t('app.tagline')}
              </span>
            </div>
          </Link>

          <nav className="flex items-center gap-1.5 sm:gap-2" aria-label="Main navigation">
            <Link
              to="/"
              className={`hidden md:inline-flex items-center gap-1.5 min-h-[40px] px-3 rounded-md text-sm font-medium transition-colors ${
                location.pathname === '/'
                  ? 'bg-primary-tint text-primary font-semibold'
                  : 'text-muted hover:text-ink hover:bg-bg'
              }`}
            >
              <FolderOpen className="w-4 h-4" />
              {t('nav.cases')}
            </Link>
            <Link
              to="/new"
              className={`hidden md:inline-flex items-center gap-1.5 min-h-[40px] px-3 rounded-md text-sm font-medium transition-colors ${
                location.pathname === '/new'
                  ? 'bg-primary-tint text-primary font-semibold'
                  : 'text-muted hover:text-ink hover:bg-bg'
              }`}
            >
              <PlusCircle className="w-4 h-4" />
              {t('nav.newCase')}
            </Link>

            {activeCaseId && onOpenTrace && (
              <button
                type="button"
                onClick={onOpenTrace}
                className="inline-flex items-center gap-1.5 min-h-[40px] px-3 rounded-md border border-border bg-bg text-xs sm:text-sm font-medium text-ink hover:border-primary"
              >
                <Activity className="w-4 h-4 text-primary" />
                <span className="hidden sm:inline">{t('nav.trace')}</span>
              </button>
            )}

            <LanguageToggle />

            <button
              type="button"
              onClick={toggleTheme}
              aria-label={theme === 'dark' ? t('nav.themeLight') : t('nav.themeDark')}
              className="min-w-[40px] min-h-[40px] inline-flex items-center justify-center rounded-md border border-border bg-surface text-ink hover:bg-primary-tint/50"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
          </nav>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 py-5 sm:py-7 pb-24 md:pb-10">
        {children}
      </main>

      {/* Subtle footer with hidden rehearsal/demo reset trigger */}
      <footer className="hidden md:block border-t border-border bg-surface/70 py-4">
        <div className="max-w-7xl mx-auto px-6 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
          <span>
            Zameen-Guard · DevFest Pakistan 2026 Buildathon · {t('app.notLegalAdviceShort')}
          </span>
          <button
            type="button"
            onClick={() => setAdminOpen(true)}
            className="text-muted hover:text-primary underline-offset-2 hover:underline"
          >
            {t('nav.rehearsal')}
          </button>
        </div>
      </footer>

      {/* Mobile bottom nav */}
      <nav
        aria-label="Mobile navigation"
        className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-surface border-t border-border flex items-center justify-around h-16 px-2"
      >
        <Link
          to="/"
          className={`flex flex-col items-center justify-center min-w-[64px] min-h-[44px] text-xs font-medium ${
            location.pathname === '/' ? 'text-primary font-semibold' : 'text-muted'
          }`}
        >
          <FolderOpen className="w-5 h-5" />
          <span>{t('nav.cases')}</span>
        </Link>
        <Link
          to="/new"
          className={`flex flex-col items-center justify-center min-w-[64px] min-h-[44px] text-xs font-medium ${
            location.pathname === '/new' ? 'text-primary font-semibold' : 'text-muted'
          }`}
        >
          <PlusCircle className="w-5 h-5" />
          <span>{t('nav.newCase')}</span>
        </Link>
        <button
          type="button"
          onClick={() => setAdminOpen(true)}
          className="flex flex-col items-center justify-center min-w-[64px] min-h-[44px] text-xs font-medium text-muted"
        >
          <RefreshCw className="w-5 h-5" />
          <span>{t('nav.rehearsal')}</span>
        </button>
      </nav>

      {/* Rehearsal / Demo Controls Sheet */}
      <Sheet
        open={adminOpen}
        onClose={() => setAdminOpen(false)}
        title={t('nav.rehearsal')}
        subtitle="Quick switch between canonical synthetic cases or reset demo state."
      >
        <div className="space-y-4">
          <div className="space-y-2">
            <Button
              variant="secondary"
              fullWidth
              onClick={() => {
                setAdminOpen(false);
                navigate('/cases/case-sample-double-sale/result');
              }}
            >
              Red Case · Double Sale + Cross-Case Seller
            </Button>
            <Button
              variant="secondary"
              fullWidth
              onClick={() => {
                setAdminOpen(false);
                navigate('/cases/case-sample-dead-seller/result');
              }}
            >
              Red Case · Sale After Death (R4)
            </Button>
            <Button
              variant="secondary"
              fullWidth
              onClick={() => {
                setAdminOpen(false);
                navigate('/cases/case-sample-clean/result');
              }}
            >
              Green Case · Clean Transfer
            </Button>
          </div>
          <div className="pt-3 border-t border-border">
            <Button
              variant="primary"
              fullWidth
              loading={resetting}
              onClick={handleResetDemo}
            >
              <RefreshCw className="w-4 h-4" />
              {resetting ? t('cases.resetting') : t('cases.resetDemo')}
            </Button>
          </div>
        </div>
      </Sheet>
    </div>
  );
};
