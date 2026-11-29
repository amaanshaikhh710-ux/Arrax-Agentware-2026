
import os
import re
import json
import time
import threading
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

import database

BASE_DIR = Path(__file__).resolve().parent
MEMORY_FILE = BASE_DIR / "memory.json"
DEFAULT_MEMORY = {
    "preferences": {
        "safe_mode": True,
        "voice_enabled": True,
        "assistant_name": "Arrax",
    },
    "recent_commands": [],
    "automation_history": [],
    "current_task": None,
    "active_window": None,
    "created_projects": [],
    "last_updated": None,
}


def _ensure_memory_file():
    if not MEMORY_FILE.exists():
        save_memory(DEFAULT_MEMORY)


def load_memory():
    _ensure_memory_file()
    try:
        raw = MEMORY_FILE.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Invalid memory format")
        return data
    except Exception:
        save_memory(DEFAULT_MEMORY)
        return DEFAULT_MEMORY.copy()


def save_memory(data):
    if not isinstance(data, dict):
        return
    data["last_updated"] = datetime.datetime.now().isoformat()
    MEMORY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_preference(key, default=None):
    memory = load_memory()
    return memory.get("preferences", {}).get(key, default)


def set_preference(key, value):
    memory = load_memory()
    preferences = memory.setdefault("preferences", {})
    preferences[key] = value
    save_memory(memory)
    return memory


def add_recent_command(command):
    if not command:
        return
    memory = load_memory()
    history = memory.setdefault("recent_commands", [])
    entry = {
        "command": command,
        "time": datetime.datetime.now().isoformat(),
    }
    history.insert(0, entry)
    memory["recent_commands"] = history[:30]
    save_memory(memory)


def get_recent_memory(limit=20):
    try:
        rows = database.get_recent_memory(limit)
        if rows is not None:
            return rows
    except Exception:
        pass
    memory = load_memory()
    return memory.get("recent_commands", [])[:limit]


def get_memory_by_date(date_value):
    if date_value is None:
        return []
    try:
        rows = database.get_memory_by_date(date_value, limit=20)
        if rows is not None:
            return rows
    except Exception:
        pass
    memory = load_memory()
    results = []
    for item in memory.get("recent_commands", []):
        timestamp = item.get("time")
        if not timestamp:
            continue
        try:
            entry_date = datetime.datetime.fromisoformat(timestamp).date()
        except Exception:
            continue
        target_date = None
        if isinstance(date_value, str):
            try:
                target_date = datetime.datetime.fromisoformat(date_value).date()
            except Exception:
                try:
                    target_date = datetime.datetime.strptime(date_value, "%Y-%m-%d").date()
                except Exception:
                    target_date = None
        elif isinstance(date_value, datetime.datetime):
            target_date = date_value.date()
        elif isinstance(date_value, datetime.date):
            target_date = date_value
        if target_date and entry_date == target_date:
            results.append(item)
    return results[:20]


def get_last_command():
    try:
        last = database.get_last_command()
        if last is not None:
            return last
    except Exception:
        pass
    memory = load_memory().get("recent_commands", [])
    return memory[0] if memory else None


def add_automation_history(entry):
    if not isinstance(entry, dict):
        return
    memory = load_memory()
    history = memory.setdefault("automation_history", [])
    entry.setdefault("time", datetime.datetime.now().isoformat())
    history.insert(0, entry)
    memory["automation_history"] = history[:50]
    save_memory(memory)


def update_context(active_window=None, current_task=None):
    memory = load_memory()
    if active_window is not None:
        memory["active_window"] = active_window
        try:
            database.save_active_window(active_window, details=current_task)
        except Exception as ex:
            print(f"[DB] save_active_window failed: {ex}")
    if current_task is not None:
        memory["current_task"] = current_task
    save_memory(memory)


def record_created_project(project_path, description=None):
    memory = load_memory()
    created = memory.setdefault("created_projects", [])
    created.insert(0, {
        "path": str(project_path),
        "description": description or "",
        "time": datetime.datetime.now().isoformat(),
    })
    memory["created_projects"] = created[:20]
    save_memory(memory)
    try:
        database.save_file_history(str(project_path), action="project_created", details=description)
    except Exception as ex:
        print(f"[DB] save_file_history failed: {ex}")


