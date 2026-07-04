# Architecture

## Overview

The agent follows a Plan -> Execute -> Synthesize loop driven by Gemini 2.0 Flash.

```
User goal
    |
    v
agent/decomposer.py  ---- Gemini 2.0 Flash (JSON mode)
    |                     Parses goal into ordered list of tool calls
    v
agent/core.py        ---- Executes each tool call in sequence
    |                     Logs success/failure to SQLite
    v
tools/github.py      ---- Thin httpx wrappers over GitHub REST API
    |
    v
agent/synthesizer.py ---- Gemini 2.0 Flash (text mode)
    |                     Formats raw results into markdown
    v
Streamlit UI / CLI
```

## Components

### tools/github.py
Stateless HTTP client. Each function maps 1:1 to a GitHub REST endpoint. No business logic -- just request, raise on error, return JSON. Uses `httpx` with a Bearer token from `GITHUB_TOKEN`.

### agent/decomposer.py
Sends the user's natural language goal to Gemini with a system prompt listing the available tools. Gemini returns a JSON array of `{"tool": ..., "params": ...}` objects. Uses `response_mime_type="application/json"` to guarantee structured output.

### agent/core.py
The orchestration layer. Calls the decomposer, iterates over the planned tool calls, dispatches to `tools/github.py`, records each tool use in the capability registry, then calls the synthesizer. Logs the full run to SQLite.

### agent/synthesizer.py
Takes the raw list of tool results and asks Gemini to produce a readable markdown summary that directly answers the original goal.

### memory/db.py
SQLite connection factory and schema initialization. Two tables:
- `execution_log` -- full history of every agent run
- `capability_registry` -- per-tool success/failure counts

### memory/execution_log.py / capability_registry.py
Simple read/write helpers over the two SQLite tables.

### app.py
Streamlit UI. Sidebar accepts owner/repo and exposes memory panels. Main area accepts the goal and displays the synthesized result.

### main.py
Argparse CLI for non-interactive use: `python main.py <owner> <repo> "<goal>"`.

## Data Flow: Write Path

Every `core.run()` call:
1. Inserts a row into `execution_log` (goal, tools used, synthesized output)
2. Upserts into `capability_registry` (increments success or failure count per tool)

## Error Handling

- **Tool layer (`tools/github.py`):** `httpx.raise_for_status()` -- 4xx/5xx raise `HTTPStatusError`
- **Core layer (`agent/core.py`):** wraps each tool call in try/except, records failure, includes error in results passed to synthesizer
- **Synthesizer:** instructed to acknowledge errors but focus on what succeeded
- **UI layer:** wraps `core.run()` in try/except and displays `st.error()` on failure
