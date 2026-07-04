# Demo Guide

This guide walks through demonstrating the GitHub PR Intelligence Agent end to end.

## Prerequisites

- `.env` filled in with `GITHUB_TOKEN` and `GEMINI_API_KEY`
- Dependencies installed: `pip install -r requirements.txt`
- A public GitHub repo to query (examples below use `torvalds/linux` but any repo with open PRs works)

## Scenario 1: List open PRs with review status

**Goal:** "Show all open PRs and flag any that have no reviews yet"

What happens internally:
1. Decomposer asks Gemini to plan -> returns `list_pull_requests`, then `get_pull_request_reviews` for each PR
2. Core executes each call, logs results
3. Synthesizer produces a table of PRs with review status

**UI steps:**
1. Run `streamlit run app.py`
2. Enter owner: `torvalds`, repo: `linux`
3. Paste the goal above
4. Click Run Agent
5. Observe the markdown table in the main area

## Scenario 2: Check CI status on open PRs

**Goal:** "Which open PRs have failing CI checks?"

What happens internally:
1. Decomposer plans `list_pull_requests` + `get_check_runs` per PR head SHA
2. Synthesizer flags PRs where any check run has `conclusion: failure`

## Scenario 3: Label management

**Goal:** "List all labels in this repo"

What happens internally:
1. Decomposer plans a single `list_labels` call
2. Synthesizer lists them with colors and descriptions

**Goal:** "Create a label called 'needs-review' with color ff0000"

What happens internally:
1. Decomposer plans `create_label` with name and color params
2. Core executes the POST, records success
3. Synthesizer confirms creation

## Scenario 4: Memory panels

After running a few queries:
1. Click "Execution History" in the sidebar
2. Each prior run shows as an expandable card with the goal and synthesized output
3. Click "Capability Registry" to see which tools were used and their success rates

## CLI Demo

```bash
# Quick check of open PRs
python main.py facebook react "Show all open PRs"

# CI status check
python main.py vercel next.js "Which open PRs have failing checks?"
```

## What to highlight in an interview

- The decomposer uses Gemini's JSON response mode (`response_mime_type="application/json"`) to guarantee structured output rather than parsing free text
- The tool layer is completely stateless -- every function is a pure HTTP call that raises on error
- The capability registry persists across sessions in SQLite, giving the agent a primitive form of self-knowledge about which tools succeed or fail for a given repo
- The agent degrades gracefully: if one tool call fails, the error is included in the synthesis prompt and Gemini reports it without crashing the whole run
