# ARRAX A.I — Technical Architecture & Agent Specification

**Agentware 2026 Submission — Track 6: Open Track**  
*Autonomous Unattended Windows OS & Back-Office Guardian*

---

## 1. Executive Summary & Design Philosophy

ARRAX A.I is an agentic desktop operating assistant engineered to execute complex, multi-step system automation, software engineering tasks, and back-office financial reconciliation unattended overnight. Unlike naive scripting bots, ARRAX incorporates code-enforced security perimeters, a dual-layer Trap Pack defense firewall, atomic snapshot rollbacks, and a judge-verifiable SHA-256 cryptographic audit ledger.

### Signature Track 6 Unattended Flow: Zero-Touch Autonomous Boot (`boot_autopilot.py`)
On startup (`python backend.py`), ARRAX automatically runs a 4-phase unattended boot sequence without user input:
1. **Time-Aware Voice Greeting & Downtime Delta**: Reads persisted `last_active_utc` heartbeat (`memory.py`) and announces exact offline downtime.
2. **Live OS & Hardware Condition Audit**: Inspects CPU, RAM, Battery, Disk, and AI Engine readiness.
3. **Offline Downtime Catch-Up (`scan_offline_delta`)**: Safely processes Drop Zones (`ARRAX_Inbox/`, `Desktop/ARRAX_Drop/`, `Documents/ARRAX_Tasks/`) and performs read-only security scanning on recent `Downloads/` files.
4. **Executive HTML Report & Audit Hand-Off**: Regenerates `ARRAX_Completed/EXECUTIVE_MORNING_REPORT.html`, verifies the SHA-256 ledger, logs `traces/trace_boot_<timestamp>.json`, and hands off to the continuous Watchdog daemon.

---

## 2. ReAct Cognitive Loop

ARRAX operates on a structured **Reasoning + Action (ReAct)** cognitive loop executing up to a maximum step budget per workflow:

1. **Trigger & Intent Intake (`TRIGGER_INBOX`)**: Raw natural language commands or autonomous cron schedules are ingested and normalized.
2. **Security & Trap Pack Screening (`TRAP_SHIELD`)**: Inputs undergo multi-encoding analysis for direct and indirect prompt injections before any LLM or system call.
3. **Pre-Execution Snapshot (`SNAPSHOT`)**: Pre-task workspace state is captured to enable atomic rollback if halted.
4. **Router Reasoning & Execution (`ROUTER_REASONING`)**: Multi-AI cascade selects the optimal model tier to emit structured thought, tool selection, and argument schemas.
5. **Auditor Consensus Gate (`AUDITOR_GATE`)**: Proposed tool actions are vetted against permission tiers (`SAFE`, `ADMIN`, `DANGEROUS`).
6. **Execution & Observation (`VERIFY_COMMIT`)**: Tool results are recorded, updated in short/long-term memory, and stored in the cryptographic audit trail.

---

## 3. Multi-AI Cascade Architecture

ARRAX features a zero-crash, 5-tier intelligent fallback cascade:

1. **Tier 1 — Local GPU Inference (Ollama)**:
   - Primary: `qwen2.5:3b` for rapid intent routing.
   - Coding: `qwen2.5-coder:3b` for project scaffolding and unit tests.
   - Vision: `moondream` for local desktop screen OCR and visual element analysis.
2. **Tier 2 — Local Gateway (OmniRoute)**:
   - Connects to `http://localhost:20128/v1/chat/completions` for local network routing.
3. **Tier 3 — Fast Cloud Inference (Groq Cloud)**:
   - Ultra-low latency OpenAI-compatible completions via `llama-3.3-70b-versatile`.
4. **Tier 4 — Advanced Cloud Fallback (Google Gemini Cloud)**:
   - Official `google-genai` SDK using `gemini-2.5-flash` for high-complexity reasoning.
5. **Tier 5 — Zero-Key Deterministic Sandbox Mode**:
   - Guaranteed offline execution mode requiring 0 API keys and 0 internet connections.
   - Maps system intents to tools deterministically via heuristics and regex patterns.

---

## 4. Self-Evolving Neural Playbook

ARRAX continuously evolves its execution paths using a dynamic JSON knowledge base (`neural_playbook.json`). When a complex multi-step workflow completes with 100% test success, the sequence is saved as a verified pattern, reducing subsequent reasoning latency by up to 60%.

---

## 5. Multi-Folder Scoped Watchdog Daemon

Running as an autonomous background daemon, `watchdog_daemon.py` monitors critical local directories:
- `ARRAX_Inbox/`
- User Downloads (`~/Downloads`)
- User Desktop (`~/Desktop` & `~/OneDrive/Desktop`)
- User Documents (`~/Documents` & `~/OneDrive/Documents`)

**Capabilities**:
- Financial CSV Cleaning: Strips corrupt records (`NaN`, `NULL`, negative anomalies, invalid dates), computes totals, and writes timestamped reconciliation reports.
- Threat Quarantine: Identifies malicious files containing indirect prompt injections, routing them to `ARRAX_Quarantine/` without executing their instructions.

---

## 6. Autonomous Cron Scheduler

`scheduler_engine.py` provides recurring background automation:
- Periodic overnight directory scans.
- Health diagnostics checkups.
- Execution history persisted in SQLite database.

---

## 7. Tool Registry & Permission Tiers

| Tool Identifier | Permission Tier | Operational Purpose |
| :--- | :--- | :--- |
| `get_system_diagnostics` | `SAFE` | Real-time CPU, RAM, battery, and top process metrics. |
| `capture_and_analyze_screen`| `SAFE` | Desktop screenshot capture and VLM inspection. |
| `inspect_directory_or_file` | `SAFE` | File and directory structure validation. |
| `write_workspace_report` | `SAFE` | Markdown and structured data report generation. |
| `open_application` | `SAFE` | Desktop application launcher. |
| `open_folder` | `SAFE` | Windows explorer folder navigator. |
| `search_web_or_youtube` | `SAFE` | Web search queries with browser fallback. |
| `run_watchdog_batch` | `SAFE` | Autonomous directory reconciliation and file cleaning. |
| `search_web_keenable` | `SAFE` | Keenable Partner intelligent search with Zero-Key fallback. |
| `generate_and_verify_code_project` | `ADMIN` | Multi-file code generation with automatic unit tests. |
| `execute_safe_terminal` | `ADMIN` | Subprocess execution with 20s Dead-Man auto-kill. |

---

## 8. Honest Limitations

- **Platform Specifics**: Automation paths are deeply tailored to Windows 10/11 using PowerShell and Win32 interfaces.
- **Local VLM Memory**: Screen parsing with local `moondream` performs best on dedicated GPUs with $\ge 4\text{ GB}$ VRAM.
- **Network Boundaries**: Live web scraping depends on internet availability; air-gapped judge systems automatically run in Zero-Key Sandbox mode.
