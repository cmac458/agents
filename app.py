from __future__ import annotations

from typing import Any, Dict, List

from flask import Flask, render_template_string, request, url_for

from account_stats import account_panel_state, refresh_growth_state
from config import get_config, require_config, require_reply_config
from finder import find_opportunities
from persona import load_persona, persona_terms, save_persona
from reply_client import XReplyClient
from settings_store import credential_status, save_env_settings


app = Flask(__name__)
LAST_RUN: List[Dict[str, Any]] = []


APP_NAME = "XEngage"

BASE_STYLES = """
  <style>
    :root {
      color-scheme: light;
      --bg: #f5f6f3;
      --ink: #1d2421;
      --muted: #68736e;
      --line: #d7ddd7;
      --panel: #ffffff;
      --panel-soft: #fbfcfb;
      --accent: #195f54;
      --accent-dark: #10463d;
      --error: #9f1d20;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
    }
    main { width: min(1180px, calc(100vw - 32px)); margin: 28px auto 56px; }
    header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
      margin-bottom: 22px;
    }
    h1 { margin: 0 0 4px; font-size: clamp(30px, 4vw, 46px); letter-spacing: 0; }
    h2 { margin: 0 0 10px; font-size: 18px; letter-spacing: 0; }
    p { margin: 0; color: var(--muted); }
    a { color: var(--accent-dark); }
    nav { display: flex; gap: 8px; align-items: center; }
    nav a {
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 8px 12px;
      color: var(--ink);
      text-decoration: none;
      background: var(--panel);
      font-size: 14px;
      font-weight: 750;
    }
    nav a.active { background: var(--accent); color: #fff; border-color: var(--accent); }
    label { display: grid; gap: 6px; color: var(--muted); font-size: 13px; font-weight: 650; }
    input, textarea, select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 10px 11px;
      font: inherit;
      color: var(--ink);
      background: #fff;
    }
    textarea { min-height: 92px; resize: vertical; }
    textarea.persona { min-height: 210px; }
    button {
      border: 0;
      border-radius: 6px;
      background: var(--accent);
      color: #fff;
      font-weight: 750;
      padding: 11px 14px;
      cursor: pointer;
      min-height: 42px;
    }
    button:hover { background: var(--accent-dark); }
    .secondary { background: #e9eeeb; color: var(--ink); }
    .secondary:hover { background: #dfe7e3; }
    .danger { background: var(--error); }
    .message {
      padding: 12px 14px;
      margin-bottom: 16px;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: #fff;
    }
    .message.error { border-color: #e3b3b5; color: var(--error); }
    .message.ok { border-color: #a8cdbf; color: var(--accent-dark); }
    .dashboard-panel, .settings-panel, .opportunity {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
      margin-bottom: 18px;
    }
    .dashboard-head {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      justify-content: space-between;
      align-items: start;
      margin-bottom: 14px;
    }
    .stats-grid, .settings-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(130px, 1fr));
      gap: 10px;
    }
    .settings-grid { grid-template-columns: repeat(2, minmax(220px, 1fr)); }
    .stat {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      background: var(--panel-soft);
    }
    .stat strong { display: block; font-size: 24px; line-height: 1.1; color: var(--accent-dark); }
    .stat span { display: block; margin-top: 4px; color: var(--muted); font-size: 13px; font-weight: 650; }
    .inline-actions { display: flex; flex-wrap: wrap; gap: 8px; }
    .inline-actions form { margin: 0; }
    form.controls {
      display: grid;
      grid-template-columns: repeat(4, minmax(120px, 1fr)) auto;
      gap: 12px;
      align-items: end;
      padding: 16px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      margin-bottom: 18px;
    }
    .topic-strip {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 18px;
      padding: 12px 14px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
    }
    .pill, .term-preview li {
      border: 1px solid var(--line);
      background: #f7faf8;
      color: #38443f;
      border-radius: 999px;
      padding: 5px 8px;
      font-size: 12px;
      font-weight: 700;
    }
    .term-preview {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 12px 0 0;
      padding: 0;
      list-style: none;
    }
    .topline {
      display: flex;
      flex-wrap: wrap;
      gap: 10px 16px;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--line);
      padding-bottom: 12px;
      margin-bottom: 14px;
    }
    .score { font-size: 22px; font-weight: 850; color: var(--accent-dark); }
    .author { color: var(--muted); font-weight: 650; }
    .profile-metrics, .status-list {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 8px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 650;
    }
    .profile-metrics span, .status-list span {
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 4px 8px;
      background: #fbfcfb;
    }
    .status-list .ok { color: var(--accent-dark); }
    .status-list .missing { color: var(--error); }
    .tweet { white-space: pre-wrap; font-size: 16px; margin: 12px 0; }
    .reasons {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 12px 0 16px;
      padding: 0;
      list-style: none;
    }
    .reasons li {
      border: 1px solid var(--line);
      background: #f7faf8;
      color: #38443f;
      border-radius: 999px;
      padding: 6px 9px;
      font-size: 13px;
    }
    .reply-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
    .reply-box { border-top: 1px solid var(--line); padding-top: 12px; }
    .reply-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      margin-top: 8px;
    }
    .count { color: var(--muted); font-size: 13px; }
    .settings-actions { margin-top: 14px; display: flex; justify-content: flex-end; }
    @media (max-width: 820px) {
      header { display: block; }
      nav { margin-top: 14px; }
      form.controls, .settings-grid { grid-template-columns: 1fr 1fr; }
      form.controls button { grid-column: 1 / -1; }
      .stats-grid { grid-template-columns: 1fr 1fr; }
    }
    @media (max-width: 520px) {
      form.controls, .settings-grid, .stats-grid { grid-template-columns: 1fr; }
      main { width: min(100vw - 20px, 1180px); margin-top: 18px; }
    }
  </style>
"""


PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>XEngage</title>
  """ + BASE_STYLES + """
</head>
<body>
<main>
  <header>
    <div>
      <h1>XEngage</h1>
      <p>Find high-upside X discussions, tune the angle, and manually send better replies.</p>
    </div>
    <nav>
      <a class="active" href="{{ url_for('index') }}">Dashboard</a>
      <a href="{{ url_for('settings') }}">Settings</a>
    </nav>
  </header>

  {% if message %}
    <div class="message {{ message_type }}">{{ message }}</div>
  {% endif %}

  <section class="dashboard-panel">
    <div class="dashboard-head">
      <div>
        <h2>Audience Growth</h2>
        {% if account_stats.available %}
          <p>@{{ account_stats.current.username }} · refreshed {{ account_stats.current.refreshed_at|datetime_short }}</p>
        {% else %}
          <p>{{ account_stats.message }}</p>
        {% endif %}
      </div>
      <div class="inline-actions">
        <form method="post" action="{{ url_for('refresh_account_stats') }}">
          <button class="secondary" type="submit">Refresh Stats</button>
        </form>
        <form method="post" action="{{ url_for('reset_growth_baseline') }}">
          <button class="secondary" type="submit">Reset Baseline</button>
        </form>
      </div>
    </div>

    <div class="stats-grid">
      <div class="stat">
        <strong>{{ account_stats.current.followers|default(0)|number }}</strong>
        <span>followers</span>
      </div>
      <div class="stat">
        <strong>{{ account_stats.growth|default(0)|signed_number }}</strong>
        <span>growth since baseline</span>
      </div>
      <div class="stat">
        <strong>{{ account_stats.growth_pct|default(0) }}%</strong>
        <span>growth rate</span>
      </div>
      <div class="stat">
        <strong>{{ account_stats.baseline.followers|default(0)|number }}</strong>
        <span>baseline followers</span>
      </div>
    </div>
  </section>

  <form class="controls" method="post" action="{{ url_for('run_finder') }}">
    <label>Max results
      <input name="max_results" type="number" min="10" max="100" value="{{ max_results }}">
    </label>
    <label>Top
      <input name="top" type="number" min="1" max="25" value="{{ top }}">
    </label>
    <label>Min score
      <input name="min_score" type="number" min="0" max="200" value="{{ min_score }}">
    </label>
    <label>Replies
      <select name="generate_replies" style="height:42px;border:1px solid var(--line);border-radius:6px;padding:0 10px;font:inherit;background:#fff;">
        <option value="yes" selected>Generate</option>
        <option value="no">Skip Ollama</option>
      </select>
    </label>
    <button type="submit">Run Finder</button>
  </form>

  <div class="topic-strip" aria-label="Active persona search terms">
    <span class="pill">Active persona topics</span>
    {% for term in persona_terms %}
      <span class="pill">{{ term }}</span>
    {% endfor %}
    <a class="pill" href="{{ url_for('settings') }}">Edit in settings</a>
  </div>

  {% for item in opportunities %}
    <section class="opportunity">
      <div class="topline">
        <div>
          <div class="score">Score {{ item.score }}</div>
          <div class="author">{{ item.author.name or "Unknown" }} · @{{ item.author.username or "unknown" }}</div>
          <div class="profile-metrics">
            <span>{{ item.profile.followers|number }} followers</span>
            <span>{{ item.profile.following|number }} following</span>
            <span>{{ item.profile.posts|number }} posts</span>
            {% if item.profile.verified %}
              <span>verified</span>
            {% endif %}
          </div>
        </div>
        <a href="{{ item.tweet_url }}" target="_blank" rel="noreferrer">Open on X</a>
      </div>

      <div class="tweet">{{ item.tweet.text }}</div>

      <ul class="reasons">
        {% for reason in item.reasons %}
          <li>{{ reason }}</li>
        {% endfor %}
      </ul>

      <div class="reply-grid">
        {% for reply in item.suggested_replies %}
          <form class="reply-box" method="post" action="{{ url_for('send_reply') }}">
            <input type="hidden" name="tweet_id" value="{{ item.tweet.id }}">
            <textarea name="reply_text" maxlength="280" oninput="this.nextElementSibling.querySelector('span').textContent = this.value.length">{{ reply }}</textarea>
            <div class="reply-actions">
              <div class="count"><span>{{ reply|length }}</span>/280 characters</div>
              <button class="danger" type="submit">Send Manual Reply</button>
            </div>
          </form>
        {% endfor %}
        {% if not item.suggested_replies %}
          <form class="reply-box" method="post" action="{{ url_for('send_reply') }}">
            <input type="hidden" name="tweet_id" value="{{ item.tweet.id }}">
            <textarea name="reply_text" maxlength="280" placeholder="Write your reply..."></textarea>
            <div class="reply-actions">
              <div class="count"><span>0</span>/280 characters</div>
              <button class="danger" type="submit">Send Manual Reply</button>
            </div>
          </form>
        {% endif %}
      </div>
    </section>
  {% endfor %}
