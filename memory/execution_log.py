import json
from memory.db import get_connection


def log_execution(goal: str, tools_used: list[str], result: str):
    conn = get_connection()
    conn.execute(
        "INSERT INTO execution_log (goal, tools_used, result) VALUES (?, ?, ?)",
        (goal, json.dumps(tools_used), result),
    )
    conn.commit()
    conn.close()


def get_recent_logs(limit: int = 10) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM execution_log ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
