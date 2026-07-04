import streamlit as st
from agent.core import run
from memory.db import init_db
from memory.execution_log import get_recent_logs
from memory.capability_registry import get_registry
from tools.url_parser import parse_github_url

init_db()

st.set_page_config(
    page_title="GitHub PR Intelligence Agent",
    layout="wide",
)

# --- Lightweight styling ---
st.markdown(
    """
    <style>
      .app-title { font-size: 2.1rem; font-weight: 700; margin-bottom: 0.1rem; }
      .app-subtitle { color: #9aa0a6; margin-bottom: 1.25rem; font-size: 0.95rem; }
      .step-row { font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
                  padding: 4px 0; font-size: 0.92rem; }
      .params-pill { color: #9aa0a6; font-size: 0.8rem; margin-left: 6px; }
      .status-pending { color: #9aa0a6; }
      .status-running { color: #fbbc04; }
      .status-done    { color: #34a853; }
      .status-error   { color: #ea4335; }
      div[data-testid="stExpander"] details summary p { font-size: 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="app-title">GitHub PR Intelligence Agent</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="app-subtitle">Ask any question about a repo\'s pull requests in plain English. '
    "The agent plans, executes against the GitHub API, and synthesizes a markdown answer.</div>",
    unsafe_allow_html=True,
)

# --- Preset prompts ---
PRESETS = [
    ("List open PRs", "List all open pull requests with their authors and labels."),
    ("Failing CI", "Show me open PRs whose CI checks are failing. Include PR number, title, and which checks failed."),
    ("Needs review", "Find open PRs that have no reviews yet. Include the author and when they were opened."),
    ("Ready to merge", "Which open PRs are approved and have passing CI? List oldest first."),
    ("Repo labels", "List every label in this repo with its color."),
]


# --- Sidebar ---
with st.sidebar:
    st.subheader("Repository")
    repo_input = st.text_input(
        "GitHub URL or owner/repo",
        placeholder="torvalds/linux",
        key="repo_raw",
    )
    owner, repo = parse_github_url(repo_input)
    if repo_input and not (owner and repo):
        st.error("Can't parse — try `owner/repo` or a github.com URL.")
    elif owner and repo:
        st.success(f"`{owner}/{repo}`")

    st.divider()

    tab_history, tab_registry = st.tabs(["History", "Tools"])

    with tab_history:
        logs = get_recent_logs(limit=10)
        if not logs:
            st.caption("No runs yet.")
        for log in logs:
            label = log["goal"][:48] + ("..." if len(log["goal"]) > 48 else "")
            with st.expander(label):
                st.markdown(log["result"])
                st.caption(f"Run at: {log['created_at']}")

    with tab_registry:
        registry = get_registry()
        if not registry:
            st.caption("No tool usage recorded yet.")
        else:
            st.dataframe(
                [
                    {
                        "Tool": r["tool_name"],
                        "Successes": r["success_count"],
                        "Failures": r["failure_count"],
                        "Last used": (r["last_used"] or "")[:19],
                    }
                    for r in registry
                ],
                use_container_width=True,
                hide_index=True,
            )


# --- Main: goal input + presets ---
st.subheader("Ask the Agent")

def _apply_preset(prompt: str) -> None:
    st.session_state.goal_textarea = prompt


goal = st.text_area(
    "What do you want to know about this repo's PRs?",
    placeholder='e.g. "Show all open PRs and flag any without reviews"',
    height=100,
    key="goal_textarea",
)

st.caption("Quick starts")
preset_cols = st.columns(len(PRESETS))
for col, (label, prompt) in zip(preset_cols, PRESETS):
    with col:
        st.button(
            label,
            use_container_width=True,
            key=f"preset_{label}",
            on_click=_apply_preset,
            args=(prompt,),
        )

can_run = bool(owner and repo and goal.strip())
run_clicked = st.button("Run Agent", disabled=not can_run, type="primary")

if not can_run and goal.strip() and not (owner and repo):
    st.warning("Add a repo in the sidebar first.")


# --- Execution: consume events from the agent generator ---
_STATUS_LABEL = {
    "pending": ("[ ]", "status-pending"),
    "running": ("[~]", "status-running"),
    "done":    ("[ok]", "status-done"),
    "error":   ("[!]",  "status-error"),
}


def render_step_line(call: dict, status: str, error: str | None = None) -> str:
    glyph, cls = _STATUS_LABEL[status]
    tool = call.get("tool") or "?"
    params = call.get("params") or {}
    params_str = ", ".join(f"{k}={v!r}" for k, v in params.items())
    pill = f' <span class="params-pill">{params_str}</span>' if params_str else ""
    line = f'<div class="step-row"><span class="{cls}">{glyph}</span> <code>{tool}</code>{pill}'
    if error:
        line += f' <span class="status-error">— {error}</span>'
    line += "</div>"
    return line


if run_clicked:
    plan_box = st.container()
    steps_box = st.container()
    summary_box = st.container()

    plan_data: list[dict] = []
    step_placeholders: dict[int, st.delta_generator.DeltaGenerator] = {}
    summary_placeholder = None
    summary_text = ""

    try:
        for event, payload in run(goal=goal, owner=owner, repo=repo):

            if event == "plan":
                plan_data = payload
                with plan_box:
                    st.markdown("### Agent's plan")
                    st.caption(
                        f"{len(plan_data)} step{'s' if len(plan_data) != 1 else ''} "
                        "decomposed from your goal"
                    )
                with steps_box:
                    st.markdown("### Execution")
                    for i, call in enumerate(plan_data):
                        step_placeholders[i] = st.empty()
                        step_placeholders[i].markdown(
                            render_step_line(call, "pending"),
                            unsafe_allow_html=True,
                        )

            elif event == "tool_start":
                i = payload["index"]
                step_placeholders[i].markdown(
                    render_step_line(plan_data[i], "running"),
                    unsafe_allow_html=True,
                )

            elif event == "tool_done":
                i = payload["index"]
                status = "done" if payload["success"] else "error"
                step_placeholders[i].markdown(
                    render_step_line(plan_data[i], status, payload.get("error")),
                    unsafe_allow_html=True,
                )

            elif event == "summary_start":
                with summary_box:
                    st.markdown("### Answer")
                    summary_placeholder = st.empty()

            elif event == "summary_chunk":
                summary_text += payload
                if summary_placeholder is not None:
                    summary_placeholder.markdown(summary_text)

            elif event == "done":
                pass

    except Exception as exc:
        st.error(f"Agent error: {exc}")
