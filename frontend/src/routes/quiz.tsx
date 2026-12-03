import { useMutation } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useCallback } from "react";
import { FlipCard } from "../components/quiz/FlipCard";
import { QuizSetupForm, type QuizSetup } from "../components/quiz/QuizSetupForm";
import { QuizSummary } from "../components/quiz/QuizSummary";
import { Button } from "../components/ui/button";
import { getJson, type Flashcard } from "../lib/api";
import { missedCount, useQuizStore } from "../store/useQuizStore";

function QuizPage() {
  const { deck, currentIndex, ratings, startDeck, rate, next, retryMissed, reset } = useQuizStore();

  const start = useMutation({
    mutationFn: (s: QuizSetup) =>
      getJson<Flashcard[]>("/flashcards/session", {
        categories: s.categories.join(",") || undefined,
        difficulty: s.difficulty,
        count: s.count,
      }),
    onSuccess: (cards) => startDeck(cards),
  });

  const onRate = useCallback(
    (rating: "missed" | "mastered") => {
      const card = deck[currentIndex];
      if (!card) return;
      rate(card.id, rating);
      next();
    },
    [deck, currentIndex, rate, next],
  );

  const finished = deck.length > 0 && currentIndex >= deck.length;
  const card = deck[currentIndex];
  const missed = missedCount(ratings);
  const mastered = Object.values(ratings).filter((r) => r === "mastered").length;

  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <header>
        <h1 className="text-2xl font-bold">Practice</h1>
        <p className="text-stone-600">Choose what to study. Space flips the card. ← or 1 marks Needs Review, → or 2 marks Mastered.</p>
      </header>

      {deck.length === 0 && <QuizSetupForm onStart={(s) => start.mutate(s)} busy={start.isPending} />}

      {deck.length > 0 && !finished && card && (
        <div className="space-y-4">
          <div className="flex items-center justify-between text-sm text-stone-600">
            <span>
              Card {currentIndex + 1} of {deck.length}
            </span>
            <Button variant="ghost" onClick={reset}>End session</Button>
          </div>
          <FlipCard key={card.id} card={card} onRate={onRate} />
        </div>
      )}

      {finished && (
        <QuizSummary
          total={deck.length}
          mastered={mastered}
          missed={missed}
          onRetry={retryMissed}
          onNewDeck={reset}
        />
      )}
    </div>
  );
}

export const Route = createFileRoute("/quiz")({ component: QuizPage });
