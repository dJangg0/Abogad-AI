import { Link } from "@tanstack/react-router";
import type { ProvisionNode } from "../../lib/api";
import { Button } from "../ui/button";

export function ProvisionCard({ lawSlug, provision }: { lawSlug: string; provision: ProvisionNode }) {
  const paragraphs = provision.content.split(/\n{2,}/);
  return (
    <section id={provision.anchor_id} className="scroll-mt-24 border-b border-stone-200 py-6">
      <header className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-lg font-semibold text-stone-900">
          {provision.section_number}
          {provision.section_title ? <span className="font-normal text-stone-600"> · {provision.section_title}</span> : null}
        </h2>
        <div className="flex items-center gap-2">
          <a href={`#${provision.anchor_id}`} className="text-xs text-stone-500 hover:text-stone-800" aria-label="Copy link to this section">
            #{provision.anchor_id}
          </a>
          <Link
            to="/chat"
            search={{ scope: lawSlug, q: `Explain ${provision.section_number}${provision.section_title ? ` (${provision.section_title})` : ""} in plain English` }}
          >
            <Button variant="outline" className="text-xs">Ask AI about this</Button>
          </Link>
        </div>
      </header>
      <div className="prose-statute space-y-3 text-[0.98rem] leading-7 text-stone-800">
        {paragraphs.map((p, i) => (
          <p key={i}>{p}</p>
        ))}
      </div>
    </section>
  );
}
