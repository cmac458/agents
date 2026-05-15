from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

import requests


RECENT_SEARCH_URL = "https://api.x.com/2/tweets/search/recent"

TWEET_FIELDS = [
    "created_at",
    "author_id",
    "conversation_id",
    "public_metrics",
    "referenced_tweets",
    "lang",
]

USER_FIELDS = [
    "username",
    "name",
    "verified",
    "public_metrics",
    "description",
]


@dataclass
class SearchResult:
    tweets: List[Dict[str, Any]]
    users_by_id: Dict[str, Dict[str, Any]]


class XClient:
    def __init__(self, bearer_token: str, timeout: int = 30) -> None:
        self.bearer_token = bearer_token
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {bearer_token}",
                "User-Agent": "GrandeCoderXDiscussionFinder/1.0",
            }
        )

    def search_recent(
        self,
        queries: Iterable[str],
        max_results_per_query: int = 25,
        retries: int = 2,
    ) -> SearchResult:
        tweets_by_id: Dict[str, Dict[str, Any]] = {}
        users_by_id: Dict[str, Dict[str, Any]] = {}

        for query in queries:
            payload = self._search_query(query, max_results_per_query, retries)
            for user in payload.get("includes", {}).get("users", []):
                users_by_id[user["id"]] = user

            for tweet in payload.get("data", []):
                tweet.setdefault("_matched_query", query)
                tweets_by_id[tweet["id"]] = tweet

        return SearchResult(
            tweets=list(tweets_by_id.values()),
            users_by_id=users_by_id,
        )

    def _search_query(
        self,
        query: str,
        max_results: int,
        retries: int,
    ) -> Dict[str, Any]:
        params = {
            "query": query,
            "max_results": max(10, min(max_results, 100)),
            "tweet.fields": ",".join(TWEET_FIELDS),
            "expansions": "author_id",
            "user.fields": ",".join(USER_FIELDS),
        }

        last_error: Optional[Exception] = None
        for attempt in range(retries + 1):
            try:
                response = self.session.get(
                    RECENT_SEARCH_URL,
                    params=params,
                    timeout=self.timeout,
                )

                if response.status_code == 429 and attempt < retries:
                    reset_at = response.headers.get("x-rate-limit-reset")
                    sleep_for = 5
                    if reset_at and reset_at.isdigit():
                        sleep_for = max(1, min(int(reset_at) - int(time.time()), 60))
                    time.sleep(sleep_for)
                    continue

                if response.status_code == 401:
                    raise RuntimeError(
                        "X rejected the recent-search request with 401 Unauthorized. "
                        "Check Settings and make sure X_BEARER_TOKEN contains the app's "
                        "X API v2 Bearer Token, not the API key, API secret, access token, "
                        "or access token secret. If you regenerated keys in the X Developer "
                        "Portal, save the new bearer token and restart XEngage."
                    )

                if response.status_code == 403:
                    raise RuntimeError(
                        "X rejected the recent-search request with 403 Forbidden. "
                        "Your bearer token may be valid, but the X app/project may not have "
                        "access to GET /2/tweets/search/recent on your current X API plan."
                    )

                response.raise_for_status()
                return response.json()
            except RuntimeError:
                raise
            except requests.RequestException as exc:
                last_error = exc
                if attempt < retries:
                    time.sleep(2 * (attempt + 1))
                    continue
                break

        raise RuntimeError(f"X recent search failed for query {query!r}: {last_error}")


def tweet_url(tweet: Dict[str, Any], author: Optional[Dict[str, Any]]) -> str:
    username = (author or {}).get("username")
    if username:
        return f"https://x.com/{username}/status/{tweet['id']}"
    return f"https://x.com/i/web/status/{tweet['id']}"