</main>
</body>
</html>
"""


SETTINGS_PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>XEngage Settings</title>
  """ + BASE_STYLES + """
</head>
<body>
<main>
  <header>
    <div>
      <h1>XEngage Settings</h1>
      <p>Configure the posting account, local model, and persona used to find and draft replies.</p>
    </div>
    <nav>
      <a href="{{ url_for('index') }}">Dashboard</a>
      <a class="active" href="{{ url_for('settings') }}">Settings</a>
    </nav>
  </header>

  {% if message %}
    <div class="message {{ message_type }}">{{ message }}</div>
  {% endif %}

  <form method="post" action="{{ url_for('save_settings') }}">
    <section class="settings-panel">
      <h2>Account Persona</h2>
      <label>Persona used for topic discovery, scoring, and reply suggestions
        <textarea class="persona" name="persona">{{ persona }}</textarea>
      </label>
      <ul class="term-preview" aria-label="Persona search terms">
        {% for term in persona_terms %}
          <li>{{ term }}</li>
        {% endfor %}
      </ul>
    </section>

    <section class="settings-panel">
      <h2>Credentials</h2>
      <p>Leave a secret blank to keep the existing saved value.</p>
      <div class="status-list">
        {% for key, configured in credential_status.items() %}
          <span class="{{ 'ok' if configured else 'missing' }}">{{ key }}: {{ 'configured' if configured else 'missing' }}</span>
        {% endfor %}
      </div>
      <div class="settings-grid" style="margin-top:14px;">
        <label>X bearer token
          <input name="X_BEARER_TOKEN" type="password" autocomplete="off" placeholder="Required for search">
        </label>
        <label>Ollama URL
          <input name="OLLAMA_URL" type="text" value="{{ ollama_url }}" placeholder="http://localhost:11434">
        </label>
        <label>Ollama model
          <input name="OLLAMA_MODEL" type="text" value="{{ ollama_model }}" placeholder="qwen2.5:7b">
        </label>
        <label>X API key
          <input name="X_API_KEY" type="password" autocomplete="off" placeholder="Required for sending replies">
        </label>
        <label>X API secret
          <input name="X_API_SECRET" type="password" autocomplete="off" placeholder="Required for sending replies">
        </label>
        <label>X access token
          <input name="X_ACCESS_TOKEN" type="password" autocomplete="off" placeholder="Required for sending replies">
        </label>
        <label>X access token secret
          <input name="X_ACCESS_TOKEN_SECRET" type="password" autocomplete="off" placeholder="Required for sending replies">
        </label>
      </div>
      <div class="settings-actions">
        <button type="submit">Save Settings</button>
      </div>
    </section>
  </form>
</main>
</body>
</html>
"""


