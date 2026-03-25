import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

import { breakdownLabels, breakdownOrder, formatPercentage } from '../../utils/format';
import { SectionCard } from '../common/AppShell';

interface ScoreBreakdownCardProps {
  breakdown: Record<string, number>;
}

const barColors = ['#2563eb', '#0f766e', '#d97706', '#7c3aed', '#475569'];

export function ScoreBreakdownCard({ breakdown }: ScoreBreakdownCardProps) {
  const data = breakdownOrder.map((key, index) => ({
    key,
    label: breakdownLabels[key],
    value: breakdown[key] ?? 0,
    fill: barColors[index],
  }));

  return (
    <SectionCard
      title='Score breakdown'
      description='The weighted categories used to produce the final resume score.'
    >
      <div className='space-y-5'>
        <div className='h-72'>
          <ResponsiveContainer width='100%' height='100%'>
            <BarChart data={data} layout='vertical' margin={{ left: 8, right: 16, top: 8, bottom: 8 }}>
              <XAxis type='number' domain={[0, 100]} hide />
              <YAxis type='category' dataKey='label' width={110} tickLine={false} axisLine={false} />
              <Tooltip formatter={(value) => formatPercentage(Number(value))} cursor={{ fill: '#f8fafc' }} />
              <Bar dataKey='value' radius={[999, 999, 999, 999]}>
                {data.map((entry) => (
                  <Cell key={entry.key} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className='space-y-3'>
          {data.map((entry) => (
            <div key={entry.key} className='space-y-2'>
              <div className='flex items-center justify-between text-sm'>
                <span className='font-medium text-slate-700'>{entry.label}</span>
                <span className='text-slate-500'>{formatPercentage(entry.value)}</span>
              </div>
              <div className='h-2 rounded-full bg-slate-100'>
                <div className='h-2 rounded-full' style={{ width: `${Math.max(entry.value, 4)}%`, backgroundColor: entry.fill }} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </SectionCard>
  );
}
