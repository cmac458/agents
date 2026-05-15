# XEngage

A Python CLI and local web UI that finds active, relevant X discussions for your account persona and uses local Ollama to draft high-quality reply suggestions.

It does not browser scrape, auto reply, or store API keys in code. The UI can manually send a reply only after you review or edit the text and press the send button.

## Default Persona

XEngage ships with a GrandeCoder-style default persona: an AI product executive, software architect, and indie builder creating content about:

- AI coding tools
- Claude Code
- Cursor
- OpenAI
- Anthropic
- developer workflows
- app building
- AI agents
- product strategy
- startup tooling
- building real products with AI

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

You can edit settings in the UI, or edit `.env` directly and add your X API bearer token:

```bash
X_BEARER_TOKEN=your_x_api_v2_bearer_token
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b
```

If you want to send edited replies from the local UI, also add user-context X credentials from an app with write permissions:

```bash
X_API_KEY=your_api_key
X_API_SECRET=your_api_secret
X_ACCESS_TOKEN=your_access_token
X_ACCESS_TOKEN_SECRET=your_access_token_secret
```

Make sure Ollama is running locally and the selected model is available:

```bash
ollama pull qwen2.5:7b
ollama serve
```

## Usage

CLI:

```bash
python main.py --max-results 25
```

Useful options:

```bash
python main.py --max-results 50 --top 10
python main.py --max-results 25 --min-score 45
python main.py --max-results 25 --skip-ollama
```

Local UI:

```bash
python app.py
```

Then open:

```text
http://127.0.0.1:5050
```

The UI lets you:

- see current followers and growth since your saved baseline
- refresh account stats and reset the growth baseline
- run the finder
- edit the account persona in Settings
- save X and Ollama credentials in Settings
- use the account persona to expand search queries and score thread relevance
- view scored opportunities
- edit suggested replies
- manually send a reply to the selected post

The persona is saved locally to `persona_config.json`, which is ignored by git. The account growth snapshot is saved locally to `account_growth.json`, also ignored by git. The UI previews the search/scoring terms extracted from the persona.

## What It Searches

The tool uses X API v2 recent search:

```text
GET /2/tweets/search/recent
```

Queries:

- `("Claude Code" OR "Cursor" OR "AI coding") -is:retweet lang:en`
- `("OpenAI" OR "Anthropic") ("developers" OR "coding" OR "agents") -is:retweet lang:en`
- `("vibe coding" OR "AI app builder" OR "developer tools") -is:retweet lang:en`
- `("AI agents" OR "agentic coding") ("software" OR "startup") -is:retweet lang:en`

Tweet fields:

- `created_at`
- `author_id`
- `conversation_id`
- `public_metrics`
- `referenced_tweets`
- `lang`

Expansions:

- `author_id`

User fields:

- `username`
- `name`
- `verified`
- `public_metrics`
- `description`

## Scoring

`score_tweet(tweet, author)` scores opportunities using:

- active account persona relevance
- niche relevance
- recency
- reply count
- like count
- repost count
- quote count
- author follower count
- follower-growth upside
- whether the post asks a question
- whether it is opinionated or debatable
- whether your account persona can add a useful builder/operator perspective

The follower-growth component looks for:

- author bio and audience fit
- useful follower range
- author follower count and verification status
- conversation momentum
- reply volume that is active but not too crowded
- a timely niche discussion where a practical builder take can surface

The UI shows profile metrics for each opportunity so you can quickly judge whether the account is worth replying to.

The scorer filters or penalizes:

- politics
- culture war topics
- crypto spam
- generic AI hype
- obvious engagement bait
- NSFW
- insults
- low-effort memes

## Output

For each opportunity, the CLI prints:

- score
- author
- username
- tweet URL
- original post
- why it is worth replying
- 3 suggested replies

Reply suggestions are generated locally through Ollama and constrained to be under 280 characters, with no hashtags, emojis, generic praise, or auto-posting behavior.
