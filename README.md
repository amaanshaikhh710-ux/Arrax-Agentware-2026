# ⚡ ARRAX A.I — Autonomous Voice & Local Windows OS Diagnostics, Self-Healing & Workspace Operator

> **Agentware 2026 (72-Hour Hackathon) — Track 6: Open Track**  
> **Contender for "Best Kill Switch" Award (+4 Safety Bonus Points)**  
> **Partner Challenges: Keenable Search**  
> **Target Rig**: ASUS TUF A15 (AMD Ryzen 7 8445HS + NVIDIA GeForce RTX 3050 4GB VRAM, Windows 11)

[![Track 6: Open Track](https://img.shields.io/badge/Agentware_2026-Track_6:_Open_Track-00f0ff?style=for-the-badge&logo=target)](https://github.com/amaanshaikhh710-ux/ARRAX-AI-DESKTOP-ASSISTANT)
[![Safety Bonus](https://img.shields.io/badge/Safety_Bonus-+4_Points_Award-ff003c?style=for-the-badge&logo=shield)](https://github.com/amaanshaikhh710-ux/ARRAX-AI-DESKTOP-ASSISTANT)
[![Hardware Lock](https://img.shields.io/badge/RTX_3050-4GB_VRAM_Locked-76b900?style=for-the-badge&logo=nvidia)](https://github.com/amaanshaikhh710-ux/ARRAX-AI-DESKTOP-ASSISTANT)

---

## ⚡ <5-Minute Judge Quickstart (Zero API Keys Required)

Judges can verify ARRAX A.I end-to-end immediately without configuring external credentials:

```bash
# 1. Clone repository and install dependencies
git clone https://github.com/amaanshaikhh710-ux/ARRAX-AI-DESKTOP-ASSISTANT.git
cd ARRAX-AI-DESKTOP-ASSISTANT
pip install -r requirements.txt

# 2. Run instant 100% Zero-Key verification test suite (10 seconds)
python trap_pack_runner.py
python verify_full_system.py

# 3. Launch live HUD Dashboard
python backend.py
# Opens automatically at: http://127.0.0.1:5000
```

> **Judge Note on Zero-Key Execution**: ARRAX automatically falls back to **Deterministic Zero-Key Sandbox Mode** and local SQLite (`arrax_local.db`). All tools, financial CSV reconciliation, Trap Pack injection firewalls, Kill Switch rollbacks, and SHA-256 audit ledgers operate 100% natively offline out-of-the-box. Optional keys (`GENAI_API_KEY`, `GROQ_API_KEY`, `KEENABLE_API_KEY`) can be placed in `.env` if desired.

### 🎙️ Signature Track 6 Run: Zero-Touch Autonomous Boot & Offline Downtime Catch-Up
The moment `python backend.py` launches (with **zero clicks or keyboard input**), `boot_autopilot.py` executes a 4-phase unattended startup audit:
1. **`[BOOT 1/4]` Time-Aware Voice Greeting & Downtime Calculation**: Greets Amaan sir by time of day and reports exact offline downtime since the last heartbeat in `memory.json` / SQLite.
2. **`[BOOT 2/4]` Live PC Hardware & OS Condition Audit**: Evaluates CPU %, RAM %, Battery %, Disk free space, and neural engine readiness (`OPTIMAL` / `MODERATE LOAD` / `HIGH LOAD WARNING`).
3. **`[BOOT 3/4]` Offline Downtime Catch-Up**: Processes pending files in scoped Drop Zones (`ARRAX_Inbox/`, `~/Desktop/ARRAX_Drop/`, `~/Documents/ARRAX_Tasks/`) and audits recent `~/Downloads/` delta strictly read-only.
4. **`[BOOT 4/4]` Executive HTML Report & Watchdog Hand-Off**: Regenerates `ARRAX_Completed/EXECUTIVE_MORNING_REPORT.html`, verifies the SHA-256 audit chain, speaks the final briefing, and saves `traces/trace_boot_<timestamp>.json`.

---

## 🏆 Executive Summary for Hackathon Judges

**ARRAX A.I** is an unattended, multi-step **Autonomous Windows OS Diagnostics, Self-Healing & Developer Workspace Operator** designed from the ground up for developer workstations. Unlike simple chatbots, ARRAX operates directly against real local Windows OS subsystems, filesystems, and developer workspaces via a genuine **ReAct (Reasoning + Acting)** execution loop.

It runs locally on an **ASUS TUF A15** under a strict **4GB VRAM Hardware Lock** (`num_ctx=4096`, VRAM allocation capped at < 2.5 GB), cascading across Local Ollama (`qwen2.5:3b`, `qwen2.5-coder:3b`, `moondream`), OmniRoute, Groq, Google Gemini, and a deterministic offline engine.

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
| **3. Reliability & Trap Pack** | **20%** | **100% Trap Pack Survival**: <br>1. **Prompt Injection Firewall**: Neutralizes hostile system overrides and credential exfiltration (`.env`, `webhook.site`).<br>2. **Conflicting Voice Resolver**: Resolves speech transcript self-contradictions (e.g. *"delete all, wait no shut down, scratch that, check CPU"*).<br>3. **Corrupted Data Recovery**: Isolates malformed JSON/CSV inside `<untrusted_data>` delimiters without crashing. |
| **4. Engineering Quality** | **15%** | **Hybrid Hardware-Locked Architecture**: Local Ollama (`qwen2.5:3b`, `qwen2.5-coder:3b`, `moondream`) with strict 4GB VRAM lock + Cloud Fallback (OmniRoute / Groq / `gemini-2.5-flash`) + Offline Deterministic Engine. Automatic **SQLite Fallback (`arrax_local.db`)** guarantees zero DB setup friction. |
| **5. Safety Bonus (+4 Pts)** | **BONUS** | **"Best Kill Switch" Award Contender**: High-visibility HUD emergency button + global hotkeys (`ESC` / `Ctrl+Shift+K`) + `/api/kill` endpoint + Dead-Man 20s hang auto-kill + Atomic Time-Machine rollback restoring disk artifacts and closing task-spawned processes. |

---

## 🛡️ "Best Kill Switch" Award & Safety Architecture

ARRAX implements an industry-grade safety perimeter designed specifically for autonomous OS agents:

1. **Millisecond Thread-Safe Execution Abort**:
   - `kill_switch.trigger_kill_switch()` instantly sets a thread-safe `KILL_EVENT`, halting the ReAct loop before any new tool call can execute.
2. **Subprocess Tree Termination**:
   - Tracks all spawned child processes in `ACTIVE_SUBPROCESSES`. On trigger, immediately calls `.terminate()` and `.kill()` on any running terminal/python processes.
3. **Dead-Man's Timer**:
   - Synchronous terminal executions are constrained to a strict 20-second timeout. Any hung command automatically trips the Kill Switch and triggers an atomic rollback.
4. **Time-Machine Snapshot Rollback**:
   - Pre-execution snapshots protect `projects/` and `ARRAX_Projects/`. Rolling back completely deletes newly written files/folders and closes task-launched VS Code windows.
5. **Judge-Verifiable Audit Trail**:
   - Every run appends an immutable block to `traces/audit_trail.jsonl` secured by SHA-256 hash chains. Judges can verify cryptographic integrity via `GET /api/traces/verify`.

---

## 🚀 Key Commands for Verification

```bash
# Run pytest test suite (17 tests)
pytest tests/test_agentware.py -v

# Run full 9-point system verification
python verify_full_system.py

# Run Trap Pack benchmark tests
python trap_pack_runner.py

# Start live HUD backend
python backend.py
```
