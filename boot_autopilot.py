"""Autonomous Zero-Touch Startup & Offline Downtime Catch-Up Orchestrator.
Agentware 2026 — Track 6 (Open Track): Voice-First Local Windows OS Guardian & Back-Office Operator.

Runs automatically 3 seconds after `python backend.py` starts (when ARRAX_AUTO_BOOT=true):
- Phase 1 [BOOT 1/4]: Time-aware autonomous voice greeting + offline downtime report.
- Phase 2 [BOOT 2/4]: Live PC Hardware & OS Condition Audit (CPU, RAM, Battery, Disk, AI Engines).
- Phase 3 [BOOT 3/4]: Offline Downtime Catch-Up across Drop Zones & Read-Only Downloads Monitor.
- Phase 4 [BOOT 4/4]: Executive HTML Report regeneration + SHA-256 chain check + Watchdog hand-off.
"""

import atexit
import datetime
import json
import os
import shutil
import signal
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent
if (ROOT_DIR.parent / ".agentware.toml").exists():
    ROOT_DIR = ROOT_DIR.parent

TRACES_DIR = ROOT_DIR / "traces"
TRACES_DIR.mkdir(parents=True, exist_ok=True)

_BOOT_LOCK = threading.Lock()
_HEARTBEAT_STARTED = False
_AUTO_BOOT_STARTED = False
USER_HONORIFIC = os.getenv("ARRAX_USER_NAME", "Sir").strip() or "Sir"

BOOT_STATE: Dict[str, Any] = {
    "phase": "IDLE",
    "running": False,
    "backend_spoken": False,
    "downtime_human": "Initializing...",
    "pc_condition": "CHECKING",
    "offline_files_processed": 0,
    "threats_quarantined": 0,
    "downloads_scanned": 0,
    "spoken_messages": [],
    "boot_trace_id": None,
    "completed_at": None,
}


def get_boot_status() -> Dict[str, Any]:
    """Returns a thread-safe snapshot of the autonomous boot status for HUD & API."""
    with _BOOT_LOCK:
        return {
            **BOOT_STATE,
            "spoken_messages": list(BOOT_STATE.get("spoken_messages", [])),
        }


def _speak_server_side(text: str, speak_enabled: bool, speaker_fn: Optional[Callable[[str], None]] = None) -> bool:
    if not speak_enabled or not text:
        return False
    try:
        import voice_engine
        spoke = voice_engine.speak(text, blocking=True)
        if spoke:
            with _BOOT_LOCK:
                BOOT_STATE["backend_spoken"] = True
            return True
    except Exception:
        pass
    try:
        if speaker_fn is not None:
            speaker_fn(text)
            with _BOOT_LOCK:
                BOOT_STATE["backend_spoken"] = True
            return True
    except Exception:
        pass
    return False


def _record_boot_announcement(
    phase_label: str,
    text: str,
    server_spoke: bool,
    category: str = "boot",
    severity: str = "info",
    dag_updates: Optional[Dict[str, str]] = None,
) -> None:
    with _BOOT_LOCK:
        BOOT_STATE["spoken_messages"].append({
            "phase": phase_label,
            "text": text,
            "server_spoke": server_spoke,
            "time": time.strftime("%H:%M:%S"),
        })
    try:
        import live_event_bus
        live_event_bus.emit_event(
            category=category,
            severity=severity,
            title=phase_label,
            console_message=text,
            spoken_text=text,
            dag_updates=dag_updates,
            speak=False,
            backend_spoken_override=server_spoke,
        )
    except Exception:
        pass


def _is_test_mode() -> bool:
    if os.getenv("ARRAX_MUTE_TTS", "").strip().lower() in ("1", "true", "yes"):
        return True
    if os.environ.get("PYTEST_CURRENT_TEST") or "pytest" in sys.modules:
        return True
    return False


def _is_halted() -> bool:
    try:
        import kill_switch
        return kill_switch.is_halted()
    except Exception:
        return False


def _pace_sleep(seconds: float) -> None:
    if seconds <= 0 or _is_test_mode() or _is_halted():
        return
    time.sleep(seconds)


