import { cn } from "../../lib/utils";

interface Props {
  scope: string | null;
  scopeLabel: string | null;
  onChange: (scope: string | null) => void;
}

// Toggle between all laws and the law currently being read.
export function ScopeSelector({ scope, scopeLabel, onChange }: Props) {
  return (
    <div role="radiogroup" aria-label="Search scope" className="inline-flex rounded-md border border-stone-300 bg-white p-0.5 text-sm">
      <button
        role="radio"
        aria-checked={scope === null}
        onClick={() => onChange(null)}
        className={cn("rounded px-3 py-1", scope === null ? "bg-stone-900 text-white" : "text-stone-700 hover:bg-stone-100")}
      >
        All Philippine Laws
      </button>
      <button
        role="radio"
        aria-checked={scope !== null}
        disabled={!scope}
        onClick={() => scope && onChange(scope)}
        className={cn(
          "rounded px-3 py-1 disabled:opacity-40",
          scope !== null ? "bg-stone-900 text-white" : "text-stone-700 hover:bg-stone-100",
        )}
      >
        {scopeLabel ? `Only ${scopeLabel}` : "Current law only"}
      </button>
    </div>
  );
}
