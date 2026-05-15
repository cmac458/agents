from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import requests


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: int = 90) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def generate_replies(
        self,
        tweet: Dict[str, Any],
        author: Dict[str, Any],
        why_reply: str,
        persona: str,
    ) -> List[str]:
        prompt = _build_prompt(tweet, author, why_reply, persona)
        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.65,
                    "top_p": 0.9,
                },
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        raw = response.json().get("response", "")
        return _parse_replies(raw)


def _build_prompt(
    tweet: Dict[str, Any],
    author: Dict[str, Any],
    why_reply: str,
    persona: str,
) -> str:
    username = author.get("username", "unknown")
    description = author.get("description", "")
    text = tweet.get("text", "")

    return f"""
You are writing possible X replies for this account persona:
{persona}

Original author: @{username}
Author bio: {description}
Original post:
{text}

Why this is worth replying to:
{why_reply}

Generate exactly 3 possible replies.

Rules:
- Each reply must be under 280 characters.
- No hashtags.
- No emojis.
- No generic praise.
- Do not say "great point".
- No obvious AI phrasing.
- Add insight, experience, or useful framing.
- Follow the account persona and tone.
- Do not mention that you are an AI.

Return only valid JSON in this exact shape:
{{"replies":["reply one","reply two","reply three"]}}
""".strip()


def _parse_replies(raw: str) -> List[str]:
    raw = raw.strip()
    try:
        payload = json.loads(raw)
        replies = payload.get("replies", [])
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            replies = []
        else:
            try:
                replies = json.loads(match.group(0)).get("replies", [])
            except json.JSONDecodeError:
                replies = []

    cleaned = []
    for reply in replies:
        text = " ".join(str(reply).split())
        text = text.strip('"')
        if text and len(text) <= 280:
            cleaned.append(text)

    return cleaned[:3]
