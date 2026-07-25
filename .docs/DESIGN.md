# app.py — design

## Purpose
Flask backend that wires `ingest.py`, `retrieval.py`, `agent.py`, and
`prompts.py` together behind a small HTTP API for the local chat UI.
Single-user, local-only — no auth, no database beyond Chroma, per the
project's ground rules.

## Routes

### `GET /`
Serves `static/index.html` (the chat UI). No logic beyond `send_file`.

### `POST /api/upload`
- Accepts a multipart file upload (`request.files["file"]`).
- Validates extension is one of `.pdf`, `.txt`, `.md` — reject anything
  else with 400.
- Saves the raw file to `data/uploads/<filename>` (create the dir if
  missing).
- Calls `ingest.ingest_file(path, filename)`, which chunks + embeds +
  stores it using the winning `sentence` chunking strategy from
  `config.py`.
- Returns JSON: `{"filename": ..., "chunks_added": <int>}`.
- If a file with the same name is re-uploaded, decide: overwrite (delete
  existing chunks for that source from Chroma first) vs. reject as
  duplicate. Overwrite is simpler and matches "re-upload to re-ingest"
  from the CLAUDE.md commands section — implement it that way.

### `POST /api/chat`
- Accepts JSON: `{"message": "<user text>"}`.
- Appends the user message to a server-side, in-memory conversation
  history (a module-level list — no session IDs, no persistence across
  restarts; this is a personal local tool, not multi-user).
- Calls `agent.run_agent(conversation_history)`.
- Replaces `conversation_history` with the returned `messages` (this is
  what preserves `encrypted_content` on web search results across turns
  — never hand-roll the history yourself, always use what `run_agent`
  returns).
- Returns JSON: `{"reply": <text>, "sources": [<urls>]}`.
- The frontend does NOT need to send history back — the backend owns it.
  This keeps the client dumb (just message in, reply out) and avoids the
  risk of a client-side bug corrupting `encrypted_content` and breaking
  the next turn.

### `POST /api/reset`
- Clears `conversation_history` back to `[]`.
- Lets you start a fresh conversation from the UI without restarting the
  server.

## State

conversation_history: list[dict] = [] # module-level, in-memory

No Flask session, no cookies, no database row per conversation. Justified
by the "single-user local tool" constraint — don't over-engineer this.

## Startup checks
- Fail fast if `GROQ_API_KEY` isn't set — print a clear message pointing
  to the README instead of letting the first `/api/chat` call fail with
  an opaque SDK error. The check runs before `import agent`, because
  constructing the Groq client with no key is exactly that opaque error.
- Ensure `data/uploads/` and the Chroma persist dir exist (`os.makedirs`,
  `exist_ok=True`) before the app starts serving.

## Error handling
- `/api/upload`: wrap `ingest_file` in try/except, return 400 with the
  error message for bad/corrupt files rather than a raw 500 traceback.
- `/api/chat`: wrap `run_agent` in try/except for `groq.APIError`
  subclasses (rate limit, auth, overloaded) and return a 502 with a
  human-readable message the frontend can display inline in the chat.
  Leave `conversation_history` unmodified on failure so the turn can be
  retried.

## What it does NOT do
- No auth, no per-user sessions, no request logging to a DB.
- No streaming (keep the first version simple — request/response, not
  SSE/websockets). Can be added later if response latency feels bad.
- No rate limiting — local single-user tool.

## Run
`python app.py`, binds to `127.0.0.1:5000` by default (not `0.0.0.0` —
no reason to expose this beyond localhost).