// Citation tokens emitted by the model: [[cite:{law_slug}|{anchor_id}|{Display Label}]]
export const CITE_RE = /\[\[cite:([^|\]]+)\|([^|\]]+)\|([^\]]+)\]\]/g;

export type Segment = { kind: "text"; text: string } | { kind: "cite"; slug: string; anchor: string; label: string };

export function splitCitations(text: string): Segment[] {
  const out: Segment[] = [];
  let last = 0;
  for (const m of text.matchAll(CITE_RE)) {
    const index = m.index ?? 0;
    if (index > last) out.push({ kind: "text", text: text.slice(last, index) });
    out.push({ kind: "cite", slug: m[1], anchor: m[2], label: m[3] });
    last = index + m[0].length;
  }
  if (last < text.length) out.push({ kind: "text", text: text.slice(last) });
  return out;
}
