import { createContext, useReducer, useCallback } from 'react';
import { clearValidationState } from '../workbench/workflow';

// eslint-disable-next-line react-refresh/only-export-components -- context must live with provider
export const WorkbenchContext = createContext(null);

const initialState = {
  template: {
    content: '',
    name: 'Untitled',
    fillings: {},
    exampleParams: {},
    note: '',
    dirty: false,
    id: null,
  },
  runs: { list: [], current: null },
  settings: { llm: {}, ragflow: {}, output: {}, mock_mode: false },
  ui: {
    sidebar: false,
    panel: null,       // 'filling' | 'settings' | 'runs' | 'import' | null
    preview: false,
    toasts: [],
    selectedPlaceholder: null,
    importDialog: false,
    validationResult: null,
    aiSuggestions: [],
    ignoredSuggestionIds: [],
    syncInitialized: false,
    syncFingerprint: null,
  },
};

let toastId = 0;

function reducer(state, action) {
  switch (action.type) {
    case 'SET_TEMPLATE':
      return {
        ...state,
        template: {
          ...state.template,
          ...action.payload,
          dirty: action.payload?.dirty ?? true,
        },
        ui: {
          ...clearValidationState({ ...state.ui }),
          aiSuggestions: [],
          ignoredSuggestionIds: [],
        },
      };
    case 'SET_TEMPLATE_CLEAN':
      return { ...state, template: { ...state.template, dirty: false } };
    case 'SET_RUNS':
      return { ...state, runs: { ...state.runs, list: action.payload } };
    case 'SET_CURRENT_RUN':
      return { ...state, runs: { ...state.runs, current: action.payload } };
    case 'SET_SETTINGS':
      return {
        ...state,
        settings: action.payload,
        ui: clearValidationState({ ...state.ui }),
      };
    case 'TOGGLE_SIDEBAR':
      return { ...state, ui: { ...state.ui, sidebar: !state.ui.sidebar } };
    case 'SET_PANEL':
      return { ...state, ui: { ...state.ui, panel: action.payload } };
    case 'TOGGLE_PREVIEW':
      return { ...state, ui: { ...state.ui, preview: !state.ui.preview } };
    case 'SET_SELECTED_PLACEHOLDER':
      return { ...state, ui: { ...state.ui, selectedPlaceholder: action.payload } };
    case 'SET_VALIDATION_RESULT':
      return { ...state, ui: { ...state.ui, validationResult: action.payload } };
    case 'SET_AI_SUGGESTIONS':
      return { ...state, ui: { ...state.ui, aiSuggestions: action.payload || [], ignoredSuggestionIds: [] } };
    case 'IGNORE_AI_SUGGESTION':
      return {
        ...state,
        ui: {
          ...state.ui,
          ignoredSuggestionIds: [...state.ui.ignoredSuggestionIds, action.payload],
        },
      };
    case 'RESET_AI_SUGGESTIONS':
      return { ...state, ui: { ...state.ui, aiSuggestions: [], ignoredSuggestionIds: [] } };
    case 'SET_SYNC_INITIALIZED':
      return { ...state, ui: { ...state.ui, syncInitialized: true } };
    case 'MARK_SYNCED':
      return { ...state, ui: { ...state.ui, syncFingerprint: action.payload } };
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
