import { createRootRoute, Link, Outlet } from "@tanstack/react-router";
import { CitationDrawer } from "../components/handbook/CitationDrawer";
import { CommandSearch } from "../components/search/CommandSearch";
import { DISCLAIMER_TEXT } from "../lib/disclaimer";

const navItems = [
  { to: "/laws", label: "Laws" },
  { to: "/chat", label: "Ask" },
  { to: "/quiz", label: "Quiz" },
] as const;

function RootLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-stone-50 text-stone-900">
      <header className="border-b border-stone-200 bg-white">
        <nav className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3">
          <Link to="/" className="flex items-baseline gap-2 text-lg font-semibold text-stone-900 no-underline">
            Abogad-AI
            <span className="hidden text-xs font-normal text-stone-500 sm:inline">Bawal ang manghula, mag-Abogad-AI ka.</span>
          </Link>
          <div className="flex items-center gap-4 text-sm">
            <ul className="flex gap-4">
              {navItems.map((item) => (
                <li key={item.to}>
                  <Link to={item.to} className="text-stone-600 no-underline hover:text-stone-900 [&.active]:font-semibold [&.active]:text-stone-900">
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
            <kbd className="hidden rounded border border-stone-300 px-1.5 py-0.5 text-xs text-stone-500 md:inline">⌘K</kbd>
          </div>
        </nav>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
        <Outlet />
      </main>

      <footer className="border-t border-stone-200 bg-white">
        <p className="mx-auto max-w-6xl px-4 py-4 text-xs leading-relaxed text-stone-500">
          {DISCLAIMER_TEXT} Law text: BetterGov.PH legal library, from Lawphil.net (CC BY-NC 4.0).
        </p>
      </footer>

      <CommandSearch />
      <CitationDrawer />
    </div>
  );
}

export const Route = createRootRoute({ component: RootLayout });
