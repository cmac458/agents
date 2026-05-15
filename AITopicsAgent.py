import os
import re
import json
import time
import hashlib
import requests
import feedparser
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from notion_client import Client
from dotenv import load_dotenv

load_dotenv()

# -----------------------------
# Helpers
# -----------------------------

def normalize_notion_id(value: str) -> str:
    value = (value or "").strip().replace("-", "")
    matches = re.findall(r"[a-fA-F0-9]{32}", value)

    if matches:
        return matches[0]

    if len(value) == 32:
        return value

    raise ValueError(f"Invalid Notion ID: {value}")


def clean_text(value: str, max_length: int = 1200) -> str:
    if not value:
        return ""

    text = value.replace("\n", " ").replace("\r", " ").strip()
    return text[:max_length]


def make_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


# -----------------------------
# Configuration
# -----------------------------

NOTION_API_KEY = os.getenv("NOTION_API_KEY")
RAW_NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "")
RAW_NOTION_PARENT_PAGE_ID = os.getenv("NOTION_PARENT_PAGE_ID", "35f23b1fff5f8005a5acf861ae58ae4e")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

if not NOTION_API_KEY:
    raise ValueError("Missing NOTION_API_KEY")

notion = Client(auth=NOTION_API_KEY)

FEEDS = [
    "https://hnrss.org/frontpage",
    "https://hnrss.org/newest?q=Claude",
    "https://hnrss.org/newest?q=Cursor",
    "https://hnrss.org/newest?q=OpenAI",
    "https://hnrss.org/newest?q=AI+coding",
    "https://hnrss.org/newest?q=developer+tools",
    "https://hnrss.org/newest?q=agents",
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
]

KEYWORDS = [
    "ai coding",
    "claude",
    "claude code",
    "cursor",
    "openai",
    "chatgpt",
    "anthropic",
    "developer tools",
    "software engineering",
    "agents",
    "llm",
    "productivity",
    "startup",
    "app builder",
    "vibe coding",
    "flutter",
    "firebase",
    "vercel",
    "supabase",
    "framer",
    "github copilot",
    "code assistant",
    "automation",
    "ai workflow",
]

HIGH_VALUE_KEYWORDS = [
    "claude code",
    "cursor",
    "ai coding",
    "developer tools",
    "agents",
    "openai",
    "anthropic",
    "github copilot",
    "vibe coding",
    "app builder",
]


# -----------------------------
# Notion Database Creation
# -----------------------------

def create_content_database(parent_page_id: str) -> str:
    response = notion.databases.create(
        parent={
            "type": "page_id",
            "page_id": normalize_notion_id(parent_page_id),
        },
        title=[
            {
                "type": "text",
                "text": {
                    "content": "GrandeCoder Content Ideas"
                },
            }
        ],
        properties={
            "Title": {"title": {}},
            "Source": {"rich_text": {}},
            "Source URL": {"url": {}},
            "Priority": {
                "select": {
                    "options": [
                        {"name": "High", "color": "red"},
                        {"name": "Medium", "color": "yellow"},
                        {"name": "Low", "color": "gray"},
                    ]
                }
            },
            "Status": {
                "status": {
                    "options": [
                        {"name": "Idea", "color": "blue"},
                        {"name": "Drafting", "color": "yellow"},
                        {"name": "Recorded", "color": "purple"},
                        {"name": "Published", "color": "green"},
                        {"name": "Ignore", "color": "gray"},
                    ]
                }
            },
            "Content Type": {
                "select": {
                    "options": [
                        {"name": "News reaction", "color": "blue"},
                        {"name": "Tutorial", "color": "green"},
                        {"name": "Build log", "color": "purple"},
                        {"name": "Opinion", "color": "orange"},
                        {"name": "Tool review", "color": "pink"},
                        {"name": "Strategy", "color": "yellow"},
                        {"name": "Manual review", "color": "gray"},
                    ]
                }
            },
            "Content Hash": {"rich_text": {}},
            "Created": {"date": {}},
        },
    )

    return response["id"]


def get_or_create_database_id() -> str:
    if RAW_NOTION_DATABASE_ID:
        database_id = normalize_notion_id(RAW_NOTION_DATABASE_ID)
        print("Using existing Notion database:", database_id)
        return database_id

    if not RAW_NOTION_PARENT_PAGE_ID:
        raise ValueError(
            "Missing NOTION_DATABASE_ID or NOTION_PARENT_PAGE_ID. "
            "Add NOTION_PARENT_PAGE_ID to create the database automatically."
        )

    print("No NOTION_DATABASE_ID found. Creating database...")
    database_id = create_content_database(RAW_NOTION_PARENT_PAGE_ID)

    print("\nCreated Notion database.")
    print("Add this to your .env so the script reuses it next time:")
    print(f"NOTION_DATABASE_ID={database_id}\n")

    return normalize_notion_id(database_id)


