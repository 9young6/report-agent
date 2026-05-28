import { createContext, useContext, useReducer, useCallback } from 'react';

const WorkbenchContext = createContext(null);

const initialState = {
  template: { content: '', name: 'Untitled', fillings: {}, dirty: false, id: null },
  runs: { list: [], current: null },
  settings: { llm: {}, ragflow: {}, output: {}, mock_mode: false },
  ui: {
    sidebar: false,
    panel: null,       // 'filling' | 'settings' | 'runs' | 'import' | null
    preview: false,
    toasts: [],
    selectedPlaceholder: null,
    importDialog: false,
  },
};

let toastId = 0;

function reducer(state, action) {
  switch (action.type) {
    case 'SET_TEMPLATE':
      return { ...state, template: { ...state.template, ...action.payload, dirty: true } };
    case 'SET_TEMPLATE_CLEAN':
      return { ...state, template: { ...state.template, dirty: false } };
    case 'SET_RUNS':
      return { ...state, runs: { ...state.runs, list: action.payload } };
    case 'SET_CURRENT_RUN':
      return { ...state, runs: { ...state.runs, current: action.payload } };
    case 'SET_SETTINGS':
      return { ...state, settings: action.payload };
    case 'TOGGLE_SIDEBAR':
      return { ...state, ui: { ...state.ui, sidebar: !state.ui.sidebar } };
    case 'SET_PANEL':
      return { ...state, ui: { ...state.ui, panel: action.payload } };
    case 'TOGGLE_PREVIEW':
      return { ...state, ui: { ...state.ui, preview: !state.ui.preview } };
    case 'SET_SELECTED_PLACEHOLDER':
      return { ...state, ui: { ...state.ui, selectedPlaceholder: action.payload } };
    case 'TOGGLE_IMPORT_DIALOG':
      return { ...state, ui: { ...state.ui, importDialog: !state.ui.importDialog } };
    case 'ADD_TOAST':
      return { ...state, ui: { ...state.ui, toasts: [...state.ui.toasts, { ...action.payload, id: ++toastId }] } };
    case 'REMOVE_TOAST':
      return { ...state, ui: { ...state.ui, toasts: state.ui.toasts.filter(t => t.id !== action.payload) } };
    default:
      return state;
  }
}

export function WorkbenchProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  const addToast = useCallback((message, type = 'info') => {
    dispatch({ type: 'ADD_TOAST', payload: { message, type } });
  }, []);

  return (
    <WorkbenchContext.Provider value={{ state, dispatch, addToast }}>
      {children}
    </WorkbenchContext.Provider>
  );
}

export function useWorkbench() {
  const ctx = useContext(WorkbenchContext);
  if (!ctx) throw new Error('useWorkbench must be used within WorkbenchProvider');
  return ctx;
}
