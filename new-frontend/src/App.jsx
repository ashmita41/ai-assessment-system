/**
 * App Component with Material UI Theme Provider
 * 
 * Root application component with MUI theme
 */

import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Provider } from 'react-redux';
import { ThemeProvider, CssBaseline } from '@mui/material';
import { store } from './store/store';
import theme from './theme/theme';
import Layout from './components/layout/Layout';
import Dashboard from './pages/Dashboard';
import Upload from './pages/Upload';
import Tests from './pages/Tests';
import Submissions from './pages/Submissions';
import Processing from './pages/Processing';
import Evaluations from './pages/Evaluations';
import ClassPerformance from './pages/ClassPerformance';
import StudentPerformance from './pages/StudentPerformance';
import EvaluationResults from './pages/EvaluationResults';
import ReportCard from './pages/ReportCard';
import StudentResults from './pages/StudentResults';

function App() {
  return (
    <Provider store={store}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <BrowserRouter>
          <Layout>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/upload" element={<Upload />} />
              <Route path="/tests" element={<Tests />} />
              <Route path="/submissions" element={<Submissions />} />
              <Route path="/processing" element={<Processing />} />
              <Route path="/evaluations" element={<Evaluations />} />
              <Route path="/evaluation-results" element={<EvaluationResults />} />
              <Route path="/student-results" element={<StudentResults />} />
              <Route path="/report-card" element={<ReportCard />} />
              <Route path="/class-performance" element={<ClassPerformance />} />
              <Route path="/student-performance" element={<StudentPerformance />} />
              {/* Placeholder routes */}
              <Route path="/analytics" element={
                <Dashboard />
              } />
              <Route path="/results" element={
                <Dashboard />
              } />
              <Route path="/history" element={
                <Dashboard />
              } />
              <Route path="*" element={
                <Dashboard />
              } />
            </Routes>
          </Layout>
        </BrowserRouter>
      </ThemeProvider>
    </Provider>
  );
}

export default App;
