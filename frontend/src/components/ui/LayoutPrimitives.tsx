import type { ReactNode } from 'react';
import { AlertCircle, Inbox, Loader2 } from 'lucide-react';
import { BaraImambaraSilhouette } from './LucknowIllustrations';

export function PageContainer({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`page-container ${className}`}>{children}</div>;
}

export function PageHeader({
  title,
  accentTitle,
  subtitle,
  actions,
  showArchitecture = false,
}: {
  title: string;
  accentTitle?: string;
  subtitle?: string;
  actions?: ReactNode;
  showArchitecture?: boolean;
}) {
  return (
    <header className="page-header hero-backdrop">
      {showArchitecture && (
        <div className="hero-backdrop__art">
          <BaraImambaraSilhouette />
        </div>
      )}
      <div style={{ position: 'relative', zIndex: 1 }}>
        <h2 className="page-header__title">
          {title}
          {accentTitle && (
            <span style={{ color: 'var(--saffron)', marginLeft: 8 }}>{accentTitle}</span>
          )}
        </h2>
        {subtitle && <p className="page-header__subtitle">{subtitle}</p>}
      </div>
      {actions && (
        <div className="page-header__actions" style={{ position: 'relative', zIndex: 1 }}>
          {actions}
        </div>
      )}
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
  accentColor = '#527D8A',
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  icon?: ReactNode;
  mono?: boolean;
  accentColor?: string;
}) {
  return (
    <div className="metric-card">
      <div className="metric-card__top">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          {icon && (
            <span
              className="metric-card__icon"
              style={{ background: `${accentColor}1A`, color: accentColor }}
            >
              {icon}
            </span>
          )}
          <span className="metric-card__label">{label}</span>
        </div>
      </div>
      <div
        className={`metric-card__value ${mono ? 'metric-card__value--mono' : ''}`}
        style={{ paddingLeft: icon ? 44 : 0 }}
      >
        {value}
      </div>
      {sub && (
        <div className="metric-card__sub" style={{ paddingLeft: icon ? 44 : 0 }}>
          {sub}
        </div>
      )}
      <svg className="metric-card__wave" viewBox="0 0 280 24" preserveAspectRatio="none" aria-hidden="true">
        <path
          d="M0 24 Q90 6 190 18 T280 8 L280 24 Z"
          fill={accentColor}
          opacity="0.14"
        />
      </svg>
    </div>
  );
}

export type BadgeTone = 'green' | 'saffron' | 'gold' | 'teal' | 'navy' | 'error' | 'neutral';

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
