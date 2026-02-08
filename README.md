# AI Social Media Agent

AI-powered social media post generator. Give it a URL and intent — it scrapes the page for brand context, generates multiple post variants with agentic self-critique loops, scores them, and lets you refine with feedback.

## How it works

1. **Brand inference** — scrapes the URL, feeds the text + your intent to GPT to infer brand voice, visual identity, and language rules
2. **Variant generation** — creates 3 distinct post variants (caption + overlay + image prompt) in parallel
3. **Self-critique loop** — each variant goes through 2 rounds of automated critique → revise
4. **Judge scoring** — a separate scoring pass ranks variants 0-100 on brand fit, clarity, CTA, and visual readability
5. **Human refinement** — select a variant, give feedback, and it refines further

## Setup

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```
OPENAI_API_KEY=sk-your-key-here
```

## Run

```bash
# Terminal 1: backend
uvicorn backend.main:app --reload

# Terminal 2: frontend
streamlit run frontend/app.py
```

## Config (optional env vars)

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | — | Required |
| `OPENAI_TEXT_MODEL` | `gpt-4o` | Text generation model |
| `OPENAI_IMAGE_MODEL` | `dall-e-3` | Image generation model |
| `OPENAI_TIMEOUT_S` | `120` | API timeout in seconds |

## API

- `POST /generate` — generates 3 scored variants from URL + intent
- `POST /refine` — refines a selected variant with user feedback
- `GET /health` — health check
