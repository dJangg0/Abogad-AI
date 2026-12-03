import { useQuery } from "@tanstack/react-query";
import { getJson, type ProvisionDetail } from "../../lib/api";
import { useCitationDrawer } from "../../store/useCitationDrawer";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "../ui/sheet";
import { Button } from "../ui/button";

// Global slide-over that shows the exact provision behind a citation. Mounted once in the root layout.
export function CitationDrawer() {
  const { lawSlug, anchorId, close, open } = useCitationDrawer();
  const isOpen = lawSlug !== null && anchorId !== null;

  const { data, isLoading, isError } = useQuery({
    queryKey: ["provision", lawSlug, anchorId],
    queryFn: () => getJson<ProvisionDetail>(`/provisions/${lawSlug}/${anchorId}`),
    enabled: isOpen,
    staleTime: 1000 * 60 * 60,
  });

  return (
    <Sheet open={isOpen} onOpenChange={(o) => !o && close()}>
      <SheetContent>
        <div className="flex items-start justify-between gap-3 border-b border-stone-200 p-5">
          <div>
            <SheetTitle className="text-base font-semibold text-stone-900">
              {data ? `${data.code_number}, ${data.section_number}` : "Citation"}
            </SheetTitle>
            <SheetDescription className="text-sm text-stone-500">{data?.law_title ?? ""}</SheetDescription>
          </div>
          <Button variant="ghost" onClick={close} aria-label="Close">
            ✕
          </Button>
        </div>
        <div className="flex-1 overflow-y-auto p-5">
          {isLoading && <p className="text-sm text-stone-500">Loading…</p>}
          {isError && <p className="text-sm text-red-700">This provision could not be loaded.</p>}
          {data && (
            <article className="space-y-4">
              {data.parent_heading && <p className="text-xs uppercase tracking-wide text-stone-500">{data.parent_heading}</p>}
              {data.section_title && <h3 className="text-lg font-semibold">{data.section_title}</h3>}
              {data.plain_summary && (
                <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">
                  <span className="font-semibold">In plain English: </span>
                  {data.plain_summary}
                </p>
              )}
              <div className="space-y-3 leading-7 text-stone-800">
                {data.content.split(/\n{2,}/).map((p, i) => (
                  <p key={i}>{p}</p>
                ))}
              </div>
            </article>
          )}
        </div>
        {data && (
          <div className="flex items-center justify-between border-t border-stone-200 p-4">
            <Button
              disabled={!data.prev_anchor_id}
              onClick={() => data.prev_anchor_id && open(data.law_slug, data.prev_anchor_id)}
            >
              ← Previous
            </Button>
            <Button
              disabled={!data.next_anchor_id}
              onClick={() => data.next_anchor_id && open(data.law_slug, data.next_anchor_id)}
            >
              Next →
            </Button>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
