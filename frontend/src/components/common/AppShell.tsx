import type { PropsWithChildren, ReactNode } from 'react';
import { Link } from 'react-router-dom';

export function AppShell({ children }: PropsWithChildren) {
  return (
    <div className='min-h-screen bg-slate-100 text-slate-900'>
      <header className='border-b border-slate-200 bg-white/90 backdrop-blur'>
        <div className='mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-4 lg:px-8'>
          <div>
            <Link to='/' className='text-lg font-semibold tracking-tight text-slate-950'>
              Resume Analyzer
            </Link>
            <p className='mt-1 text-sm text-slate-500'>
              Clean resume scoring, ATS checks, and job match feedback.
            </p>
          </div>
          <span className='rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700 ring-1 ring-blue-100'>
            MVP dashboard
          </span>
        </div>
      </header>
      <main className='mx-auto flex w-full max-w-6xl flex-1 px-6 py-8 lg:px-8'>{children}</main>
      <footer className='border-t border-slate-200 bg-white/80'>
        <div className='mx-auto flex w-full max-w-6xl flex-col gap-2 px-6 py-4 text-sm text-slate-500 md:flex-row md:items-center md:justify-between lg:px-8'>
          <span>Built for fast resume reviews and clear next steps.</span>
          <span>React, TypeScript, TanStack Query, FastAPI.</span>
        </div>
      </footer>
    </div>
  );
}

interface SectionCardProps extends PropsWithChildren {
  title: string;
  description?: string;
  aside?: ReactNode;
  className?: string;
}

export function SectionCard({ title, description, aside, className = '', children }: SectionCardProps) {
  return (
    <section className={`rounded-3xl border border-slate-200 bg-white p-6 shadow-sm ${className}`.trim()}>
      <div className='flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between'>
        <div>
          <h2 className='text-lg font-semibold text-slate-950'>{title}</h2>
          {description ? <p className='mt-1 text-sm text-slate-500'>{description}</p> : null}
        </div>
        {aside ? <div className='shrink-0'>{aside}</div> : null}
      </div>
      <div className='mt-5'>{children}</div>
    </section>
  );
}

interface LoadingPanelProps {
  title: string;
  message: string;
}

export function LoadingPanel({ title, message }: LoadingPanelProps) {
  return (
    <SectionCard title={title}>
      <div className='flex items-center gap-3 rounded-2xl bg-slate-50 px-4 py-5 text-sm text-slate-600'>
        <span className='h-3 w-3 animate-pulse rounded-full bg-blue-600' />
        <span>{message}</span>
      </div>
    </SectionCard>
  );
}

interface ErrorPanelProps {
  title: string;
  message: string;
  details?: string[];
  actionLabel?: string;
  onAction?: () => void;
}

export function ErrorPanel({
  title,
  message,
  details = [],
  actionLabel = 'Try again',
  onAction,
}: ErrorPanelProps) {
  return (
    <SectionCard title={title}>
      <div className='rounded-2xl border border-rose-200 bg-rose-50 px-4 py-5 text-sm text-rose-900'>
        <p>{message}</p>
        {details.length > 0 ? (
          <ul className='mt-3 space-y-2 pl-5 text-rose-800'>
            {details.map((detail) => (
              <li key={detail} className='list-disc'>
                {detail}
              </li>
            ))}
          </ul>
        ) : null}
        {onAction ? (
          <button
            type='button'
            onClick={onAction}
            className='mt-4 inline-flex items-center rounded-xl bg-rose-600 px-4 py-2 font-medium text-white transition hover:bg-rose-700'
          >
            {actionLabel}
          </button>
        ) : null}
      </div>
    </SectionCard>
  );
}
