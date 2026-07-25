## Tech stack
| Layer | Choice | Why |
|---|---|---|
| Backend | Flask | minimal, easy to read for learning |
| Embeddings | sentence-transformers (local) | no extra API key, free, fast enough locally |
| Vector store | Chroma (persistent, local file) | no server to run, simple API |
| Keyword search (hybrid) | rank-bm25 | lightweight, no extra service |
| Reranking | cross-encoder (sentence-transformers) | local, no extra API key |
| Agent/generation | Anthropic Claude API | tool use + native web_search tool |
| Judge (eval) | Anthropic Claude API | consistent scoring rubric |
| Frontend | single static HTML/JS file | no build step |
