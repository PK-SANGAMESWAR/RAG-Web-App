# CLAUDE.md — working notes for an AI assistant in this repo

## What this project is
A local RAG agent (Flask + Claude + Chroma) where chunking strategy,
retrieval strategy, and system prompt are all swappable via `config.py`,
and an eval harness in `eval/` determines empirically which combination
performs best on the owner's real documents before that combination
becomes the live default.

See `problem.md` for why this exists and `architecture.md` for the full
component breakdown. Read both before making structural changes.

## Ground rules
- Never hardcode a "best" chunking/retrieval/prompt choice without it
  having gone through `eval/run_eval.py` first. If asked to add a new
  strategy, add it behind the existing interface and let the harness
  decide whether it wins — don't make it the default preemptively.
- Every chunking strategy implements `chunk(text: str) -> list[str]`.
  Every retrieval strategy implements `retrieve(query: str, k: int) ->
  list[Chunk]`. Keep these interfaces stable so the eval harness can grid
  over them without special-casing.
- No cloud vector DB, no hosted embedding API. Embeddings and vector
  storage stay local (sentence-transformers + Chroma) so the only required
  secret is `ANTHROPIC_API_KEY`.
- Don't write API keys or secrets into any file that gets committed —
  read from an environment variable. If `.env` file creation is blocked
  by a permission gate, fall back to documenting `export
  ANTHROPIC_API_KEY=...` in the README instead of finding a workaround.
- This is a single-user local tool — don't add auth, multi-tenancy, or a
  database beyond Chroma unless explicitly asked.

## Commands
- Install: `pip install -r requirements.txt`
- Run app: `python app.py` (serves on localhost)
- Run eval grid: `python eval/run_eval.py` (writes `eval/results.csv`)
- Re-ingest a document after changing chunking config: re-upload via
  `/api/upload`, or call `ingest.py` functions directly for scripting.

## Key design decisions (don't relitigate without reason)
- Chunking, retrieval, and prompt variants are compared via
  Claude-as-judge + retrieval hit-rate, not vibes. If quality seems off,
  the fix is "add a test question to `eval/test_set.json` and re-run the
  grid," not "just change the default."
- `search_documents` is a client-side tool the agent calls explicitly —
  it is not injected into every prompt automatically. This is what makes
  the agent "decide" between docs and web rather than always doing RAG.
- `web_search` is Anthropic's native server tool
  (`web_search_20250305`). Don't reimplement web search with a scraper or
  third-party search API — the server tool already handles search +
  citations.
- Conversation history for `/api/chat` must be passed back to the API
  unmodified when it contains `web_search_tool_result` blocks —
  `encrypted_content` must round-trip exactly or the API will reject the
  next turn.

## When extending this repo
- New chunking strategy: add a function in `ingest.py` (or split into
  `chunking/` if it grows), register it in `config.py`'s strategy list, add
  it to the grid in `eval/run_eval.py`.
- New retrieval strategy: same pattern in `retrieval.py`.
- New prompt variant: add to `prompts/variants.py`, add to the eval grid.
- Changing the eval test set: edit `eval/test_set.json` directly — it's
  the owner's questions/expected answers, not something to invent.