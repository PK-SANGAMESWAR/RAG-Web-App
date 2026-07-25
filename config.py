## config.py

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

CLAUDE_MODEL = "claude-sonnet-5"  # production model, not the eval model