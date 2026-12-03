import { Button } from "../ui/button";

interface Props {
  total: number;
  mastered: number;
  missed: number;
  onRetry: () => void;
  onNewDeck: () => void;
}

export function QuizSummary({ total, mastered, missed, onRetry, onNewDeck }: Props) {
  const pct = total ? Math.round((mastered / total) * 100) : 0;
  return (
    <div className="mx-auto max-w-md space-y-5 rounded-xl border border-stone-200 bg-white p-6 text-center">
      <h2 className="text-xl font-semibold">Session complete</h2>
      <p className="text-4xl font-bold">{pct}%</p>
      <p className="text-stone-600">
        {mastered} mastered · {missed} need review · {total} cards
      </p>
      <div className="flex flex-col gap-2 sm:flex-row sm:justify-center">
        <Button variant="primary" onClick={onRetry} disabled={missed === 0}>
          Retry Missed Cards ({missed})
        </Button>
        <Button onClick={onNewDeck}>New deck</Button>
      </div>
    </div>
  );
}
