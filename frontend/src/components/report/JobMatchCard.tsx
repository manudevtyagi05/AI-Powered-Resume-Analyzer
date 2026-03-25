import type { JobMatchResponse } from '../../types/api';
import { formatPercentage } from '../../utils/format';
import { SectionCard } from '../common/AppShell';

interface JobMatchCardProps {
  jobMatch: JobMatchResponse | null;
}

function SkillList({ label, items, tone }: { label: string; items: string[]; tone: 'match' | 'gap' }) {
  const className =
    tone === 'match'
      ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
      : 'bg-amber-50 text-amber-700 ring-1 ring-amber-200';

  return (
    <div>
      <p className='text-sm font-medium text-slate-900'>{label}</p>
      <div className='mt-3 flex flex-wrap gap-2'>
        {items.length === 0 ? (
          <span className='text-sm text-slate-500'>None identified.</span>
        ) : (
          items.map((item) => (
            <span key={item} className={`rounded-full px-3 py-1 text-xs font-semibold ${className}`}>
              {item}
            </span>
          ))
        )}
      </div>
    </div>
  );
}

export function JobMatchCard({ jobMatch }: JobMatchCardProps) {
  return (
    <SectionCard
      title='Job match'
      description='How the resume lines up with the pasted role description.'
    >
      {!jobMatch ? (
        <div className='rounded-2xl bg-slate-50 px-4 py-4 text-sm text-slate-500'>
          Add a job description to unlock role matching insights, missing skills, and keyword gaps.
        </div>
      ) : (
        <div className='space-y-6'>
          <div className='grid gap-4 md:grid-cols-3'>
            <div className='rounded-2xl bg-slate-50 px-4 py-4'>
              <p className='text-sm text-slate-500'>Match score</p>
              <p className='mt-2 text-2xl font-semibold text-slate-950'>{formatPercentage(jobMatch.overall_score)}</p>
            </div>
            <div className='rounded-2xl bg-slate-50 px-4 py-4'>
              <p className='text-sm text-slate-500'>Text similarity</p>
              <p className='mt-2 text-2xl font-semibold text-slate-950'>{formatPercentage(jobMatch.text_similarity_score)}</p>
            </div>
            <div className='rounded-2xl bg-slate-50 px-4 py-4'>
              <p className='text-sm text-slate-500'>Skill overlap</p>
              <p className='mt-2 text-2xl font-semibold text-slate-950'>{formatPercentage(jobMatch.skill_match_score)}</p>
            </div>
          </div>

          {jobMatch.explanation ? (
            <p className='text-sm leading-6 text-slate-700'>{jobMatch.explanation}</p>
          ) : null}

          <div className='grid gap-6 md:grid-cols-2'>
            <SkillList label='Matched skills' items={jobMatch.matched_skills} tone='match' />
            <SkillList label='Missing skills' items={jobMatch.missing_skills} tone='gap' />
          </div>
        </div>
      )}
    </SectionCard>
  );
}
