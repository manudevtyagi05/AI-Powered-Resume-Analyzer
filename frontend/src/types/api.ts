export interface ApiFieldError {
  field: string;
  message: string;
}

export interface ApiErrorPayload {
  detail: string;
  errors?: ApiFieldError[];
}

export interface ResumeUploadResponse {
  id: number | null;
  file_name: string;
  stored_file_path: string;
  content_type: string | null;
  file_size_bytes: number;
  processing_status: string;
  created_at: string | null;
}

export interface ExtractedProfileResponse {
  candidate_name: string | null;
  email: string | null;
  phone: string | null;
  summary: string | null;
  skills: string[];
  education: string[];
  experience: string[];
  projects: string[];
  certifications: string[];
  experience_years: number | null;
}

export interface AnalysisArtifactResponse {
  id: number | null;
  stage: string;
  provider: string;
  status: string;
  provider_version: string | null;
  model_name: string | null;
  payload: Record<string, unknown>;
  artifact_metadata: Record<string, unknown>;
  created_at: string | null;
}

export interface AtsWarningResponse {
  code: string;
  severity: string;
  message: string;
}

export interface AtsAnalysisResponse {
  score: number;
  warnings: AtsWarningResponse[];
  metrics: Record<string, number>;
}

export interface JobMatchResponse {
  overall_score: number;
  text_similarity_score: number;
  skill_match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  explanation: string | null;
}

export interface ImprovementSuggestionResponse {
  code: string;
  category: string;
  priority: string;
  title: string;
  reason: string;
  action: string;
}

export interface CanonicalAnalysisReportResponse {
  score: number;
  breakdown: Record<string, number>;
  strengths: string[];
  weaknesses: string[];
  suggestions: ImprovementSuggestionResponse[];
  ats_warnings: AtsWarningResponse[];
  matched_skills: string[];
  missing_skills: string[];
}

export interface AnalysisCreateRequest {
  resume_id: number;
  job_description_text?: string;
}

export interface AnalysisReportResponse {
  id: number;
  resume_id: number;
  report_type: string;
  job_description_text: string | null;
  matched_keywords: string[];
  missing_keywords: string[];
  created_at: string | null;
  file_name: string;
  candidate_name: string | null;
  processing_status: string;
  error_message: string | null;
  report: CanonicalAnalysisReportResponse;
  score: number;
  score_breakdown: Record<string, number>;
  score_explanation: string | null;
  extracted_text_preview: string;
  profile: ExtractedProfileResponse | null;
  ats: AtsAnalysisResponse | null;
  job_match: JobMatchResponse | null;
  improvement_suggestions: ImprovementSuggestionResponse[];
  artifacts: AnalysisArtifactResponse[];
}
