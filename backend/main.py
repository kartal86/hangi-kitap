# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Literal, List, Dict, Any
import httpx
import asyncio

app = FastAPI(title="Hangi Kitap? API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Models ----------
class Filters(BaseModel):
    language: Optional[Literal["tr", "en"]] = None
    author_origin: Optional[Literal["domestic", "foreign"]] = None
    level: Optional[Literal["beginner", "mid", "advanced"]] = None

class RecommendRequest(BaseModel):
    query: str
    filters: Optional[Filters] = None
    limit: int = 10

# ---------- Small helpers ----------
TR_LIKE_NAMES = [
    "Ahmet","Mehmet","Ali","Veli","Ömer","Mustafa","İbrahim","Hüseyin",
    "Ayşe","Fatma","Emre","Burak","Murat","Halil","Furkan","Zeynep","Hatice",
    "Selim","Yunus","Yusuf","Osman","Özlem","Ezgi","Cem","Can","Hakan","Eren"
]

def guess_author_origin(name: Optional[str]) -> str:
    """very naive heuristic; later we will replace with LLM"""
    if not name:
        return "unknown"
    # Türkçe karakter içeriyorsa yerli olma olasılığı
    if any(ch in name for ch in "çğıöşüÇĞİÖŞÜ"):
        return "domestic"
    if any(n in name.split() for n in TR_LIKE_NAMES):
        return "domestic"
    return "foreign"

def simple_reason(item: Dict[str, Any], f: Filters) -> str:
    bits = []
    if f.language == "tr":
        bits.append("Türkçe baskısı mevcut")
    elif item.get("language"):
        bits.append(f"Dil: {item['language']}")
    if f.level == "beginner":
        bits.append("başlangıç düzeyi için uygun")
    elif f.level == "advanced":
        bits.append("daha derin/ileri okuma")
    if item.get("author_origin") == "foreign":
        bits.append("yabancı bir yazarın eseri")
    elif item.get("author_origin") == "domestic":
        bits.append("yerli bir yazarın eseri")
    text = ", ".join(bits) if bits else "Filtrelerinle uyumlu görünüyor"
    return text + "."

# ---------- Providers ----------
GOOGLE_BOOKS = "https://www.googleapis.com/books/v1/volumes"
OPEN_LIBRARY = "https://openlibrary.org/search.json"

async def search_google_books(query: str, language: Optional[str], limit: int) -> List[Dict[str, Any]]:
    params = {"q": query, "maxResults": min(limit, 40)}
    if language:
        params["langRestrict"] = language
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(GOOGLE_BOOKS, params=params)
        r.raise_for_status()
        data = r.json()

    items: List[Dict[str, Any]] = []
    for v in data.get("items", []):
        info = v.get("volumeInfo", {})
        items.append({
            "title": info.get("title"),
            "author": ", ".join(info.get("authors", [])) if info.get("authors") else None,
            "language": info.get("language"),
            "pages": info.get("pageCount"),
            "published": info.get("publishedDate"),
            "description": info.get("description"),
            "sources": [{"type":"google_books","url": info.get("infoLink")}],
        })
    return items

async def search_open_library(query: str, language: Optional[str], limit: int) -> List[Dict[str, Any]]:
    params = {"q": query, "limit": limit}
    if language:
        params["language"] = language
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(OPEN_LIBRARY, params=params)
        r.raise_for_status()
        data = r.json()

    items: List[Dict[str, Any]] = []
    for d in data.get("docs", []):
        items.append({
            "title": d.get("title"),
            "author": ", ".join(d.get("author_name", [])) if d.get("author_name") else None,
            "language": (d.get("language",[None])[0] if d.get("language") else None),
            "pages": d.get("number_of_pages_median"),
            "published": d.get("first_publish_year"),
            "description": None,  # detay çağrısı gerektirir
            "sources": [{"type":"open_library","url": f"https://openlibrary.org{d.get('key')}"}],
        })
    return items

def merge_dedup(lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """title+author ile kaba tekilleştirme ve alanları birleştirme"""
    def key(x: Dict[str, Any]) -> str:
        t = (x.get("title") or "").strip().lower()
        a = (x.get("author") or "").strip().lower()
        return f"{t}|{a}"

    merged: Dict[str, Dict[str, Any]] = {}
    for lst in lists:
        for it in lst:
            k = key(it)
            if not k:
                # Başlık yoksa atla
                continue
            if k not in merged:
                merged[k] = it
            else:
                # kaynakları ve boş alanları birleştir
                merged[k]["sources"] = merged[k].get("sources", []) + it.get("sources", [])
                for fld in ["language","pages","published","description","author"]:
                    if not merged[k].get(fld) and it.get(fld):
                        merged[k][fld] = it.get(fld)
    return list(merged.values())

# ---------- Health ----------
@app.get("/health")
def health():
    return {"status": "ok"}

# ---------- Recommend ----------
@app.post("/recommend")
async def recommend(req: RecommendRequest):
    filters = req.filters or Filters()

    # 1) Sorgu varyasyonları (LLM’siz basitçe)
    queries = [req.query]
    if filters.language == "tr":
        queries += [f"{req.query} türkçe", f"{req.query} çeviri"]
    if filters.level == "beginner":
        queries += [f"{req.query} giriş", f"{req.query} introduction"]
    # benzersizleştir
    seen = set()
    qlist = []
    for q in queries:
        if q not in seen:
            seen.add(q)
            qlist.append(q)
    qlist = qlist[:5]

    # 2) Provider çağrıları paralel
    tasks = []
    for q in qlist:
        tasks.append(search_google_books(q, filters.language, req.limit))
        tasks.append(search_open_library(q, filters.language, req.limit))
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 3) Başarılı olanları topla
    all_lists: List[List[Dict[str, Any]]] = []
    for res in results:
        if isinstance(res, Exception):
            # basitçe yutuyoruz; log eklenebilir
            continue
        all_lists.append(res)

    merged = merge_dedup(all_lists)

    # 4) Ek alanlar: author_origin & is_translation (heuristic)
    for it in merged:
        it["author_origin"] = guess_author_origin(it.get("author") or "")
        # kaba yaklaşım: TR dil + yabancı yazar → çeviri olma ihtimali yüksek
        it["is_translation"] = True if (it.get("language")=="tr" and it["author_origin"]=="foreign") else False

    # 5) Sert filtreler
    if filters.language:
        merged = [x for x in merged if x.get("language")==filters.language]
    if filters.author_origin:
        merged = [x for x in merged if x.get("author_origin")==filters.author_origin]

    # 6) Seviye filtresi (kaba)
    if filters.level == "beginner":
        merged = [x for x in merged if (x.get("pages") or 0) <= 300]
    elif filters.level == "advanced":
        merged = [x for x in merged if (x.get("pages") or 10**9) >= 300]

    # 7) Skor ve açıklama (LLM’siz)
    scored: List[Dict[str, Any]] = []
    for it in merged:
        score = 0.0
        if filters.language and it.get("language")==filters.language:
            score += 0.4
        if filters.author_origin and it.get("author_origin")==filters.author_origin:
            score += 0.3
        if filters.level == "beginner" and (it.get("pages") or 0) <= 300:
            score += 0.2
        if filters.level == "advanced" and (it.get("pages") or 10**9) >= 300:
            score += 0.2
        it["reason"] = simple_reason(it, filters)
        it["score"] = score
        scored.append(it)

    scored.sort(key=lambda x: x.get("score", 0), reverse=True)
    return {"items": scored[:req.limit]}
