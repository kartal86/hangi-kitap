# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Literal

app = FastAPI(title="Hangi Kitap? API")

# CORS (frontend localhost:3000'dan istek gelecek)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Filters(BaseModel):
    language: Optional[Literal["tr", "en"]] = None
    author_origin: Optional[Literal["domestic", "foreign"]] = None
    level: Optional[Literal["beginner", "mid", "advanced"]] = None

class RecommendRequest(BaseModel):
    query: str
    filters: Optional[Filters] = None
    limit: int = 10

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/recommend")
def recommend(req: RecommendRequest):
    """
    Şimdilik STUB (örnek) veri döndürüyoruz.
    Birazdan frontend burayı çağıracak ve listeleri yazdıracağız.
    """
    sample_items = [
        {
            "title": "Faizsiz Bankacılık",
            "author": "Muhammad Nejatullah Siddiqi",
            "language": "tr",
            "is_translation": True,
            "author_origin": "foreign",
            "pages": 220,
            "sources": [
                {"type": "google_books", "url": "https://books.google.com/"},
                {"type": "open_library", "url": "https://openlibrary.org/"},
            ],
            "reason": "Faizsiz bankacılığa giriş için kısa ve erişilebilir bir çerçeve sunar.",
            "score": 0.9,
        },
        {
            "title": "Islam and the Economic Challenge",
            "author": "M. Umer Chapra",
            "language": "en",
            "is_translation": False,
            "author_origin": "foreign",
            "pages": 400,
            "sources": [
                {"type": "google_books", "url": "https://books.google.com/"},
            ],
            "reason": "İslami iktisadın teorik temellerini tartışır.",
            "score": 0.7,
        },
    ]

    # Basit filtre uygulama (dil vb.)
    items = sample_items
    if req.filters:
        f = req.filters
        if f.language:
            items = [x for x in items if x.get("language") == f.language]
        if f.author_origin:
            items = [x for x in items if x.get("author_origin") == f.author_origin]
        if f.level == "beginner":
            items = [x for x in items if x.get("pages", 10**9) <= 300]
        elif f.level == "advanced":
            items = [x for x in items if x.get("pages", 0) >= 300]

    # Skora göre sırala ve limit uygula
    items = sorted(items, key=lambda x: x.get("score", 0), reverse=True)[: req.limit]
    return {"items": items}
