import { create } from "zustand";

interface CitationDrawerState {
  lawSlug: string | null;
  anchorId: string | null;
  open: (lawSlug: string, anchorId: string) => void;
  close: () => void;
}

// Global drawer state. Opening a citation does not unmount the page underneath,
// so chat scroll position is preserved.
export const useCitationDrawer = create<CitationDrawerState>((set) => ({
  lawSlug: null,
  anchorId: null,
  open: (lawSlug, anchorId) => set({ lawSlug, anchorId }),
  close: () => set({ lawSlug: null, anchorId: null }),
}));