NOTION_DATABASE_ID = get_or_create_database_id()


# -----------------------------
# Relevance
# -----------------------------

def is_relevant(title: str, summary: str) -> bool:
    combined = f"{title} {summary}".lower()
    return any(keyword in combined for keyword in KEYWORDS)


def score_relevance(title: str, summary: str) -> int:
    combined = f"{title} {summary}".lower()
    score = 0

    for keyword in KEYWORDS:
        if keyword in combined:
            score += 1

    for keyword in HIGH_VALUE_KEYWORDS:
        if keyword in combined:
            score += 3

    return score


# -----------------------------
# RSS Fetching
# -----------------------------

def fetch_articles(limit_per_feed: int = 10) -> List[Dict[str, Any]]:
    articles = []
    seen_links = set()

    for feed_url in FEEDS:
        feed = feedparser.parse(feed_url)
        source = feed.feed.get("title", feed_url)

        for entry in feed.entries[:limit_per_feed]:
            title = clean_text(entry.get("title", ""), 300)
            summary = clean_text(entry.get("summary", ""), 1000)
            link = entry.get("link", "").strip()

            if not title or not link:
                continue

            if link in seen_links:
                continue

            seen_links.add(link)

            if not is_relevant(title, summary):
                continue

            articles.append({
                "title": title,
                "summary": summary,
                "link": link,
                "source": source,
                "relevance_score": score_relevance(title, summary),
                "content_hash": make_hash(link),
            })

    articles.sort(key=lambda x: x["relevance_score"], reverse=True)
    return articles


# -----------------------------
# Ollama
# -----------------------------

def call_ollama(prompt: str) -> str:
    response = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_ctx": 8192,
            },
        },
        timeout=120,
    )

    response.raise_for_status()
    return response.json().get("response", "").strip()


def extract_json(raw: str) -> Dict[str, Any]:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", raw, re.DOTALL)

    if match:
        return json.loads(match.group(0))

    raise json.JSONDecodeError("No JSON object found", raw, 0)


def analyze_article(article: Dict[str, Any]) -> Dict[str, Any]:
    prompt = f"""
You are the content intelligence agent for GrandeCoder.

GrandeCoder positioning:
- Experienced AI product executive
- Software architect
- Indie app builder
- Creates content about building real products with AI
- Audience: developers, founders, product people, AI-curious builders
- Tone: practical, sharp, slightly dry, authoritative
- Avoid generic AI hype

Analyze this news item and decide if it is worth turning into content.

Article:
Title: {article["title"]}
Source: {article["source"]}
Summary: {article["summary"]}
URL: {article["link"]}

Return ONLY valid JSON in this exact structure:

{{
  "news_summary": "A concise summary of the news.",
  "why_it_matters": "Why this matters to builders, developers, or product people.",
  "grandecoder_fit": "Why this fits the GrandeCoder content niche.",
  "creator_angle": "The strongest opinion or angle to take.",
  "x_post": "A sharp X post under 220 characters. No hashtags. No emojis.",
  "youtube_short_idea": "A short-form video idea.",
  "youtube_short_hook": "A strong opening line for the Short.",
  "long_form_idea": "A longer YouTube video idea.",
  "long_form_title": "A clickable YouTube title.",
  "discussion_question": "A question that could drive comments.",
  "priority": "High",
  "content_type": "News reaction",
  "should_create": true
}}
"""

    raw = call_ollama(prompt)

    try:
        return extract_json(raw)
    except Exception:
        return {
            "news_summary": article["summary"][:500],
            "why_it_matters": "Ollama returned unstructured output.",
            "grandecoder_fit": "Needs manual review.",
            "creator_angle": raw[:1000],
            "x_post": "",
            "youtube_short_idea": "",
            "youtube_short_hook": "",
            "long_form_idea": "",
            "long_form_title": article["title"],
            "discussion_question": "",
            "priority": "Medium",
            "content_type": "Manual review",
            "should_create": True,
        }


# -----------------------------
# Notion Helpers
# -----------------------------

def notion_text(value: Optional[str]) -> List[Dict[str, Any]]:
    value = value or ""
    return [{"type": "text", "text": {"content": value[:2000]}}]


def notion_rich_text_property(value: Optional[str]) -> Dict[str, Any]:
    value = value or ""
    return {
        "rich_text": [
            {
                "type": "text",
                "text": {
                    "content": value[:2000]
                },
            }
        ]
    }


def notion_title_property(value: str) -> Dict[str, Any]:
    return {
        "title": [
            {
                "type": "text",
                "text": {
                    "content": value[:2000]
                },
            }
        ]
    }


