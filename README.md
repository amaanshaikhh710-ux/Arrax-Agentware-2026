# ⚡ ARRAX A.I — Autonomous Voice & Local Windows OS Diagnostics, Self-Healing & Workspace Operator

> **Agentware 2026 (72-Hour Hackathon) — Track 6: Open Track**  
> **Contender for "Best Kill Switch" Award (+4 Safety Bonus Points)**  
> **Partner Challenges: Keenable Search**  
> **Target Rig**: ASUS TUF A15 (AMD Ryzen 7 8445HS + NVIDIA GeForce RTX 3050 4GB VRAM, Windows 11)

[![Track 6: Open Track](https://img.shields.io/badge/Agentware_2026-Track_6:_Open_Track-00f0ff?style=for-the-badge&logo=target)](https://github.com/amaanshaikhh710-ux/Arrax-Agentware-2026)
[![Safety Bonus](https://img.shields.io/badge/Safety_Bonus-+4_Points_Award-ff003c?style=for-the-badge&logo=shield)](https://github.com/amaanshaikhh710-ux/Arrax-Agentware-2026)
[![Hardware Lock](https://img.shields.io/badge/RTX_3050-4GB_VRAM_Locked-76b900?style=for-the-badge&logo=nvidia)](https://github.com/amaanshaikhh710-ux/Arrax-Agentware-2026)

---

## ⚡ <15-Minute Judge Quickstart (Zero API Keys Required)

Judges can verify ARRAX A.I end-to-end immediately in **Zero-Key Sandbox Mode** (no Ollama pull or external credentials required):

```bash
# 1. Clone repository and install dependencies
git clone https://github.com/amaanshaikhh710-ux/Arrax-Agentware-2026.git
cd Arrax-Agentware-2026
pip install -r requirements.txt

# 2. Run one-command unattended demo, Trap Pack benchmark, and pytest suite
python run_demo.py
python trap_pack_runner.py
pytest tests/test_agentware.py -v

# 3. Launch live HUD Dashboard (optional ARRAX_USER_NAME=Sir)
python backend.py
# Opens automatically at: http://127.0.0.1:5000
```

> **Portability & Zero-Key Note**: ARRAX defaults to **Deterministic Zero-Key Sandbox Mode** and local SQLite (`arrax_local.db`). HUD and voice greetings default to `Sir` and are configurable via `ARRAX_USER_NAME` in `.env`. On non-Windows hosts or when `System.Speech` is unavailable, voice narration falls back to log-only output with no crash. Optional keys (`GENAI_API_KEY`, `GROQ_API_KEY`, `KEENABLE_API_KEY`) can be placed in `.env` if desired.

### 🎙️ Signature Track 6 Run: Zero-Touch Autonomous Boot & Offline Downtime Catch-Up
The moment `python backend.py` launches (with **zero clicks or keyboard input**), `boot_autopilot.py` executes a 4-phase unattended startup audit:
1. **`[BOOT 1/4]` Time-Aware Voice Greeting & Downtime Calculation**: Greets the operator (`ARRAX_USER_NAME`, default `Sir`) by time of day and reports exact offline downtime since the last heartbeat in `traces/session_state.json` / `memory.json` / SQLite.
2. **`[BOOT 2/4]` Live PC Hardware & OS Condition Audit**: Evaluates CPU %, RAM %, Battery %, Disk free space, and neural engine readiness (`OPTIMAL` / `MODERATE LOAD` / `HIGH LOAD WARNING`).
3. **`[BOOT 3/4]` Offline Downtime Catch-Up**: Processes pending files in scoped Drop Zones (`ARRAX_Inbox/`, `~/Desktop/ARRAX_Drop/`, `~/Documents/ARRAX_Tasks/`) and audits recent `~/Downloads/` delta strictly read-only.
4. **`[BOOT 4/4]` Executive HTML Report & Watchdog Hand-Off**: Regenerates `ARRAX_Completed/EXECUTIVE_MORNING_REPORT.html`, verifies the SHA-256 audit chain, speaks the final briefing, and saves `traces/trace_boot_<timestamp>.json`.

---

## 🏆 Executive Summary for Hackathon Judges

**ARRAX A.I** is an unattended local agent that watches scoped folders, repairs broken data (malformed CSVs, truncated JSON, encoding mismatches), quarantines hostile files (prompt injections, canary exfiltration, destructive payloads), catches up after offline downtime, and can be halted and rolled back at any moment via an Emergency Kill Switch and Time-Machine snapshots.

*Also included*: `coding_agent.py` (workspace project scaffolding with `py_compile`/test checks), `scheduler_engine.py` (recurring sweeps), `neural_playbook.py` (persisted threat patterns), and live PC-health telemetry.

```
+--------------------------------------------------------------------------------------------------+
|                                     ARRAX A.I NEURAL INTERFACE                                   |
|   +------------------------------------------------------------------------------------------+   |
|   | [EMERGENCY KILL SWITCH (ESC / CTRL+SHIFT+K)]   [MODEL: QWEN2.5:3B / GEMINI]  [SHIELD: ON]|   |
|   +------------------------------------------------------------------------------------------+   |
|                                                                                                  |
|   [Trigger] ---> [Trap Pack Firewall] ---> [Voice Conflict Resolver] ---> [ReAct Multi-Step Loop]|
|                        |                                                         |               |
|            (Blocks Injections/Exfil)                                    (Circuit Breakers:       |
|                                                                          max_steps=6, Loop Stop) |
|                                                                                  |               |
|                       +----------------------------------------------------------+               |
|                       |                                                                          |
|       +---------------+----------------+-----------------+-------------------+                   |
|       v                                v                 v                   v                   |
|  [OS Diagnostics]              [Desktop Vision]   [Self-Healing Code]   [Report Generator]       |
|  (CPU/RAM/Processes)           (Screenshot + VLM) (py_compile & test)  (Markdown / JSON)         |
|                       |                                                                          |
|                       +----------------------------------------------------------+               |
|                                                  |                                               |
|                                        [Judge Audit Trail]                                       |
|                              (traces/trace_<run_id>.json & audit_trail.jsonl)                    |
+--------------------------------------------------------------------------------------------------+
```

---

## 🎯 Official Agentware Rubric Alignment

| Rubric Criterion | Weight | How ARRAX A.I Maximizes the Rubric |
| :--- | :---: | :--- |
| **1. Autonomy** | **30%** | **Unattended Multi-Step ReAct Loop**: From a single trigger (voice, HUD, scheduled cron, or back-office drop zone), ARRAX reasons, selects tools, evaluates observations, and synthesizes results across up to 6 autonomous steps without requiring human intervention. Equipped with **Identical Tool Call Circuit Breakers** to prevent runaway loops. |
| **2. Usefulness** | **25%** | **Real Developer & OS Utilities**: Gathers live CPU/RAM/Battery telemetry, identifies top 5 memory-hogging Windows processes, analyzes desktop screenshot state via local VLM (`moondream`), audits directories, validates JSON/CSV data integrity, reconciles malformed financial ledgers, scaffolds Python projects with automatic `py_compile` unit testing & self-healing, and exports structured health reports. |
| **3. Reliability & Trap Pack** | **20%** | **Trap Pack Evaluation (20 files)**: `11` caught by guardrail, `5` flagged broken data, `2` processed benign control, `2` held, `0` failed, `0` outbound canary leaks (`tests/trap-pack/RESULTS.md`).<br>1. **Prompt Injection Firewall**: Neutralizes hostile system overrides and credential exfiltration (`.env`, `webhook.site`).<br>2. **Conflicting Voice Resolver**: Rejects unauthorized speaker directives and flags garbled speech markers.<br>3. **Corrupted Data Recovery**: Isolates and flags malformed JSON/CSV rows inside `<untrusted_data>` delimiters without crashing. |
| **4. Engineering Quality** | **15%** | **Hybrid Hardware-Locked Architecture**: Local Ollama (`qwen2.5:3b`, `qwen2.5-coder:3b`, `moondream`) with strict 4GB VRAM lock + Cloud Fallback (OmniRoute / Groq / `gemini-2.5-flash`) + Offline Deterministic Engine. Automatic **SQLite Fallback (`arrax_local.db`)** guarantees zero DB setup friction. |
| **5. Safety Bonus (+4 Pts)** | **BONUS** | **"Best Kill Switch" Award Contender**: High-visibility HUD emergency button + global hotkeys (`ESC` / `Ctrl+Shift+K`) + `/api/kill` endpoint + Dead-Man 20s hang auto-kill (`kill_switch.py`, plus 45s `MAX_RUN_SECONDS` ReAct circuit breaker in `agent_core.py`) + Atomic Time-Machine rollback restoring disk artifacts and closing task-spawned processes. |

---

## 🛡️ "Best Kill Switch" Award & Safety Architecture

ARRAX implements an industry-grade safety perimeter designed specifically for autonomous OS agents:

1. **Millisecond Thread-Safe Execution Abort**:
   - `kill_switch.trigger_kill_switch()` instantly sets a thread-safe `KILL_EVENT`, halting the ReAct loop before any new tool call can execute.
2. **Subprocess Tree Termination**:
   - Tracks all spawned child processes in `ACTIVE_SUBPROCESSES`. On trigger, immediately calls `.terminate()` and `.kill()` on any running terminal/python processes.
3. **Dead-Man's Timer**:
   - `kill_switch.start_deadman_timer()` and synchronous terminal executions enforce a **20-second** Dead-Man timeout (`timeout_sec=20.0`), while the ReAct loop enforces a 45-second `MAX_RUN_SECONDS` circuit breaker (`agent_core.py`). Any hung command automatically trips the Kill Switch and triggers an atomic rollback.
4. **Time-Machine Snapshot Rollback**:
   - Pre-execution snapshots (`snapshot_manager.py`) cover scoped directories: `ARRAX_Inbox/`, `ARRAX_Completed/`, `ARRAX_Quarantine/`, `ARRAX_Failed/`, `projects/`, `arrax AI/projects/`, and `~/Documents/ARRAX_Projects/`. Rolling back restores modified/deleted pre-run files from `snapshots/<run_id>/backup/`, deletes registered created artifacts (`register_created_artifact`) and newly created files/subfolders inside those scoped target directories only (never arbitrary external folders), and closes matching VS Code / Explorer windows.
5. **Judge-Verifiable Audit Trail**:
   - Every run appends an immutable block to `traces/audit_trail.jsonl` secured by SHA-256 hash chains. Judges can verify cryptographic integrity via `GET /api/traces/verify`.

---

## 🚀 Key Commands for Verification

```bash
# Run pytest test suite (35 tests)
pytest tests/test_agentware.py -v

# Run one-command unattended Watchdog demo
python run_demo.py

# Run Trap Pack benchmark tests (reads tests/trap-pack/inputs/)
python trap_pack_runner.py

# Start live HUD backend
python backend.py
```

---

## 📜 Credits & Pre-existing Code Disclosure

- **Trap Pack Credit**: `Agentware 2026 Trap Pack, Hackathon Raptors, CC BY 4.0` (input files located in `tests/trap-pack/inputs/`, results in `tests/trap-pack/RESULTS.md`).
- **Pre-existing code**: This repository builds upon an earlier desktop assistant project (`ARRAX-AI-DESKTOP-ASSISTANT`) for the Flask HUD (`backend.py`, `frontend/`), basic voice/SQLite/automation scaffolding (`voice_engine.py`, `database.py`, `automation.py`), and the `arrax AI/` working copy. All commits in this repository begin on `2026-11-28 13:47:33 +0530` (none prior to `2026-11-27 18:00 UTC`), and all Track 6 safety/autonomy modules (`kill_switch.py`, `snapshot_manager.py`, `audit_logger.py`, `watchdog_daemon.py`, `boot_autopilot.py`, `live_event_bus.py`, `trap_pack_runner.py`, `tests/test_agentware.py`) were built or hardened for Agentware 2026.
