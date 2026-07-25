# Problem

## What we're building
A local, agentic RAG (Retrieval-Augmented Generation) system. The user asks a
question in a chat UI; an agent decides, per question, whether to answer from
a personal document corpus, from a live web search, or both — then answers
with cited sources.

## Why
Plain RAG pipelines (chunk -> embed -> retrieve -> stuff into prompt) are
easy to build and easy to get subtly wrong. Chunk size, retrieval strategy,
and prompt phrasing all materially change answer quality, and the "right"
choice is corpus-specific. The goal of this project is not just a working
RAG app, but a system that empirically determines which chunking strategy,
retrieval strategy, and prompt variant work best for a given document set,
via a repeatable evaluation harness — rather than shipping with guessed
defaults.

## Goals
- An agent that correctly decides doc-retrieval vs. web-search vs. both,
  per query.
- A chunking/retrieval/prompt pipeline where every stage is swappable via
  config, not hardcoded.
- An eval harness that runs a grid of (chunking strategy x retrieval
  strategy x prompt variant) against a fixed test set of questions, scores
  each combination, and reports a winner.
- A simple local web UI to upload documents and chat with the resulting
  agent, running the winning config by default.

## Non-goals
- Not a multi-user / hosted product. Single user, local, runs on one
  machine.
- Not optimizing for massive corpora (millions of chunks). Personal
  document sets — tens to low hundreds of files.
- Not building a custom embedding model or vector DB. Using existing local
  tools (sentence-transformers, Chroma).
- Not chasing state-of-the-art RAG research techniques exhaustively — a
  small, well-chosen set of variants to compare, not an infinite search
  space.

## Users
Just the project owner. Docs and eval questions come from them.

## Success criteria
- Eval harness produces a comparison table (per config: retrieval hit-rate,
  answer quality score) that clearly identifies a best config on the
  owner's real document set and real questions.
- Chat UI, running the winning config, answers the eval questions
  correctly with correct citations.
- Adding a new chunking or retrieval strategy later requires writing one
  new function/class, not touching the rest of the pipeline.

## Constraints
- Only external dependency requiring a paid API key: Anthropic API
  (for the agent's generation + tool use + web_search tool + judge scoring).
- Embeddings run locally (no embedding API key needed).
- No cloud vector DB — Chroma persisted to local disk.