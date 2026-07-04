import os
import httpx
from dotenv import load_dotenv

load_dotenv()

GITHUB_API = "https://api.github.com"
_TOKEN = os.getenv("GITHUB_TOKEN")

if not _TOKEN:
    raise EnvironmentError("GITHUB_TOKEN is not set. Add it to your .env file.")

_HEADERS = {
    "Authorization": f"Bearer {_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


def _get(path: str, params: dict = None) -> dict | list:
    url = f"{GITHUB_API}{path}"
    response = httpx.get(url, headers=_HEADERS, params=params)
    response.raise_for_status()
    return response.json()


def _post(path: str, body: dict) -> dict:
    url = f"{GITHUB_API}{path}"
    response = httpx.post(url, headers=_HEADERS, json=body)
    response.raise_for_status()
    return response.json()


# --- Pull Requests ---

def list_pull_requests(owner: str, repo: str, state: str = "open", per_page: int = 30) -> list:
    """GET /repos/:owner/:repo/pulls"""
    return _get(f"/repos/{owner}/{repo}/pulls", params={"state": state, "per_page": per_page})


def get_pull_request(owner: str, repo: str, pull_number: int) -> dict:
    """GET /repos/:owner/:repo/pulls/:pull_number"""
    return _get(f"/repos/{owner}/{repo}/pulls/{pull_number}")


def get_pull_request_reviews(owner: str, repo: str, pull_number: int) -> list:
    """GET /repos/:owner/:repo/pulls/:pull_number/reviews"""
    return _get(f"/repos/{owner}/{repo}/pulls/{pull_number}/reviews")


# --- Statuses & Check Runs ---

def get_commit_statuses(owner: str, repo: str, ref: str) -> dict:
    """GET /repos/:owner/:repo/statuses/:ref — combined status for a commit SHA or branch."""
    return _get(f"/repos/{owner}/{repo}/commits/{ref}/status")


def get_check_runs(owner: str, repo: str, ref: str) -> dict:
    """GET /repos/:owner/:repo/commits/:ref/check-runs — CI check runs for a commit."""
    return _get(f"/repos/{owner}/{repo}/commits/{ref}/check-runs")


# --- Labels ---

def list_labels(owner: str, repo: str) -> list:
    """GET /repos/:owner/:repo/labels"""
    return _get(f"/repos/{owner}/{repo}/labels")


def create_label(owner: str, repo: str, name: str, color: str, description: str = "") -> dict:
    """POST /repos/:owner/:repo/labels — color must be a hex string without '#', e.g. 'e11d48'."""
    return _post(f"/repos/{owner}/{repo}/labels", {"name": name, "color": color, "description": description})


def add_labels_to_issue(owner: str, repo: str, issue_number: int, labels: list[str]) -> list:
    """POST /repos/:owner/:repo/issues/:issue_number/labels — PRs are issues in GitHub's API."""
    return _post(f"/repos/{owner}/{repo}/issues/{issue_number}/labels", {"labels": labels})
