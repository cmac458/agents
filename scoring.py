from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple


NICHE_TERMS = {
    "claude code": 16,
    "cursor": 13,
    "ai coding": 12,
    "agentic coding": 12,
    "ai agents": 11,
    "developer workflow": 10,
    "developer workflows": 10,
    "developer tools": 10,
    "app builder": 9,
    "ai app builder": 10,
    "openai": 9,
    "anthropic": 9,
    "software": 6,
    "startup": 6,
    "product strategy": 8,
    "vibe coding": 8,
    "llm": 7,
    "coding assistant": 8,
    "github copilot": 8,
}

AVOID_TERMS = [
    "trump",
    "biden",
    "election",
    "democrat",
    "republican",
    "leftist",
    "woke",
    "maga",
    "crypto",
    "memecoin",
    "airdrop",
    "token",
    "nft",
    "nsfw",
    "onlyfans",
    "idiot",
    "moron",
    "scam pump",
]

GENERIC_HYPE = [
    "ai will change everything",
    "you are not ready",
    "this changes everything",
    "mind blowing",
    "10x your productivity",
    "unlock your potential",
]

BUILDER_OPPORTUNITY_TERMS = [
    "shipping",
    "production",
    "architecture",
    "workflow",
    "team",
    "product",
    "prototype",
    "mvp",
    "codebase",
    "debugging",
    "eval",
    "quality",
    "maintain",
    "real app",
    "customers",
]

AUDIENCE_FIT_TERMS = [
    "founder",
    "builder",
    "developer",
    "engineer",
    "cto",
    "product",
    "startup",
    "ai",
    "agent",
    "llm",
    "devtools",
    "developer tools",
    "software",
    "saas",
    "indie",
]


def score_tweet(
    tweet: Dict[str, Any],
    author: Dict[str, Any],
    persona_terms: List[str] | None = None,
) -> Tuple[float, List[str]]:
    text = tweet.get("text", "")
    lowered = text.lower()
    reasons: List[str] = []

    if _contains_any(lowered, AVOID_TERMS):
        return 0.0, ["Filtered: avoid-list topic or low-signal content."]

    if _is_low_effort(lowered):
        return 0.0, ["Filtered: looks like engagement bait, spam, or a low-effort meme."]

    metrics = tweet.get("public_metrics", {}) or {}
    author_metrics = author.get("public_metrics", {}) if author else {}

    score = 0.0

    relevance = _niche_relevance(lowered)
    persona_relevance = _persona_relevance(lowered, author, persona_terms or [])
    relevance += persona_relevance
    score += relevance
    if persona_relevance >= 12:
        reasons.append("strong match to the active account persona")
    elif relevance >= 18:
        reasons.append("strong match to the account niche")
    elif relevance >= 8:
        reasons.append("relevant to the account niche")

    recency = _recency_score(tweet.get("created_at"))
    score += recency
    if recency >= 12:
        reasons.append("recent enough to join while the discussion is still alive")

    replies = metrics.get("reply_count", 0)
    likes = metrics.get("like_count", 0)
    reposts = metrics.get("retweet_count", 0)
    quotes = metrics.get("quote_count", 0)
    followers = author_metrics.get("followers_count", 0)

    engagement = (
        min(math.log1p(replies) * 7.5, 22)
        + min(math.log1p(likes) * 2.0, 15)
        + min(math.log1p(reposts) * 2.2, 10)
        + min(math.log1p(quotes) * 4.0, 14)
    )
    score += engagement
    if replies or quotes:
        reasons.append("already has signs of conversation, not just passive likes")

    follower_score = min(math.log10(max(followers, 1)) * 4, 20)
    score += follower_score
    if followers >= 1_000:
        reasons.append("author has enough reach for a thoughtful reply to matter")

    if _asks_question(text):
        score += 12
        reasons.append("asks a question or invites a substantive answer")

    if _is_opinionated_or_debatable(lowered):
        score += 10
        reasons.append("has a debatable claim GrandeCoder can sharpen or reframe")

    builder_score = _builder_operator_score(lowered)
    score += builder_score
    if builder_score >= 8:
        reasons.append("good opening for a builder/operator perspective")

    growth_score, growth_reasons = _follower_growth_score(
        tweet,
        author,
        relevance,
        recency,
        builder_score,
        persona_terms or [],
    )
    score += growth_score
    reasons.extend(growth_reasons)

    if _contains_any(lowered, GENERIC_HYPE):
        score -= 18
        reasons.append("penalized because it leans toward generic AI hype")

    if not reasons:
        reasons.append("moderate relevance with some reply potential")

    return round(max(score, 0.0), 2), reasons


def _niche_relevance(lowered: str) -> float:
    score = 0.0
    for term, weight in NICHE_TERMS.items():
        if term in lowered:
            score += weight
    return min(score, 45)


