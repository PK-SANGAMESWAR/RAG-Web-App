## ingest.py

import re
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

from config import (
    CHUNK_TARGET_SIZE, EMBEDDING_MODEL,
    CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME,
)

_embedder = SentenceTransformer(EMBEDDING_MODEL)
_chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)


def load_pdf_text(path: str) -> str:
    reader = PdfReader(path)
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def chunk(text: str, target_size: int = CHUNK_TARGET_SIZE) -> list[str]:
    """Winning strategy: sentence-based chunking, never splits mid-sentence."""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks, current = [], ""
    for sent in sentences:
        if len(current) + len(sent) <= target_size:
            current += (" " if current else "") + sent
        else:
            if current:
                chunks.append(current.strip())
            current = sent
    if current:
        chunks.append(current.strip())
    return [c for c in chunks if c]


def get_collection():
    return _chroma_client.get_or_create_collection(CHROMA_COLLECTION_NAME)


def ingest_file(file_path: str, source_name: str) -> int:
    """Chunk, embed, and store one document. Returns number of chunks added."""
    text = load_pdf_text(file_path) if file_path.lower().endswith(".pdf") else open(file_path).read()
    chunks = chunk(text)
    if not chunks:
        return 0

    collection = get_collection()
    ids = [f"{source_name}::{i}" for i in range(len(chunks))]
    metadatas = [{"source": source_name, "chunk_index": i} for i in range(len(chunks))]
    embeddings = _embedder.encode(chunks, show_progress_bar=False).tolist()

    collection.add(ids=ids, documents=chunks, metadatas=metadatas, embeddings=embeddings)
    return len(chunks)


def embed_query(query: str):
    return _embedder.encode([query]).tolist()