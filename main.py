from __future__ import annotations

import argparse
from typing import Any, Dict, List

from config import get_config, require_config
from finder import find_opportunities
from persona import load_persona


MIN_SCORE = 55


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find active X discussions for GrandeCoder and draft reply suggestions."
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=25,
        help="Maximum recent-search results per query. X requires at least 10 and allows up to 100.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=8,
        help="Maximum number of opportunities to print.",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=MIN_SCORE,
        help="Minimum opportunity score required before generating replies.",
    )
    parser.add_argument(
        "--skip-ollama",
        action="store_true",
        help="Print scored opportunities without generating reply suggestions.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = get_config()
    require_config(config)

    opportunities = find_opportunities(
        config,
        max_results=args.max_results,
        top=args.top,
        min_score=args.min_score,
        generate_replies=not args.skip_ollama,
        persona=load_persona(),
    )

    if not opportunities:
        print("No strong opportunities found. Try increasing --max-results or lowering --min-score.")
        return

    print(f"\nFound {len(opportunities)} strong GrandeCoder reply opportunities.\n")
    for index, opportunity in enumerate(opportunities, start=1):
        tweet = opportunity["tweet"]
        author = opportunity["author"]
        reasons = opportunity["reasons"]
        replies = opportunity["suggested_replies"]

        print_opportunity(index, tweet, author, opportunity["score"], reasons, replies)


def print_opportunity(
    index: int,
    tweet: Dict[str, Any],
    author: Dict[str, Any],
    score: float,
    reasons: List[str],
    replies: List[str],
) -> None:
    from x_client import tweet_url

    name = author.get("name", "Unknown")
    username = author.get("username", "unknown")

    print("=" * 88)
    print(f"Opportunity {index}")
    print(f"Score: {score}")
    print(f"Author: {name}")
    print(f"Username: @{username}")
    print(f"Tweet URL: {tweet_url(tweet, author)}")
    print("\nOriginal post:")
    print(_indent(tweet.get("text", "").strip()))
    print("\nWhy it is worth replying:")
    for reason in reasons:
        print(f"- {reason}")
    print("\nSuggested replies:")
    if replies:
        for reply_index, reply in enumerate(replies, start=1):
            print(f"{reply_index}. {reply}")
    else:
        print("- Reply generation skipped.")
    print()


def _indent(text: str) -> str:
    return "\n".join(f"  {line}" for line in text.splitlines())


if __name__ == "__main__":
    main()