@app.get("/")
def index():
    persona = load_persona()
    return render(
        opportunities=LAST_RUN,
        max_results=25,
        top=8,
        min_score=55,
        persona=persona,
        persona_terms=persona_terms(persona),
        account_stats=account_panel_state(),
    )


@app.post("/run")
def run_finder():
    global LAST_RUN
    max_results = int(request.form.get("max_results", "25"))
    top = int(request.form.get("top", "8"))
    min_score = float(request.form.get("min_score", "55"))
    generate_replies = request.form.get("generate_replies") == "yes"
    persona = load_persona()

    try:
        config = get_config()
        require_config(config)
        LAST_RUN = find_opportunities(
            config,
            max_results=max_results,
            top=top,
            min_score=min_score,
            generate_replies=generate_replies,
            persona=persona,
        )
        return render(
            opportunities=LAST_RUN,
            max_results=max_results,
            top=top,
            min_score=min_score,
            persona=persona,
            persona_terms=persona_terms(persona),
            account_stats=account_panel_state(),
            message=f"Found {len(LAST_RUN)} opportunities.",
            message_type="ok",
        )
    except Exception as exc:
        return render(
            opportunities=LAST_RUN,
            max_results=max_results,
            top=top,
            min_score=min_score,
            persona=persona,
            persona_terms=persona_terms(persona),
            account_stats=account_panel_state(),
            message=str(exc),
            message_type="error",
        ), 400


@app.get("/settings")
def settings():
    persona = load_persona()
    config = get_config()
    return render_template_string(
        SETTINGS_PAGE,
        persona=persona,
        persona_terms=persona_terms(persona),
        credential_status=credential_status(),
        ollama_url=config.ollama_url,
        ollama_model=config.ollama_model,
    )


