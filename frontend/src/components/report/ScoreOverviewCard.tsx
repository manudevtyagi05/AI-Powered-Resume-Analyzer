import {
  PolarAngleAxis,
  RadialBar,
  RadialBarChart,
  ResponsiveContainer,
} from 'recharts';

import { getScoreTone } from '../../utils/format';
import { SectionCard } from '../common/AppShell';

interface ScoreOverviewCardProps {
  candidateName: string | null;
  fileName: string;
  score: number;
  scoreExplanation: string | null;
}

export function ScoreOverviewCard({
  candidateName,
  fileName,
  score,
  scoreExplanation,
}: ScoreOverviewCardProps) {
  const tone = getScoreTone(score);
  const chartData = [{ name: 'score', value: score, fill: tone.fill }];

  return (
    <SectionCard
      title='Overall score'
      description='A single view of how the resume performed across core scoring categories.'
      aside={<span className={`rounded-full px-3 py-1 text-xs font-semibold ${tone.badgeClassName}`}>{tone.label}</span>}
    >
      <div className='grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)] lg:items-center'>
        <div className='relative mx-auto h-56 w-full max-w-[240px]'>
          <ResponsiveContainer width='100%' height='100%'>
            <RadialBarChart
              data={chartData}
              innerRadius='72%'
              outerRadius='100%'
              startAngle={90}
              endAngle={-270}
            >
              <PolarAngleAxis type='number' domain={[0, 100]} tick={false} />
              <RadialBar background dataKey='value' cornerRadius={12} />
            </RadialBarChart>
          </ResponsiveContainer>
          <div className='pointer-events-none absolute inset-0 flex flex-col items-center justify-center'>
            <span className='text-5xl font-semibold tracking-tight text-slate-950'>{Math.round(score)}</span>
            <span className='mt-1 text-sm text-slate-500'>out of 100</span>
          </div>
        </div>

        <div className='space-y-4'>
          <div>
            <p className='text-sm text-slate-500'>Candidate</p>
            <p className='mt-1 text-xl font-semibold text-slate-950'>{candidateName || fileName}</p>
          </div>
          <div>
            <p className='text-sm text-slate-500'>Uploaded file</p>
            <p className='mt-1 text-sm text-slate-700'>{fileName}</p>
          </div>
          <div>
            <p className='text-sm text-slate-500'>Summary</p>
            <p className='mt-1 text-sm leading-6 text-slate-700'>
              {scoreExplanation || 'Score generated from skills, experience, projects, education, and ATS compatibility.'}
            </p>
          </div>
        </div>
      </div>
    </SectionCard>
  );
}

