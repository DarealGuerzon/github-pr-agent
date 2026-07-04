import os
import json
import time
from typing import Iterator
from groq import Groq, RateLimitError

_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
_MODEL = "llama-3.3-70b-versatile"

_SYSTEM = """You are a GitHub PR analyst. Given a user goal and raw GitHub API results,
write a clear, concise markdown summary that directly answers the goal.

Be specific: include PR numbers, titles, authors, review states, CI statuses, and
label names where relevant. Use bullet points or tables when listing multiple items.
If a tool call returned an error, mention it briefly but focus on what succeeded."""

_RETRIES = 3
_RETRY_WAIT = 65  # seconds — free tier resets per minute


def _build_messages(goal: str, results: list[dict]) -> list[dict]:
    user_prompt = (
        f"Goal: {goal}\n\n"
        f"Raw results:\n{json.dumps(results, indent=2)}"
    )
    return [
        {"role": "system", "content": _SYSTEM},
        {"role": "user", "content": user_prompt},
    ]


def synthesize(goal: str, results: list[dict]) -> str:
    """One-shot synthesis (used by CLI)."""
    messages = _build_messages(goal, results)
    for attempt in range(_RETRIES):
        try:
            response = _client.chat.completions.create(
                model=_MODEL,
                messages=messages,
                temperature=0.3,
            )
            return response.choices[0].message.content
        except RateLimitError:
            if attempt < _RETRIES - 1:
                time.sleep(_RETRY_WAIT)
            else:
                raise


def synthesize_stream(goal: str, results: list[dict]) -> Iterator[str]:
    """Streaming synthesis (used by UI). Yields content chunks as they arrive."""
    messages = _build_messages(goal, results)
    for attempt in range(_RETRIES):
        try:
            response = _client.chat.completions.create(
                model=_MODEL,
                messages=messages,
                temperature=0.3,
                stream=True,
            )
            for chunk in response:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
            return
        except RateLimitError:
            if attempt < _RETRIES - 1:
                time.sleep(_RETRY_WAIT)
            else:
                raise
