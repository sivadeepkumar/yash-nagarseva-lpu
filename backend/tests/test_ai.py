"""AI response parsing, using a fake Groq HTTP response (no network)."""
import json

import httpx

from app import ai
from app.config import settings


class FakeResp:
    def __init__(self, content, status=200):
        self.status_code = status
        self._content = content
        self.text = content if isinstance(content, str) else ""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=None)

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


def test_groq_parse(monkeypatch):
    object.__setattr__(settings, "groq_api_key", "test")
    payload = {"category": "pothole_road_damage", "confidence": 1.7, "severity": "high",
               "is_civic_issue": True, "photo_matches_text": True, "looks_like_screenshot": False,
               "language": "hi", "ai_summary": "Large pothole", "danger_signals": ["accident risk"],
               "visible_objects": ["road", "pothole"]}
    seen = {}

    def fake_post(url, headers, json, timeout):
        seen["body"] = json
        return FakeResp("<think>hmm</think>```json\n" + __import__("json").dumps(payload) + "\n```")

    monkeypatch.setattr(httpx, "post", fake_post)
    out = ai.analyze("bada gadda hai road par", ["data:image/jpeg;base64,AAAA"])
    assert out["ai_source"] == "groq"
    assert out["category"] == "pothole_road_damage"
    assert out["confidence"] == 1.0           # clamped
    assert out["severity"] == "HIGH"          # normalised
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert seen["body"]["messages"][1]["content"][1]["type"] == "image_url"

    # invalid category -> unclear ; API failure -> fallback
    payload["category"] = "spaceship"
    assert ai.analyze("x", [])["category"] == "unclear"
    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResp("boom", 500))
    out = ai.analyze("garbage everywhere", [])
    assert out["ai_source"] == "keyword_fallback" and out["category"] == "garbage_pile"
    object.__setattr__(settings, "groq_api_key", "")
