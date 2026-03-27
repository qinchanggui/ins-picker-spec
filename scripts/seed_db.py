"""数据库初始化脚本 — 从源数据库导入华泰49个产品数据"""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

# 项目根目录
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "ins_picker.db"
SOURCE_DB = Path(os.environ.get("INS_SOURCE_DB", "/root/projects/ins-picker/data/ins_picker.db"))


def seed(source_db: str | None = None):
    src = Path(source_db) if source_db else SOURCE_DB
    if not src.exists():
        print(f"源数据库不存在: {src}")
        sys.exit(1)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    # 导出源数据库 SQL 并导入新库
    sql_dump = subprocess.check_output(["sqlite3", str(src), ".dump"], text=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.executescript(sql_dump)
    conn.close()

    # 验证
    conn = sqlite3.connect(str(DB_PATH))
    count = conn.execute("SELECT COUNT(*) FROM insurance_products").fetchone()[0]
    conn.close()
    print(f"数据库初始化完成: {count} 个产品")


if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else None)
