"""Projection layer: trim verbose GitHub API responses to only the fields
the synthesizer LLM needs. Keeps prompt tokens (and Gemini quota) low."""

_BODY_LIMIT = 400  # chars — truncate long PR/review bodies


def _truncate(text: str | None, limit: int = _BODY_LIMIT) -> str | None:
    if not text:
        return text
    return text if len(text) <= limit else text[:limit] + "…"


def _slim_pr(pr: dict) -> dict:
    return {
        "number": pr.get("number"),
        "title": pr.get("title"),
        "state": pr.get("state"),
        "draft": pr.get("draft"),
        "author": (pr.get("user") or {}).get("login"),
        "labels": [l.get("name") for l in pr.get("labels", [])],
        "requested_reviewers": [r.get("login") for r in pr.get("requested_reviewers", [])],
        "head_sha": (pr.get("head") or {}).get("sha"),
        "base_ref": (pr.get("base") or {}).get("ref"),
        "url": pr.get("html_url"),
        "created_at": pr.get("created_at"),
        "updated_at": pr.get("updated_at"),
    }


def _slim_pr_detail(pr: dict) -> dict:
    base = _slim_pr(pr)
    base.update({
        "mergeable": pr.get("mergeable"),
        "mergeable_state": pr.get("mergeable_state"),
        "additions": pr.get("additions"),
        "deletions": pr.get("deletions"),
        "changed_files": pr.get("changed_files"),
        "comments": pr.get("comments"),
        "review_comments": pr.get("review_comments"),
        "body": _truncate(pr.get("body")),
    })
    return base


def _slim_review(review: dict) -> dict:
    return {
        "reviewer": (review.get("user") or {}).get("login"),
        "state": review.get("state"),
        "submitted_at": review.get("submitted_at"),
        "body": _truncate(review.get("body")),
    }


def _slim_combined_status(status: dict) -> dict:
    return {
        "state": status.get("state"),
        "total_count": status.get("total_count"),
        "statuses": [
            {
                "context": s.get("context"),
                "state": s.get("state"),
                "description": s.get("description"),
            }
            for s in status.get("statuses", [])
        ],
    }


def _slim_check_runs(payload: dict) -> dict:
    return {
        "total_count": payload.get("total_count"),
        "check_runs": [
            {
                "name": r.get("name"),
                "status": r.get("status"),
                "conclusion": r.get("conclusion"),
                "url": r.get("html_url"),
            }
            for r in payload.get("check_runs", [])
        ],
    }


def _slim_label(label: dict) -> dict:
    return {
        "name": label.get("name"),
        "color": label.get("color"),
        "description": label.get("description"),
    }


_PROJECTORS = {
    "list_pull_requests":       lambda data: [_slim_pr(pr) for pr in data],
    "get_pull_request":         _slim_pr_detail,
    "get_pull_request_reviews": lambda data: [_slim_review(r) for r in data],
    "get_commit_statuses":      _slim_combined_status,
    "get_check_runs":           _slim_check_runs,
    "list_labels":              lambda data: [_slim_label(l) for l in data],
    "create_label":             _slim_label,
    "add_labels_to_issue":      lambda data: [_slim_label(l) for l in data],
}


def project(tool_name: str, data):
    """Slim a tool's raw response down to fields the synthesizer needs.

    Falls through unchanged if no projector is registered — safe default
    so adding a new tool doesn't silently drop data."""
    projector = _PROJECTORS.get(tool_name)
    return projector(data) if projector else data
