"""Phase 2 AI: read photo(s) + description with a Groq vision model and return structured fields.

If no GROQ_API_KEY is set (or the call fails), a simple keyword classifier is used so the
system keeps working; such results are marked `ai_source = "keyword_fallback"` and always
go to human triage.
"""
import json
import logging
import re

import httpx

from .config import settings
from .departments import CATEGORIES, SEVERITIES

log = logging.getLogger("nagarseva.ai")

SYSTEM_PROMPT = """You are a civic-complaint analyst for an Indian municipal corporation.
You receive a citizen's complaint text and 1-3 photos. Return ONLY a JSON object with these keys:

{
  "category": one of %(cats)s,
  "confidence": number 0..1 (how sure you are about category),
  "severity": one of %(sevs)s,
  "severity_reason": short phrase,
  "is_civic_issue": true if the photo shows a real public civic problem (road, garbage, drain, streetlight, water); false for selfies, documents, indoor rooms, memes, unrelated scenes,
  "photo_matches_text": true if the photo shows the same problem the text describes,
  "looks_like_screenshot": true if the image is a phone/computer screenshot or a photo of a screen,
  "language": ISO code of the complaint text (e.g. "en", "hi", "te"),
  "ai_summary": one plain-English line, max 15 words,
  "danger_signals": list of short strings for safety risks seen or mentioned (open wire, open manhole, sewage in house, road collapse, accident) or [],
  "visible_objects": list of up to 6 short strings describing what is in the photo
}

Severity guide: CRITICAL = immediate danger to life (live wire, open manhole, road cave-in, sewage entering homes).
HIGH = serious health/traffic impact or pending many days. MEDIUM = clear problem, no immediate danger. LOW = minor.
If nothing fits or the photo is not a civic problem, use category "unclear".
Never invent a location. Answer in JSON only.""" % {
    "cats": json.dumps(list(CATEGORIES.keys())),
    "sevs": json.dumps(SEVERITIES),
}

KEYWORDS = {
    "pothole_road_damage": ["pothole", "road damage", "broken road", "crack", "gadda", "sadak", "footpath"],
    "garbage_pile": ["garbage", "trash", "waste", "dustbin", "bin", "kachra", "kooda", "litter", "dump"],
    "dead_animal": ["dead animal", "dead dog", "dead cow", "carcass"],
    "blocked_drain": ["drain", "nala", "nali", "clogged", "blocked drain"],
    "sewage_overflow": ["sewage", "sewer", "manhole overflow", "gutter"],
    "waterlogging": ["waterlogging", "flooded", "water logged", "stagnant water"],
    "streetlight_fault": ["streetlight", "street light", "lamp post", "light not working", "dark street"],
    "open_wire": ["wire", "sparking", "electric shock", "live wire"],
    "no_water": ["no water", "water not coming", "water supply", "paani nahi"],
    "pipe_leak": ["leak", "pipeline burst", "pipe burst", "leakage"],
    "dirty_water": ["dirty water", "contaminated", "muddy water", "smelly water"],
}
DANGER_WORDS = ["live wire", "sparking", "open manhole", "accident", "collapse", "electrocut", "child fell", "sewage in house"]


def _fallback(description: str) -> dict:
    text = (description or "").lower()
    scores = {c: sum(1 for k in kws if k in text) for c, kws in KEYWORDS.items()}
    best = max(scores, key=scores.get)
    hit = scores[best] > 0
    danger = [w for w in DANGER_WORDS if w in text]
    sev = "CRITICAL" if danger else ("MEDIUM" if hit else "LOW")
    return {
        "category": best if hit else "unclear",
        "confidence": 0.5 if hit else 0.0,
        "severity": sev,
        "severity_reason": "keyword rules (AI unavailable)",
        "is_civic_issue": hit,
        "photo_matches_text": None,
        "looks_like_screenshot": None,
        "language": "unknown",
        "ai_summary": (description or "")[:90],
        "danger_signals": danger,
        "visible_objects": [],
        "ai_source": "keyword_fallback",
        "model": None,
    }


def _clean(d: dict) -> dict:
    cat = d.get("category") if d.get("category") in CATEGORIES else "unclear"
    sev = str(d.get("severity", "MEDIUM")).upper()
    try:
        conf = max(0.0, min(1.0, float(d.get("confidence", 0))))
    except (TypeError, ValueError):
        conf = 0.0
    as_list = lambda v: [str(x)[:60] for x in v][:6] if isinstance(v, list) else []
    return {
        "category": cat,
        "confidence": round(conf, 3),
        "severity": sev if sev in SEVERITIES else "MEDIUM",
        "severity_reason": str(d.get("severity_reason", ""))[:120],
        "is_civic_issue": bool(d.get("is_civic_issue", False)),
        "photo_matches_text": bool(d.get("photo_matches_text", False)),
        "looks_like_screenshot": bool(d.get("looks_like_screenshot", False)),
        "language": str(d.get("language", "unknown"))[:8],
        "ai_summary": str(d.get("ai_summary", ""))[:160],
        "danger_signals": as_list(d.get("danger_signals")),
        "visible_objects": as_list(d.get("visible_objects")),
    }


def _parse_json(content: str) -> dict:
    content = re.sub(r"<think>.*?</think>", "", content or "", flags=re.S).strip()
    m = re.search(r"\{.*\}", content, flags=re.S)
    if not m:
        raise ValueError("no JSON object in model output")
    return json.loads(m.group(0))


def analyze(description: str, image_data_urls: list[str]) -> dict:
    if not settings.groq_api_key:
        log.warning("GROQ_API_KEY not set - using keyword fallback")
        return _fallback(description)

    content = [{"type": "text", "text": f"Citizen complaint text:\n\"\"\"{description}\"\"\""}]
    for url in image_data_urls[:3]:
        content.append({"type": "image_url", "image_url": {"url": url}})

    body = {
        "model": settings.groq_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1,
        "max_completion_tokens": 800,
        "reasoning_effort": "none",
    }
    try:
        r = httpx.post(
            f"{settings.groq_base_url}/chat/completions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json=body, timeout=settings.groq_timeout_s,
        )
        if r.status_code == 400 and "reasoning_effort" in r.text:
            body.pop("reasoning_effort")  # model without reasoning controls
            r = httpx.post(f"{settings.groq_base_url}/chat/completions",
                           headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                           json=body, timeout=settings.groq_timeout_s)
        r.raise_for_status()
        raw = r.json()["choices"][0]["message"]["content"]
        out = _clean(_parse_json(raw))
        out["ai_source"] = "groq"
        out["model"] = settings.groq_model
        return out
    except Exception as e:  # network, rate limit, bad JSON...
        log.error("Groq call failed (%s) - using keyword fallback", e)
        fb = _fallback(description)
        fb["ai_error"] = str(e)[:200]
        return fb
