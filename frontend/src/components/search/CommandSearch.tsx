import { Command } from "cmdk";
import { useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { getJson, type SearchResponse } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../ui/dialog";
import { useCitationDrawer } from "../../store/useCitationDrawer";

// Cmd+K / Ctrl+K quick search over laws and provisions (keyword search, instant).
export function CommandSearch() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResponse | null>(null);
  const navigate = useNavigate();
  const openCitation = useCitationDrawer((s) => s.open);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((o) => !o);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (query.trim().length < 2) {
      setResults(null);
      return;
    }
    const handle = window.setTimeout(() => {
      getJson<SearchResponse>("/search", { q: query.trim() }).then(setResults).catch(() => setResults(null));
    }, 150);
    return () => window.clearTimeout(handle);
  }, [query]);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="flex items-center gap-2 rounded border border-stone-300 px-2 py-0.5 text-xs text-stone-500 hover:border-stone-500 hover:text-stone-800"
      >
        Search <kbd className="hidden font-sans md:inline">⌘K</kbd>
      </button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogTitle className="sr-only">Search laws and provisions</DialogTitle>
          <DialogDescription className="sr-only">Type a law name, article, or section number.</DialogDescription>
          <Command label="Search laws" shouldFilter={false} className="rounded-xl">
            <Command.Input
              autoFocus
              value={query}
              onValueChange={setQuery}
              placeholder='Search laws and sections, e.g. "Article 248" or "data privacy"'
              className="w-full border-b border-stone-200 px-4 py-3 text-base outline-none"
            />
            <Command.List className="max-h-[60vh] overflow-auto p-2">
              {query.trim().length >= 2 && results && results.laws.length === 0 && results.provisions.length === 0 && (
                <Command.Empty className="px-3 py-6 text-center text-sm text-stone-500">No matches.</Command.Empty>
              )}
              {results && results.laws.length > 0 && (
                <Command.Group heading="Laws" className="px-2 py-1 text-xs text-stone-500">
                  {results.laws.map((law) => (
                    <Command.Item
                      key={law.slug}
                      value={`law-${law.slug}`}
                      onSelect={() => {
                        setOpen(false);
                        navigate({ to: "/laws/$slug", params: { slug: law.slug } });
                      }}
                      className="cursor-pointer rounded-md px-3 py-2 text-sm text-stone-900 aria-selected:bg-stone-100"
                    >
                      <span className="font-medium">{law.title}</span>
                      <span className="ml-2 text-stone-500">{law.code_number}</span>
                    </Command.Item>
                  ))}
                </Command.Group>
              )}
              {results && results.provisions.length > 0 && (
                <Command.Group heading="Provisions" className="px-2 py-1 text-xs text-stone-500">
                  {results.provisions.map((p) => (
                    <Command.Item
                      key={p.provision_id}
                      value={`prov-${p.provision_id}`}
                      onSelect={() => {
                        setOpen(false);
                        openCitation(p.law_slug, p.anchor_id);
                      }}
                      className="cursor-pointer rounded-md px-3 py-2 text-sm aria-selected:bg-stone-100"
                    >
                      <div className="font-medium text-stone-900">
                        {p.code_number}, {p.section_number}
                        {p.section_title ? `: ${p.section_title}` : ""}
                      </div>
                      <div className="line-clamp-2 text-stone-600">{p.snippet}</div>
                    </Command.Item>
                  ))}
                </Command.Group>
              )}
            </Command.List>
          </Command>
        </DialogContent>
      </Dialog>
    </>
  );
}
