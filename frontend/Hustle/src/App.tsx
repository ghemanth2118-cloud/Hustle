import { MotionConfig } from 'framer-motion';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ToastProvider } from './components/Toast';
import { DashboardPage } from './pages/DashboardPage';
import { GapsPage } from './pages/GapsPage';
import { LandingPage } from './pages/LandingPage';
import { MapPage } from './pages/MapPage';
import { ProcessingPage } from './pages/ProcessingPage';
import { QuizPage } from './pages/QuizPage';
import { RevisionPage } from './pages/RevisionPage';
import { UploadPage } from './pages/UploadPage';

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/upload" element={<UploadPage />} />
            <Route path="/processing/:docId" element={<ProcessingPage />} />
            <Route path="/map/:docId" element={<MapPage />} />
            <Route path="/quiz/:docId" element={<QuizPage />} />
            <Route path="/gaps/:docId" element={<GapsPage />} />
            <Route path="/revision" element={<RevisionPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </MotionConfig>
  );
}

export default App;
