## Tech stack
| Layer | Choice | Why |
|---|---|---|
| Backend | Flask | minimal, easy to read for learning |
| Embeddings | sentence-transformers (local) | no extra API key, free, fast enough locally |
| Vector store | Chroma (persistent, local file) | no server to run, simple API |
| Keyword search (hybrid) | rank-bm25 | lightweight, no extra service |
| Reranking | cross-encoder (sentence-transformers) | local, no extra API key |
| Agent/generation | Groq API (`openai/gpt-oss-120b`) | fast, cheap, solid tool use |
| Web search | Groq `groq/compound-mini` | server-side search + citations, no scraper |
| Judge (eval) | Groq API | consistent scoring rubric |
| Frontend | single static HTML/JS file | no build step |
