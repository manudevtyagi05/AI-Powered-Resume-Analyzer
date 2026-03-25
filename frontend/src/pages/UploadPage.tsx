import { useState, type FormEvent } from 'react';

import { ErrorPanel, SectionCard } from '../components/common/AppShell';
import { AnalyzeButton } from '../components/upload/AnalyzeButton';
import { FileUpload } from '../components/upload/FileUpload';
import { JobDescriptionInput } from '../components/upload/JobDescriptionInput';
import { UploadProgress } from '../components/upload/UploadProgress';
import { useAnalyzeResume } from '../hooks/useAnalysis';
import { formatFileSize } from '../utils/format';
import { validateUploadForm } from '../utils/validation';

export function UploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [jobDescription, setJobDescription] = useState('');
  const [formErrors, setFormErrors] = useState<{ file?: string; jobDescription?: string }>({});
  const { analyze, error, isWorking, reset, stage, uploadProgress } = useAnalyzeResume();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const nextErrors = validateUploadForm({
      file: selectedFile,
      jobDescription,
    });
    setFormErrors(nextErrors);

    if (Object.keys(nextErrors).length > 0 || !selectedFile) {
      return;
    }

    try {
      await analyze({
        file: selectedFile,
        jobDescription,
      });
    } catch {
      // The mutation error is rendered in the UI state below.
    }
  }

  const isSubmitDisabled =
    isWorking || !selectedFile || Boolean(formErrors.file) || Boolean(formErrors.jobDescription);

  return (
    <div className='w-full space-y-6'>
      <div className='max-w-3xl'>
        <p className='text-sm font-medium uppercase tracking-[0.2em] text-blue-700'>Resume dashboard</p>
        <h1 className='mt-3 text-4xl font-semibold tracking-tight text-slate-950'>Upload a resume and review the report.</h1>
        <p className='mt-4 text-base leading-7 text-slate-600'>
          Keep the workflow simple: upload one resume, optionally add a job description, and open a clear report with score breakdowns, ATS warnings, and suggestions.
        </p>
      </div>

      <div className='grid gap-6 xl:grid-cols-[minmax(0,1.8fr)_minmax(280px,1fr)]'>
        <form className='space-y-6' onSubmit={handleSubmit} noValidate>
          <SectionCard title='Upload resume' description='Start with a supported file type and add an optional target role.'>
            <div className='space-y-6'>
              <FileUpload
                file={selectedFile}
                error={formErrors.file}
                disabled={isWorking}
                onFileSelect={(file) => {
                  setSelectedFile(file);
                  reset();
                  const nextErrors = validateUploadForm({ file, jobDescription });
                  setFormErrors({
                    file: file ? nextErrors.file : undefined,
                    jobDescription: nextErrors.jobDescription,
                  });
                }}
              />

              <JobDescriptionInput
                value={jobDescription}
                error={formErrors.jobDescription}
                disabled={isWorking}
                onChange={(value) => {
                  setJobDescription(value);
                  reset();
                  const nextErrors = validateUploadForm({ file: selectedFile, jobDescription: value });
                  setFormErrors({
                    file: selectedFile ? nextErrors.file : formErrors.file,
                    jobDescription: nextErrors.jobDescription,
                  });
                }}
              />

              <div className='flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-slate-50 px-4 py-4'>
                <div>
                  <p className='text-sm font-medium text-slate-900'>Ready to analyze</p>
                  <p className='mt-1 text-sm text-slate-500'>
                    Supported files: PDF, DOCX, TXT. Current backend limit: {formatFileSize(5 * 1024 * 1024)}.
                  </p>
                </div>
                <AnalyzeButton disabled={isSubmitDisabled} isWorking={isWorking} stage={stage} />
              </div>
            </div>
          </SectionCard>

          <UploadProgress stage={stage} uploadProgress={uploadProgress} />

          {error ? (
            <ErrorPanel
              title='Request failed'
              message={error.message}
              details={error.fieldErrors.map((item) => `${item.field}: ${item.message}`)}
            />
          ) : null}
        </form>

        <div className='space-y-6'>
          <SectionCard title='What the report includes' description='The dashboard stays focused on the signal recruiters care about.'>
            <ul className='space-y-3 text-sm leading-6 text-slate-700'>
              <li className='rounded-2xl bg-slate-50 px-4 py-3'>Overall resume score with a category breakdown.</li>
              <li className='rounded-2xl bg-slate-50 px-4 py-3'>Strengths, weaknesses, and concrete improvement suggestions.</li>
              <li className='rounded-2xl bg-slate-50 px-4 py-3'>ATS warnings and optional job-match scoring when a role description is included.</li>
            </ul>
          </SectionCard>

          <SectionCard title='Recommended flow' description='Use the persisted pipeline so reports can be revisited by id.'>
            <ol className='space-y-3 text-sm leading-6 text-slate-700'>
              <li className='rounded-2xl bg-slate-50 px-4 py-3'>1. Upload the resume file.</li>
              <li className='rounded-2xl bg-slate-50 px-4 py-3'>2. Paste an optional job description.</li>
              <li className='rounded-2xl bg-slate-50 px-4 py-3'>3. Open the saved analysis report at a dedicated route.</li>
            </ol>
          </SectionCard>
        </div>
      </div>
    </div>
  );
}


