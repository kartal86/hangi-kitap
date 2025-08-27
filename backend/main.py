# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Literal, List, Dict, Any
import httpx
import asyncio
import os
from dotenv import load_dotenv  
load_dotenv()

try:
    from llm_adapter import build_queries as llm_build_queries, classify_author as llm_classify, score_and_explain as llm_score
    LLM_OK = True
except Exception as e:
    print("LLM adapter import error:", e)
    LLM_OK = False
app = FastAPI(title="Hangi Kitap? API")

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

TR_LIKE_NAMES = [
    "Ahmet","Mehmet","Ali","Veli","Ömer","Mustafa","İbrahim","Hüseyin",
    "Ayşe","Fatma","Emre","Burak","Murat","Halil","Furkan","Zeynep","Hatice",
    "Selim","Yunus","Yusuf","Osman","Özlem","Ezgi","Cem","Can","Hakan","Eren"
]

def guess_author_origin(name: Optional[str]) -> str:
    if not name: return "unknown"
    if any(ch in name for ch in "çğıöşüÇĞİÖŞÜ"): return "domestic"
    if any(n in name.split() for n in TR_LIKE_NAMES): return "domestic"
    return "foreign"

def simple_reason(item: Dict[str, Any], f: Filters) -> str:
    bits = []
    if f.language == "tr": bits.append("Türkçe baskısı mevcut")
    elif item.get("language"): bits.append(f"Dil: {item['language']}")
    if f.level == "beginner": bits.append("başlangıç düzeyi için uygun")
    elif f.level == "advanced": bits.append("daha derin/ileri okuma")
    if item.get("author_origin") == "foreign": bits.append("yabancı bir yazarın eseri")
    elif item.get("author_origin") == "domestic": bits.append("yerli bir yazarın eseri")
    return (", ".join(bits) or "Filtrelerinle uyumlu görünüyor") + "."

GOOGLE_BOOKS = "https://www.googleapis.com/books/v1/volumes"
OPEN_LIBRARY = "https://openlibrary.org/search.json"

async def search_google_books(query: str, language: Optional[str], limit: int) -> List[Dict[str, Any]]:
    params = {"q": query, "maxResults": min(limit, 40)}
    if language: params["langRestrict"] = language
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
    if language: params["language"] = language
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
            "description": None,
            "sources": [{"type":"open_library","url": f"https://openlibrary.org{d.get('key')}"}],
        })
    return items

def merge_dedup(lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    def key(x: Dict[str, Any]) -> str:
        t = (x.get("title") or "").strip().lower()
        a = (x.get("author") or "").strip().lower()
        return f"{t}|{a}"
    merged: Dict[str, Dict[str, Any]] = {}
    for lst in lists:
        for it in lst:
            k = key(it)
            if not k: continue
            if k not in merged:
                merged[k] = it
            else:
                merged[k]["sources"] = merged[k].get("sources", []) + it.get("sources", [])
                for fld in ["language","pages","published","description","author"]:
                    if not merged[k].get(fld) and it.get(fld):
                        merged[k][fld] = it.get(fld)
    return list(merged.values())

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/recommend")
async def recommend(req: RecommendRequest):
    f = req.filters or Filters()
    # 1) sorgu listesi
    if LLM_OK:
        queries = await llm_build_queries(req.query, f.model_dump())
        if not queries: queries = [req.query]
    else:
        queries = [req.query]
        if f.language == "tr": queries += [f"{req.query} türkçe", f"{req.query} çeviri"]
        if f.level == "beginner": queries += [f"{req.query} giriş", f"{req.query} introduction"]

    # benzersizleştir
    qlist, seen = [], set()
    for q in queries:
        if q not in seen:
            seen.add(q); qlist.append(q)
    qlist = qlist[:5]

    tasks = []
    for q in qlist:
        tasks.append(search_google_books(q, f.language, req.limit))
        tasks.append(search_open_library(q, f.language, req.limit))
    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_lists: List[List[Dict[str, Any]]] = []
    for res in results:
        if isinstance(res, Exception): continue
        all_lists.append(res)

    merged = merge_dedup(all_lists)

    # 2) yazar kökeni
    for it in merged:
        if LLM_OK:
            it["author_origin"] = await llm_classify(it.get("author") or "")
        else:
            it["author_origin"] = guess_author_origin(it.get("author") or "")
        it["is_translation"] = True if (it.get("language")=="tr" and it["author_origin"]=="foreign") else False



    if f.language:
        merged = [x for x in merged if x.get("language")==f.language]
    if f.author_origin:
        merged = [x for x in merged if x.get("author_origin")==f.author_origin]
    if f.level == "beginner":
        merged = [x for x in merged if (x.get("pages") or 0) <= 300]
    elif f.level == "advanced":
        merged = [x for x in merged if (x.get("pages") or 10**9) >= 300]
    
    # 3) skor + reason
    items_for_llm = merged[:req.limit*2]
    if LLM_OK and items_for_llm:
        arr = await llm_score(items_for_llm, f.model_dump())
        for it, extra in zip(items_for_llm, arr):
            it["score"] = extra.get("score", 0)
            it["reason"] = extra.get("reason", "Filtrelerinle uyumlu.")
        scored = sorted(items_for_llm, key=lambda x: x.get("score", 0), reverse=True)[:req.limit]
        return {"items": scored}


    scored: List[Dict[str, Any]] = []
    for it in merged:
        score = 0.0
        if f.language and it.get("language")==f.language: score += 0.4
        if f.author_origin and it.get("author_origin")==f.author_origin: score += 0.3
        if f.level == "beginner" and (it.get("pages") or 0) <= 300: score += 0.2
        if f.level == "advanced" and (it.get("pages") or 10**9) >= 300: score += 0.2
        it["reason"] = simple_reason(it, f)
        it["score"] = score
        scored.append(it)

    scored.sort(key=lambda x: x.get("score", 0), reverse=True)
    return {"items": scored[:req.limit]}
