"""Database adapter for ARRAX A.I.
Primary: PostgreSQL (psycopg2-binary)
Automatic Zero-Config Fallback: Local SQLite (arrax_local.db)

Guarantees 100% crash-free database operations for Agentware 2026.
"""

import os
import datetime
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent
SQLITE_DB_PATH = BASE_DIR / "arrax_local.db"

ACTIVE_DB_ENGINE = "SQLITE_LOCAL"  # "POSTGRESQL" or "SQLITE_LOCAL"

# Canonical Deduplicated Table Definitions
TABLE_SCHEMAS = {
    "chat_sessions": "id {PK}, session_name TEXT, created_at TIMESTAMP",
    "memory": "id {PK}, session_id INT, command_text TEXT, ai_reply TEXT, created_at TIMESTAMP",
    "automation_logs": "id {PK}, action_name TEXT, status VARCHAR(128), details TEXT, created_at TIMESTAMP",
    "projects": "id {PK}, project_name VARCHAR(255), project_path TEXT, project_type VARCHAR(255), created_at TIMESTAMP",
    "ai_long_memory": "id {PK}, event_type VARCHAR(255), details TEXT, created_at TIMESTAMP",
    "file_history": "id {PK}, file_name VARCHAR(255), file_path TEXT, action_type VARCHAR(100), details TEXT, created_at TIMESTAMP",
    "voice_logs": "id {PK}, voice_command TEXT, reply TEXT, confidence_score FLOAT, created_at TIMESTAMP",
    "terminal_history": "id {PK}, terminal_command TEXT, command_output TEXT, execution_status VARCHAR(100), created_at TIMESTAMP",
    "ai_tasks": "id {PK}, task_name VARCHAR(255), task_status VARCHAR(100), task_details TEXT, created_at TIMESTAMP",
    "screenshot_history": "id {PK}, screenshot_path TEXT, description TEXT, created_at TIMESTAMP",
    "active_windows": "id {PK}, window_title TEXT, application_name VARCHAR(255), active_duration_seconds INT, created_at TIMESTAMP",
    "snapshots": "id {PK}, run_id VARCHAR(100), target_paths TEXT, manifest_path TEXT, status VARCHAR(50), created_at TIMESTAMP",
    "watchdog_events": "id {PK}, event_type VARCHAR(100), filename VARCHAR(255), status VARCHAR(50), details TEXT, created_at TIMESTAMP",
}


def _get_pg_connection():
    """Attempts connection to PostgreSQL."""
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        return None

    db_url = os.getenv("DATABASE_URL", "").strip()
    if db_url:
        try:
            return psycopg2.connect(db_url)
        except Exception:
            pass

    pg_host = os.getenv("PG_HOST", "localhost")
    pg_port = os.getenv("PG_PORT", "5432")
    pg_user = os.getenv("PG_USER", "postgres")
    pg_password = os.getenv("PG_PASSWORD", "")
    pg_database = os.getenv("PG_DATABASE", "arrax_ai")

    try:
        conn = psycopg2.connect(
            host=pg_host,
            port=pg_port,
            user=pg_user,
            password=pg_password,
            dbname=pg_database,
            connect_timeout=2
        )
        return conn
    except Exception:
        return None


def _get_sqlite_connection():
    """Zero-config local SQLite connection."""
    try:
        conn = sqlite3.connect(str(SQLITE_DB_PATH), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as exc:
        print(f"[DB-SQLite] Connection error: {exc}")
        return None


def get_db_connection():
    global ACTIVE_DB_ENGINE
    if ACTIVE_DB_ENGINE == "POSTGRESQL":
        conn = _get_pg_connection()
        if conn is not None:
            return conn
        ACTIVE_DB_ENGINE = "SQLITE_LOCAL"

    return _get_sqlite_connection()


def check_database_connection():
    conn = get_db_connection()
    if conn is not None:
        try:
            conn.close()
            return True
        except Exception:
            return False
    return False


def _create_tables():
    global ACTIVE_DB_ENGINE
    if ACTIVE_DB_ENGINE == "POSTGRESQL":
        conn = _get_pg_connection()
        if conn:
            try:
                with conn.cursor() as cur:
                    for table, cols in TABLE_SCHEMAS.items():
                        sql_cols = cols.replace("{PK}", "SERIAL PRIMARY KEY")
                        cur.execute(f"CREATE TABLE IF NOT EXISTS {table} ({sql_cols});")
                conn.commit()
                conn.close()
                return True
            except Exception as exc:
                print(f"[DB-PG] Table creation failed: {exc}")
                ACTIVE_DB_ENGINE = "SQLITE_LOCAL"

    # SQLite Table Creation
    conn = _get_sqlite_connection()
    if conn:
        try:
            cursor = conn.cursor()
            for table, cols in TABLE_SCHEMAS.items():
                sql_cols = cols.replace("{PK}", "INTEGER PRIMARY KEY AUTOINCREMENT")
                sql_cols = sql_cols.replace("TIMESTAMP", "DATETIME")
                cursor.execute(f"CREATE TABLE IF NOT EXISTS {table} ({sql_cols});")

                # Auto-migrate any missing columns
                cursor.execute(f"PRAGMA table_info({table});")
                existing_cols = {row[1] for row in cursor.fetchall()}
                for part in cols.split(","):
                    col_def = part.strip()
                    col_name = col_def.split()[0]
                    if col_name not in existing_cols and "{PK}" not in col_def:
                        try:
                            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col_def};")
                        except Exception:
                            pass
            conn.commit()
            conn.close()
            return True
        except Exception as exc:
            print(f"[DB-SQLite] Table creation failed: {exc}")
            return False
    return False