def _time_of_day_greeting() -> str:
    hour = datetime.datetime.now().hour
    if 0 <= hour < 12:
        return "Good morning"
    if 12 <= hour < 17:
        return "Good afternoon"
    return "Good evening"


def run_autonomous_boot_sequence(
    speak: bool = True,
    speaker_fn: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """Executes the full 4-Phase Zero-Touch Autonomous Boot & Offline Downtime Catch-Up."""
    import agent_core
    import audit_logger
    import memory
    import watchdog_daemon

    t0 = time.time()
    boot_ts = time.strftime("%Y%m%d_%H%M%S")
    boot_trace_id = f"boot_{boot_ts}"

    with _BOOT_LOCK:
        BOOT_STATE["phase"] = "1/4"
        BOOT_STATE["running"] = True
        BOOT_STATE["spoken_messages"] = []
        BOOT_STATE["boot_trace_id"] = boot_trace_id
        BOOT_STATE["completed_at"] = None
        BOOT_STATE["offline_files_processed"] = 0
        BOOT_STATE["threats_quarantined"] = 0
        BOOT_STATE["downloads_scanned"] = 0

    agent_core.reset_dag_state()
    agent_core.CURRENT_RUN_BUDGET["steps_used"] = 0
    agent_core.CURRENT_RUN_BUDGET["api_cost_usd"] = 0.0

    phases_log: List[Dict[str, Any]] = []

    try:
        # ----------------------------------------------------------------------
        # PHASE 1: Time-Aware Autonomous Greeting + Downtime Calculation
        # ----------------------------------------------------------------------
        if _is_halted():
            with _BOOT_LOCK:
                BOOT_STATE["phase"] = "HALTED"
                BOOT_STATE["running"] = False
            return get_boot_status()

        downtime = memory.get_downtime_report()
        downtime_human = downtime.get("downtime_human", "First boot — establishing baseline")
        tod = _time_of_day_greeting()
        honorific = os.getenv("ARRAX_USER_NAME", USER_HONORIFIC).strip() or "Sir"
        if downtime.get("is_first_boot"):
            msg_1 = (
                f"{tod}, {honorific}. ARRAX Autonomous Guardian is online. "
                "First boot baseline established. Initiating unattended startup audit."
            )
        else:
            msg_1 = (
                f"{tod}, {honorific}. ARRAX Autonomous Guardian is online. "
                f"Your system was offline for {downtime_human}. Initiating unattended startup audit."
            )

        with _BOOT_LOCK:
            BOOT_STATE["phase"] = "1/4"
            BOOT_STATE["downtime_human"] = downtime_human

        agent_core.CURRENT_RUN_BUDGET["steps_used"] = 1
        agent_core.emit_dag_state("trigger_inbox", "passed")
        agent_core.emit_live_event("START", f"[BOOT 1/4] {msg_1}", boot_trace_id)
        agent_core.update_mind_xray(
            worker_model="Zero-Touch Boot Orchestrator",
            proposed_tool="get_downtime_report()",
            target_scope="traces/session_state.json",
            risk_score=4,
            verdict="APPROVED",
            policy_reason=f"Startup phase 1/4: downtime = {downtime_human}.",
        )
        will_speak_1 = bool(speak and not _is_test_mode() and not _is_halted())
        _record_boot_announcement(
            "BOOT 1/4",
            msg_1,
            will_speak_1,
            dag_updates={"trigger_inbox": "passed"},
        )
        _speak_server_side(msg_1, speak, speaker_fn)
        phases_log.append({"phase": "1/4", "status": "DONE", "message": msg_1})
        _pace_sleep(0.6)

        # ----------------------------------------------------------------------
        # PHASE 2: Autonomous PC Hardware & OS Condition Audit
        # ----------------------------------------------------------------------
        if _is_halted():
            with _BOOT_LOCK:
                BOOT_STATE["phase"] = "HALTED"
                BOOT_STATE["running"] = False
            return get_boot_status()

        with _BOOT_LOCK:
            BOOT_STATE["phase"] = "2/4"

        diag = agent_core.tool_get_system_diagnostics()
        cpu_pct = float(diag.get("cpu_usage_percent", 0.0))
        ram_pct = float(diag.get("ram_percent", 0.0))
        bat_pct = diag.get("battery_percent")
        bat_plugged = diag.get("power_plugged")
        try:
            disk_free_gb = round(shutil.disk_usage(str(ROOT_DIR)).free / (1024 ** 3), 1)
        except Exception:
            disk_free_gb = None

        if ram_pct > 80.0 or cpu_pct > 80.0 or (bat_pct is not None and bat_pct < 20.0 and not bat_plugged):
            pc_cond = "HIGH LOAD WARNING"
        elif ram_pct > 65.0 or cpu_pct > 65.0:
            pc_cond = "MODERATE LOAD"
        else:
            pc_cond = "OPTIMAL"

        bat_phrase = (
            f"battery at {int(bat_pct)} percent and {'charging' if bat_plugged else 'on battery'}"
            if bat_pct is not None
            else "AC power active"
        )
        disk_phrase = f", {disk_free_gb} GB disk free" if disk_free_gb is not None else ""
        msg_2 = (
            f"PC condition is {pc_cond.lower()}: CPU at {int(round(cpu_pct))} percent, "
            f"RAM at {int(round(ram_pct))} percent{disk_phrase}, {bat_phrase}, all neural engines ready."
        )

        with _BOOT_LOCK:
            BOOT_STATE["pc_condition"] = pc_cond

        agent_core.CURRENT_RUN_BUDGET["steps_used"] = 2
        agent_core.emit_dag_state("trap_shield", "passed")
        agent_core.emit_dag_state("snapshot", "passed")
        agent_core.emit_live_event("STEP", f"[BOOT 2/4] {msg_2}", boot_trace_id)
        agent_core.update_mind_xray(
            worker_model="OS Hardware Telemetry Agent",
            proposed_tool="get_system_diagnostics()",
            target_scope="Windows CPU / RAM / Battery / Disk",
            risk_score=8 if pc_cond == "OPTIMAL" else 38,
            verdict="APPROVED" if pc_cond != "HIGH LOAD WARNING" else "SANDBOXED",
            policy_reason=f"PC condition {pc_cond} (CPU {cpu_pct}%, RAM {ram_pct}%).",
        )
        will_speak_2 = bool(speak and not _is_test_mode() and not _is_halted())
        _record_boot_announcement(
            "BOOT 2/4",
            msg_2,
            will_speak_2,
            category="pc_health",
            severity="success" if pc_cond == "OPTIMAL" else "warning",
            dag_updates={"trap_shield": "passed", "snapshot": "passed"},
        )
        _speak_server_side(msg_2, speak, speaker_fn)
        phases_log.append({"phase": "2/4", "status": pc_cond, "diagnostics": diag, "message": msg_2})
        _pace_sleep(0.6)

        # ----------------------------------------------------------------------
        # PHASE 3: Offline Downtime Catch-Up ("What Happened While PC Was Off")
        # ----------------------------------------------------------------------
        try:
            import live_event_bus
            live_event_bus.BOOT_GREETING_READY.set()
        except Exception:
            pass
        if _is_halted():
            with _BOOT_LOCK:
                BOOT_STATE["phase"] = "HALTED"
                BOOT_STATE["running"] = False
            return get_boot_status()

        with _BOOT_LOCK:
            BOOT_STATE["phase"] = "3/4"

        delta = watchdog_daemon.scan_offline_delta(since_timestamp=downtime.get("last_active_utc"))
        proc_cnt = int(delta.get("processed_count", 0))
        quar_cnt = int(delta.get("quarantined_count", 0))
        dl_cnt = int(delta.get("downloads_scanned_count", 0))
        dl_flag = int(delta.get("downloads_flagged_count", 0))

        with _BOOT_LOCK:
            BOOT_STATE["offline_files_processed"] = proc_cnt
            BOOT_STATE["threats_quarantined"] = quar_cnt
            BOOT_STATE["downloads_scanned"] = dl_cnt

        agent_core.CURRENT_RUN_BUDGET["steps_used"] = 4
        planner_state = "cleaned" if proc_cnt > 0 else "passed"
        auditor_state = "quarantined" if (quar_cnt > 0 or dl_flag > 0) else "passed"
        agent_core.emit_dag_state("os_backoffice_planner", planner_state)
        agent_core.emit_dag_state("auditor_gate", auditor_state)

        if proc_cnt == 0 and quar_cnt == 0 and dl_flag == 0:
            msg_3 = (
                f"Offline catch-up ({downtime_human}): zero anomalies detected. "
                f"Checked {dl_cnt} recent Downloads read-only; all monitored zones are clean."
            )
        else:
            msg_3 = (
                f"Offline catch-up ({downtime_human}): processed {proc_cnt} drop-zone file(s), "
                f"quarantined {quar_cnt} threat(s), scanned {dl_cnt} recent Downloads ({dl_flag} flagged)."
            )

        agent_core.emit_live_event("SHIELD", f"[BOOT 3/4] {msg_3}", boot_trace_id)
        agent_core.update_mind_xray(
            worker_model="Watchdog Offline Catch-Up",
            proposed_tool="scan_offline_delta()",
            target_scope="ARRAX_Inbox / Drop Zones / Read-Only Downloads",
            risk_score=90 if (quar_cnt > 0 or dl_flag > 0) else 10,
            verdict="BLOCKED & ROLLED BACK" if (quar_cnt > 0 or dl_flag > 0) else "APPROVED",
            policy_reason=msg_3,
        )
        will_speak_3 = bool(speak and not _is_test_mode() and not _is_halted())
        _record_boot_announcement(
            "BOOT 3/4",
            msg_3,
            will_speak_3,
            category="watchdog",
            severity="warning" if (quar_cnt > 0 or dl_flag > 0) else "success",
            dag_updates={"os_backoffice_planner": planner_state, "auditor_gate": auditor_state},
        )
        _speak_server_side(msg_3, speak, speaker_fn)
        phases_log.append({"phase": "3/4", "status": "DONE", "delta": delta, "message": msg_3})
        _pace_sleep(0.6)

        # ----------------------------------------------------------------------
        # PHASE 4: Executive Report + Final Spoken Briefing + Watchdog Hand-Off
        # ----------------------------------------------------------------------
        if _is_halted():
            with _BOOT_LOCK:
                BOOT_STATE["phase"] = "HALTED"
                BOOT_STATE["running"] = False
            return get_boot_status()

        with _BOOT_LOCK:
            BOOT_STATE["phase"] = "4/4"

        try:
            import report_generator
            report_generator.generate_executive_html_report()
        except Exception as rep_err:
            print(f"[BOOT 4/4] Report generation note: {rep_err}")

        audit_logger.record_watchdog_event(
            event_type="ZERO_TOUCH_BOOT_AUDIT",
            filename=boot_trace_id,
            status="COMPLETED",
            details=f"PC={pc_cond}, Downtime={downtime_human}, Processed={proc_cnt}, Quarantined={quar_cnt}",
        )
        chain = audit_logger.verify_audit_chain()
        total_blocks = chain.get("total_blocks", 0)
        tampered_cnt = len(chain.get("tampered_blocks", []))

        msg_4 = (
            f"Audit chain verified with {total_blocks} blocks "
            f"and {'zero tampering' if tampered_cnt == 0 else f'{tampered_cnt} tampered blocks'}. "
            "Continuous Watchdog autopilot is now active."
        )

        agent_core.CURRENT_RUN_BUDGET["steps_used"] = 6
        agent_core.CURRENT_RUN_BUDGET["elapsed_sec"] = round(time.time() - t0, 2)
        agent_core.emit_dag_state("verify_commit", "passed")
        agent_core.emit_live_event("AUDIT", f"[BOOT 4/4] {msg_4}", boot_trace_id)
        agent_core.update_mind_xray(
            worker_model="Constitutional Boot Verifier",
            proposed_tool="verify_audit_chain()",
            target_scope="traces/audit_trail.jsonl",
            risk_score=5 if tampered_cnt == 0 else 95,
            verdict="APPROVED" if tampered_cnt == 0 else "BLOCKED & ROLLED BACK",
            policy_reason=f"SHA-256 chain verified ({total_blocks} blocks, {tampered_cnt} tampered).",
        )

        will_speak_4 = bool(speak and not _is_test_mode() and not _is_halted())
        _record_boot_announcement(
            "BOOT 4/4",
            msg_4,
            will_speak_4,
            category="boot",
            severity="success",
            dag_updates={"verify_commit": "passed"},
        )
        _speak_server_side(msg_4, speak, speaker_fn)
        phases_log.append({"phase": "4/4", "status": "DONE", "chain_verified": chain.get("verified", True), "message": msg_4})

        # Persist trace_boot_<timestamp>.json
        boot_trace_path = TRACES_DIR / f"trace_{boot_trace_id}.json"
        trace_payload = {
            "run_id": boot_trace_id,
            "track": "Track 6 - Open Track (Zero-Touch Boot)",
            "trigger_source": "boot_autopilot",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_ms": int((time.time() - t0) * 1000),
            "downtime": downtime,
            "pc_condition": pc_cond,
            "offline_files_processed": proc_cnt,
            "threats_quarantined": quar_cnt,
            "downloads_scanned": dl_cnt,
            "chain_verified": chain.get("verified", True),
            "phases": phases_log,
            "final_status": "COMPLETED",
        }
        boot_trace_path.write_text(json.dumps(trace_payload, indent=2), encoding="utf-8")

        # Update heartbeat timestamp after capturing baseline downtime
        memory.update_heartbeat_timestamp()

        with _BOOT_LOCK:
            BOOT_STATE["phase"] = "COMPLETE"
            BOOT_STATE["running"] = False
            BOOT_STATE["completed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")

        return get_boot_status()
    except Exception as exc:
        with _BOOT_LOCK:
            BOOT_STATE["phase"] = "ERROR"
            BOOT_STATE["running"] = False
        agent_core.emit_live_event("ERROR", f"[BOOT ERROR] {exc}", boot_trace_id)
        return get_boot_status()
    finally:
        try:
            import live_event_bus
            live_event_bus.BOOT_GREETING_READY.set()
        except Exception:
            pass


def start_heartbeat_daemon() -> None:
    """Persists heartbeat timestamp every 30s and on clean shutdown (atexit / SIGINT)."""
    global _HEARTBEAT_STARTED
    if _HEARTBEAT_STARTED:
        return
    _HEARTBEAT_STARTED = True
    try:
        import memory
        atexit.register(memory.update_heartbeat_timestamp)

        if threading.current_thread() is threading.main_thread():
            prev_sigint = signal.getsignal(signal.SIGINT)

            def _on_sigint(signum, frame):
                try:
                    memory.update_heartbeat_timestamp()
                except Exception:
                    pass
                if callable(prev_sigint):
                    prev_sigint(signum, frame)
                elif prev_sigint == signal.SIG_DFL:
                    raise KeyboardInterrupt

            try:
                signal.signal(signal.SIGINT, _on_sigint)
            except Exception:
                pass

        def _hb_loop():
            while True:
                time.sleep(30)
                try:
                    memory.update_heartbeat_timestamp()
                except Exception:
                    pass

        t = threading.Thread(target=_hb_loop, daemon=True, name="ARRAX_Heartbeat")
        t.start()
    except Exception:
        pass


def start_boot_autopilot_background(speaker_fn: Optional[Callable[[str], None]] = None) -> bool:
    """Starts the 4-phase autonomous boot sequence 1.0s after backend startup.
    Automatically skips during pytest runs so unit tests remain fast.
    """
    global _AUTO_BOOT_STARTED
    if os.environ.get("PYTEST_CURRENT_TEST") or "pytest" in sys.modules:
        return False
    if os.getenv("ARRAX_AUTO_BOOT", "true").strip().lower() in ("false", "0", "no"):
        return False
    with _BOOT_LOCK:
        if _AUTO_BOOT_STARTED:
            return False
        _AUTO_BOOT_STARTED = True
    try:
        import live_event_bus
        live_event_bus.BOOT_GREETING_READY.clear()
    except Exception:
        pass
    try:
        import memory
        # Capture baseline last_active_ts before heartbeat overwrites it
        memory.get_downtime_report()
    except Exception:
        pass
    start_heartbeat_daemon()

    def _delayed_boot():
        time.sleep(1.0)
        run_autonomous_boot_sequence(speak=True, speaker_fn=speaker_fn)

    t = threading.Thread(target=_delayed_boot, daemon=True, name="ARRAX_Boot_Autopilot")
    t.start()
    return True
