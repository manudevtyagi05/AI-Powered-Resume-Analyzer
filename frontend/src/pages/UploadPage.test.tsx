import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';

import App from '../App';
import { ApiError } from '../api/client';
import * as apiClient from '../api/client';
import { sampleAnalysisReport } from '../test/fixtures';
import { renderWithProviders } from '../test/test-utils';
import { validateUploadForm } from '../utils/validation';

vi.mock('../api/client', async () => {
  const actual = await vi.importActual<typeof import('../api/client')>('../api/client');
  return {
    ...actual,
    uploadResume: vi.fn(),
    createAnalysis: vi.fn(),
    getAnalysis: vi.fn(),
  };
});

const uploadResumeMock = vi.mocked(apiClient.uploadResume);
const createAnalysisMock = vi.mocked(apiClient.createAnalysis);
const getAnalysisMock = vi.mocked(apiClient.getAnalysis);

describe('UploadPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    uploadResumeMock.mockResolvedValue({
      id: 12,
      file_name: 'resume.txt',
      stored_file_path: 'uploads/resume.txt',
      content_type: 'text/plain',
      file_size_bytes: 128,
      processing_status: 'text_extracted',
      created_at: '2026-03-25T08:00:00Z',
    });
    createAnalysisMock.mockResolvedValue(sampleAnalysisReport);
    getAnalysisMock.mockResolvedValue(sampleAnalysisReport);
  });

  it('enables submit after a valid resume is selected', async () => {
    const user = userEvent.setup();
    renderWithProviders(<App />);

    const analyzeButton = screen.getByRole('button', { name: 'Analyze Resume' });
    expect(analyzeButton).toBeDisabled();

    await user.upload(
      screen.getByLabelText('Upload resume file'),
      new File(['Jane Doe'], 'resume.txt', { type: 'text/plain' }),
    );

    expect(analyzeButton).toBeEnabled();
  });

  it('rejects unsupported file types before submit', () => {
    const result = validateUploadForm({
      file: new File(['bad'], 'resume.exe', { type: 'application/octet-stream' }),
      jobDescription: '',
    });

    expect(result.file).toBe('Unsupported file type. Use PDF, DOCX, or TXT.');
  });

  it('rejects oversized files before submit', async () => {
    const user = userEvent.setup();
    renderWithProviders(<App />);

    const oversizedFile = new File(
      [new Uint8Array(5 * 1024 * 1024 + 1)],
      'resume.txt',
      { type: 'text/plain' },
    );

    await user.upload(screen.getByLabelText('Upload resume file'), oversizedFile);

    expect(screen.getByText('File is too large. Choose a file smaller than 5 MB.')).toBeInTheDocument();
  });

  it('runs upload then analysis and redirects to the saved report', async () => {
    const user = userEvent.setup();
    renderWithProviders(<App />);

    const file = new File(['Jane Doe'], 'resume.txt', { type: 'text/plain' });
    await user.upload(screen.getByLabelText('Upload resume file'), file);
    await user.type(screen.getByLabelText('Job description'), 'Python FastAPI role');
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }));

    await waitFor(() => {
      expect(uploadResumeMock).toHaveBeenCalledTimes(1);
      expect(createAnalysisMock).toHaveBeenCalledTimes(1);
    });

    expect(uploadResumeMock.mock.invocationCallOrder[0]).toBeLessThan(
      createAnalysisMock.mock.invocationCallOrder[0],
    );
    expect(createAnalysisMock).toHaveBeenCalledWith({
      resume_id: 12,
      job_description_text: 'Python FastAPI role',
    });

    expect(
      await screen.findByRole('heading', { name: 'Jane Doe' }, { timeout: 5000 }),
    ).toBeInTheDocument();
    expect(screen.getByText('Overall score')).toBeInTheDocument();
  });

  it('shows backend errors clearly when the request fails', async () => {
    const user = userEvent.setup();
    uploadResumeMock.mockRejectedValueOnce(new ApiError('Unsupported file from server.'));
    renderWithProviders(<App />);

    await user.upload(
      screen.getByLabelText('Upload resume file'),
      new File(['Jane Doe'], 'resume.txt', { type: 'text/plain' }),
    );
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }));

    expect(await screen.findByText('Unsupported file from server.')).toBeInTheDocument();
  });
});

