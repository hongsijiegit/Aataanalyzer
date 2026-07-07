"""
数据库连接与初始化模块
"""
import sqlite3
import os
from config import DB_PATH, USER_DATA_DIR


def get_connection() -> sqlite3.Connection:
    """获取数据库连接"""
    os.makedirs(USER_DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_database():
    """初始化数据库：创建所有表"""
    from models.schema import ALL_TABLES_SQL
    conn = get_connection()
    try:
        cursor = conn.cursor()
        for sql in ALL_TABLES_SQL:
            cursor.execute(sql)
        conn.commit()
        print(f"[DB] 数据库初始化完成: {DB_PATH}")
    finally:
        conn.close()


def get_dict_cursor(conn):
    """返回字典式游标（row_factory 已在连接级别设置）"""
    return conn.cursor()