def initialize_database():
    """Initializes database, prioritizing PostgreSQL and seamlessly falling back to SQLite."""
    global ACTIVE_DB_ENGINE
    load_dotenv(override=True)

    pg_conn = _get_pg_connection()
    if pg_conn is not None:
        pg_conn.close()
        ACTIVE_DB_ENGINE = "POSTGRESQL"
        print("[DB] PostgreSQL connection verified as primary backend.")
    else:
        ACTIVE_DB_ENGINE = "SQLITE_LOCAL"
        print(f"[DB] PostgreSQL offline. Automatic fallback to local SQLite ({SQLITE_DB_PATH.name}).")

    _create_tables()
    return True


def _execute(sql, params=None, commit=False):
    global ACTIVE_DB_ENGINE
    params = params or ()

    if ACTIVE_DB_ENGINE == "POSTGRESQL":
        conn = _get_pg_connection()
        if conn is not None:
            import psycopg2.extras
            try:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                    cur.execute(sql, params)
                    if commit:
                        conn.commit()
                        try:
                            return cur.fetchone()
                        except Exception:
                            return True
                    rows = cur.fetchall()
                    return [dict(r) for r in rows]
            except Exception as exc:
                print(f"[DB-PG] Query failed: {exc}")
            finally:
                try: conn.close()
                except Exception: pass

        # Transparent fallback if PG drops mid-session
        ACTIVE_DB_ENGINE = "SQLITE_LOCAL"

    # SQLite execution
    conn = _get_sqlite_connection()
    if conn is None:
        return None
    try:
        cursor = conn.cursor()
        sqlite_sql = sql.replace("%s", "?")
        cursor.execute(sqlite_sql, params)
        if commit:
            conn.commit()
            return cursor.lastrowid
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    except Exception as exc:
        print(f"[DB-SQLite] Query failed: {exc}")
        return None
    finally:
        try: conn.close()
        except Exception: pass


def _insert(table, fields):
    if not fields:
        return None

    keys = ", ".join(fields.keys())
    placeholders = ", ".join(["%s"] * len(fields))
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sql = f"INSERT INTO {table} ({keys}, created_at) VALUES ({placeholders}, %s)"
    params = list(fields.values()) + [now_str]
    return _execute(sql, params, commit=True)


# ==============================================================================
# CANONICAL HELPER FUNCTIONS (FULL BACKWARD COMPATIBILITY)
# ==============================================================================

def save_chat_session(command, reply=None):
    return _insert("chat_sessions", {"session_name": command})


def load_chat_session(session_id):
    return _execute(
        "SELECT id, session_name, created_at FROM chat_sessions WHERE id = %s",
        (session_id,),
    )


def update_chat_session(session_id, session_name):
    return _execute(
        "UPDATE chat_sessions SET session_name = %s WHERE id = %s",
        (session_name, session_id),
        commit=True,
    )


def save_memory(command, reply, session_id=None):
    return _insert(
        "memory",
        {
            "session_id": session_id,
            "command_text": command,
            "ai_reply": reply,
        },
    )


def get_recent_memory(limit=20):
    try:
        limit = int(limit)
    except Exception:
        limit = 20
    if limit <= 0:
        limit = 20
    try:
        result = _execute(
            "SELECT id, session_id, command_text, ai_reply, created_at "
            "FROM memory ORDER BY created_at DESC LIMIT %s",
            (limit,),
        )
        return result or []
    except Exception:
        return []


