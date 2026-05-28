import { useEffect } from 'react';
import { useWorkbench } from '../../context/WorkbenchContext';

const TOAST_STYLES = {
  info: { background: 'var(--surface)', color: 'var(--text)', border: '1px solid var(--border)' },
  success: { background: 'var(--success)', color: '#fff', border: 'none' },
  error: { background: 'var(--error)', color: '#fff', border: 'none' },
};

export default function ToastContainer() {
  const { state, dispatch } = useWorkbench();

  useEffect(() => {
    if (state.ui.toasts.length === 0) return;
    const timer = setTimeout(() => {
      dispatch({ type: 'REMOVE_TOAST', payload: state.ui.toasts[0].id });
    }, 3000);
    return () => clearTimeout(timer);
  }, [state.ui.toasts, dispatch]);

  return (
    <div className="fixed bottom-12 right-4 z-50 space-y-2 pointer-events-none">
      {state.ui.toasts.map(toast => (
        <div
          key={toast.id}
          className="px-4 py-2 rounded-md shadow-lg text-sm pointer-events-auto"
          style={TOAST_STYLES[toast.type] || TOAST_STYLES.info}
        >
          {toast.message}
        </div>
      ))}
    </div>
  );
}
