import { useEffect, useMemo, useState } from "react";
import type { ProvisionNode } from "../../lib/api";
import { cn } from "../../lib/utils";

// Collapsible headings (Chapter / Article groups) with a scrollspy highlight on the current section.
export function LawTocSidebar({ provisions }: { provisions: ProvisionNode[] }) {
  // A long section is stored as several parts; the table of contents lists it once, at its first part.
  const groups = useMemo(() => {
    const map = new Map<string, ProvisionNode[]>();
    const seen = new Set<string>();
    for (const p of provisions) {
      const key = p.parent_heading ?? "General";
      const dedupe = `${key}|${p.section_number}`;
      if (seen.has(dedupe)) continue;
      seen.add(dedupe);
      if (!map.has(key)) map.set(key, []);
      map.get(key)!.push(p);
    }
    return [...map.entries()];
  }, [provisions]);

  const [active, setActive] = useState<string | null>(null);
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});

  useEffect(() => {
    const nodes = provisions
      .map((p) => document.getElementById(p.anchor_id))
      .filter((n): n is HTMLElement => n !== null);
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]) setActive(visible[0].target.id);
      },
      { rootMargin: "0px 0px -70% 0px", threshold: 0 },
    );
    nodes.forEach((n) => observer.observe(n));
    return () => observer.disconnect();
  }, [provisions]);

  return (
    <nav aria-label="Table of contents" className="space-y-3 text-sm">
      {groups.map(([heading, items]) => (
        <div key={heading}>
          <button
            type="button"
            onClick={() => setCollapsed((c) => ({ ...c, [heading]: !c[heading] }))}
            aria-expanded={!collapsed[heading]}
            className="w-full text-left text-xs font-semibold uppercase tracking-wide text-stone-500 hover:text-stone-800"
          >
            {collapsed[heading] ? "▸" : "▾"} {heading.length > 60 ? `${heading.slice(0, 57)}…` : heading}
          </button>
          {!collapsed[heading] && (
            <ul className="mt-1 space-y-0.5 border-l border-stone-200 pl-3">
              {items.map((p) => (
                <li key={p.anchor_id}>
                  <a
                    href={`#${p.anchor_id}`}
                    className={cn(
                      "block rounded px-2 py-1 text-stone-600 no-underline hover:bg-stone-100 hover:text-stone-900",
                      active === p.anchor_id && "bg-stone-200 font-semibold text-stone-900",
                    )}
                  >
                    {p.section_number}
                    {p.section_title ? ` · ${p.section_title}` : ""}
                  </a>
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </nav>
  );
}
