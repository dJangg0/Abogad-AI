import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Flashcard } from "../lib/api";

export type Rating = "missed" | "mastered";

interface QuizState {
  deck: Flashcard[];
  currentIndex: number;
  ratings: Record<string, Rating>;
  startDeck: (cards: Flashcard[]) => void;
  rate: (cardId: string, rating: Rating) => void;
  next: () => void;
  retryMissed: () => void;
  reset: () => void;
}

// Persisted so a study session survives a page reload (HANDOFF.md, section 7).
export const useQuizStore = create<QuizState>()(
  persist(
    (set, get) => ({
      deck: [],
      currentIndex: 0,
      ratings: {},
      startDeck: (cards) => set({ deck: cards, currentIndex: 0, ratings: {} }),
      rate: (cardId, rating) => set({ ratings: { ...get().ratings, [cardId]: rating } }),
      next: () => set({ currentIndex: get().currentIndex + 1 }),
      retryMissed: () => {
        const { deck, ratings } = get();
        const missed = deck.filter((c) => ratings[c.id] === "missed");
        set({ deck: missed, currentIndex: 0, ratings: {} });
      },
      reset: () => set({ deck: [], currentIndex: 0, ratings: {} }),
    }),
    { name: "abogad-ai-quiz" },
  ),
);

export const missedCount = (ratings: Record<string, Rating>) =>
  Object.values(ratings).filter((r) => r === "missed").length;
