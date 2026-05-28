import { WorkbenchProvider } from './context/WorkbenchContext';
import EditorPage from './pages/EditorPage';
import ErrorBoundary from './components/common/ErrorBoundary';

export default function App() {
  return (
    <ErrorBoundary>
      <WorkbenchProvider>
        <EditorPage />
      </WorkbenchProvider>
    </ErrorBoundary>
  );
}
