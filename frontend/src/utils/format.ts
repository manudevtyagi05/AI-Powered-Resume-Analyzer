export const breakdownOrder = [
  'skills',
  'experience',
  'projects',
  'education',
  'ats_compatibility',
] as const;

export const breakdownLabels: Record<(typeof breakdownOrder)[number], string> = {
  skills: 'Skills',
  experience: 'Experience',
  projects: 'Projects',
  education: 'Education',
  ats_compatibility: 'ATS compatibility',
};

export function formatPercentage(value: number): string {
  return `${Math.round(value)}%`;
}

export function formatScore(value: number): string {
  return Math.round(value).toString();
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }

  const units = ['KB', 'MB', 'GB'];
  let size = bytes / 1024;
  let unitIndex = 0;

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex += 1;
  }

  return `${size.toFixed(size >= 10 ? 0 : 1)} ${units[unitIndex]}`;
}

export function getScoreTone(score: number) {
  if (score >= 80) {
    return {
      fill: '#059669',
      badgeClassName: 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200',
      label: 'Strong',
    };
  }

  if (score >= 60) {
    return {
      fill: '#d97706',
      badgeClassName: 'bg-amber-50 text-amber-700 ring-1 ring-amber-200',
      label: 'Promising',
    };
  }

  return {
    fill: '#dc2626',
    badgeClassName: 'bg-rose-50 text-rose-700 ring-1 ring-rose-200',
    label: 'Needs work',
  };
}
