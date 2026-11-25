import type { ReactNode } from 'react';
import { AlertCircle, Inbox, Loader2 } from 'lucide-react';

export function PageContainer({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`page-container ${className}`}>{children}</div>;
}

export function PageHeader({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="page-header">
      <div>
        <h2 className="page-header__title">{title}</h2>
        {subtitle && <p className="page-header__subtitle">{subtitle}</p>}
      </div>
      {actions && <div className="page-header__actions">{actions}</div>}
    </header>
  );
}

export function ContentGrid({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`grid-12 ${className}`}>{children}</div>;
}

export function SectionHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="section-header">
      <div>
        <h3 className="section-header__title">{title}</h3>
        {subtitle && <p className="section-header__subtitle">{subtitle}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

export function MetricCard({
  label,
  value,
  sub,
  icon,
  mono = false,
  accentColor,
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  icon?: ReactNode;
  mono?: boolean;
  accentColor?: string;
}) {
  return (
    <div
      className="metric-card"
      style={accentColor ? { borderTop: `3px solid ${accentColor}` } : undefined}
    >
      <div className="metric-card__top">
        <span className="metric-card__label">{label}</span>
        {icon && <span className="metric-card__icon">{icon}</span>}
      </div>
      <div
        className={`metric-card__value ${mono ? 'metric-card__value--mono' : ''}`}
        style={accentColor ? { color: accentColor } : undefined}
      >
        {value}
      </div>
      {sub && <div className="metric-card__sub">{sub}</div>}
    </div>
  );
}

export type BadgeTone = 'green' | 'saffron' | 'gold' | 'teal' | 'error' | 'neutral';

export function StatusBadge({
  tone = 'neutral',
  dot = false,
  children,
}: {
  tone?: BadgeTone;
  dot?: boolean;
  children: ReactNode;
}) {
  return (
    <span className={`status-badge status-badge--${tone}`}>
      {dot && <span className="status-dot" />}
      {children}
    </span>
  );
}

export function GlassPanel({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`glass-panel ${className}`}>{children}</div>;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="state-box" role="status">
      <div className="state-box__icon">{icon || <Inbox size={20} />}</div>
      <div className="state-box__title">{title}</div>
      {description && <p className="state-box__desc">{description}</p>}
      {action && <div style={{ marginTop: 8 }}>{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = 'Data Unavailable',
  description,
  action,
}: {
  title?: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="alert alert--warning" role="status">
      <AlertCircle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
      <div style={{ flex: 1 }}>
        <strong style={{ display: 'block', marginBottom: 2 }}>{title}</strong>
        <span>{description}</span>
      </div>
      {action}
    </div>
  );
}

export function LoadingState({ label = 'Loading transit data…' }: { label?: string }) {
  return (
    <div className="state-box" role="status">
      <div className="state-box__icon">
        <Loader2 size={20} style={{ animation: 'spin 1s linear infinite' }} />
      </div>
      <div className="state-box__title">{label}</div>
    </div>
  );
}

export function DataTable({ children }: { children: ReactNode }) {
  return (
    <div className="data-table-wrap">
      <table className="data-table">{children}</table>
    </div>
  );
}