def _persona_relevance(
    lowered_tweet: str,
    author: Dict[str, Any],
    terms: List[str],
) -> float:
    if not terms:
        return 0.0

    author_description = (author.get("description", "") if author else "").lower()
    score = 0.0
    for term in terms:
        normalized = term.lower()
        if normalized in lowered_tweet:
            score += 7 if " " in normalized else 4
        if normalized in author_description:
            score += 3

    return min(score, 28)


def _recency_score(created_at: str | None) -> float:
    if not created_at:
        return 0.0

    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError:
        return 0.0

    age_hours = max(
        (datetime.now(timezone.utc) - created.astimezone(timezone.utc)).total_seconds()
        / 3600,
        0,
    )
    if age_hours <= 1:
        return 18
    if age_hours <= 6:
        return 15
    if age_hours <= 24:
        return 10
    if age_hours <= 72:
        return 5
    return 1


def _asks_question(text: str) -> bool:
    lowered = text.lower()
    return "?" in text or any(
        phrase in lowered
        for phrase in [
            "what do you think",
            "how are you",
            "how do you",
            "why does",
            "why do",
            "anyone else",
            "which tool",
            "what's your",
            "what is your",
        ]
    )


def _is_opinionated_or_debatable(lowered: str) -> bool:
    markers = [
        "better than",
        "worse than",
        "overrated",
        "underrated",
        "the real",
        "the problem",
        "i think",
        "hot take",
        "unpopular opinion",
        "most people",
        "nobody",
        "everyone",
        "will replace",
        "won't replace",
        "dead",
        "future of",
    ]
    return any(marker in lowered for marker in markers)


def _builder_operator_score(lowered: str) -> float:
    matches = sum(1 for term in BUILDER_OPPORTUNITY_TERMS if term in lowered)
    return min(matches * 4, 18)


def _follower_growth_score(
    tweet: Dict[str, Any],
    author: Dict[str, Any],
    relevance: float,
    recency: float,
    builder_score: float,
    persona_terms: List[str],
) -> Tuple[float, List[str]]:
    metrics = tweet.get("public_metrics", {}) or {}
    author_metrics = author.get("public_metrics", {}) if author else {}
    followers = author_metrics.get("followers_count", 0)
    replies = metrics.get("reply_count", 0)
    likes = metrics.get("like_count", 0)
    reposts = metrics.get("retweet_count", 0)
    quotes = metrics.get("quote_count", 0)
    description = (author.get("description", "") if author else "").lower()

    score = 0.0
    reasons: List[str] = []

    audience_matches = sum(1 for term in AUDIENCE_FIT_TERMS if term in description)
    persona_audience_matches = sum(
        1 for term in persona_terms if term.lower() in description
    )
    if audience_matches >= 2:
        score += 12
        reasons.append("author bio suggests an audience likely to care about this niche")
    elif audience_matches == 1:
        score += 6
    if persona_audience_matches >= 2:
        score += 10
        reasons.append("author profile overlaps with the active account persona")
    elif persona_audience_matches == 1:
        score += 5

    if 1_000 <= followers <= 75_000:
        score += 14
        reasons.append("author is in a useful visibility range: enough reach without being impossible to be seen")
    elif 75_000 < followers <= 500_000:
        score += 8
        reasons.append("large author reach, but reply visibility may be more competitive")
    elif 250 <= followers < 1_000 and replies + likes + quotes >= 8:
        score += 5
        reasons.append("smaller account, but the post is showing early conversation")
    elif followers < 250:
        score -= 8
        reasons.append("limited follower-growth upside from the author's current reach")

    conversation_actions = replies + quotes
    broadcast_actions = likes + reposts
    if 3 <= replies <= 80:
        score += 10
        reasons.append("reply volume is active but not yet too crowded")
    elif replies > 180:
        score -= 10
        reasons.append("thread may already be too crowded for a reply to surface")

    if conversation_actions >= 2 and broadcast_actions >= 10:
        score += 8
        reasons.append("healthy mix of discussion and reach")

    if relevance >= 18 and builder_score >= 4 and recency >= 10:
        score += 10
        reasons.append("timely niche discussion where a practical persona-aligned take can attract the right followers")

    if author.get("verified"):
        score += 4

    return min(score, 38), reasons


def _is_low_effort(lowered: str) -> bool:
    stripped = re.sub(r"https?://\S+", "", lowered).strip()
    if len(stripped) < 35:
        return True
    if stripped.count("#") >= 4:
        return True
    if re.search(r"\b(like|follow|retweet|comment)\b.*\b(win|dm|giveaway)\b", stripped):
        return True
    if "reply with" in stripped or "drop a" in stripped:
        return True
    return False


def _contains_any(lowered: str, terms: List[str]) -> bool:
    return any(term in lowered for term in terms)
