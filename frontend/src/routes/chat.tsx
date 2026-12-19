import { useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { MessageBubble } from "../components/chat/MessageBubble";
import { ScopeSelector } from "../components/chat/ScopeSelector";
import { Button } from "../components/ui/button";
import { API_BASE, getJson, type LawSummary } from "../lib/api";
import { DISCLAIMER_TEXT } from "../lib/disclaimer";
import { readSse } from "../lib/sse";
import { useChatStore, type ChatMessage, type SourceRef } from "../store/useChatStore";

interface ChatSearch {
  scope?: string;
  q?: string;
}

function ChatPage() {
  const search = Route.useSearch();
  const { messages, setMessages, clear } = useChatStore();
  const [input, setInput] = useState(search.q ?? "");
  const [scope, setScope] = useState<string | null>(search.scope ?? null);
  const [streaming, setStreaming] = useState(false);
  const listRef = useRef<HTMLDivElement>(null);

  const { data: laws } = useQuery({ queryKey: ["laws"], queryFn: () => getJson<LawSummary[]>("/laws") });
  const scopeLabel = scope ? laws?.find((l) => l.slug === scope)?.title ?? scope : null;

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  async function send(text: string) {
    const question = text.trim();
    if (!question || streaming) return;
    const history: ChatMessage[] = [...messages, { role: "user", content: question }];
    const assistant: ChatMessage = { role: "assistant", content: "" };
    setMessages([...history, assistant]);
    setInput("");
    setStreaming(true);

    // Failed replies stay in the transcript with empty content; the API rejects empty messages (422).
    const apiMessages = history
      .filter((m) => m.content.trim())
      .map((m) => ({ role: m.role, content: m.content }));
    let current = [...history, { ...assistant }];
    const update = (patch: (m: ChatMessage) => ChatMessage) => {
      current = [...current.slice(0, -1), patch(current[current.length - 1])];
      setMessages(current);
    };

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: apiMessages, scope_law_slug: scope }),
      });
      if (!response.ok || !response.body) throw new Error(`Request failed (${response.status})`);
      await readSse(response.body, ({ event, data }) => {
        const payload = data as Record<string, unknown>;
        if (event === "sources") update((m) => ({ ...m, sources: payload as unknown as SourceRef[] }));
        else if (event === "token") update((m) => ({ ...m, content: m.content + String(payload.text ?? "") }));
        else if (event === "error") update((m) => ({ ...m, error: String(payload.message ?? "Something went wrong.") }));
      });
    } catch (err) {
      update((m) => ({ ...m, error: err instanceof Error ? err.message : "The answer could not be loaded." }));
    } finally {
      setStreaming(false);
    }
  }

  // Opened from "Ask AI about this" or the home page search box.
  useEffect(() => {
    if (search.q && messages.length === 0) send(search.q);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="mx-auto flex h-[calc(100vh-12rem)] max-w-3xl flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <ScopeSelector scope={scope} scopeLabel={scopeLabel} onChange={setScope} />
        <Button variant="ghost" onClick={clear} disabled={streaming}>
          New conversation
        </Button>
      </div>

      <div role="note" className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-5 text-amber-900">
        {DISCLAIMER_TEXT}
      </div>

      <div ref={listRef} className="flex-1 space-y-4 overflow-y-auto rounded-xl border border-stone-200 bg-stone-100/50 p-4" aria-live="polite">
        {messages.length === 0 && (
          <p className="text-stone-500">
            Describe your situation in English, Tagalog, or Taglish. For example: "Anong batas ang pasok dito?" or
            "What law protects my personal data?"
          </p>
        )}
        {messages.map((m, i) => (
          <MessageBubble key={i} message={m} />
        ))}
        {streaming && <p className="text-sm text-stone-500">Searching the law…</p>}
      </div>

      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about a situation or a law…"
          aria-label="Your question"
          maxLength={4000}
          className="flex-1 rounded-md border border-stone-300 bg-white px-4 py-3 outline-none focus:border-stone-900"
        />
        <Button type="submit" variant="primary" disabled={streaming || !input.trim()}>
          Send
        </Button>
      </form>
    </div>
  );
}

export const Route = createFileRoute("/chat")({
  component: ChatPage,
  validateSearch: (raw: Record<string, unknown>): ChatSearch => ({
    scope: typeof raw.scope === "string" ? raw.scope : undefined,
    q: typeof raw.q === "string" ? raw.q.slice(0, 1000) : undefined,
  }),
});
