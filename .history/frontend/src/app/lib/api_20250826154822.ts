// frontend/src/lib/api.ts

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL && process.env.NEXT_PUBLIC_API_URL.trim().length > 0
    ? process.env.NEXT_PUBLIC_API_URL
    : "http://localhost:8000";

export type Filters = {
  language?: "tr" | "en";
  author_origin?: "domestic" | "foreign";
  level?: "beginner" | "mid" | "advanced";
};

export type RecommendItem = {
  title: string;
  author?: string;
  language?: string;
  is_translation?: boolean;
  author_origin?: string;
  pages?: number;
  sources?: { type: string; url: string }[];
  reason?: string;
  score?: number;
};

export async function recommend(query: string, filters: Filters, limit = 10) {
  const res = await fetch(`${API_BASE}/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, filters, limit }),
  });
  if (!res.ok) throw new Error("API error");
  return res.json() as Promise<{ items: RecommendItem[] }>;
}

