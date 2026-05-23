-- config/schema.sql
-- SQLite schema for JARVIS
-- Applied with CREATE TABLE IF NOT EXISTS on every startup

-- ─────────────────────────────────────────────────────────────────────────────
-- FILE INDEX: Stores metadata for all indexed files
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS file_index (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    path            TEXT UNIQUE NOT NULL,
    filename        TEXT NOT NULL,
    extension       TEXT,
    size_bytes      INTEGER,
    modified_at     TEXT,
    content_preview TEXT,
    indexed_at      TEXT DEFAULT (datetime('now'))
);

-- ─────────────────────────────────────────────────────────────────────────────
-- EMBEDDINGS: Stores semantic embeddings for each file
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS embeddings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id     INTEGER NOT NULL REFERENCES file_index(id) ON DELETE CASCADE,
    embedding   BLOB NOT NULL,
    model_name  TEXT DEFAULT 'all-MiniLM-L6-v2',
    embedded_at TEXT DEFAULT (datetime('now')),
    UNIQUE(file_id)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- COMMAND LOG: Every command JARVIS receives
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS command_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    transcript      TEXT NOT NULL,
    tool_name       TEXT,
    parameters      TEXT,
    success         INTEGER,
    result          TEXT,
    error           TEXT,
    routing_method  TEXT,
    execution_time_ms INTEGER,
    logged_at       TEXT DEFAULT (datetime('now'))
);

-- ─────────────────────────────────────────────────────────────────────────────
-- SCHEDULED WORKFLOWS: For Phase 5 time-based automation
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS scheduled_workflows (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT UNIQUE NOT NULL,
    description     TEXT,
    schedule_cron   TEXT NOT NULL,
    workflow_name   TEXT NOT NULL,
    enabled         INTEGER DEFAULT 1,
    last_run_at     TEXT,
    next_run_at     TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

-- ─────────────────────────────────────────────────────────────────────────────
-- SESSION MEMORY: Persisted session context (Phase 5+)
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS session_memory (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      TEXT NOT NULL,
    transcript      TEXT,
    tool_name       TEXT,
    result_summary  TEXT,
    timestamp       TEXT DEFAULT (datetime('now'))
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_file_index_extension ON file_index(extension);
CREATE INDEX IF NOT EXISTS idx_file_index_modified ON file_index(modified_at);
CREATE INDEX IF NOT EXISTS idx_command_log_tool ON command_log(tool_name);
CREATE INDEX IF NOT EXISTS idx_command_log_date ON command_log(logged_at);
CREATE INDEX IF NOT EXISTS idx_embeddings_file_id ON embeddings(file_id);
