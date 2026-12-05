// Base URL: "/api" in dev (Vite proxies to the backend), set VITE_API_BASE_URL in production.
export const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "/api";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function getJson<T>(path: string, params?: Record<string, string | number | undefined | null>): Promise<T> {
  const url = new URL(`${API_BASE}${path}`, window.location.origin);
  for (const [k, v] of Object.entries(params ?? {})) {
    if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, String(v));
  }
  const response = await fetch(url);
  if (!response.ok) throw new ApiError(response.status, `Request failed (${response.status})`);
  return (await response.json()) as T;
}

// ---- Shared response types (mirror backend/app/api) ----

export interface LawSummary {
  id: string;
  slug: string;
  code_number: string;
  title: string;
  category: string;
  summary: string | null;
  provision_count: number;
}

export interface ProvisionNode {
  id: string;
  parent_heading: string | null;
  section_number: string;
  section_title: string | null;
  anchor_id: string;
  content: string;
}

export interface LawDetail {
  law: Omit<LawSummary, "provision_count">;
  provisions: ProvisionNode[];
}

export interface ProvisionDetail {
  id: string;
  law_slug: string;
  law_title: string;
  code_number: string;
  parent_heading: string | null;
  section_number: string;
  section_title: string | null;
  anchor_id: string;
  content: string;
  plain_summary: string | null;
  prev_anchor_id: string | null;
  next_anchor_id: string | null;
}

export interface SearchResponse {
  laws: LawSummary[];
  provisions: {
    provision_id: string;
    law_slug: string;
    code_number: string;
    law_title: string;
    section_number: string;
    section_title: string | null;
    anchor_id: string;
    snippet: string;
  }[];
}

export interface Flashcard {
  id: string;
  category: string;
  difficulty: "basic" | "bar-level";
  question: string;
  answer: string;
  legal_basis: string;
  law_slug: string;
  anchor_id: string | null;
}

export interface FlashcardsMeta {
  categories: string[];
  difficulties: string[];
  total_available: number;
  counts: { category: string; difficulty: string; count: number }[];
}
