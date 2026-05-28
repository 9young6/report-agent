import { useContext } from 'react';
import { WorkbenchContext } from '../context/WorkbenchContext';

export function useWorkbench() {
  const ctx = useContext(WorkbenchContext);
  if (!ctx) throw new Error('useWorkbench must be used within WorkbenchProvider');
  return ctx;
}
