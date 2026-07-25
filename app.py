## app.py

import os
import sys

from flask import Flask, jsonify, request, send_file
from werkzeug.utils import secure_filename

from config import CHROMA_PERSIST_DIR, GROQ_API_KEY

# Checked before `import agent`, on purpose: constructing the Groq client at
# agent-import time with no key raises an opaque SDK error, and the point of
# this check is to print something actionable instead.
if not GROQ_API_KEY:
    sys.exit(
        "GROQ_API_KEY is not set.\n"
        "Set it before starting the app:\n"
        "    export GROQ_API_KEY=...       # or put GROQ_API_KEY=... in a .env file\n"
        "See README.md for setup."
    )

from groq import APIError  # noqa: E402

import ingest  # noqa: E402
from agent import run_agent  # noqa: E402

UPLOAD_DIR = "data/uploads"
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)

app = Flask(__name__, static_folder=None)

# Module-level, in-memory. No session IDs, no persistence across restarts —
# this is a single-user local tool (see .docs/DESIGN.md "State").
conversation_history: list[dict] = []


@app.get("/")
def index():
    return send_file(os.path.join(STATIC_DIR, "index.html"))


@app.post("/api/upload")
def upload():
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "No file uploaded."}), 400

    filename = secure_filename(uploaded.filename)
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        return jsonify({"error": f"Unsupported file type '{ext}'. Allowed: {allowed}."}), 400

    path = os.path.join(UPLOAD_DIR, filename)
    uploaded.save(path)

    try:
        # Re-upload means re-ingest: drop the old chunks for this source first so
        # a changed file (or a changed chunking config) doesn't leave stale
        # chunks alongside the new ones.
        ingest.delete_source(filename)
        chunks_added = ingest.ingest_file(path, filename)
    except Exception as exc:
        return jsonify({"error": f"Could not ingest '{filename}': {exc}"}), 400

    return jsonify({"filename": filename, "chunks_added": chunks_added})


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    if not message:
        return jsonify({"error": "No message provided."}), 400

    global conversation_history
    messages = [*conversation_history, {"role": "user", "content": message}]

    try:
        result = run_agent(messages)
    except APIError as exc:
        # Rate limit / auth / overloaded / etc. Leave conversation_history
        # untouched so the failed turn can simply be retried.
        return jsonify({"error": f"The model API call failed: {exc}"}), 502

    # Always adopt the history run_agent returns — hand-rolling it risks
    # dropping tool_calls / tool messages, which breaks the next turn.
    conversation_history = result["messages"]
    return jsonify({"reply": result["reply"], "sources": result["sources"]})


@app.post("/api/reset")
def reset():
    global conversation_history
    conversation_history = []
    return jsonify({"ok": True})


if __name__ == "__main__":
    # localhost only — no reason to expose a personal local tool on 0.0.0.0.
    app.run(host="127.0.0.1", port=5000)
