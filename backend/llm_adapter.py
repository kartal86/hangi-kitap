# backend/llm_adapter.py
import json
import os
import httpx
from typing import List, Dict, Any

# Hangi modeli kullanacağımızı env'den al, yoksa varsayılanı seç
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")

async def _ollama_generate(prompt: str, system: str = "", temperature: float = 0.2, max_tokens: int = 512) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": f"{system}\n{prompt}".strip(),
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens
        },
        # stream=false -> tek parça döndür
        "stream": False
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.post(OLLAMA_URL, json=payload)
        r.raise_for_status()
        data = r.json()
        # Ollama 'response' alanında metni döndürür
        return (data.get("response") or "").strip()

async def build_queries(query: str, filters: Dict[str, Any]) -> List[str]:
    prompt = f"""
Aşağıdaki kullanıcı niyetine göre Türkçe ve İngilizce kısa 5 arama sorgusu üret.
Sadece JSON liste döndür (başka metin ekleme).

Kullanıcı niyeti: "{query}"
Filtreler (ipuçları için): {filters}
Örnek çıktı: ["islami finans giriş","interest-free banking beginner", "..."]
"""
    text = await _ollama_generate(prompt, system="Sen kısa ve yapışık formatta yanıt veren yardımcı bir asistansın.", temperature=0.3, max_tokens=200)
    try:
        qs = json.loads(text)
        if isinstance(qs, list):
            # temizle + kısalt
            qs = [str(x).strip() for x in qs if str(x).strip()]
            # benzersiz, en fazla 5
            uniq = []
            seen = set()
            for q in qs:
                if q not in seen:
                    seen.add(q); uniq.append(q)
            return uniq[:5]
    except Exception:
        pass
    return [query]

async def classify_author(author_name: str) -> str:
    if not author_name:
        return "unknown"
    prompt = f"""
Yazar: "{author_name}"
Sadece şu üç değerden birini döndür: "domestic" (Türkiye kökenli), "foreign" (Türkiye dışı), "unknown".
Başka kelime yazma.
"""
    text = await _ollama_generate(prompt, system="Kısa ve tek kelimelik sınıflandırma yapan yardımcı.", temperature=0.0, max_tokens=10)
    out = text.strip().lower()
    return out if out in {"domestic","foreign","unknown"} else "unknown"

async def score_and_explain(items: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    items: [{title, author, language, pages, author_origin, is_translation, description, sources}]
    filters: {language, author_origin, level}
    ÇIKTI: items sayısı ile aynı uzunlukta,
           her öğe için {"score":0..1,"reason":"(TR, max 2 cümle)"} döndür.
    """
    prompt = f"""
Aşağıdaki kitap JSON'una dayanarak (yeni bilgi UYDURMA):
- Kullanıcı filtreleri: {filters}
- Her kitap için 0..1 "score" ver (filtre uyumu + konu uygunluğu + okunabilirlik).
- Türkçe ve en fazla 2 cümlelik "reason" yaz.
- SADECE JSON liste döndür. Örnek:
  [{{"score":0.82,"reason":"..."}}, ...]

KITAPLAR JSON:
{json.dumps(items, ensure_ascii=False)}
"""
    text = await _ollama_generate(prompt, system="Sadece verilen JSON verisine göre puanlayan ve Türkçe açıklayan yardımcı.", temperature=0.2, max_tokens=500)
    try:
        arr = json.loads(text)
        if isinstance(arr, list) and len(arr) == len(items):
            # küçük güvenlik: score alanını sınırlayalım
            for a in arr:
                s = float(a.get("score", 0))
                a["score"] = max(0.0, min(1.0, s))
                a["reason"] = (a.get("reason") or "").strip()
            return arr
    except Exception:
        pass
    # fallback: basit skor + kısa reason
    out = []
    for it in items:
        score = 0.5
        if filters.get("language") and it.get("language")==filters["language"]: score += 0.2
        if filters.get("author_origin") and it.get("author_origin")==filters["author_origin"]: score += 0.2
        out.append({"score": score, "reason": "Filtrelerinle uyumlu görünüyor."})
    return out