def notion_select_property(value: str) -> Dict[str, Any]:
    return {
        "select": {
            "name": value or "Medium"
        }
    }


def notion_status_property(value: str) -> Dict[str, Any]:
    return {
        "status": {
            "name": value or "Idea"
        }
    }


def notion_url_property(value: str) -> Dict[str, Any]:
    return {"url": value}


def notion_date_property() -> Dict[str, Any]:
    return {
        "date": {
            "start": datetime.now(timezone.utc).isoformat()
        }
    }


# -----------------------------
# Notion Operations
# -----------------------------

def test_notion_connection() -> None:
    db = notion.databases.retrieve(database_id=NOTION_DATABASE_ID)
    title = db.get("title", [])

    if title:
        print("Connected to Notion database:", title[0]["plain_text"])
    else:
        print("Connected to Notion database.")


def already_exists(content_hash: str) -> bool:
    result = notion.databases.query(
        database_id=NOTION_DATABASE_ID,
        filter={
            "property": "Content Hash",
            "rich_text": {
                "equals": content_hash
            },
        },
    )

    return len(result.get("results", [])) > 0


def safe_priority(value: str) -> str:
    value = value or "Medium"

    if value not in ["High", "Medium", "Low"]:
        return "Medium"

    return value


def safe_content_type(value: str) -> str:
    value = value or "Opinion"

    allowed = [
        "News reaction",
        "Tutorial",
        "Build log",
        "Opinion",
        "Tool review",
        "Strategy",
        "Manual review",
    ]

    if value not in allowed:
        return "Opinion"

    return value


def save_to_notion(article: Dict[str, Any], analysis: Dict[str, Any]) -> None:
    content_hash = article["content_hash"]

    if already_exists(content_hash):
        print(f"Skipped duplicate: {article['title']}")
        return

    title = analysis.get("long_form_title") or article["title"]

    properties = {
        "Title": notion_title_property(title),
        "Source": notion_rich_text_property(article["source"]),
        "Source URL": notion_url_property(article["link"]),
        "Priority": notion_select_property(safe_priority(analysis.get("priority", "Medium"))),
        "Status": notion_status_property("Idea"),
        "Content Type": notion_select_property(
            safe_content_type(analysis.get("content_type", "Opinion"))
        ),
        "Content Hash": notion_rich_text_property(content_hash),
        "Created": notion_date_property(),
    }

    children = [
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("News Summary")},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": notion_text(analysis.get("news_summary"))},
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("Why It Matters")},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": notion_text(analysis.get("why_it_matters"))},
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("GrandeCoder Fit")},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": notion_text(analysis.get("grandecoder_fit"))},
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("Creator Angle")},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": notion_text(analysis.get("creator_angle"))},
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("X Post Draft")},
        },
        {
            "object": "block",
            "type": "quote",
            "quote": {"rich_text": notion_text(analysis.get("x_post"))},
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("YouTube Short")},
        },
        {
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": notion_text(
                    f"Hook: {analysis.get('youtube_short_hook', '')}"
                )
            },
        },
        {
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": notion_text(
                    f"Idea: {analysis.get('youtube_short_idea', '')}"
                )
            },
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("Long Form Video")},
        },
        {
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": notion_text(
                    f"Title: {analysis.get('long_form_title', '')}"
                )
            },
        },
        {
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": notion_text(
                    f"Idea: {analysis.get('long_form_idea', '')}"
                )
            },
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": notion_text("Discussion Question")},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": notion_text(analysis.get("discussion_question"))
            },
        },
    ]

    notion.pages.create(
        parent={"database_id": NOTION_DATABASE_ID},
        properties=properties,
        children=children,
    )

    print(f"Saved to Notion: {title}")


# -----------------------------
# Main Agent
# -----------------------------

def run_agent(max_articles: int = 8) -> None:
    print("Testing Notion connection...")
    test_notion_connection()

    print("Fetching RSS articles...")
    articles = fetch_articles()

    if not articles:
        print("No relevant articles found.")
        return

    selected_articles = articles[:max_articles]

    print(f"Found {len(articles)} relevant articles.")
    print(f"Analyzing top {len(selected_articles)} articles with Ollama...")

    for article in selected_articles:
        print(f"\nAnalyzing: {article['title']}")

        try:
            analysis = analyze_article(article)

            should_create = analysis.get("should_create", True)
            priority = analysis.get("priority", "Medium")

            if not should_create:
                print(f"Skipped by model: {article['title']}")
                continue

            if priority == "Low":
                print(f"Low priority but saving for backlog: {article['title']}")

            save_to_notion(article, analysis)
            time.sleep(1)

        except Exception as e:
            print(f"Error processing article: {article['title']}")
            print(str(e))


if __name__ == "__main__":
    run_agent(max_articles=8)