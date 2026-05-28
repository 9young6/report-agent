import { useWorkbench } from '../context/WorkbenchContext';
import Header from '../components/layout/Header';
import MarkdownEditor from '../components/editor/MarkdownEditor';
import BottomBar from '../components/layout/BottomBar';
import TemplateSidebar from '../components/panels/TemplateSidebar';
import FillingPanel from '../components/panels/FillingPanel';
import SettingsPanel from '../components/panels/SettingsPanel';
import RunHistoryDrawer from '../components/panels/RunHistoryDrawer';
import ImportDialog from '../components/import/ImportDialog';
import ToastContainer from '../components/common/ToastContainer';

export default function EditorPage() {
  const { state } = useWorkbench();
  const { ui } = state;

  return (
    <div className="h-screen flex flex-col" style={{ background: 'var(--bg)' }}>
      <Header />
      <div className="flex-1 flex overflow-hidden relative">
        {ui.sidebar && <TemplateSidebar />}
        <main className="flex-1 flex flex-col overflow-hidden">
          <div className="flex-1 overflow-auto">
            <MarkdownEditor />
          </div>
        </main>
        {ui.panel === 'filling' && <FillingPanel />}
        {ui.panel === 'settings' && <SettingsPanel />}
        {ui.panel === 'runs' && <RunHistoryDrawer />}
      </div>
      <BottomBar />
      <ToastContainer />
      {ui.importDialog && <ImportDialog />}
    </div>
  );
}
