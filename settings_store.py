from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

try:
    from dotenv import set_key
except ImportError:
    set_key = None


ENV_PATH = Path(".env")

SETTING_KEYS = [
    "X_BEARER_TOKEN",
    "OLLAMA_URL",
    "OLLAMA_MODEL",
    "X_API_KEY",
    "X_API_SECRET",
    "X_ACCESS_TOKEN",
    "X_ACCESS_TOKEN_SECRET",
]


def credential_status() -> Dict[str, bool]:
    return {key: bool(os.getenv(key, "").strip()) for key in SETTING_KEYS}


def save_env_settings(values: Dict[str, str]) -> None:
    ENV_PATH.touch(exist_ok=True)
    for key in SETTING_KEYS:
        value = values.get(key, "").strip()
        if value:
            _set_env_value(key, value)


def _set_env_value(key: str, value: str) -> None:
    os.environ[key] = value
    if set_key:
        set_key(str(ENV_PATH), key, value)
        return

    lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
    prefix = f"{key}="
    updated = False
    for index, line in enumerate(lines):
        if line.startswith(prefix):
            lines[index] = f"{key}={value}"
            updated = True
            break
    if not updated:
        lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
