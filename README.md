# GitHub PR Intelligence Agent

A natural language agent that analyzes GitHub pull requests using Gemini 2.0 Flash. Ask questions about a repo's PRs in plain English; the agent plans the right API calls, executes them, and returns a synthesized markdown summary.

## Features

- Natural language goal input ("Show all open PRs with failing CI")
- Gemini 2.0 Flash decomposes goals into GitHub API calls
- Executes calls against: PR list, PR detail, reviews, CI statuses, check runs, labels
- Synthesizes raw results into readable markdown
- Streamlit web UI + CLI
- SQLite memory: execution history and per-tool success rates

## Setup

```bash
cd github-pr-agent
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env and fill in GITHUB_TOKEN and GEMINI_API_KEY
```

### Getting API keys

- **GITHUB_TOKEN**: Settings > Developer settings > Personal access tokens > Fine-grained tokens. Needs `repo` read access.
- **GEMINI_API_KEY**: https://aistudio.google.com/app/apikey

## Running

### Streamlit UI

```bash
streamlit run app.py
```

Open http://localhost:8501, enter owner/repo in the sidebar, type a goal, click Run Agent.

### CLI

```bash
python main.py <owner> <repo> "<goal>"

# Example
python main.py torvalds linux "Show all open PRs and flag any without reviews"
```

## Example Goals

- "List all open PRs and show which ones have failing CI checks"
- "Which PRs have been approved and are ready to merge?"
- "Show me PRs that have no reviews yet"
- "What labels exist in this repo?"
- "Add a 'needs-review' label to PR #42"

## Project Structure

```
github-pr-agent/
  agent/
    core.py          # Orchestration loop
    decomposer.py    # Gemini: goal -> tool calls
    synthesizer.py   # Gemini: raw results -> markdown
  memory/
    db.py            # SQLite connection + schema
    execution_log.py # Run history
    capability_registry.py  # Tool success tracking
  tools/
    github.py        # GitHub REST API wrappers
  app.py             # Streamlit UI
  main.py            # CLI entry point
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for a detailed breakdown.