def search_semantic_memory(query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Semantic Long-Term Memory Recall:
    Searches across historical database records, memory.json, and traces/trace_*.json.
    Primary: Ollama /api/embeddings (nomic-embed-text / qwen2.5:3b) with cosine similarity.
    Fallback: High-speed TF-IDF keyword overlap scoring.
    Returns top_k most relevant past findings.
    """
    if not query or not str(query).strip():
        return []

    query_str = str(query).strip()
    candidates: List[Dict[str, Any]] = []

    # 1. Collect from memory.json
    try:
        mem = load_memory()
        for cmd in mem.get("recent_commands", []):
            if isinstance(cmd, dict) and cmd.get("command"):
                candidates.append({
                    "text": cmd["command"],
                    "source": "recent_commands",
                    "timestamp": cmd.get("time", ""),
                })
        for aut in mem.get("automation_history", []):
            if isinstance(aut, dict):
                c_text = aut.get("command", "")
                r_text = aut.get("reply", "")
                full_t = f"{c_text} -> {r_text}".strip()
                if full_t:
                    candidates.append({
                        "text": full_t,
                        "source": "automation_history",
                        "timestamp": aut.get("time", ""),
                    })
    except Exception:
        pass

    # 2. Collect from database
    try:
        db_rows = database.get_recent_memory(limit=30)
        if db_rows:
            for r in db_rows:
                cmd_t = r.get("command_text", "")
                rep_t = r.get("reply_text", "")
                combined = f"{cmd_t} -> {rep_t}".strip()
                if combined and combined not in [c["text"] for c in candidates]:
                    candidates.append({
                        "text": combined,
                        "source": "database_memory",
                        "timestamp": r.get("created_at", ""),
                    })
    except Exception:
        pass

    # 3. Collect from traces/trace_*.json
    try:
        traces_dir = BASE_DIR.parent / "traces" if (BASE_DIR.parent / "traces").exists() else BASE_DIR / "traces"
        if traces_dir.exists():
            trace_files = sorted(traces_dir.glob("trace_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:30]
            for tf in trace_files:
                try:
                    t_data = json.loads(tf.read_text(encoding="utf-8"))
                    raw_in = t_data.get("raw_input", "")
                    f_rep = t_data.get("final_reply", "")
                    f_stat = t_data.get("final_status", "")
                    entry_text = f"Task: {raw_in} | Status: {f_stat} | Outcome: {f_rep[:150]}".strip()
                    if entry_text:
                        candidates.append({
                            "text": entry_text,
                            "source": f"trace_{tf.stem}",
                            "timestamp": t_data.get("started_at", ""),
                        })
                except Exception:
                    continue
    except Exception:
        pass

    if not candidates:
        return []

    # Attempt Ollama embeddings if reachable
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    embed_model = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
    q_vec = None
    try:
        import urllib.request
        req_data = json.dumps({"model": embed_model, "prompt": query_str}).encode("utf-8")
        req = urllib.request.Request(f"{ollama_url}/api/embeddings", data=req_data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1.0) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            q_vec = resp_data.get("embedding")
    except Exception:
        try:
            req_data = json.dumps({"model": "qwen2.5:3b", "prompt": query_str}).encode("utf-8")
            req = urllib.request.Request(f"{ollama_url}/api/embeddings", data=req_data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=1.0) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
                q_vec = resp_data.get("embedding")
        except Exception:
            q_vec = None

    if q_vec:
        scored = []
        for cand in candidates[:25]:
            try:
                c_data = json.dumps({"model": embed_model, "prompt": cand["text"][:200]}).encode("utf-8")
                c_req = urllib.request.Request(f"{ollama_url}/api/embeddings", data=c_data, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(c_req, timeout=1.0) as c_resp:
                    c_resp_data = json.loads(c_resp.read().decode("utf-8"))
                    c_vec = c_resp_data.get("embedding")
                    if c_vec and len(c_vec) == len(q_vec):
                        dot = sum(a * b for a, b in zip(q_vec, c_vec))
                        norm_q = (sum(a * a for a in q_vec) ** 0.5) or 1e-9
                        norm_c = (sum(b * b for b in c_vec) ** 0.5) or 1e-9
                        sim = dot / (norm_q * norm_c)
                        scored.append({**cand, "score": round(sim, 4)})
            except Exception:
                continue
        if scored:
            scored.sort(key=lambda x: x["score"], reverse=True)
            return scored[:top_k]

    # Fast, Deterministic Fallback: TF-IDF / Token Overlap Scoring
    stopwords = {"the", "a", "an", "and", "or", "to", "for", "in", "on", "with", "is", "was", "my", "me", "i", "sir", "arrax"}
    q_tokens = [w.lower() for w in re.findall(r"\w+", query_str) if len(w) > 2 and w.lower() not in stopwords]
    if not q_tokens:
        q_tokens = [w.lower() for w in re.findall(r"\w+", query_str) if len(w) > 1]

    scored_tf = []
    for cand in candidates:
        c_text = cand["text"].lower()
        matches = sum(1 for qt in q_tokens if qt in c_text)
        if matches > 0:
            score = round(matches / max(len(q_tokens), 1), 3)
            if query_str.lower() in c_text:
                score += 0.5
            scored_tf.append({**cand, "score": score})

    scored_tf.sort(key=lambda x: x["score"], reverse=True)
    return scored_tf[:top_k]


_HEARTBEAT_LOCK = threading.Lock()
_BASELINE_LAST_ACTIVE_UTC: Optional[float] = None
_BASELINE_CAPTURED: bool = False
_ROOT_TRACES_DIR = BASE_DIR.parent / "traces" if (BASE_DIR.parent / "traces").exists() or (BASE_DIR.parent / ".agentware.toml").exists() else BASE_DIR / "traces"
SESSION_STATE_FILE = _ROOT_TRACES_DIR / "session_state.json"


def _read_session_state_ts() -> Optional[float]:
    try:
        if SESSION_STATE_FILE.exists():
            data = json.loads(SESSION_STATE_FILE.read_text(encoding="utf-8"))
            ts = data.get("last_active_ts")
            if ts is not None:
                return float(ts)
    except Exception:
        pass
    return None


def _write_session_state_ts(now_ts: float) -> None:
    try:
        SESSION_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "last_active_ts": float(now_ts),
            "updated_at": datetime.datetime.now().isoformat(),
        }
        SESSION_STATE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except Exception:
        pass


def _format_duration_human(seconds: int) -> str:
    if seconds < 60:
        return f"{max(0, int(seconds))} seconds"
    minutes, rem_s = divmod(int(seconds), 60)
    hours, mins = divmod(minutes, 60)
    days, hrs = divmod(hours, 24)
    parts = []
    if days > 0:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hrs > 0:
        parts.append(f"{hrs} hour{'s' if hrs != 1 else ''}")
    if mins > 0:
        parts.append(f"{mins} minute{'s' if mins != 1 else ''}")
    return " ".join(parts) if parts else f"{rem_s} seconds"


def update_heartbeat_timestamp() -> float:
    """Persists the current UTC epoch timestamp to traces/session_state.json, memory.json,
    and database.py so ARRAX can compute exact offline downtime on next boot.
    """
    global _BASELINE_LAST_ACTIVE_UTC, _BASELINE_CAPTURED
    now_ts = time.time()
    with _HEARTBEAT_LOCK:
        mem = load_memory()
        if not _BASELINE_CAPTURED:
            prev = _read_session_state_ts() or mem.get("last_active_utc")
            _BASELINE_LAST_ACTIVE_UTC = float(prev) if prev else None
            _BASELINE_CAPTURED = True
        mem["last_active_utc"] = now_ts
        save_memory(mem)
        _write_session_state_ts(now_ts)
    try:
        database.save_ai_task("arrax_heartbeat", status="ONLINE", details=str(now_ts))
    except Exception:
        pass
    return now_ts


def get_downtime_report() -> Dict[str, Any]:
    """Computes how long ARRAX / the PC was offline since the last persisted heartbeat."""
    global _BASELINE_LAST_ACTIVE_UTC, _BASELINE_CAPTURED
    with _HEARTBEAT_LOCK:
        if not _BASELINE_CAPTURED:
            mem = load_memory()
            prev = _read_session_state_ts() or mem.get("last_active_utc")
            _BASELINE_LAST_ACTIVE_UTC = float(prev) if prev else None
            _BASELINE_CAPTURED = True
        baseline = _BASELINE_LAST_ACTIVE_UTC

    if not baseline:
        return {
            "is_first_boot": True,
            "last_active_utc": None,
            "downtime_seconds": 0,
            "downtime_human": "First boot — establishing baseline",
        }

    now_ts = time.time()
    downtime_sec = max(0, int(now_ts - float(baseline)))
    return {
        "is_first_boot": False,
        "last_active_utc": float(baseline),
        "downtime_seconds": downtime_sec,
        "downtime_human": _format_duration_human(downtime_sec),
    }

