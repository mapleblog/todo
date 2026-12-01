"""数据库层：只负责读写 SQLite 数据库文件 todo.db。"""

import sqlite3
from pathlib import Path

# 项目根目录：db.py 所在的文件夹
BASE_DIR = Path(__file__).resolve().parent

# 数据库文件的位置。阶段 5 会改成从 .env 读取文件名
DB_FILE = "todo.db"
DB_PATH = BASE_DIR / DB_FILE


def get_connection() -> sqlite3.Connection:
    """打开一个数据库连接。文件不存在时，sqlite3 会自动新建。"""
    conn = sqlite3.connect(DB_PATH)
    # 让查询结果可以用列名取值，例如 row["title"]
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """建表。表已存在时什么也不做，所以每次启动都可以安全执行。"""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                title      TEXT    NOT NULL,
                done       INTEGER NOT NULL DEFAULT 0,
                created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
            )
            """
        )
    conn.close()


def row_to_dict(row: sqlite3.Row) -> dict:
    """把数据库的一行转成字典。done 在数据库里存 0/1，这里转成 False/True。"""
    return {
        "id": row["id"],
        "title": row["title"],
        "done": bool(row["done"]),
        "created_at": row["created_at"],
    }


def list_todos() -> list[dict]:
    """查出全部待办，新建的排在前面。"""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, title, done, created_at FROM todos ORDER BY id DESC"
        ).fetchall()
    conn.close()
    return [row_to_dict(row) for row in rows]


def get_todo(todo_id: int) -> dict | None:
    """按 id 查一条待办。找不到时返回 None。"""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, title, done, created_at FROM todos WHERE id = ?",
            (todo_id,),
        ).fetchone()
    conn.close()
    return row_to_dict(row) if row else None


def create_todo(title: str) -> dict:
    """新增一条待办，返回新增后的完整数据。"""
    with get_connection() as conn:
        # ? 是占位符：值由 sqlite3 安全地填进去，防止 SQL 注入
        cursor = conn.execute("INSERT INTO todos (title) VALUES (?)", (title,))
        new_id = cursor.lastrowid
    conn.close()
    return get_todo(new_id)


def set_done(todo_id: int, done: bool) -> dict | None:
    """标记完成或取消完成。找不到这条待办时返回 None。"""
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE todos SET done = ? WHERE id = ?",
            (int(done), todo_id),
        )
        changed = cursor.rowcount
    conn.close()
    if changed == 0:
        return None
    return get_todo(todo_id)


def delete_todo(todo_id: int) -> bool:
    """删除一条待办。删到了返回 True，没找到返回 False。"""
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
        deleted = cursor.rowcount
    conn.close()
    return deleted > 0