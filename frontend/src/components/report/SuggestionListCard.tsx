import type { ImprovementSuggestionResponse } from '../../types/api';
import { SectionCard } from '../common/AppShell';

interface SuggestionListCardProps {
  suggestions: ImprovementSuggestionResponse[];
}

function priorityClassName(priority: string): string {
  if (priority.toLowerCase() === 'high') {
    return 'bg-rose-50 text-rose-700 ring-1 ring-rose-200';
  }

  if (priority.toLowerCase() === 'medium') {
    return 'bg-amber-50 text-amber-700 ring-1 ring-amber-200';
  }

  return 'bg-slate-100 text-slate-700 ring-1 ring-slate-200';
}

export function SuggestionListCard({ suggestions }: SuggestionListCardProps) {
  return (
    <SectionCard
      title='Suggestions'
      description='Actionable updates that can improve both readability and role relevance.'
    >
      {suggestions.length === 0 ? (
        <p className='rounded-2xl bg-slate-50 px-4 py-4 text-sm text-slate-500'>
          No suggestions were returned for this analysis.
        </p>
      ) : (
        <div className='space-y-4'>
          {suggestions.map((suggestion) => (
            <article key={suggestion.code} className='rounded-2xl border border-slate-200 bg-slate-50 p-4'>
              <div className='flex flex-wrap items-start justify-between gap-3'>
                <div>
                  <h3 className='text-base font-semibold text-slate-950'>{suggestion.title}</h3>
                  <p className='mt-1 text-sm text-slate-500'>{suggestion.category}</p>
                </div>
                <span className={`rounded-full px-3 py-1 text-xs font-semibold ${priorityClassName(suggestion.priority)}`}>
                  {suggestion.priority}
                </span>
              </div>
              <p className='mt-4 text-sm leading-6 text-slate-700'>{suggestion.reason}</p>
              <div className='mt-4 rounded-xl bg-white px-4 py-3 text-sm font-medium text-slate-900'>
                {suggestion.action}
              </div>
            </article>
          ))}
        </div>
      )}
    </SectionCard>
  );
}
