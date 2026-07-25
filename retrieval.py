## retrieval.py

from rank_bm25 import BM25Okapi
from config import RETRIEVAL_K, RETRIEVAL_FETCH_K
from ingest import get_collection, embed_query


class Chunk:
    def __init__(self, text: str, source: str, chunk_index: int):
        self.text = text
        self.source = source
        self.chunk_index = chunk_index


def retrieve(query: str, k: int = RETRIEVAL_K) -> list[Chunk]:
    """Winning strategy: hybrid vector + BM25 via reciprocal rank fusion."""
    collection = get_collection()
    q_emb = embed_query(query)
    res = collection.query(query_embeddings=q_emb, n_results=RETRIEVAL_FETCH_K)

    if not res["documents"] or not res["documents"][0]:
        return []

    docs, metas = res["documents"][0], res["metadatas"][0]

    bm25 = BM25Okapi([d.lower().split() for d in docs])
    bm25_scores = bm25.get_scores(query.lower().split())
    bm25_order = sorted(range(len(docs)), key=lambda i: bm25_scores[i], reverse=True)
    bm25_ranks = {i: r for r, i in enumerate(bm25_order)}

    fused = sorted(
        range(len(docs)),
        key=lambda i: 1 / (60 + i) + 1 / (60 + bm25_ranks[i]),
        reverse=True,
    )[:k]

    return [Chunk(docs[i], metas[i]["source"], metas[i]["chunk_index"]) for i in fused]