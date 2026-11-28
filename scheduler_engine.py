"""Autonomous Cron Scheduler Engine for ARRAX A.I.
Agentware 2026 — Track 6: Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator.

Executes scheduled unattended maintenance:
- "Nightly OS & Downloads Security Sweep"
- Configurable cadence with HUD autopilot toggle (CRON AUTOPILOT: ON/OFF).
- Instant on-demand execution via POST /api/scheduler/run-now.
"""

import os
import sys
import time
import threading
from pathlib import Path
from typing import Dict, Any, Optional

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import watchdog_daemon
import audit_logger

_LOCK = threading.Lock()
_ENABLED = True
_INTERVAL_SEC = 3600  # Default: 1 hour between unattended sweeps
_LAST_RUN: Optional[str] = None
_NEXT_RUN: Optional[str] = None
_TASKS_EXECUTED = 0
_LAST_RESULT: Optional[Dict[str, Any]] = None
_THREAD: Optional[threading.Thread] = None
_STOP_EVENT = threading.Event()


def run_scheduled_sweep_now() -> Dict[str, Any]:
    """Runs the scheduled security and workspace sweep immediately."""
    global _LAST_RUN, _NEXT_RUN, _TASKS_EXECUTED, _LAST_RESULT
    t_start = time.time()
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")

    print("[SCHEDULER ENGINE] ⏱ Executing 'Nightly OS & Downloads Security Sweep'...")

    try:
        # Run autonomous batch via watchdog daemon
        batch_res = watchdog_daemon.simulate_overnight_batch()
        _TASKS_EXECUTED += 1
        _LAST_RUN = now_iso
        _NEXT_RUN = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + _INTERVAL_SEC))

        duration_ms = int((time.time() - t_start) * 1000)
        _LAST_RESULT = {
            "status": "COMPLETED",
            "task_name": "Nightly OS & Downloads Security Sweep",
            "timestamp": now_iso,
            "duration_ms": duration_ms,
            "tasks_executed": _TASKS_EXECUTED,
            "batch_details": batch_res
        }
        print(f"[SCHEDULER ENGINE] ✅ Scheduled sweep finished successfully in {duration_ms}ms.")
        return _LAST_RESULT
    except Exception as exc:
        print(f"[SCHEDULER ENGINE] ❌ Sweep execution error: {exc}")
        _LAST_RESULT = {
            "status": "ERROR",
            "task_name": "Nightly OS & Downloads Security Sweep",
            "timestamp": now_iso,
            "error": str(exc),
            "tasks_executed": _TASKS_EXECUTED
        }
        return _LAST_RESULT


def toggle_scheduler(enabled: Optional[bool] = None) -> bool:
    """Toggles or sets cron scheduler enabled status."""
    global _ENABLED
    with _LOCK:
        if enabled is not None:
            _ENABLED = bool(enabled)
        else:
            _ENABLED = not _ENABLED
        print(f"[SCHEDULER ENGINE] Autopilot set to: {'ON' if _ENABLED else 'OFF'}")
        return _ENABLED


def is_scheduler_running() -> bool:
    """Checks if scheduler autopilot is enabled."""
    return _ENABLED


def get_scheduler_status() -> Dict[str, Any]:
    """Returns current scheduler state, schedule, and execution telemetry."""
    now = time.time()
    next_run_str = _NEXT_RUN or time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now + _INTERVAL_SEC))
    return {
        "enabled": _ENABLED,
        "status": "RUNNING" if _ENABLED else "STANDBY",
        "task_name": "Nightly OS & Downloads Security Sweep",
        "interval_sec": _INTERVAL_SEC,
        "last_run": _LAST_RUN,
        "next_run": next_run_str,
        "tasks_executed": _TASKS_EXECUTED,
        "last_result": _LAST_RESULT
    }


def _scheduler_loop():
    """Background worker daemon executing periodic sweeps when enabled."""
    global _NEXT_RUN
    while not _STOP_EVENT.is_set():
        with _LOCK:
            active = _ENABLED
            cadence = _INTERVAL_SEC

        if active:
            _NEXT_RUN = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + cadence))
            # Sleep in small slices to respond quickly to stops or triggers
            slept = 0
            while slept < cadence and not _STOP_EVENT.is_set():
                if not _ENABLED:
                    break
                time.sleep(1)
                slept += 1

            if not _STOP_EVENT.is_set() and _ENABLED:
                run_scheduled_sweep_now()
        else:
            time.sleep(2)


def start_scheduler():
    """Starts the background scheduler daemon."""
    global _THREAD
    if _THREAD and _THREAD.is_alive():
        return
    _STOP_EVENT.clear()
    _THREAD = threading.Thread(target=_scheduler_loop, daemon=True, name="ARRAX_CronScheduler")
    _THREAD.start()
    print("[SCHEDULER ENGINE] ⏱ Autonomous Cron Scheduler daemon started.")


def stop_scheduler():
    """Stops the background scheduler daemon."""
    _STOP_EVENT.set()


# Auto-start scheduler on module load
start_scheduler()
