import os
import json
import time
from groq import Groq, RateLimitError

_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
_MODEL = "llama-3.3-70b-versatile"

_TOOLS_REFERENCE = """
- list_pull_requests(owner, repo, state="open", per_page=30)
- get_pull_request(owner, repo, pull_number)
- get_pull_request_reviews(owner, repo, pull_number)
- get_commit_statuses(owner, repo, ref)
- get_check_runs(owner, repo, ref)
- list_labels(owner, repo)
- create_label(owner, repo, name, color, description="")
- add_labels_to_issue(owner, repo, issue_number, labels)
""".strip()

_SYSTEM = f"""You are a GitHub PR analysis planner.

Given a user goal and a target repo (owner/repo), output a JSON object with a
single key "calls" whose value is an array of tool calls needed to accomplish
the goal. Each tool call must be:
  {{"tool": "<tool_name>", "params": {{"<param>": "<value>"}}}}

Rules:
- owner and repo are always provided by the system — do NOT include them in params.
- Only use tools from this list:
{_TOOLS_REFERENCE}
- Respond with ONLY a valid JSON object of the form {{"calls": [...]}}.
"""

_RETRIES = 3
_RETRY_WAIT = 65  # seconds — free tier resets per minute


def decompose(goal: str, owner: str, repo: str) -> list[dict]:
    user_prompt = f"Goal: {goal}\nRepo: {owner}/{repo}"
    for attempt in range(_RETRIES):
        try:
            response = _client.chat.completions.create(
                model=_MODEL,
                messages=[
                    {"role": "system", "content": _SYSTEM},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            payload = json.loads(response.choices[0].message.content)
            return payload.get("calls", [])
        except RateLimitError:
            if attempt < _RETRIES - 1:
                time.sleep(_RETRY_WAIT)
            else:
                raise
