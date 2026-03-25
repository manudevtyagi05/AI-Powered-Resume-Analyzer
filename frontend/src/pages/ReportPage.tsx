import { useQuery } from '@tanstack/react-query';
import { useParams } from 'react-router-dom';

import { getAnalysis, normalizeApiError } from '../api/client';
import { ErrorPanel, LoadingPanel } from '../components/common/AppShell';
import { AtsWarningsCard } from '../components/report/AtsWarningsCard';
import { InsightListCard } from '../components/report/InsightListCard';
import { JobMatchCard } from '../components/report/JobMatchCard';
import { ScoreBreakdownCard } from '../components/report/ScoreBreakdownCard';
import { ScoreOverviewCard } from '../components/report/ScoreOverviewCard';
import { SuggestionListCard } from '../components/report/SuggestionListCard';
import { getAnalysisQueryKey } from '../hooks/useAnalysis';

export function ReportPage() {
  const params = useParams();
  const analysisId = Number(params.analysisId);

  if (!Number.isInteger(analysisId) || analysisId <= 0) {
    return (
      <div className='w-full'>
        <ErrorPanel
          title='Report not found'
          message='The report id in the URL is invalid. Return to the upload page and run a new analysis.'
        />
      </div>
    );
  }

  const query = useQuery({
    queryKey: getAnalysisQueryKey(analysisId),
    queryFn: () => getAnalysis(analysisId),
  });

  if (query.isPending && !query.data) {
    return (
      <div className='w-full'>
        <LoadingPanel title='Loading report' message='Fetching the latest analysis from the API.' />
      </div>
    );
  }

  if (query.isError && !query.data) {
    const error = normalizeApiError(query.error);
    return (
      <div className='w-full'>
        <ErrorPanel
          title='Could not load report'
          message={error.message}
          details={error.fieldErrors.map((item) => `${item.field}: ${item.message}`)}
          onAction={() => {
            void query.refetch();
          }}
        />
      </div>
    );
  }

  if (!query.data) {
    return (
      <div className='w-full'>
        <ErrorPanel title='Missing report data' message='No analysis data was returned for this report.' />
      </div>
    );
  }

  const analysis = query.data;
  const atsWarnings = analysis.ats?.warnings ?? analysis.report.ats_warnings;
  const suggestions = analysis.improvement_suggestions.length > 0 ? analysis.improvement_suggestions : analysis.report.suggestions;

  if (analysis.processing_status !== 'analysis_completed' && analysis.error_message) {
    return (
      <div className='w-full'>
        <ErrorPanel title='Analysis failed' message={analysis.error_message} />
      </div>
    );
  }

  return (
    <div className='w-full space-y-6'>
      <div className='flex flex-col gap-3 md:flex-row md:items-end md:justify-between'>
        <div>
          <p className='text-sm font-medium uppercase tracking-[0.2em] text-blue-700'>Analysis report</p>
          <h1 className='mt-3 text-3xl font-semibold tracking-tight text-slate-950'>
            {analysis.candidate_name || analysis.file_name}
          </h1>
          <p className='mt-2 text-base text-slate-600'>Saved analysis id #{analysis.id} for {analysis.file_name}.</p>
        </div>
        <div className='text-sm text-slate-500'>{query.isFetching ? 'Refreshing report...' : 'Latest report loaded.'}</div>
      </div>

      <div className='grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]'>
        <ScoreOverviewCard
          candidateName={analysis.candidate_name}
          fileName={analysis.file_name}
          score={analysis.score}
          scoreExplanation={analysis.score_explanation}
        />
        <ScoreBreakdownCard breakdown={analysis.score_breakdown} />
      </div>

      <div className='grid gap-6 xl:grid-cols-2'>
        <InsightListCard
          title='Strengths'
          description='Signals that already work well in the current resume.'
          items={analysis.report.strengths}
          emptyMessage='No strengths were highlighted for this report.'
        />
        <InsightListCard
          title='Weaknesses'
          description='The main issues that lowered the score.'
          items={analysis.report.weaknesses}
          emptyMessage='No weaknesses were highlighted for this report.'
        />
      </div>

      <div className='grid gap-6 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]'>
        <SuggestionListCard suggestions={suggestions} />
        <AtsWarningsCard warnings={atsWarnings} />
      </div>

      <JobMatchCard jobMatch={analysis.job_match} />
    </div>
  );
}
