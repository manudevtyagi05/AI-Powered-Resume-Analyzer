import axios, { AxiosError } from 'axios';
import type { AxiosProgressEvent } from 'axios';

import type {
  AnalysisCreateRequest,
  AnalysisReportResponse,
  ApiErrorPayload,
  ApiFieldError,
  ResumeUploadResponse,
} from '../types/api';

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim() || '';
const defaultErrorMessage = 'We could not complete that request.';

export class ApiError extends Error {
  status?: number;
  fieldErrors: ApiFieldError[];

  constructor(detail: string, status?: number, fieldErrors: ApiFieldError[] = []) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  headers: {
    Accept: 'application/json',
  },
});

function isApiErrorPayload(payload: unknown): payload is ApiErrorPayload {
  return Boolean(
    payload &&
      typeof payload === 'object' &&
      'detail' in payload &&
      typeof (payload as { detail: unknown }).detail === 'string',
  );
}

export function normalizeApiError(error: unknown): ApiError {
  if (error instanceof ApiError) {
    return error;
  }

  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ApiErrorPayload>;
    const payload = axiosError.response?.data;

    if (isApiErrorPayload(payload)) {
      return new ApiError(payload.detail, axiosError.response?.status, payload.errors ?? []);
    }

    return new ApiError(axiosError.message || defaultErrorMessage, axiosError.response?.status);
  }

  if (error instanceof Error) {
    return new ApiError(error.message || defaultErrorMessage);
  }

  return new ApiError(defaultErrorMessage);
}

export async function uploadResume(
  file: File,
  onUploadProgress?: (progress: number) => void,
): Promise<ResumeUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await apiClient.post<ResumeUploadResponse>('/api/v1/resumes', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (event: AxiosProgressEvent) => {
      if (!onUploadProgress) {
        return;
      }

      const total = event.total ?? file.size;
      if (!total) {
        onUploadProgress(0);
        return;
      }

      onUploadProgress(Math.min(100, Math.round((event.loaded / total) * 100)));
    },
  });

  return response.data;
}

export async function createAnalysis(
  payload: AnalysisCreateRequest,
): Promise<AnalysisReportResponse> {
  const response = await apiClient.post<AnalysisReportResponse>('/api/v1/analyses', payload);
  return response.data;
}

export async function getAnalysis(analysisId: number): Promise<AnalysisReportResponse> {
  const response = await apiClient.get<AnalysisReportResponse>(`/api/v1/analyses/${analysisId}`);
  return response.data;
}
