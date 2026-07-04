from memory.db import get_connection


def record_tool_use(tool_name: str, success: bool):
    success_inc = 1 if success else 0
    failure_inc = 0 if success else 1
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO capability_registry (tool_name, success_count, failure_count, last_used)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(tool_name) DO UPDATE SET
            success_count = success_count + ?,
            failure_count = failure_count + ?,
            last_used     = CURRENT_TIMESTAMP
        """,
        (tool_name, success_inc, failure_inc, success_inc, failure_inc),
    )
    conn.commit()
    conn.close()


def get_registry() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM capability_registry ORDER BY tool_name"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
