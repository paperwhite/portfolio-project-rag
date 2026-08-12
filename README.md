# Portfolio Project RAG

A small, safety-first retrieval-augmented generation module for answering questions about portfolio projects on a website.

The design goal is to make the assistant useful without turning it into an exploitable agent. It retrieves from curated project cards, gives the LLM only the relevant snippets, caps output, rate-limits callers, and never exposes tools, secrets, shell access, or arbitrary file/network access to the model.

## Architecture

```text
Website
  -> POST /ask
      -> question and origin checks
      -> per-client in-memory rate limit
      -> local retrieval from curated project JSON
      -> constrained LLM call, or mock answer when disabled
      -> cited answer
```

## Safety Model

- API keys are server-side only.
- The browser never calls the model provider directly.
- Project context is curated JSON, not raw repo contents.
- The runtime does not fetch arbitrary URLs.
- The model has no tools, shell, filesystem write access, database write access, or GitHub token.
- Prompt text treats retrieved project content as untrusted data.
- Questions, retrieved context, and output all have hard size caps.
- Rate limits and provider spend limits are expected deployment controls.
- If retrieval finds no relevant project context, the API refuses instead of improvising.

## Install

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
```

Run the API:

```bash
uvicorn portfolio_project_rag.app:app --reload
```

Ask locally:

```bash
curl -s http://127.0.0.1:8000/ask \
  -H 'content-type: application/json' \
  -d '{"question":"What is the forensic energy map project?"}' | python -m json.tool
```

By default `LLM_ENABLED=false`, so the service returns a deterministic retrieved-context answer. To enable OpenAI-compatible generation, set:

```bash
LLM_ENABLED=true
LLM_PROVIDER=openai
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4.1-mini
```

## Project Card Schema

Each file in `data/projects/*.json` is a curated card:

```json
{
  "id": "forensic-energy-map",
  "name": "Forensic Energy Map",
  "status": "research baseline",
  "summary": "Learns spatial forensic energy maps for AI-generated image detection.",
  "tech": ["Python", "PyTorch", "computer vision"],
  "highlights": [
    "Patchwise spectral-energy teacher",
    "Dual-head map and classifier model",
    "Heatmap inference CLI"
  ],
  "links": {
    "github": "https://github.com/paperwhite/forensic-energy-map"
  }
}
```

Keep these cards concise. Do not include secrets, local paths, raw logs, `.env` contents, or unpublished credentials.

## API

`GET /health`

Returns service status and project count.

`POST /ask`

Request:

```json
{"question":"Which projects use computer vision?"}
```

Response:

```json
{
  "answer": "The strongest match is Forensic Energy Map...",
  "citations": [{"id":"forensic-energy-map","name":"Forensic Energy Map"}],
  "used_llm": false
}
```

## Testing

```bash
pytest
ruff check .
```

## Deployment Notes

Use provider-side spend limits in addition to this service's local limits. For production, put the API behind your website backend, set restrictive CORS origins, monitor token usage, and add a kill switch such as `LLM_ENABLED=false`.
