## agent.py

import json

from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL, GROQ_WEB_SEARCH_MODEL
from prompts import get_system_prompt
from retrieval import retrieve

client = Groq(api_key=GROQ_API_KEY)

SEARCH_DOCUMENTS_TOOL = {
    "type": "function",
    "function": {
        "name": "search_documents",
        "description": (
            "Search the user's uploaded document corpus (personal papers/files) "
            "for chunks relevant to a query. Returns the most relevant excerpts "
            "with their source filenames."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to run against the document corpus.",
                }
            },
            "required": ["query"],
        },
    },
}

# Groq's server-side web search only runs on the compound systems, and those
# can't also host our client-side search_documents tool. So web_search stays a
# client-side tool here: we delegate the query to groq/compound-mini, which does
# the actual searching server-side (no scraper, no third-party search API), and
# hand its synthesized answer + result URLs back as the tool result.
WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": (
            "Search the live web. Use this for current information, or for "
            "anything the user's own documents don't cover. Returns a "
            "synthesized answer plus the URLs it was based on."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to run against the live web.",
                }
            },
            "required": ["query"],
        },
    },
}

TOOLS = [SEARCH_DOCUMENTS_TOOL, WEB_SEARCH_TOOL]

MAX_TOOL_ITERATIONS = 6  # safety cap against runaway tool-use loops


def _run_search_documents(query: str) -> str:
    chunks = retrieve(query)
    if not chunks:
        return "No relevant results found in the document corpus."
    return "\n\n".join(f"[{c.source} | chunk {c.chunk_index}]\n{c.text}" for c in chunks)


def _iter_search_results(message) -> list:
    """Flatten the search_results Groq attaches to each executed built-in tool."""
    results = []
    for tool in getattr(message, "executed_tools", None) or []:
        search_results = getattr(tool, "search_results", None)
        if search_results is None:
            continue
        # Shape has varied between "a list of results" and "an object with a
        # .results list" — accept either.
        inner = getattr(search_results, "results", None)
        results.extend(inner if inner is not None else search_results)
    return results


def _run_web_search(query: str) -> tuple[str, list[str]]:
    response = client.chat.completions.create(
        model=GROQ_WEB_SEARCH_MODEL,
        max_completion_tokens=2048,
        messages=[
            {
                "role": "system",
                "content": (
                    "Search the web and answer the query factually and concisely. "
                    "Include the URL of every source you draw on."
                ),
            },
            {"role": "user", "content": query},
        ],
    )
    message = response.choices[0].message

    urls = []
    lines = []
    for result in _iter_search_results(message):
        url = getattr(result, "url", None)
        title = getattr(result, "title", None) or url
        if url and url not in urls:
            urls.append(url)
            lines.append(f"- {title}: {url}")

    answer = message.content or "No answer returned by the web search."
    if lines:
        answer += "\n\nSources:\n" + "\n".join(lines)
    return answer, urls


def _assistant_message(message) -> dict:
    """Serialize an assistant turn to a plain dict so history round-trips."""
    out = {"role": "assistant", "content": message.content or ""}
    if message.tool_calls:
        out["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
            for call in message.tool_calls
        ]
    return out


def run_agent(messages: list[dict]) -> dict:
    """
    messages: full conversation history ending in the latest user turn, in Groq
    (OpenAI-style) chat format. Assistant turns that made tool calls must be
    passed back with their `tool_calls` intact, each followed by its matching
    `{"role": "tool", "tool_call_id": ...}` message, or the API will reject the
    next turn.

    Returns {"messages": <updated history to persist and pass in next call>,
             "reply": <final answer text>, "sources": <web URLs cited>}
    """
    system_prompt = get_system_prompt()
    working_messages = list(messages)
    sources: list[str] = []
    reply_text = None

    for _ in range(MAX_TOOL_ITERATIONS):
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            max_completion_tokens=2048,
            messages=[{"role": "system", "content": system_prompt}, *working_messages],
            tools=TOOLS,
        )
        message = response.choices[0].message
        working_messages.append(_assistant_message(message))

        if not message.tool_calls:
            reply_text = message.content or ""
            break

        for call in message.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            query = args.get("query", "")

            if call.function.name == "search_documents":
                result_text = _run_search_documents(query)
            elif call.function.name == "web_search":
                result_text, urls = _run_web_search(query)
                sources.extend(url for url in urls if url not in sources)
            else:
                result_text = f"Unknown tool: {call.function.name}"

            working_messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": result_text,
            })
    else:
        # Hit MAX_TOOL_ITERATIONS without a final answer.
        reply_text = (
            "I wasn't able to finish researching this in time — try rephrasing "
            "or narrowing the question."
        )

    return {"messages": working_messages, "reply": reply_text, "sources": sources}
