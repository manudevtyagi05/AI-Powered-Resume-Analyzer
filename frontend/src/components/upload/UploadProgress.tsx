import type { AnalysisStage } from '../../hooks/useAnalysis';

interface UploadProgressProps {
  stage: AnalysisStage;
  uploadProgress: number;
}

const stageLabels: Record<Exclude<AnalysisStage, 'idle'>, string> = {
  uploading: 'Uploading',
  analyzing: 'Analyzing',
  preparing: 'Preparing report',
};

export function UploadProgress({ stage, uploadProgress }: UploadProgressProps) {
  if (stage === 'idle') {
    return null;
  }

  const progress = stage === 'uploading' ? uploadProgress : stage === 'analyzing' ? 88 : 100;

  return (
    <div className='rounded-2xl border border-blue-200 bg-blue-50 px-4 py-4'>
      <div className='flex items-center justify-between gap-3'>
        <div>
          <p className='text-sm font-semibold text-blue-950'>{stageLabels[stage]}</p>
          <p className='mt-1 text-sm text-blue-800'>Please keep this tab open while we prepare the report.</p>
        </div>
        <span className='text-sm font-medium text-blue-900'>{progress}%</span>
      </div>
      <div className='mt-3 h-2 rounded-full bg-blue-100'>
        <div
          className='h-2 rounded-full bg-blue-600 transition-all duration-300'
          style={{ width: `${progress}%` }}
        />
      </div>
    </div>
  );
}
