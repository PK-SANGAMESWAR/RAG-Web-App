## config.py

import os

from dotenv import load_dotenv

load_dotenv()

# Winning combination from eval/results.csv grid search
# (chunking=sentence_1000, retrieval=hybrid, prompt=concise_cited)
# See notebook results: tied for top avg_judge_score (4.0) with a perfect
# hit_rate across every retrieval strategy tested — the only chunking
# strategy that never missed.

CHUNKING_STRATEGY = "sentence"
CHUNK_TARGET_SIZE = 1000

RETRIEVAL_STRATEGY = "hybrid"
RETRIEVAL_K = 5
RETRIEVAL_FETCH_K = 20  # candidate pool before fusion

PROMPT_VARIANT = "concise_cited"

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHROMA_PERSIST_DIR = "data/chroma_db"
CHROMA_COLLECTION_NAME = "documents"

# Groq. GROK_API_KEY is accepted as a fallback because that's what the .env
# was originally written with.
GROQ_API_KEY = os.environ.get("GROQ_API_KEY") or os.environ.get("GROK_API_KEY")

GROQ_MODEL = "openai/gpt-oss-120b"  # production agent model, not the eval model

# Groq's server-side web search lives on the compound systems only, so the
# web_search tool delegates to this model (see agent.py).
GROQ_WEB_SEARCH_MODEL = "groq/compound-mini"