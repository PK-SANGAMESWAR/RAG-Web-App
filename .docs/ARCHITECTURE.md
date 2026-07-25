# Architecture

## Overview
Flask backend + local vector store + Groq agent with two tools
(`search_documents`, `web_search`) + a config-driven pipeline + an offline
eval harness that picks the pipeline config the live app uses.

## Components

### 1. Ingestion (`ingest.py`)
Takes an uploaded file (pdf/txt/md) -> extracts text -> chunks it using
whichever chunking strategy is active in `config.py` -> embeds each chunk
locally (sentence-transformers, `all-MiniLM-L6-v2`) -> stores vectors +
text + metadata (source filename, chunk index, char offsets) in a Chroma
collection on disk.

Chunking strategies (swappable, same interface: `chunk(text) -> list[str]`):
- `fixed_overlap`: fixed token/char window with overlap (e.g. 500/50,
  1000/100 — size is a config parameter, tested at multiple sizes).
- `sentence`: group sentences up to a target size, never split mid-sentence.
- `recursive_paragraph`: split on paragraph boundaries first, fall back to
  sentence, then char, only when a paragraph exceeds target size (mirrors
  LangChain's RecursiveCharacterTextSplitter approach, implemented directly
  to avoid a framework dependency).

### 2. Retrieval (`retrieval.py`)
Given a query, returns the top-k relevant chunks. Strategies (same
interface: `retrieve(query, k) -> list[Chunk]`):
- `vector_only`: cosine similarity over embeddings in Chroma.
- `hybrid`: vector similarity + BM25 keyword score, combined (weighted sum
  or reciprocal rank fusion).
- `reranked`: vector_only or hybrid over-fetches (e.g. top 20), then a
  cross-encoder reranker re-scores and returns top-k.

k is a config parameter, tested at a couple of values (e.g. 3 and 6).

### 3. Prompting (`prompts/variants.py`)
A few candidate system prompts, differing in:
- how directively they instruct the agent to prefer docs vs. web
- how retrieved context is formatted into the prompt (raw chunks vs.
  labeled/numbered chunks with source tags)
- how strictly they require citations

### 4. Agent loop (`agent.py`)
Calls the Groq chat completions API (`config.GROQ_MODEL`) with two
client-side function tools:
- `search_documents`: input `{query}`, executes `retrieval.retrieve()`
  against the active Chroma collection, returns matched chunks + sources as
  the tool result.
- `web_search`: input `{query}`, delegates to `groq/compound-mini`
  (`config.GROQ_WEB_SEARCH_MODEL`), whose built-in web search runs
  server-side at Groq. Returns that model's synthesized answer plus the
  result URLs (read off `message.executed_tools[*].search_results`), which
  also become the turn's `sources`.

Both tools are client-side because Groq's server-side search tools only run
on the compound systems, and those can't simultaneously host a custom tool
like `search_documents`. Delegating keeps search server-side at Groq
instead of reimplementing it.

Loop: send message with both tools available -> if the response has
`tool_calls`, execute each one and append a `{"role": "tool",
"tool_call_id": ...}` message -> re-send -> repeat until the model returns a
message with no tool calls.

### 5. Config (`config.py`)
Single source of truth for which chunking strategy, retrieval strategy, k,
and prompt variant are active. The eval harness overrides this per run;
the live app reads whatever the eval harness determined to be the winner.

### 6. Eval harness (`eval/`)
- `test_set.json`: owner-provided questions, each with an expected
  answer/expected source chunk(s).
- `run_eval.py`: for each (chunking x retrieval x prompt) combination —
  re-ingest the test corpus with that chunking strategy into a scratch
  Chroma collection, run every test question through retrieval + agent
  with that combo, score:
  - retrieval hit-rate: did the expected source chunk appear in top-k?
  - answer quality: LLM-as-judge (Groq) compares the agent's answer to the
    expected answer, scores 1-5 with justification.
  - writes one row per combo to `results.csv`.
- Owner reviews `results.csv`, winning combo gets set as the default in
  `config.py`.

### 7. Web app (`app.py` + `static/index.html`)
- `GET /` — serves the chat UI.
- `POST /api/upload` — ingest a new file using the active config.
- `POST /api/chat` — run the agent loop on a message, return answer +
  sources.
Single-user, in-memory conversation history (no auth, no multi-session
storage — local personal tool).

## Data flow (chat turn)