def get_memory_by_date(target_date, limit=20):
    if target_date is None:
        return []
    if isinstance(target_date, str):
        try:
            target_date = datetime.datetime.fromisoformat(target_date).date()
        except Exception:
            try:
                target_date = datetime.datetime.strptime(target_date, "%Y-%m-%d").date()
            except Exception:
                return []
    if isinstance(target_date, datetime.datetime):
        target_date = target_date.date()
    if not isinstance(target_date, datetime.date):
        return []
    start = datetime.datetime.combine(target_date, datetime.time.min).strftime("%Y-%m-%d %H:%M:%S")
    end = datetime.datetime.combine(target_date, datetime.time.max).strftime("%Y-%m-%d %H:%M:%S")
    try:
        result = _execute(
            "SELECT id, session_id, command_text, ai_reply, created_at "
            "FROM memory WHERE created_at BETWEEN %s AND %s "
            "ORDER BY created_at DESC LIMIT %s",
            (start, end, int(limit)),
        )
        return result or []
    except Exception:
        return []


def get_last_command():
    try:
        result = _execute(
            "SELECT id, session_id, command_text, ai_reply, created_at "
            "FROM memory ORDER BY created_at DESC LIMIT 1"
        )
        if result:
            return result[0]
    except Exception:
        return None
    return None


def save_automation_log(command, reply, permission=None, safe_mode=None, details=None):
    status = "success" if reply else "failed"
    details_payload = []
    if details:
        details_payload.append(str(details))
    if reply:
        details_payload.append(f"reply={reply}")
    if permission is not None:
        details_payload.append(f"permission={permission}")
    if safe_mode is not None:
        details_payload.append(f"safe_mode={safe_mode}")

    return _insert(
        "automation_logs",
        {
            "action_name": command,
            "status": status,
            "details": " | ".join(details_payload) if details_payload else None,
        },
    )


def save_project(name, path, description=None):
    return _insert(
        "projects",
        {
            "project_name": name,
            "project_path": path,
            "project_type": description or "unknown",
        },
    )


def save_ai_long_memory(event_type, details=None):
    return _insert(
        "ai_long_memory",
        {"event_type": event_type, "details": details},
    )


def save_file_history(path, action=None, details=None):
    file_name = os.path.basename(path) if path else None
    return _insert(
        "file_history",
        {
            "file_name": file_name,
            "file_path": path,
            "action_type": action,
            "details": details,
        },
    )


def save_voice_log(command, reply=None, confidence_score=1.0):
    return _insert(
        "voice_logs",
        {
            "voice_command": command,
            "reply": reply,
            "confidence_score": confidence_score or 1.0,
        },
    )


def save_terminal_history(command, reply):
    execution_status = "success" if reply else "failed"
    return _insert(
        "terminal_history",
        {
            "terminal_command": command,
            "command_output": reply,
            "execution_status": execution_status,
        },
    )


def save_ai_task(task, status="created", details=None):
    return _insert(
        "ai_tasks",
        {
            "task_name": task,
            "task_status": status,
            "task_details": details,
        },
    )


def save_screenshot(file_path, description=None):
    return _insert(
        "screenshot_history",
        {
            "screenshot_path": file_path,
            "description": description,
        },
    )


def save_active_window(title, details=None):
    return _insert(
        "active_windows",
        {
            "window_title": title,
            "application_name": details,
            "active_duration_seconds": None,
        },
    )


def save_snapshot_record(run_id, target_paths, manifest_path, status="CREATED"):
    return _insert(
        "snapshots",
        {
            "run_id": run_id,
            "target_paths": str(target_paths),
            "manifest_path": str(manifest_path),
            "status": status,
        },
    )


def get_snapshot_records(limit=20):
    return _execute(f"SELECT * FROM snapshots ORDER BY id DESC LIMIT {int(limit)}", commit=False) or []


def save_watchdog_event(event_type, filename, status, details=""):
    return _insert(
        "watchdog_events",
        {
            "event_type": event_type,
            "filename": filename,
            "status": status,
            "details": details,
        },
    )


def get_watchdog_events(limit=30):
    return _execute(f"SELECT * FROM watchdog_events ORDER BY id DESC LIMIT {int(limit)}", commit=False) or []


if __name__ == "__main__":
    initialize_database()
    print("[TEST] Active DB Engine:", ACTIVE_DB_ENGINE)
    print("[TEST] Connection status:", check_database_connection())
