import { useMutation, useQueryClient } from '@tanstack/react-query';
import { startTransition, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError, createAnalysis, normalizeApiError, uploadResume } from '../api/client';
import type { AnalysisReportResponse } from '../types/api';

export type AnalysisStage = 'idle' | 'uploading' | 'analyzing' | 'preparing';

export interface AnalyzeResumeInput {
  file: File;
  jobDescription: string;
}

export function getAnalysisQueryKey(analysisId: number) {
  return ['analysis', analysisId] as const;
}

export function useAnalyzeResume() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [stage, setStage] = useState<AnalysisStage>('idle');
  const [uploadProgress, setUploadProgress] = useState(0);

  const mutation = useMutation({
    mutationFn: async ({ file, jobDescription }: AnalyzeResumeInput) => {
      setStage('uploading');
      setUploadProgress(0);

      const uploadResponse = await uploadResume(file, setUploadProgress);

      if (!uploadResponse.id) {
        throw new ApiError('The upload completed, but no resume id was returned.');
      }

      setStage('analyzing');
      const analysis = await createAnalysis({
        resume_id: uploadResponse.id,
        job_description_text: jobDescription.trim() || undefined,
      });

      setStage('preparing');
      return analysis;
    },
    onSuccess: (analysis: AnalysisReportResponse) => {
      queryClient.setQueryData(getAnalysisQueryKey(analysis.id), analysis);
      startTransition(() => {
        navigate(`/reports/${analysis.id}`);
      });
    },
    onError: () => {
      setStage('idle');
      setUploadProgress(0);
    },
  });

  return {
    analyze: mutation.mutateAsync,
    error: mutation.error ? normalizeApiError(mutation.error) : null,
    isWorking: mutation.isPending,
    reset: () => {
      mutation.reset();
      setStage('idle');
      setUploadProgress(0);
    },
    stage,
    uploadProgress,
  };
}
