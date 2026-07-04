from typing import Iterator
import tools.github as gh
from tools.projections import project
from agent.decomposer import decompose
from agent.synthesizer import synthesize_stream
from memory.db import init_db
from memory.execution_log import log_execution
from memory.capability_registry import record_tool_use

_TOOL_MAP = {
    "list_pull_requests":     gh.list_pull_requests,
    "get_pull_request":       gh.get_pull_request,
    "get_pull_request_reviews": gh.get_pull_request_reviews,
    "get_commit_statuses":    gh.get_commit_statuses,
    "get_check_runs":         gh.get_check_runs,
    "list_labels":            gh.list_labels,
    "create_label":           gh.create_label,
    "add_labels_to_issue":    gh.add_labels_to_issue,
}


def run(goal: str, owner: str, repo: str) -> Iterator[tuple[str, object]]:
    """Generator that yields (event_type, payload) tuples as the agent executes.

    Event types:
      ("plan",          list[dict])     # decomposed tool calls
      ("tool_start",    {"index", "tool", "params"})
      ("tool_done",     {"index", "tool", "success", "error"})
      ("summary_start", None)
      ("summary_chunk", str)            # streaming markdown chunk
      ("done",          str)            # full final markdown
    """
    init_db()

    tool_calls = decompose(goal, owner, repo)
    yield ("plan", tool_calls)

    results = []
    tools_used = []

    for index, call in enumerate(tool_calls):
        tool_name = call.get("tool")
        params = call.get("params", {})
        fn = _TOOL_MAP.get(tool_name)

        yield ("tool_start", {"index": index, "tool": tool_name, "params": params})

        if fn is None:
            err = f"Unknown tool: {tool_name}"
            results.append({"tool": tool_name, "error": err})
            record_tool_use(tool_name, success=False)
            yield ("tool_done", {"index": index, "tool": tool_name, "success": False, "error": err})
            continue

        try:
            data = fn(owner=owner, repo=repo, **params)
            results.append({"tool": tool_name, "result": project(tool_name, data)})
            record_tool_use(tool_name, success=True)
            tools_used.append(tool_name)
            yield ("tool_done", {"index": index, "tool": tool_name, "success": True, "error": None})
        except Exception as exc:
            results.append({"tool": tool_name, "error": str(exc)})
            record_tool_use(tool_name, success=False)
            yield ("tool_done", {"index": index, "tool": tool_name, "success": False, "error": str(exc)})

    yield ("summary_start", None)
    full_output = ""
    for chunk in synthesize_stream(goal, results):
        full_output += chunk
        yield ("summary_chunk", chunk)

    log_execution(goal, tools_used, full_output)
    yield ("done", full_output)


def run_to_string(goal: str, owner: str, repo: str) -> str:
    """Non-streaming convenience wrapper for the CLI."""
    final = ""
    for event, payload in run(goal=goal, owner=owner, repo=repo):
        if event == "done":
            final = payload
    return final
