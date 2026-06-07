import sqlite3
import os
from contextlib import contextmanager

DB_DIR = os.path.join(os.path.dirname(__file__), "data")
DB_PATH = os.path.join(DB_DIR, "agenthub.db")


def _ensure_dir():
    os.makedirs(DB_DIR, exist_ok=True)


@contextmanager
def get_conn():
    _ensure_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS agents (
            id              TEXT PRIMARY KEY,
            name            TEXT NOT NULL,
            description     TEXT,
            department      TEXT NOT NULL,
            owner           TEXT NOT NULL,
            tech_stack      TEXT NOT NULL,
            agent_type      TEXT NOT NULL,
            model_used      TEXT,
            risk_level      TEXT NOT NULL,
            status          TEXT NOT NULL DEFAULT 'draft',
            rejection_reason TEXT,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS security_reports (
            id              TEXT PRIMARY KEY,
            agent_id        TEXT NOT NULL,
            check_time      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_cases     INTEGER,
            passed_cases    INTEGER,
            pass_rate       REAL,
            details         TEXT,
            result          TEXT,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id        TEXT NOT NULL,
            date            DATE NOT NULL,
            call_count      INTEGER DEFAULT 0,
            success_count   INTEGER DEFAULT 0,
            error_count     INTEGER DEFAULT 0,
            avg_response_ms REAL DEFAULT 0,
            token_usage     INTEGER DEFAULT 0,
            satisfaction    REAL DEFAULT 0,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id        TEXT NOT NULL,
            action          TEXT NOT NULL,
            operator        TEXT,
            detail          TEXT,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        );
        """)


# ── Agent CRUD ──

def insert_agent(agent: dict):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO agents
               (id, name, description, department, owner, tech_stack,
                agent_type, model_used, risk_level, status)
               VALUES (:id, :name, :description, :department, :owner,
                       :tech_stack, :agent_type, :model_used, :risk_level, :status)""",
            agent,
        )


def get_all_agents() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM agents ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_agents_by_status(status: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM agents WHERE status = ? ORDER BY updated_at DESC", (status,)
        ).fetchall()
        return [dict(r) for r in rows]


def update_agent_status(agent_id: str, status: str, rejection_reason: str = None):
    with get_conn() as conn:
        conn.execute(
            """UPDATE agents
               SET status = ?, rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (status, rejection_reason, agent_id),
        )


# ── Security Reports ──

def insert_security_report(report: dict):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO security_reports
               (id, agent_id, total_cases, passed_cases, pass_rate, details, result)
               VALUES (:id, :agent_id, :total_cases, :passed_cases, :pass_rate, :details, :result)""",
            report,
        )


def get_security_report(agent_id: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM security_reports WHERE agent_id = ? ORDER BY check_time DESC LIMIT 1",
            (agent_id,),
        ).fetchone()
        return dict(row) if row else None


# ── Metrics ──

def insert_metrics(records: list[dict]):
    with get_conn() as conn:
        conn.executemany(
            """INSERT INTO metrics
               (agent_id, date, call_count, success_count, error_count,
                avg_response_ms, token_usage, satisfaction)
               VALUES (:agent_id, :date, :call_count, :success_count, :error_count,
                       :avg_response_ms, :token_usage, :satisfaction)""",
            records,
        )


def get_metrics_by_agent(agent_id: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM metrics WHERE agent_id = ? ORDER BY date", (agent_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_metrics() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM metrics ORDER BY date").fetchall()
        return [dict(r) for r in rows]


def get_latest_metrics_per_agent() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT m.*, a.name as agent_name, a.department, a.tech_stack, a.risk_level
            FROM metrics m
            JOIN agents a ON m.agent_id = a.id
            WHERE m.date = (SELECT MAX(date) FROM metrics WHERE agent_id = m.agent_id)
            ORDER BY m.call_count DESC
        """).fetchall()
        return [dict(r) for r in rows]


# ── Audit Logs ──

def insert_audit_log(agent_id: str, action: str, operator: str = "系统", detail: str = ""):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO audit_logs (agent_id, action, operator, detail)
               VALUES (?, ?, ?, ?)""",
            (agent_id, action, operator, detail),
        )


def get_audit_logs(agent_id: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs WHERE agent_id = ? ORDER BY created_at DESC",
            (agent_id,),
        ).fetchall()
        return [dict(r) for r in rows]
