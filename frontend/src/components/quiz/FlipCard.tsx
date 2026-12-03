import { useEffect, useState } from "react";
import type { Flashcard } from "../../lib/api";
import { cn } from "../../lib/utils";

interface Props {
  card: Flashcard;
  onRate: (rating: "missed" | "mastered") => void;
}

// 3D flip card. Keys: Space flips, ArrowLeft or 1 = Needs Review, ArrowRight or 2 = Mastered.
export function FlipCard({ card, onRate }: Props) {
  const [flipped, setFlipped] = useState(false);

  useEffect(() => setFlipped(false), [card.id]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (e.code === "Space") {
        e.preventDefault();
        setFlipped((f) => !f);
      } else if (e.key === "ArrowLeft" || e.key === "1") {
        onRate("missed");
      } else if (e.key === "ArrowRight" || e.key === "2") {
        onRate("mastered");
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onRate]);

  return (
    <div className="mx-auto w-full max-w-xl">
      <button
        type="button"
        onClick={() => setFlipped((f) => !f)}
        aria-label={flipped ? "Showing answer. Click to show question." : "Showing question. Click to show answer."}
        className="block w-full [perspective:1200px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-stone-900"
      >
        <div
          className={cn(
            "relative min-h-64 w-full transition-transform duration-500 [transform-style:preserve-3d]",
            flipped && "[transform:rotateY(180deg)]",
          )}
        >
          <div className="absolute inset-0 flex flex-col justify-between rounded-xl border border-stone-200 bg-white p-6 text-left shadow-sm [backface-visibility:hidden]">
            <span className="text-xs uppercase tracking-wide text-stone-500">
              {card.category} · {card.difficulty}
            </span>
            <p className="text-lg leading-7 text-stone-900">{card.question}</p>
            <span className="text-xs text-stone-500">Press Space to reveal</span>
          </div>
          <div className="absolute inset-0 flex flex-col justify-between rounded-xl border border-stone-300 bg-stone-900 p-6 text-left text-white shadow-sm [backface-visibility:hidden] [transform:rotateY(180deg)]">
            <p className="leading-7">{card.answer}</p>
            <span className="text-xs text-stone-300">Basis: {card.legal_basis}</span>
          </div>
        </div>
      </button>
      <div className="mt-6 flex justify-center gap-3">
        <button
          type="button"
          onClick={() => onRate("missed")}
          className="rounded-md border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900 hover:bg-amber-100"
        >
          ← Needs Review <kbd className="ml-1 text-xs text-amber-700">1</kbd>
        </button>
        <button
          type="button"
          onClick={() => onRate("mastered")}
          className="rounded-md border border-emerald-300 bg-emerald-50 px-4 py-2 text-sm text-emerald-900 hover:bg-emerald-100"
        >
          Mastered → <kbd className="ml-1 text-xs text-emerald-700">2</kbd>
        </button>
      </div>
    </div>
  );
}
