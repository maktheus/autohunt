import { create } from 'zustand';
import type { JobStatus } from '../api/client';

interface Filters {
  status: JobStatus | 'all';
  minScore: number;
  source: string;
  remoteOnly: boolean;
}

interface AppState {
  filters: Filters;
  setFilters: (f: Partial<Filters>) => void;
  activeDraftId: string | null;
  setActiveDraftId: (id: string | null) => void;
  selectedJobId: string | null;
  setSelectedJobId: (id: string | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  filters: {
    status: 'new',
    minScore: 0,
    source: 'all',
    remoteOnly: false,
  },
  setFilters: (f) => set((s) => ({ filters: { ...s.filters, ...f } })),
  activeDraftId: null,
  setActiveDraftId: (id) => set({ activeDraftId: id }),
  selectedJobId: null,
  setSelectedJobId: (id) => set({ selectedJobId: id }),
}));
