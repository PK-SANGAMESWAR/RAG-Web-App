# RAG-Web-App
a local web app where you chat with an agent that decides, per question, whether to pull from your uploaded documents, search the web, or both — then answers with citations.

## Setup
```bash
pip install -r requirements.txt
export GROQ_API_KEY=...       # or put GROQ_API_KEY=... in a .env file
python app.py
```
Generation and web search run on the Groq API; embeddings and the vector
store stay local, so `GROQ_API_KEY` is the only secret needed.
