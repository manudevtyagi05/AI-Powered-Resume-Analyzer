import type { AtsWarningResponse } from '../../types/api';
import { SectionCard } from '../common/AppShell';

interface AtsWarningsCardProps {
  warnings: AtsWarningResponse[];
}

function severityClassName(severity: string): string {
  if (severity.toLowerCase() === 'high') {
    return 'bg-rose-50 text-rose-700';
  }

  if (severity.toLowerCase() === 'medium') {
    return 'bg-amber-50 text-amber-700';
  }

  return 'bg-slate-100 text-slate-700';
}

export function AtsWarningsCard({ warnings }: AtsWarningsCardProps) {
  return (
    <SectionCard
      title='ATS warnings'
      description='Potential formatting or content issues that can hurt automated screening.'
    >
      {warnings.length === 0 ? (
        <p className='rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-4 text-sm text-emerald-800'>
          No ATS warnings were found in this report.
        </p>
      ) : (
        <div className='space-y-3'>
          {warnings.map((warning) => (
            <article key={warning.code} className='rounded-2xl border border-slate-200 bg-slate-50 p-4'>
              <div className='flex items-start justify-between gap-3'>
                <p className='text-sm leading-6 text-slate-700'>{warning.message}</p>
                <span className={`rounded-full px-3 py-1 text-xs font-semibold ${severityClassName(warning.severity)}`}>
                  {warning.severity}
                </span>
              </div>
            </article>
          ))}
        </div>
      )}
    </SectionCard>
  );
}
