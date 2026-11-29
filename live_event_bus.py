"""Unified Thread-Safe Event, Voice & DAG Hub for ARRAX A.I.
Single source of truth shared across root and mirrored modules so every autonomous
backend action (Watchdog, Boot, Security, Kill Switch, Scheduler) synchronizes
immediately to both Windows native TTS and the live Frontend HUD.
"""

import collections
import os
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

_LOCK = threading.Lock()
_EVENT_BUFFER: "collections.deque[Dict[str, Any]]" = collections.deque(maxlen=100)
_SEQ_COUNTER: int = 0
SESSION_ID: str = f"arrax-{int(time.time())}-{uuid.uuid4().hex[:6]}"
BOOT_GREETING_READY = threading.Event()

_DAG_STATE: Dict[str, str] = {
    "trigger_inbox": "idle",
    "trap_shield": "idle",
    "snapshot": "idle",
    "os_backoffice_planner": "idle",
    "react_planner": "idle",
    "auditor_gate": "idle",
    "verify_commit": "idle",
}


def _is_halted() -> bool:
    try:
        import kill_switch
        return kill_switch.is_halted()
    except Exception:
        return False


def _sync_agent_core_dag(updates: Dict[str, str]) -> None:
    try:
        ac = sys.modules.get("agent_core")
        if ac and hasattr(ac, "CURRENT_DAG_STATE"):
            for k, v in updates.items():
                if k in ac.CURRENT_DAG_STATE:
                    ac.CURRENT_DAG_STATE[k] = v
                if k in ("react_planner", "os_backoffice_planner"):
                    ac.CURRENT_DAG_STATE["react_planner"] = v
                    ac.CURRENT_DAG_STATE["os_backoffice_planner"] = v
    except Exception:
        pass


def get_session_id() -> str:
    with _LOCK:
        return SESSION_ID


def reset_session() -> str:
    """Starts a fresh foreground session (new session_id, seq=0, empty buffer, IDLE DAG)."""
    global SESSION_ID, _SEQ_COUNTER
    with _LOCK:
        SESSION_ID = f"arrax-{int(time.time())}-{uuid.uuid4().hex[:6]}"
        _EVENT_BUFFER.clear()
        _SEQ_COUNTER = 0
        for k in _DAG_STATE:
            _DAG_STATE[k] = "idle"
        _sync_agent_core_dag(_DAG_STATE)
        return SESSION_ID


def set_dag_state(stage: str, state: str) -> None:
    norm_v = str(state or "idle").lower()
    with _LOCK:
        if stage in _DAG_STATE:
            _DAG_STATE[stage] = norm_v
        if stage in ("react_planner", "os_backoffice_planner"):
            _DAG_STATE["react_planner"] = norm_v
            _DAG_STATE["os_backoffice_planner"] = norm_v
        _sync_agent_core_dag({stage: norm_v})


def get_dag_state() -> Dict[str, str]:
    with _LOCK:
        return dict(_DAG_STATE)


def reset_dag_state() -> None:
    with _LOCK:
        for k in _DAG_STATE:
            _DAG_STATE[k] = "idle"
        _sync_agent_core_dag(_DAG_STATE)


def emit_event(
    category: str,
    severity: str,
    title: str,
    console_message: str,
    spoken_text: Optional[str] = None,
    source_file: Optional[str] = None,
    destination_path: Optional[str] = None,
    dag_updates: Optional[Dict[str, str]] = None,
    speak: bool = True,
    backend_spoken_override: Optional[bool] = None,
) -> Dict[str, Any]:
    """Appends a sequenced event to the unified ring buffer, updates shared 6-Node DAG state,
    speaks aloud via native Windows TTS when requested, and logs [LIVE-SYNC #seq].
    """
    global _SEQ_COUNTER

    backend_spoken = False
    if backend_spoken_override is not None:
        backend_spoken = bool(backend_spoken_override)
    elif speak and spoken_text and not _is_halted():
        try:
            import voice_engine
            backend_spoken = bool(voice_engine.speak(spoken_text, blocking=False))
        except Exception:
            backend_spoken = False

    with _LOCK:
        _SEQ_COUNTER += 1
        seq = _SEQ_COUNTER

        if dag_updates:
            for k, v in dag_updates.items():
                norm_v = str(v).lower()
                if k in _DAG_STATE:
                    _DAG_STATE[k] = norm_v
                if k in ("react_planner", "os_backoffice_planner"):
                    _DAG_STATE["react_planner"] = norm_v
                    _DAG_STATE["os_backoffice_planner"] = norm_v
            _sync_agent_core_dag(dag_updates)

        evt: Dict[str, Any] = {
            "seq": seq,
            "timestamp": time.strftime("%H:%M:%S"),
            "iso_time": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "category": str(category or "manual").lower(),
            "severity": str(severity or "info").lower(),
            "title": str(title or "Event"),
            "console_message": str(console_message or ""),
            "spoken_text": spoken_text,
            "source_file": source_file,
            "destination_path": destination_path,
            "dag_updates": dict(dag_updates) if dag_updates else {},
            "backend_spoken": backend_spoken,
        }
        _EVENT_BUFFER.append(evt)

    print(f"[LIVE-SYNC #{seq}] [{evt['category'].upper()}] {evt['title']} -> {evt['console_message']}")
    return evt


def get_events_since(since_seq: int = 0, limit: int = 50) -> Dict[str, Any]:
    """Returns all buffered events with seq > since_seq plus current_seq and dag_state."""
    with _LOCK:
        events = [e for e in _EVENT_BUFFER if e["seq"] > since_seq]
        if limit and len(events) > limit:
            events = events[-limit:]
        return {
            "session_id": SESSION_ID,
            "latest_seq": _SEQ_COUNTER,
            "events": events,
            "dag_state": dict(_DAG_STATE),
        }