@app.post("/settings")
def save_settings():
    persona = save_persona(request.form.get("persona", ""))
    save_env_settings(
        {
            "X_BEARER_TOKEN": request.form.get("X_BEARER_TOKEN", ""),
            "OLLAMA_URL": request.form.get("OLLAMA_URL", ""),
            "OLLAMA_MODEL": request.form.get("OLLAMA_MODEL", ""),
            "X_API_KEY": request.form.get("X_API_KEY", ""),
            "X_API_SECRET": request.form.get("X_API_SECRET", ""),
            "X_ACCESS_TOKEN": request.form.get("X_ACCESS_TOKEN", ""),
            "X_ACCESS_TOKEN_SECRET": request.form.get("X_ACCESS_TOKEN_SECRET", ""),
        }
    )
    config = get_config()
    return render_template_string(
        SETTINGS_PAGE,
        persona=persona,
        persona_terms=persona_terms(persona),
        credential_status=credential_status(),
        ollama_url=config.ollama_url,
        ollama_model=config.ollama_model,
        message="Settings saved.",
        message_type="ok",
    )


@app.post("/account/refresh")
def refresh_account_stats():
    persona = load_persona()
    try:
        stats = refresh_growth_state(get_config())
        return render(
            opportunities=LAST_RUN,
            max_results=25,
            top=8,
            min_score=55,
            persona=persona,
            persona_terms=persona_terms(persona),
            account_stats=stats,
            message="Account stats refreshed.",
            message_type="ok",
        )
    except Exception as exc:
        return render(
            opportunities=LAST_RUN,
            max_results=25,
            top=8,
            min_score=55,
            persona=persona,
            persona_terms=persona_terms(persona),
            account_stats=account_panel_state(),
            message=str(exc),
            message_type="error",
        ), 400


@app.post("/account/reset-baseline")
def reset_growth_baseline():
    persona = load_persona()
    try:
        stats = refresh_growth_state(get_config(), reset_baseline=True)
        return render(
            opportunities=LAST_RUN,
            max_results=25,
            top=8,
            min_score=55,
            persona=persona,
            persona_terms=persona_terms(persona),
            account_stats=stats,
            message="Growth baseline reset to the current follower count.",
            message_type="ok",
        )
    except Exception as exc:
        return render(
            opportunities=LAST_RUN,
            max_results=25,
            top=8,
            min_score=55,
            persona=persona,
            persona_terms=persona_terms(persona),
            account_stats=account_panel_state(),
            message=str(exc),
            message_type="error",
        ), 400


@app.post("/reply")
def send_reply():
    tweet_id = request.form.get("tweet_id", "")
    reply_text = request.form.get("reply_text", "").strip()

    try:
        config = get_config()
        require_reply_config(config)
        client = XReplyClient(
            config.x_api_key,
            config.x_api_secret,
            config.x_access_token,
            config.x_access_token_secret,
        )
        reply_id = client.reply(tweet_id, reply_text)
        return render(
            opportunities=LAST_RUN,
            max_results=25,
            top=8,
            min_score=55,
            persona=load_persona(),
            persona_terms=persona_terms(load_persona()),
            account_stats=account_panel_state(),
            message=f"Reply sent: https://x.com/i/web/status/{reply_id}",
            message_type="ok",
        )
    except Exception as exc:
        return render(
            opportunities=LAST_RUN,
            max_results=25,
            top=8,
            min_score=55,
            persona=load_persona(),
            persona_terms=persona_terms(load_persona()),
            account_stats=account_panel_state(),
            message=str(exc),
            message_type="error",
        ), 400


def render(**context: Any):
    return render_template_string(PAGE, **context)


@app.template_filter("number")
def number_filter(value: Any) -> str:
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "0"


@app.template_filter("signed_number")
def signed_number_filter(value: Any) -> str:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = 0
    sign = "+" if number > 0 else ""
    return f"{sign}{number:,}"


@app.template_filter("datetime_short")
def datetime_short_filter(value: Any) -> str:
    if not value:
        return "never"
    text = str(value)
    return text.replace("T", " ").replace("+00:00", " UTC")[:19]


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
