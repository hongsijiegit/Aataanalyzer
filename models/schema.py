"""
数据库表结构定义
"""

# ============================================================
# 1. 上传文件记录
# ============================================================
CREATE_UPLOADED_FILES = """
CREATE TABLE IF NOT EXISTS uploaded_files (
    id              TEXT PRIMARY KEY,
    original_name   TEXT NOT NULL,
    stored_path     TEXT NOT NULL,
    file_type       TEXT NOT NULL,
    file_size       INTEGER NOT NULL,
    page_count      INTEGER,
    sheet_count     INTEGER,
    status          TEXT DEFAULT 'uploaded',
    error_message   TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at      TIMESTAMP
);
"""

# ============================================================
# 2. 导入的数据集
# ============================================================
CREATE_IMPORTED_DATASETS = """
CREATE TABLE IF NOT EXISTS imported_datasets (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id         TEXT NOT NULL,
    table_name      TEXT NOT NULL UNIQUE,
    sheet_name      TEXT,
    display_name    TEXT NOT NULL,
    row_count       INTEGER,
    col_count       INTEGER,
    columns_info    TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (file_id) REFERENCES uploaded_files(id) ON DELETE CASCADE
);
"""

# ============================================================
# 3. 处理任务记录
# ============================================================
CREATE_PROCESSING_TASKS = """
CREATE TABLE IF NOT EXISTS processing_tasks (
    id              TEXT PRIMARY KEY,
    file_id         TEXT NOT NULL,
    task_type       TEXT NOT NULL,
    input_path      TEXT NOT NULL,
    output_path     TEXT,
    status          TEXT DEFAULT 'pending',
    progress        REAL DEFAULT 0.0,
    result_summary  TEXT,
    error_message   TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at    TIMESTAMP,
    FOREIGN KEY (file_id) REFERENCES uploaded_files(id) ON DELETE CASCADE
);
"""

# ============================================================
# 4. 提取的表格记录
# ============================================================
CREATE_EXTRACTED_TABLES = """
CREATE TABLE IF NOT EXISTS extracted_tables (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL,
    table_index     INTEGER NOT NULL,
    page_number     INTEGER,
    table_name      TEXT,
    output_xlsx     TEXT,
    row_count       INTEGER,
    col_count       INTEGER,
    preview_json    TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES processing_tasks(id) ON DELETE CASCADE
);
"""

# ============================================================
# 5. 提取的图表数据
# ============================================================
CREATE_EXTRACTED_CHART_DATA = """
CREATE TABLE IF NOT EXISTS extracted_chart_data (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL,
    chart_index     INTEGER NOT NULL,
    page_number     INTEGER,
    chart_type      TEXT,
    extraction_method TEXT,
    confidence      REAL,
    output_xlsx     TEXT,
    preview_json    TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES processing_tasks(id) ON DELETE CASCADE
);
"""

# ============================================================
# 6. 统计分析记录
# ============================================================
CREATE_ANALYSIS_SESSIONS = """
CREATE TABLE IF NOT EXISTS analysis_sessions (
    id              TEXT PRIMARY KEY,
    dataset_id      INTEGER NOT NULL,
    analysis_type   TEXT NOT NULL,
    config_json     TEXT NOT NULL,
    result_json     TEXT,
    chart_paths     TEXT,
    status          TEXT DEFAULT 'pending',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dataset_id) REFERENCES imported_datasets(id) ON DELETE CASCADE
);
"""

# ============================================================
# 7. 用户偏好设置
# ============================================================
CREATE_USER_PREFERENCES = """
CREATE TABLE IF NOT EXISTS user_preferences (
    key             TEXT PRIMARY KEY,
    value           TEXT NOT NULL,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

# ---- 默认偏好设置 ----
DEFAULT_PREFERENCES = [
    ("export_format", "xlsx"),
    ("chart_color_scheme", "default"),
    ("auto_cleanup_hours", "24"),
    ("language", "zh"),
]

INSERT_PREFERENCE = """
INSERT OR IGNORE INTO user_preferences (key, value)
VALUES (?, ?);
"""

# 所有建表语句（按依赖顺序）
ALL_TABLES_SQL = [
    CREATE_UPLOADED_FILES,
    CREATE_IMPORTED_DATASETS,
    CREATE_PROCESSING_TASKS,
    CREATE_EXTRACTED_TABLES,
    CREATE_EXTRACTED_CHART_DATA,
    CREATE_ANALYSIS_SESSIONS,
    CREATE_USER_PREFERENCES,
]
