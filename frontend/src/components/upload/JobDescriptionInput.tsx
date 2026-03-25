interface JobDescriptionInputProps {
  value: string;
  error?: string;
  disabled?: boolean;
  onChange: (value: string) => void;
}

export function JobDescriptionInput({
  value,
  error,
  disabled = false,
  onChange,
}: JobDescriptionInputProps) {
  return (
    <div>
      <div className='flex items-center justify-between'>
        <label htmlFor='job-description' className='text-sm font-medium text-slate-900'>
          Job description
        </label>
        <span className='text-xs text-slate-400'>Optional</span>
      </div>
      <textarea
        id='job-description'
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        rows={7}
        placeholder='Paste the role description to compare required skills and keywords.'
        className='mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100 disabled:cursor-not-allowed disabled:bg-slate-50'
      />
      <div className='mt-2 flex items-center justify-between'>
        <p className='text-xs text-slate-500'>Add the target role to unlock job-match scoring and missing skill gaps.</p>
        <span className='text-xs text-slate-400'>{value.length}/10000</span>
      </div>
      {error ? <p className='mt-2 text-sm text-rose-700'>{error}</p> : null}
    </div>
  );
}
