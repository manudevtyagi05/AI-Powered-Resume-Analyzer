import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';

import { AppShell } from './components/common/AppShell';
import { UploadPage } from './pages/UploadPage';

const ReportPage = lazy(async () => {
  const module = await import('./pages/ReportPage');
  return { default: module.ReportPage };
});

function PageFallback() {
  return (
    <div className='w-full rounded-3xl border border-slate-200 bg-white px-6 py-10 text-sm text-slate-500 shadow-sm'>
      Loading page...
    </div>
  );
}

export function App() {
  return (
    <AppShell>
      <Routes>
        <Route path='/' element={<UploadPage />} />
        <Route
          path='/reports/:analysisId'
          element={
            <Suspense fallback={<PageFallback />}>
              <ReportPage />
            </Suspense>
          }
        />
        <Route path='*' element={<Navigate to='/' replace />} />
      </Routes>
    </AppShell>
  );
}

export default App;
