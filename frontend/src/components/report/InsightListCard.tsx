import { SectionCard } from '../common/AppShell';

interface InsightListCardProps {
  title: string;
  description: string;
  items: string[];
  emptyMessage: string;
}

export function InsightListCard({
  title,
  description,
  items,
  emptyMessage,
}: InsightListCardProps) {
  return (
    <SectionCard title={title} description={description}>
      {items.length === 0 ? (
        <p className='rounded-2xl bg-slate-50 px-4 py-4 text-sm text-slate-500'>{emptyMessage}</p>
      ) : (
        <ul className='space-y-3'>
          {items.map((item) => (
            <li key={item} className='rounded-2xl bg-slate-50 px-4 py-4 text-sm leading-6 text-slate-700'>
              {item}
            </li>
          ))}
        </ul>
      )}
    </SectionCard>
  );
}
