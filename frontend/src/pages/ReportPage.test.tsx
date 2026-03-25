import { screen } from '@testing-library/react';
import { vi } from 'vitest';

import App from '../App';
import { ApiError } from '../api/client';
import * as apiClient from '../api/client';
import { sampleAnalysisReport } from '../test/fixtures';
import { renderWithProviders } from '../test/test-utils';

vi.mock('../api/client', async () => {
  const actual = await vi.importActual<typeof import('../api/client')>('../api/client');
  return {
    ...actual,
    uploadResume: vi.fn(),
    createAnalysis: vi.fn(),
    getAnalysis: vi.fn(),
  };
});

const getAnalysisMock = vi.mocked(apiClient.getAnalysis);

describe('ReportPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders the report dashboard from the persisted analysis response', async () => {
    getAnalysisMock.mockResolvedValue(sampleAnalysisReport);
    renderWithProviders(<App />, '/reports/42');

    expect(
      await screen.findByRole('heading', { name: 'Jane Doe' }, { timeout: 5000 }),
    ).toBeInTheDocument();
    expect(screen.getByText('Overall score')).toBeInTheDocument();
    expect(screen.getByText('Score breakdown')).toBeInTheDocument();
    expect(screen.getByText('Suggestions')).toBeInTheDocument();
    expect(screen.getByText('Matched skills')).toBeInTheDocument();
    expect(screen.getByText('Match score')).toBeInTheDocument();
    expect(screen.getByText('Consider adding a professional profile link for completeness.')).toBeInTheDocument();
  });

  it('shows the no-job-description state when no match data is available', async () => {
    getAnalysisMock.mockResolvedValue({
      ...sampleAnalysisReport,
      job_description_text: null,
      job_match: null,
      matched_keywords: [],
      missing_keywords: [],
      report: {
        ...sampleAnalysisReport.report,
        matched_skills: [],
        missing_skills: [],
        ats_warnings: [],
      },
      ats: {
        ...sampleAnalysisReport.ats,
        warnings: [],
      },
    });

    renderWithProviders(<App />, '/reports/42');

    expect(await screen.findByText('Job match')).toBeInTheDocument();
    expect(
      screen.getByText('Add a job description to unlock role matching insights, missing skills, and keyword gaps.'),
    ).toBeInTheDocument();
    expect(screen.getByText('No ATS warnings were found in this report.')).toBeInTheDocument();
  });

  it('shows a recovery state when fetching the report fails', async () => {
    getAnalysisMock.mockRejectedValue(new ApiError('Analysis not found.'));
    renderWithProviders(<App />, '/reports/42');

    expect(await screen.findByText('Could not load report')).toBeInTheDocument();
    expect(screen.getByText('Analysis not found.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });
});




