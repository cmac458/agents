from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from config import Config, require_reply_config


STATS_PATH = Path("account_growth.json")


def fetch_account_stats(config: Config) -> Dict[str, Any]:
    require_reply_config(config)

    import tweepy

    client = tweepy.Client(
        consumer_key=config.x_api_key,
        consumer_secret=config.x_api_secret,
        access_token=config.x_access_token,
        access_token_secret=config.x_access_token_secret,
    )
    response = client.get_me(
        user_auth=True,
        user_fields=["username", "name", "verified", "public_metrics"],
    )
    user = response.data
    if user is None:
        raise RuntimeError("X did not return an authenticated user profile.")

    metrics = user.public_metrics or {}
    return {
        "id": user.id,
        "name": user.name,
        "username": user.username,
        "verified": bool(getattr(user, "verified", False)),
        "followers": metrics.get("followers_count", 0),
        "following": metrics.get("following_count", 0),
        "posts": metrics.get("tweet_count", 0),
        "listed": metrics.get("listed_count", 0),
        "refreshed_at": datetime.now(timezone.utc).isoformat(),
    }


def load_growth_state() -> Dict[str, Any]:
    if not STATS_PATH.exists():
        return {}

    try:
        return json.loads(STATS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def refresh_growth_state(config: Config, reset_baseline: bool = False) -> Dict[str, Any]:
    current = fetch_account_stats(config)
    existing = load_growth_state()

    baseline = existing.get("baseline") or {}
    if reset_baseline or not baseline:
        baseline = {
            "followers": current["followers"],
            "captured_at": current["refreshed_at"],
        }

    state = {
        "current": current,
        "baseline": baseline,
    }
    STATS_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return with_growth(state)


def account_panel_state(config: Config | None = None) -> Dict[str, Any]:
    state = load_growth_state()
    if not state:
        return {
            "available": False,
            "current": {
                "followers": 0,
                "following": 0,
                "posts": 0,
                "username": "",
                "refreshed_at": "",
            },
            "baseline": {
                "followers": 0,
                "captured_at": "",
            },
            "growth": 0,
            "growth_pct": 0.0,
            "message": "Refresh account stats after adding X write credentials to show followers and growth.",
        }
    return with_growth(state)


def with_growth(state: Dict[str, Any]) -> Dict[str, Any]:
    current = state.get("current") or {}
    baseline = state.get("baseline") or {}
    current_followers = int(current.get("followers") or 0)
    baseline_followers = int(baseline.get("followers") or 0)
    growth = current_followers - baseline_followers
    growth_pct = 0.0
    if baseline_followers > 0:
        growth_pct = (growth / baseline_followers) * 100

    return {
        "available": bool(current),
        "current": current,
        "baseline": baseline,
        "growth": growth,
        "growth_pct": round(growth_pct, 2),
        "message": "",
    }
