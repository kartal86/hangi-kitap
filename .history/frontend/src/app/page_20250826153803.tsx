"use client";

import { useState } from "react";
import { recommend, type Filters, type RecommendItem } from "../src/lib/api";

export default function HomePage() {
  const [query, setQuery] = useState("islami faizsiz bankacılık");
  const [filters, setFilters] = useState<Filters>({
    language: "tr",
    author_origin: "foreign",
    level: "beginner",
  });
  const [loading, setLoading] = useState(false);
  const [items, setItems] = useState<RecommendItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const data = await recommend(query, filters, 10);
      setItems(data.items);
    } catch (err: any) {
      setError(err.message || "Hata");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main style={{ maxWidth: 820, margin: "48px auto", padding: 16 }}>
      <h1 style={{ fontSize: 28, marginBottom: 16 }}>Hangi Kitap? (MVP)</h1>

      <form onSubmit={onSubmit} style={{ display: "grid", gap: 12 }}>
        <label>
          Arama / Konu
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="örn: islami faizsiz bankacılık"
            style={{ width: "100%", padding: 8, marginTop: 4 }}
          />
        </label>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12 }}>
          <label>
            Dil
            <select
              value={filters.language}
              onChange={(e) => setFilters((f: Filters) => ({ ...f, language: e.target.value as Filters["language"] }))}
              style={{ width: "100%", padding: 8, marginTop: 4 }}
            >
              <option value="">Farketmez</option>
              <option value="tr">Türkçe</option>
              <option value="en">İngilizce</option>
            </select>
          </label>

          <label>
            Yazar Kökeni
            <select
              value={filters.author_origin}
              onChange={(e) => setFilters((f: Filters) => ({ ...f, author_origin: e.target.value as Filters["author_origin"] }))}
              style={{ width: "100%", padding: 8, marginTop: 4 }}
            >
              <option value="">Hepsi</option>
              <option value="domestic">Yerli</option>
              <option value="foreign">Yabancı</option>
            </select>
          </label>

          <label>
            Seviye
            <select
              value={filters.level}
              onChange={(e) => setFilters((f: Filters) => ({ ...f, level: e.target.value as Filters["level"] }))}
              style={{ width: "100%", padding: 8, marginTop: 4 }}
            >
              <option value="">Hepsi</option>
              <option value="beginner">Başlangıç</option>
              <option value="mid">Orta</option>
              <option value="advanced">İleri</option>
            </select>
          </label>
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{ padding: "10px 16px", fontWeight: 600 }}
        >
          {loading ? "Aranıyor..." : "Öneri Getir"}
        </button>
      </form>

      {error && <p style={{ color: "crimson", marginTop: 16 }}>{error}</p>}

      <section style={{ marginTop: 24, display: "grid", gap: 12 }}>
        {items.map((it, idx) => (
          <article key={idx} style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
            <h3 style={{ margin: 0 }}>{it.title}</h3>
            <p style={{ margin: "6px 0" }}>
              <strong>Yazar:</strong> {it.author || "-"} &nbsp;|&nbsp; <strong>Dil:</strong>{" "}
              {it.language || "-"} &nbsp;|&nbsp; <strong>Çeviri:</strong>{" "}
              {String(it.is_translation ?? "-")}
            </p>
            <p style={{ margin: "6px 0" }}>{it.reason}</p>
            {it.sources && it.sources.length > 0 && (
              <p style={{ margin: "6px 0" }}>
                Kaynaklar:{" "}
                {it.sources.map((s: { url: string; type: string }, i: number) => (
                  <a key={i} href={s.url} target="_blank" rel="noreferrer" style={{ marginRight: 8 }}>
                    {s.type}
                  </a>
                ))}
              </p>
            )}
          </article>
        ))}
      </section>
    </main>
  );
}
