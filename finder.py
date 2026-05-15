from __future__ import annotations

from typing import Any, Dict, List

from config import SEARCH_QUERIES, Config
from persona import load_persona, persona_search_queries, persona_terms
from scoring import score_tweet


def find_opportunities(
    config: Config,
    max_results: int = 25,
    top: int = 8,
    min_score: float = 55,
    generate_replies: bool = True,
    persona: str | None = None,
) -> List[Dict[str, Any]]:
    from ollama_client import OllamaClient
    from x_client import XClient, tweet_url

    active_persona = persona or load_persona()
    active_persona_terms = persona_terms(active_persona)
    queries = _dedupe(SEARCH_QUERIES + persona_search_queries(active_persona))

    x_client = XClient(config.x_bearer_token)
    result = x_client.search_recent(
        queries,
        max_results_per_query=max_results,
    )

    opportunities: List[Dict[str, Any]] = []
    for tweet in result.tweets:
        if tweet.get("lang") != "en":
            continue

        author = result.users_by_id.get(tweet.get("author_id", ""), {})
        score, reasons = score_tweet(tweet, author, persona_terms=active_persona_terms)
        if score < min_score:
            continue

        opportunities.append(
            {
                "tweet": tweet,
                "author": author,
                "profile": _profile_summary(author),
                "persona_terms": active_persona_terms,
                "score": score,
                "reasons": reasons,
                "tweet_url": tweet_url(tweet, author),
                "suggested_replies": [],
            }
        )

    opportunities.sort(key=lambda item: item["score"], reverse=True)
    opportunities = opportunities[:top]

    if not generate_replies:
        return opportunities

    ollama = OllamaClient(config.ollama_url, config.ollama_model)
    for opportunity in opportunities:
        why_reply = "; ".join(opportunity["reasons"])
        try:
            opportunity["suggested_replies"] = ollama.generate_replies(
                opportunity["tweet"],
                opportunity["author"],
                why_reply,
                active_persona,
            )
        except Exception as exc:
            opportunity["suggested_replies"] = [
                f"[Ollama reply generation failed: {exc}]"
            ]

    return opportunities


def _dedupe(values: List[str]) -> List[str]:
    seen = set()
    deduped = []
    for value in values:
        if value not in seen:
            seen.add(value)
            deduped.append(value)
    return deduped


def _profile_summary(author: Dict[str, Any]) -> Dict[str, Any]:
    metrics = author.get("public_metrics", {}) or {}
    return {
        "followers": metrics.get("followers_count", 0),
        "following": metrics.get("following_count", 0),
        "posts": metrics.get("tweet_count", 0),
        "verified": bool(author.get("verified")),
    }
