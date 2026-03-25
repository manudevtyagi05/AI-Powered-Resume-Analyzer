import { useId, useRef, useState } from 'react';

import { formatFileSize } from '../../utils/format';

interface FileUploadProps {
  file: File | null;
  error?: string;
  disabled?: boolean;
  onFileSelect: (file: File | null) => void;
}

export function FileUpload({ file, error, disabled = false, onFileSelect }: FileUploadProps) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  function assignFile(fileList: FileList | null) {
    onFileSelect(fileList?.[0] ?? null);
  }

  return (
    <div className='space-y-3'>
      <div
        className={[
          'rounded-3xl border-2 border-dashed px-5 py-8 transition',
          disabled ? 'cursor-not-allowed opacity-70' : 'cursor-pointer',
          error ? 'border-rose-300 bg-rose-50/60' : 'border-slate-300 bg-slate-50/80',
          isDragging ? 'border-blue-400 bg-blue-50' : '',
        ].join(' ')}
        onClick={() => {
          if (!disabled) {
            inputRef.current?.click();
          }
        }}
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) {
            setIsDragging(true);
          }
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setIsDragging(false);
          if (!disabled) {
            assignFile(event.dataTransfer.files);
          }
        }}
        role='button'
        tabIndex={disabled ? -1 : 0}
        onKeyDown={(event) => {
          if (disabled) {
            return;
          }
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            inputRef.current?.click();
          }
        }}
      >
        <input
          ref={inputRef}
          id={inputId}
          aria-label='Upload resume file'
          type='file'
          accept='.pdf,.docx,.txt'
          className='hidden'
          disabled={disabled}
          onChange={(event) => {
            assignFile(event.currentTarget.files);
            event.currentTarget.value = '';
          }}
        />
        <div className='mx-auto max-w-lg text-center'>
          <p className='text-lg font-semibold text-slate-950'>Drop your resume here</p>
          <p className='mt-2 text-sm text-slate-500'>
            Choose a PDF, DOCX, or TXT file up to 5 MB.
          </p>
          <button
            type='button'
            className='mt-5 inline-flex items-center rounded-xl bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800'
            disabled={disabled}
          >
            Select file
          </button>
        </div>
      </div>

      {file ? (
        <div className='rounded-2xl border border-slate-200 bg-white px-4 py-3'>
          <p className='text-sm font-medium text-slate-900'>{file.name}</p>
          <p className='mt-1 text-sm text-slate-500'>{formatFileSize(file.size)}</p>
        </div>
      ) : null}

      {error ? <p className='text-sm text-rose-700'>{error}</p> : null}
    </div>
  );
}
