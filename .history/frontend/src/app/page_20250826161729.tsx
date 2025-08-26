"use client";

import { useState } from "react";
import { recommend, type Filters, type RecommendItem } from "../app/lib/api";
import BookCard from "@/components/BookCard";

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
    setLoading(true); setError(null);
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
    <>
      <section className="paper form" style={{ marginBottom: 14 }}>
        <h1>Hangi Kitap? <span style={{ color: "var(--muted)", fontWeight: 400 }}>— düşünmeye alan</span></h1>
        <p style={{ color: "var(--muted)", marginTop: 6 }}>
          Filtrelerle daralt, güvenilir kaynak bağlantılarıyla önerileri keşfet.
        </p>

        <form onSubmit={onSubmit} className="form" style={{ paddingTop: 0 }}>
          <div className="field">
            <label>Arama / Konu</label>
            <input
              className="input"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="örn: islami faizsiz bankacılık"
            />
          </div>

          <div className="fields">
            <div className="field">
              <label>Dil</label>
              <select
                className="select"
                value={filters.language || ""}
                onChange={(e) => setFilters((f) => ({ ...f, language: e.target.value as any || undefined }))}
              >
                <option value="">Farketmez</option>
                <option value="tr">Türkçe</option>
                <option value="en">İngilizce</option>
              </select>
            </div>

            <div className="field">
              <label>Yazar Kökeni</label>
              <select
                className="select"
                value={filters.author_origin || ""}
                onChange={(e) => setFilters((f) => ({ ...f, author_origin: e.target.value as any || undefined }))}
              >
                <option value="">Hepsi</option>
                <option value="domestic">Yerli</option>
                <option value="foreign">Yabancı</option>
              </select>
            </div>

            <div className="field">
              <label>Seviye</label>
              <select
                className="select"
                value={filters.level || ""}
                onChange={(e) => setFilters((f) => ({ ...f, level: e.target.value as any || undefined }))}
              >
                <option value="">Hepsi</option>
                <option value="beginner">Başlangıç</option>
                <option value="mid">Orta</option>
                <option value="advanced">İleri</option>
              </select>
            </div>
          </div>

          <div className="chips" aria-hidden>
            {filters.language && <span className="chip">Dil: {filters.language.toUpperCase()}</span>}
            {filters.author_origin && <span className="chip">Yazar: {filters.author_origin === "foreign" ? "Yabancı" : "Yerli"}</span>}
            {filters.level && <span className="chip">Seviye: {filters.level}</span>}
          </div>

          <div>
            <button type="submit" className="button" disabled={loading}>
              {loading ? "Aranıyor…" : "Öneri Getir"}
            </button>
          </div>

          {error && <p style={{ color: "crimson" }}>{error}</p>}
        </form>
      </section>

      <section className="results">
        {items.map((it, i) => (<BookCard key={i} it={it} />))}
      </section>
    </>
  );
}
