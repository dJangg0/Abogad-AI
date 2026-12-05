import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { getJson, type LawSummary } from "../../lib/api";
import { cn } from "../../lib/utils";

function LawsCatalog() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["laws"],
    queryFn: () => getJson<LawSummary[]>("/laws"),
  });
  const [category, setCategory] = useState<string | null>(null);
  const [filter, setFilter] = useState("");

  const categories = useMemo(() => [...new Set((data ?? []).map((l) => l.category))].sort(), [data]);
  const visible = useMemo(() => {
    const needle = filter.trim().toLowerCase();
    return (data ?? []).filter(
      (l) =>
        (!category || l.category === category) &&
        (!needle || l.title.toLowerCase().includes(needle) || l.code_number.toLowerCase().includes(needle)),
    );
  }, [data, category, filter]);

  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <h1 className="text-2xl font-bold">Laws</h1>
        <p className="text-stone-600">The Constitution, major codes, and Republic Acts. Pick one to read it section by section.</p>
      </header>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <input
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filter by name or number"
          aria-label="Filter laws"
          className="rounded-md border border-stone-300 bg-white px-3 py-2 text-sm sm:w-80"
        />
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setCategory(null)}
            className={cn("rounded-full border px-3 py-1 text-sm", !category ? "border-stone-900 bg-stone-900 text-white" : "border-stone-300 bg-white")}
          >
            All
          </button>
          {categories.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCategory(c)}
              className={cn("rounded-full border px-3 py-1 text-sm", category === c ? "border-stone-900 bg-stone-900 text-white" : "border-stone-300 bg-white")}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {isLoading && <p className="text-stone-500">Loading laws…</p>}
      {isError && <p className="text-red-700">Could not load laws. Is the API running?</p>}

      <ul className="grid gap-3 sm:grid-cols-2">
        {visible.map((law) => (
          <li key={law.slug}>
            <Link
              to="/laws/$slug"
              params={{ slug: law.slug }}
              className="block h-full rounded-lg border border-stone-200 bg-white p-4 no-underline hover:border-stone-400"
            >
              <div className="text-xs uppercase tracking-wide text-stone-500">{law.category}</div>
              <div className="mt-1 font-semibold text-stone-900">{law.title}</div>
              <div className="mt-1 text-sm text-stone-600">
                {law.code_number} · {law.provision_count} sections
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

export const Route = createFileRoute("/laws/")({ component: LawsCatalog });
