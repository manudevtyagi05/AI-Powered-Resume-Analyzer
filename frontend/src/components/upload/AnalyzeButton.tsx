import type { AnalysisStage } from '../../hooks/useAnalysis';

interface AnalyzeButtonProps {
  disabled: boolean;
  isWorking: boolean;
  stage: AnalysisStage;
}

const buttonLabels: Record<Exclude<AnalysisStage, 'idle'>, string> = {
  uploading: 'Uploading resume',
  analyzing: 'Analyzing resume',
  preparing: 'Preparing report',
};

export function AnalyzeButton({ disabled, isWorking, stage }: AnalyzeButtonProps) {
  const label = isWorking && stage !== 'idle' ? buttonLabels[stage] : 'Analyze Resume';

  return (
    <button
      type='submit'
      disabled={disabled}
      className='inline-flex items-center justify-center rounded-2xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300'
    >
      {label}
    </button>
  );
}
