import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { Button } from "../components/ui/button";

const featured = [
  { slug: "1987-const", title: "1987 Constitution" },
  { slug: "ra-10173", title: "Data Privacy Act of 2012" },
  { slug: "ra-10175", title: "Cybercrime Prevention Act of 2012" },
  { slug: "ra-9262", title: "Anti-Violence Against Women and Their Children Act" },
  { slug: "ra-11313", title: "Safe Spaces Act (Bawal Bastos Law)" },
  { slug: "rpc", title: "Revised Penal Code" },
];

function HomePage() {
  const [q, setQ] = useState("");
  const navigate = useNavigate();
  return (
    <div className="space-y-12">
      <section className="space-y-4">
        <h1 className="text-3xl font-bold">Understand Philippine law in plain English</h1>
        <p className="max-w-2xl text-lg text-stone-600">
          Search a law or describe your situation. Answers point to the exact section they come from.
        </p>
        <form
          className="flex max-w-2xl gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (q.trim()) navigate({ to: "/chat", search: { q: q.trim() } });
          }}
        >
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder='Try "Anong batas ang pasok dito?" or "pinost ko yung picture nang walang paalam"'
            aria-label="Ask a legal question"
            className="flex-1 rounded-md border border-stone-300 bg-white px-4 py-3 outline-none focus:border-stone-900"
          />
          <Button type="submit" variant="primary">Ask</Button>
        </form>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-stone-500">Start with these laws</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {featured.map((law) => (
            <Link
              key={law.slug}
              to="/laws/$slug"
              params={{ slug: law.slug }}
              className="rounded-lg border border-stone-200 bg-white p-4 no-underline hover:border-stone-400"
            >
              <span className="font-medium text-stone-900">{law.title}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="rounded-xl border border-stone-200 bg-white p-6">
        <h2 className="text-lg font-semibold">Test what you remember</h2>
        <p className="mt-1 text-stone-600">Pick the laws and difficulty, then study with flip cards.</p>
        <Link to="/quiz" className="mt-4 inline-block no-underline">
          <Button variant="primary">Start a quiz</Button>
        </Link>
      </section>
    </div>
  );
}

export const Route = createFileRoute("/")({ component: HomePage });
