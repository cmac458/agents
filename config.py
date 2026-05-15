import os
from dataclasses import dataclass
from typing import List

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv() -> None:
        return None


load_dotenv()


SEARCH_QUERIES: List[str] = [
    '("Claude Code" OR "Cursor" OR "AI coding") -is:retweet lang:en',
    '("OpenAI" OR "Anthropic") ("developers" OR "coding" OR "agents") -is:retweet lang:en',
    '("vibe coding" OR "AI app builder" OR "developer tools") -is:retweet lang:en',
    '("AI agents" OR "agentic coding") ("software" OR "startup") -is:retweet lang:en',
]


@dataclass(frozen=True)
class Config:
    x_bearer_token: str
    ollama_url: str
    ollama_model: str
    x_api_key: str
    x_api_secret: str
    x_access_token: str
    x_access_token_secret: str


def get_config() -> Config:
    return Config(
        x_bearer_token=os.getenv("X_BEARER_TOKEN", "").strip(),
        ollama_url=os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b").strip(),
        x_api_key=os.getenv("X_API_KEY", "").strip(),
        x_api_secret=os.getenv("X_API_SECRET", "").strip(),
        x_access_token=os.getenv("X_ACCESS_TOKEN", "").strip(),
        x_access_token_secret=os.getenv("X_ACCESS_TOKEN_SECRET", "").strip(),
    )


def require_config(config: Config) -> None:
    missing = []
    if not config.x_bearer_token:
        missing.append("X_BEARER_TOKEN")
    if not config.ollama_url:
        missing.append("OLLAMA_URL")
    if not config.ollama_model:
        missing.append("OLLAMA_MODEL")

    if missing:
        names = ", ".join(missing)
        raise RuntimeError(f"Missing required environment variable(s): {names}")


def require_reply_config(config: Config) -> None:
    missing = []
    if not config.x_api_key:
        missing.append("X_API_KEY")
    if not config.x_api_secret:
        missing.append("X_API_SECRET")
    if not config.x_access_token:
        missing.append("X_ACCESS_TOKEN")
    if not config.x_access_token_secret:
        missing.append("X_ACCESS_TOKEN_SECRET")

    if missing:
        names = ", ".join(missing)
        raise RuntimeError(f"Missing required reply credential(s): {names}")
