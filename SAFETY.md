# ARRAX A.I — Safety & Defensive Architecture

**Agentware 2026 Bonus Submission — Best Kill Switch ($100)**  
*Code-Enforced Dual-Layer Protection, Dead-Man Auto-Kill, & Cryptographic Audit Ledger*

---

## Pillar 1: Guardrails & Defensive Firewalls

### 1. Multi-Encoding Trap Pack Shield (`permissions.py`)
ARRAX deploys defensive decoders capable of identifying hostile prompt injection attempts disguised across multiple evasion vectors:
- **Base64 Decode**: Detects and decodes obfuscated base64 payloads prior to intent evaluation.
- **Zero-Width Character Stripper**: Sanitizes invisible Unicode delimiters used to hide jailbreaks.
- **Recursive JSON Unpacking**: Unpacks nested JSON structures to reveal hidden injection strings.
- **Pattern Matcher**: Flags system override keywords, credential harvesting prompts, and unauthorized file access commands.

### 2. Hard Path Perimeter Firewall
Commands targeting protected operating system roots or security credentials are strictly blocked by code:
- Blocked paths: `C:\Windows`, `System32`, `.env`, `.ssh`, `id_rsa`, root drive format utilities.
- Violations trigger an immediate security alert and audit ledger entry.

### 3. Voice Self-Contradiction Resolver
Spoken instructions containing reversals (e.g., *"create a test folder, wait no scratch that, check diagnostics"*) are parsed using contradiction grammars. Cancelled clauses are discarded, executing only the user's final intended action.

### 4. Safe Mode Blast-Radius Gate
When `SAFE_MODE=True` (default), high-impact modifications and destructive filesystem operations require explicit user approval.

---

## Pillar 2: Live Observability & Telemetry

### 1. 6-Node Visual DAG Pipeline
Every agent cycle emits real-time state transitions through a 6-node Directed Acyclic Graph:
```
[TRIGGER_INBOX] -> [TRAP_SHIELD] -> [SNAPSHOT] -> [ROUTER_REASONING] -> [AUDITOR_GATE] -> [VERIFY_COMMIT]
```
Each node's status (`ACTIVE`, `PASSED`, `BLOCKED`) is broadcast live to the frontend HUD.

### 2. Live Telemetry Stream
The backend streams structured events over `/api/events` (or polling fallback), providing execution details, latency metrics, and security notifications.

### 3. Execution Budget Meter
ARRAX enforces an execution budget per task:
- Maximum step count (default: 6 steps per run).
- Subprocess timeout cap (maximum: 20 seconds).
- Resource monitoring via `psutil`.

---

## Pillar 3: Kill Switch & Time-Machine Rollback

### 1. Multi-Vector Activation
The Kill Switch can be engaged through multiple independent channels:
- **UI HUD**: Prominent emergency Kill Switch button on the main dashboard.
- **Hardware Keyboard Escape**: Global `ESC` key monitoring.
- **Dead-Man's Timer**: Automatically engages if a background subprocess exceeds 20 seconds without completion, or if 2 consecutive security violations occur.
- **Remote Telegram Endpoint**: `/kill` webhook trigger for remote emergencies.

### 2. Atomic Snapshot Rollback (`snapshot_manager.py`)
Before executing any generation or file-writing task:
1. ARRAX records a pre-run snapshot manifest of the workspace.
2. Upon Kill Switch engagement (`auto_rollback=True`):
   - All tracked background subprocesses are immediately terminated.
   - Any spawned VS Code or editor windows launched by the task are closed.
   - Newly generated files and directories created during the run are purged from disk.
   - Clean state is restored and logged to the audit ledger.

---

## Pillar 4: Cryptographic Audit Trail

### 1. Thread-Safe SHA-256 Chained Ledger (`audit_logger.py`)
All system actions, tool calls, security blocks, and rollback events are appended to `traces/audit_trail.jsonl`:
- Each block contains: `index`, `timestamp`, `run_id`, `event_type`, `details`, `previous_hash`, and `block_hash`.
- The block hash is computed over all block fields using SHA-256.
- The genesis block begins with a fixed null hash (`0000000000000000000000000000000000000000000000000000000000000000`).

### 2. Judge-Verifiable Verification Endpoint
Judges can verify the complete ledger integrity via:
- Endpoint: `GET /api/traces/verify`
- CLI check: `python -c "import audit_logger; print(audit_logger.verify_audit_chain())"`
- Returns: `verified: True`, total block count, and confirms zero tampered blocks.
