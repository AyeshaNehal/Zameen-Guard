import React, { useEffect } from 'react';
import { Loader2, X } from 'lucide-react';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  size?: 'md' | 'lg' | 'sm';
  loading?: boolean;
  fullWidth?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  loading = false,
  fullWidth = false,
  className = '',
  disabled,
  children,
  ...rest
}) => {
  const base =
    'inline-flex items-center justify-center gap-2 font-medium rounded-md transition-all duration-100 active:scale-[0.99] disabled:opacity-50 disabled:cursor-not-allowed select-none';
  const sizes = {
    sm: 'min-h-[40px] px-3.5 text-sm',
    md: 'min-h-[44px] px-5 text-sm sm:text-base',
    lg: 'min-h-[50px] px-6 text-base font-semibold',
  };
  const variants = {
    primary: 'bg-primary text-primary-on hover:bg-primary-strong shadow-sm',
    secondary: 'bg-surface text-ink border border-border hover:bg-primary-tint/50',
    ghost: 'bg-transparent text-primary hover:bg-primary-tint/50',
    danger: 'bg-critical text-white hover:opacity-90',
  };

  return (
    <button
      className={`${base} ${sizes[size]} ${variants[variant]} ${fullWidth ? 'w-full' : ''} ${className}`}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin shrink-0" aria-hidden="true" />}
      {children}
    </button>
  );
};

export const Card: React.FC<{
  children: React.ReactNode;
  className?: string;
  padded?: boolean;
}> = ({ children, className = '', padded = true }) => (
  <div
    className={`bg-surface border border-border rounded-md shadow-card ${
      padded ? 'p-4 sm:p-5' : ''
    } ${className}`}
  >
    {children}
  </div>
);

export const Input: React.FC<
  React.InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string; error?: string }
> = ({ label, hint, error, id, className = '', ...rest }) => {
  const inputId = id || `input-${label.toLowerCase().replace(/\s+/g, '-')}`;
  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="block text-sm font-medium text-ink">
        {label}
      </label>
      <input
        id={inputId}
        className={`w-full min-h-[46px] px-3.5 py-2.5 rounded-md bg-surface text-ink border ${
          error ? 'border-critical' : 'border-border'
        } placeholder:text-muted/70 text-base transition-colors ${className}`}
        {...rest}
      />
      {hint && !error && <p className="text-xs text-muted">{hint}</p>}
      {error && (
        <p className="text-xs text-critical font-medium" role="alert">
          {error}
        </p>
      )}
    </div>
  );
};

export const Sheet: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  wide?: boolean;
}> = ({ open, onClose, title, subtitle, children, wide = false }) => {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-end bg-black/50 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className={`bg-surface text-ink w-full ${
          wide ? 'sm:max-w-2xl' : 'sm:max-w-lg'
        } max-h-[90vh] sm:h-full sm:max-h-full rounded-t-lg sm:rounded-none sm:rounded-s-lg border border-border shadow-card flex flex-col overflow-hidden animate-reveal`}
      >
        <div className="flex items-start justify-between gap-3 px-5 py-4 border-b border-border">
          <div>
            <h2 className="text-lg font-semibold text-ink">{title}</h2>
            {subtitle && <p className="text-sm text-muted mt-0.5">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded-md text-muted hover:text-ink hover:bg-primary-tint/50"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto flex-1">{children}</div>
      </div>
    </div>
  );
};

export const Skeleton: React.FC<{ className?: string }> = ({ className = '' }) => (
  <div className={`animate-pulse rounded-md bg-border/60 ${className}`} aria-hidden="true" />
);

export const EmptyState: React.FC<{
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="bg-surface border border-border rounded-md p-8 text-center flex flex-col items-center gap-3">
    {icon && <div className="text-primary">{icon}</div>}
    <h3 className="text-base font-semibold text-ink">{title}</h3>
    <p className="text-sm text-muted max-w-md">{description}</p>
    {action && <div className="mt-2">{action}</div>}
  </div>
);
