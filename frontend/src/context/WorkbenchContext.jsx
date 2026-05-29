import { createContext, useCallback, useReducer } from 'react';

// eslint-disable-next-line react-refresh/only-export-components
export const WorkbenchContext = createContext(null);

const initialState = {
  template: {
    id: null,
    name: '未命名模板',
    content: '',
    fillings: {},
    dirty: false,
    lastSavedAt: null,
  },
  runs: {
    list: [],
    current: null,
  },
  settings: {
    llm: {},
    ragflow: {},
    output: {},
    mock_mode: false,
  },
  schemas: [],
  ui: {
    sidebar: false,
    panel: null,
    importDialog: false,
    sourceMode: false,
    selectedPlaceholder: null,
    selectedPlaceholderRange: null,
    inspectorTab: 'preview',
    validationResult: null,
    aiSuggestions: [],
    ignoredSuggestionIds: [],
    previewSource: null,
    toasts: [],
  },
};

let toastId = 0;

function resetDerivedUi(ui, patch = {}) {
  return {
    ...ui,
    validationResult: null,
    previewSource: null,
    ...patch,
  };
}

function reducer(state, action) {
  switch (action.type) {
    case 'SET_TEMPLATE': {
      const clearSelectionRange = Object.prototype.hasOwnProperty.call(action.payload || {}, 'content');
      return {
        ...state,
        template: { ...state.template, ...action.payload, dirty: true },
        ui: resetDerivedUi(state.ui, clearSelectionRange ? { selectedPlaceholderRange: null } : {}),
      };
    }
    case 'SET_TEMPLATE_CLEAN':
      return {
        ...state,
        template: {
          ...state.template,
          dirty: false,
          lastSavedAt: action.payload?.lastSavedAt || new Date().toISOString(),
        },
      };
    case 'LOAD_TEMPLATE':
      return {
        ...state,
        template: {
          id: action.payload.id ?? null,
          name: action.payload.name ?? '未命名模板',
          content: action.payload.content ?? '',
          fillings: action.payload.fillings ?? {},
          dirty: false,
          lastSavedAt: action.payload.lastSavedAt || null,
        },
        ui: {
          ...state.ui,
          sourceMode: false,
          selectedPlaceholder: null,
          selectedPlaceholderRange: null,
          validationResult: null,
          aiSuggestions: [],
          ignoredSuggestionIds: [],
          previewSource: null,
        },
      };
    case 'SET_RUNS':
      return { ...state, runs: { ...state.runs, list: action.payload } };
    case 'SET_CURRENT_RUN':
      return {
        ...state,
        runs: { ...state.runs, current: action.payload },
        ui: { ...state.ui, previewSource: action.payload ? 'run' : state.ui.previewSource },
      };
    case 'SET_SETTINGS':
      return {
        ...state,
        settings: action.payload,
        ui: resetDerivedUi(state.ui),
      };
    case 'SET_SCHEMAS':
      return { ...state, schemas: action.payload };
    case 'TOGGLE_SIDEBAR':
      return { ...state, ui: { ...state.ui, sidebar: !state.ui.sidebar } };
    case 'SET_PANEL':
      return { ...state, ui: { ...state.ui, panel: action.payload } };
    case 'SET_EDITOR_SOURCE_MODE':
      return { ...state, ui: { ...state.ui, sourceMode: Boolean(action.payload) } };
    case 'SET_SELECTED_PLACEHOLDER':
      return {
        ...state,
        ui: {
          ...state.ui,
          selectedPlaceholder: action.payload,
          selectedPlaceholderRange: null,
        },
      };
    case 'SET_SELECTED_PLACEHOLDER_RANGE':
      return {
        ...state,
        ui: {
          ...state.ui,
          selectedPlaceholderRange: action.payload,
        },
      };
    case 'TOGGLE_IMPORT_DIALOG':
      return { ...state, ui: { ...state.ui, importDialog: !state.ui.importDialog } };
    case 'SET_INSPECTOR_TAB':
      return { ...state, ui: { ...state.ui, inspectorTab: action.payload } };
    case 'SET_VALIDATION_RESULT':
      return { ...state, ui: { ...state.ui, validationResult: action.payload } };
    case 'SET_AI_SUGGESTIONS':
      return {
        ...state,
        ui: {
          ...state.ui,
          aiSuggestions: action.payload,
          ignoredSuggestionIds: [],
        },
      };
    case 'IGNORE_AI_SUGGESTION':
      return {
        ...state,
        ui: {
          ...state.ui,
          ignoredSuggestionIds: [...state.ui.ignoredSuggestionIds, action.payload],
        },
      };
    case 'RESET_AI_SUGGESTIONS':
      return {
        ...state,
        ui: {
          ...state.ui,
          aiSuggestions: [],
          ignoredSuggestionIds: [],
        },
      };
    case 'SET_PREVIEW_SOURCE':
      return { ...state, ui: { ...state.ui, previewSource: action.payload } };
    case 'ADD_TOAST':
      return {
        ...state,
        ui: {
          ...state.ui,
          toasts: [...state.ui.toasts, { ...action.payload, id: ++toastId }],
        },
      };
    case 'REMOVE_TOAST':
      return {
        ...state,
        ui: {
          ...state.ui,
          toasts: state.ui.toasts.filter((toast) => toast.id !== action.payload),
        },
      };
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
