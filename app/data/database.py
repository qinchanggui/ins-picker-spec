"""SQLite 数据库连接管理"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.config import settings


def get_db_path() -> str:
    """获取数据库路径，自动创建 data 目录"""
    db_path = Path(settings.db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return str(db_path)


@contextmanager
def get_connection():
    """获取数据库连接的上下文管理器"""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    try:
        yield conn
    finally:
        conn.close()


def execute_query(sql: str, params: tuple | None = None) -> list[dict]:
    """执行查询，返回字典列表"""
    with get_connection() as conn:
        cursor = conn.execute(sql, params or ())
        return [dict(row) for row in cursor.fetchall()]


def execute_one(sql: str, params: tuple | None = None) -> dict | None:
    """执行查询，返回单条记录"""
    with get_connection() as conn:
        cursor = conn.execute(sql, params or ())
        row = cursor.fetchone()
        return dict(row) if row else None


def init_db_from_source(source_db_path: str):
    """从源数据库导入数据到新数据库"""
    db_path = Path(get_db_path())
    if db_path.exists():
        return

    # 导出源数据库为 SQL 并导入
    import subprocess
    sql_dump = subprocess.check_output(
        ["sqlite3", source_db_path, ".dump"],
        text=True
    )
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(sql_dump)
