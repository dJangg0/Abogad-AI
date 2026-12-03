import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect } from "react";
import { LawTocSidebar } from "../../components/handbook/LawTocSidebar";
import { ProvisionCard } from "../../components/handbook/ProvisionCard";
import { getJson, type LawDetail } from "../../lib/api";

function LawReader() {
  const { slug } = Route.useParams();
  const { data, isLoading, isError } = useQuery({
    queryKey: ["law", slug],
    queryFn: () => getJson<LawDetail>(`/laws/${slug}`),
    staleTime: 1000 * 60 * 60,
  });

  // Deep links such as /laws/ra-10173#sec-11 scroll to the section once the text has rendered.
  useEffect(() => {
    if (!data) return;
    const hash = window.location.hash.slice(1);
    if (hash) document.getElementById(hash)?.scrollIntoView({ block: "start" });
  }, [data]);

  if (isLoading) return <p className="text-stone-500">Loading…</p>;
  if (isError || !data) return <p className="text-red-700">This law could not be found.</p>;

  return (
    <div className="grid gap-8 lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside className="lg:sticky lg:top-6 lg:max-h-[calc(100vh-3rem)] lg:self-start lg:overflow-y-auto">
        <Link to="/laws" className="text-sm text-stone-500 hover:text-stone-900">← All laws</Link>
        <h2 className="mt-3 text-base font-semibold">{data.law.title}</h2>
        <p className="text-sm text-stone-500">{data.law.code_number}</p>
        <div className="mt-4">
          <LawTocSidebar provisions={data.provisions} />
        </div>
      </aside>

      <article className="min-w-0">
        <header className="border-b border-stone-200 pb-4">
          <p className="text-xs uppercase tracking-wide text-stone-500">
            {data.law.category} · {data.law.code_number}
          </p>
          <h1 className="mt-1 text-2xl font-bold">{data.law.title}</h1>
          {data.law.summary && (
            <p className="mt-3 rounded-md bg-amber-50 p-3 text-sm leading-6 text-amber-900">
              <span className="font-semibold">In plain English: </span>
              {data.law.summary}
            </p>
          )}
        </header>
        {data.provisions.map((p) => (
          <ProvisionCard key={p.id} lawSlug={slug} provision={p} />
        ))}
      </article>
    </div>
  );
}

export const Route = createFileRoute("/laws/$slug")({ component: LawReader });
