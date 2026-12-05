import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { getJson, type FlashcardsMeta } from "../../lib/api";
import { Button } from "../ui/button";
import { cn } from "../../lib/utils";

export interface QuizSetup {
  categories: string[];
  difficulty: "all" | "basic" | "bar-level";
  count: number;
}

const PRESETS = [5, 10, 20, 50];

export function QuizSetupForm({ onStart, busy }: { onStart: (s: QuizSetup) => void; busy: boolean }) {
  const { data: meta, isLoading } = useQuery({
    queryKey: ["flashcards-meta"],
    queryFn: () => getJson<FlashcardsMeta>("/flashcards/meta"),
  });
  const [selected, setSelected] = useState<string[]>([]);
  const [difficulty, setDifficulty] = useState<QuizSetup["difficulty"]>("all");
  const [count, setCount] = useState(10);

  if (isLoading) return <p className="text-sm text-stone-500">Loading…</p>;
  if (!meta || meta.total_available === 0) {
    return (
      <div className="rounded-lg border border-dashed border-stone-300 p-6 text-stone-600">
        No flashcards have been generated yet. Run <code>python -m scripts.gen_flashcards</code> on the backend.
      </div>
    );
  }

  const available = selected.length
    ? meta.counts
        .filter((c) => selected.includes(c.category) && (difficulty === "all" || c.difficulty === difficulty))
        .reduce((n, c) => n + c.count, 0)
    : meta.counts
        .filter((c) => difficulty === "all" || c.difficulty === difficulty)
        .reduce((n, c) => n + c.count, 0);
  const cap = Math.min(100, available);
  const effective = Math.min(count, cap);

  // Keep the chosen count within what is available when the filters change.
  useEffect(() => {
    if (cap > 0 && count > cap) setCount(cap);
  }, [cap, count]);

  return (
    <form
      className="space-y-6"
      onSubmit={(e) => {
        e.preventDefault();
        onStart({ categories: selected, difficulty, count: effective });
      }}
    >
      <fieldset className="space-y-2">
        <legend className="mb-2 text-sm font-semibold">Categories</legend>
        <div className="flex flex-wrap gap-2">
          {meta.categories.map((cat) => {
            const on = selected.includes(cat);
            return (
              <button
                key={cat}
                type="button"
                aria-pressed={on}
                onClick={() => setSelected(on ? selected.filter((c) => c !== cat) : [...selected, cat])}
                className={cn(
                  "rounded-full border px-3 py-1 text-sm",
                  on ? "border-stone-900 bg-stone-900 text-white" : "border-stone-300 bg-white text-stone-700",
                )}
              >
                {cat}
              </button>
            );
          })}
        </div>
        <p className="text-xs text-stone-500">Leave empty for all categories.</p>
      </fieldset>

      <fieldset className="space-y-2">
        <legend className="mb-2 text-sm font-semibold">Difficulty</legend>
        <div className="flex gap-2">
          {(["all", "basic", "bar-level"] as const).map((d) => (
            <button
              key={d}
              type="button"
              aria-pressed={difficulty === d}
              onClick={() => setDifficulty(d)}
              className={cn(
                "rounded-md border px-3 py-1.5 text-sm capitalize",
                difficulty === d ? "border-stone-900 bg-stone-900 text-white" : "border-stone-300 bg-white",
              )}
            >
              {d === "all" ? "All" : d}
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset className="space-y-2">
        <legend className="mb-2 text-sm font-semibold">How many cards</legend>
        <div className="flex flex-wrap items-center gap-2">
          {PRESETS.map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setCount(p)}
              disabled={p > cap}
              className={cn(
                "rounded-full border px-3 py-1 text-sm disabled:opacity-40",
                count === p ? "border-stone-900 bg-stone-900 text-white" : "border-stone-300 bg-white",
              )}
            >
              {p}
            </button>
          ))}
          <input
            type="number"
            aria-label="Custom number of cards"
            min={1}
            max={cap}
            value={count}
            onChange={(e) => setCount(Math.max(1, Math.min(100, Number(e.target.value) || 1)))}
            className="w-24 rounded-md border border-stone-300 px-2 py-1 text-sm"
          />
        </div>
        <p className="text-xs text-stone-500">
          {available} cards match. You can ask for 1 to {cap}.
        </p>
      </fieldset>

      <Button type="submit" variant="primary" disabled={busy || cap === 0}>
        {busy ? "Shuffling…" : `Start ${effective} cards`}
      </Button>
    </form>
  );
}
