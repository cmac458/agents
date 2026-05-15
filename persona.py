from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List


PERSONA_PATH = Path("persona_config.json")

DEFAULT_PERSONA = """GrandeCoder is an AI product executive, software architect, and indie builder.
He writes about AI coding tools, Claude Code, Cursor, OpenAI, Anthropic,
developer workflows, app building, AI agents, product strategy, startup tooling,
and building real products with AI.

Reply tone:
- practical, sharp, slightly dry, authoritative
- experienced AI product and software builder
- concise and specific
- no generic praise
- no hashtags
- no emojis"""

KNOWN_TOPIC_TERMS = [
    "claude code",
    "cursor",
    "ai coding",
    "agentic coding",
    "ai agents",
    "openai",
    "anthropic",
    "developer workflows",
    "developer tools",
    "app building",
    "app builder",
    "product strategy",
    "startup tooling",
    "startup",
    "software architect",
    "software architecture",
    "indie builder",
    "vibe coding",
    "llm",
    "github copilot",
    "product management",
    "saas",
    "devtools",
]

STOPWORDS = {
    "about",
    "account",
    "authoritative",
    "builder",
    "concise",
    "creating",
    "dry",
    "experienced",
    "generic",
    "grandecoder",
    "great",
    "hashtags",
    "indie",
    "insight",
    "practical",
    "praise",
    "product",
    "reply",
    "sharp",
    "slightly",
    "software",
    "specific",
    "tone",
    "tools",
    "used",
    "writes",
}


def load_persona() -> str:
    if not PERSONA_PATH.exists():
        return DEFAULT_PERSONA

    try:
        payload = json.loads(PERSONA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return DEFAULT_PERSONA

    persona = str(payload.get("persona", "")).strip()
    return persona or DEFAULT_PERSONA


def save_persona(persona: str) -> str:
    cleaned = persona.strip() or DEFAULT_PERSONA
    PERSONA_PATH.write_text(
        json.dumps({"persona": cleaned}, indent=2),
        encoding="utf-8",
    )
    return cleaned


def persona_terms(persona: str, limit: int = 12) -> List[str]:
    lowered = persona.lower()
    terms: List[str] = []

    for term in KNOWN_TOPIC_TERMS:
        if term in lowered:
            terms.append(term)

    quoted_phrases = re.findall(r'"([^"]{3,60})"', persona)
    for phrase in quoted_phrases:
        _append_term(terms, phrase)

    capitalized_phrases = re.findall(
        r"\b[A-Z][A-Za-z0-9.+#-]*(?:\s+[A-Z][A-Za-z0-9.+#-]*){0,2}\b",
        persona,
    )
    for phrase in capitalized_phrases:
        if phrase.lower() not in {"grandecoder", "reply"}:
            _append_term(terms, phrase)

    words = re.findall(r"\b[a-z][a-z0-9+#-]{3,}\b", lowered)
    for word in words:
        if word not in STOPWORDS and not word.endswith("ing"):
            _append_term(terms, word)

    return terms[:limit]


def persona_search_queries(persona: str) -> List[str]:
    terms = persona_terms(persona, limit=15)
    queries = []
    for index in range(0, len(terms), 5):
        chunk = terms[index : index + 5]
        if not chunk:
            continue
        quoted = " OR ".join(f'"{term}"' for term in chunk)
        queries.append(f"({quoted}) -is:retweet lang:en")
    return queries


def _append_term(terms: List[str], value: str) -> None:
    cleaned = " ".join(value.lower().split()).strip(" .,:;!?-")
    if len(cleaned) < 3:
        return
    if cleaned in STOPWORDS:
        return
    if cleaned not in terms:
        terms.append(cleaned)
