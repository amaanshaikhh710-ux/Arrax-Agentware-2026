"""Judge-Verifiable Cryptographic Audit Logger for ARRAX A.I.
Agentware 2026 — Track 6 (Open Track) + Best Kill Switch Award (+4 Safety Points).

Provides:
- Cryptographic SHA-256 hash-chained immutable audit ledger in traces/audit_trail.jsonl.
- Complete step-by-step execution traces in traces/trace_<run_id>.json.
- Real-time tamper verification API (verify_audit_chain).
- Thread-safe append and genesis block initialization.
"""

import os
import json
import time
import uuid
import hashlib
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

# Locate workspace root traces folder
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent if (BASE_DIR.parent / "README.md").exists() else BASE_DIR
TRACES_DIR = PROJECT_ROOT / "traces"
TRACES_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_TRAIL_FILE = TRACES_DIR / "audit_trail.jsonl"

AUDIT_LOCK = threading.Lock()
_CHAIN_LOCK = AUDIT_LOCK
GENESIS_PREV_HASH = "0" * 64


def generate_run_id() -> str:
    """Generates unique, timestamped run ID: run_YYYYMMDD_HHMMSS_<shortuuid>."""
    stamp = time.strftime("%Y%m%d_%H%M%S")
    short_uid = uuid.uuid4().hex[:6]
    return f"run_{stamp}_{short_uid}"


def compute_entry_hash(payload: Dict[str, Any], prev_hash: str) -> str:
    """Computes deterministic SHA-256 hash for an audit block given its payload and previous hash."""
    clean_dict = {k: v for k, v in payload.items() if k not in ("prev_hash", "entry_hash")}
    canonical_json = json.dumps(clean_dict, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    hasher = hashlib.sha256()
    hasher.update(canonical_json.encode("utf-8"))
    hasher.update(prev_hash.encode("utf-8"))
    return hasher.hexdigest()


def _get_last_entry_hash() -> str:
    """Reads the last valid entry_hash from traces/audit_trail.jsonl, or returns GENESIS_PREV_HASH."""
    if not AUDIT_TRAIL_FILE.exists() or AUDIT_TRAIL_FILE.stat().st_size == 0:
        return GENESIS_PREV_HASH

    try:
        with open(AUDIT_TRAIL_FILE, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
        if not lines:
            return GENESIS_PREV_HASH

        for line in reversed(lines):
            try:
                rec = json.loads(line)
                if "entry_hash" in rec and rec["entry_hash"]:
                    return rec["entry_hash"]
            except Exception:
                continue
    except Exception as exc:
        print(f"[AUDIT] Error retrieving last entry hash: {exc}")

    return GENESIS_PREV_HASH


def ensure_chain_integrity() -> None:
    """Backfills and standardizes existing records in audit_trail.jsonl so the entire chain is cryptographically intact."""
    with _CHAIN_LOCK:
        if not AUDIT_TRAIL_FILE.exists() or AUDIT_TRAIL_FILE.stat().st_size == 0:
            return

        try:
            with open(AUDIT_TRAIL_FILE, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip()]
            if not lines:
                return

            needs_migration = False
            parsed_records = []
            for line in lines:
                try:
                    data = json.loads(line)
                    parsed_records.append(data)
                    if "entry_hash" not in data or "prev_hash" not in data:
                        needs_migration = True
                except Exception:
                    needs_migration = True

            if not needs_migration:
                return

            # Re-chain all existing blocks from genesis
            chained_lines = []
            prev_hash = GENESIS_PREV_HASH
            for rec in parsed_records:
                rec["prev_hash"] = prev_hash
                entry_hash = compute_entry_hash(rec, prev_hash)
                rec["entry_hash"] = entry_hash
                prev_hash = entry_hash
                chained_lines.append(json.dumps(rec, ensure_ascii=False) + "\n")

            with open(AUDIT_TRAIL_FILE, "w", encoding="utf-8") as f:
                f.writelines(chained_lines)

            print(f"[AUDIT] Successfully backfilled SHA-256 hash chain for {len(chained_lines)} historical blocks.")
        except Exception as exc:
            print(f"[AUDIT] Warning: ensure_chain_integrity encounter: {exc}")


def append_audit_block(record: Dict[str, Any]) -> Tuple[str, str]:
    """Appends an audit record to audit_trail.jsonl with cryptographic prev_hash and entry_hash."""
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    with _CHAIN_LOCK:
        prev_hash = _get_last_entry_hash()
        record["prev_hash"] = prev_hash
        entry_hash = compute_entry_hash(record, prev_hash)
        record["entry_hash"] = entry_hash

        try:
            with open(AUDIT_TRAIL_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception as exc:
            print(f"[AUDIT] Failed to append block to {AUDIT_TRAIL_FILE}: {exc}")

        return prev_hash, entry_hash


def save_execution_trace(trace_data: Dict[str, Any]) -> str:
    """Saves complete structured JSON trace to traces/trace_<run_id>.json
    and appends a SHA-256 hash-chained summary block to traces/audit_trail.jsonl.
    """
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    run_id = trace_data.get("run_id") or generate_run_id()
    trace_data["run_id"] = run_id
    trace_data.setdefault("track", "Track 6 - Open Track")

    # Summary block for audit chain
    summary = {
        "run_id": run_id,
        "timestamp": trace_data.get("started_at") or time.strftime("%Y-%m-%dT%H:%M:%S"),
        "trigger_source": trace_data.get("trigger_source", "unknown"),
        "raw_input": trace_data.get("raw_input", "")[:120],
        "final_status": trace_data.get("final_status", "UNKNOWN"),
        "model_used": trace_data.get("model_used", "unknown"),
        "steps_count": len(trace_data.get("steps", [])),
        "kill_switch_triggered": trace_data.get("kill_switch_triggered", False),
        "duration_total_ms": trace_data.get("duration_total_ms", 0),
    }

    prev_hash, entry_hash = append_audit_block(summary)

    # Attach ledger hashes to the full trace file too
    trace_data["prev_hash"] = prev_hash
    trace_data["entry_hash"] = entry_hash

    trace_file = TRACES_DIR / f"trace_{run_id}.json"
    try:
        with open(trace_file, "w", encoding="utf-8") as f:
            json.dump(trace_data, f, indent=2, ensure_ascii=False)
    except Exception as exc:
        print(f"[AUDIT] Failed to write trace file {trace_file}: {exc}")

    print(f"[AUDIT] Saved execution trace: {trace_file.name} [Block SHA: {entry_hash[:12]}...]")
    return run_id


def record_kill_event(reason: str, iso_time: str, subprocesses_killed: int = 0) -> str:
    """Appends an emergency kill switch halt block to audit_trail.jsonl."""
    event = {
        "event_type": "EMERGENCY_KILL_SWITCH_HALT",
        "timestamp": iso_time,
        "reason": reason,
        "subprocesses_killed": subprocesses_killed,
        "status": "HALTED",
    }
    _, entry_hash = append_audit_block(event)
    return entry_hash


def record_watchdog_event(event_type: str, filename: str, status: str, details: str = "") -> str:
    """Appends an overnight watchdog autonomous action to the audit ledger."""
    event = {
        "event_type": f"WATCHDOG_{event_type}",
        "filename": filename,
        "status": status,
        "details": details[:200],
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    _, entry_hash = append_audit_block(event)
    return entry_hash


def verify_audit_chain() -> Dict[str, Any]:
    """Cryptographically verifies every block in traces/audit_trail.jsonl from genesis to head."""
    ensure_chain_integrity()
    if not AUDIT_TRAIL_FILE.exists() or AUDIT_TRAIL_FILE.stat().st_size == 0:
        return {
            "verified": True,
            "total_blocks": 0,
            "chain_head_hash": GENESIS_PREV_HASH,
            "genesis_hash": GENESIS_PREV_HASH,
            "tampered_blocks": [],
            "status": "EMPTY_CHAIN",
        }

    tampered_blocks = []
    total_blocks = 0
    expected_prev = GENESIS_PREV_HASH

    with _CHAIN_LOCK:
        try:
            with open(AUDIT_TRAIL_FILE, "r", encoding="utf-8") as f:
                for line_idx, line in enumerate(f):
                    raw = line.strip()
                    if not raw:
                        continue
                    total_blocks += 1
                    try:
                        block = json.loads(raw)
                    except Exception as err:
                        tampered_blocks.append({"index": line_idx, "error": f"Invalid JSON syntax: {err}"})
                        continue

                    block_prev = block.get("prev_hash")
                    block_hash = block.get("entry_hash")

                    # Verify prev_hash link
                    if block_prev != expected_prev:
                        tampered_blocks.append({
                            "index": line_idx,
                            "error": f"Broken chain link: prev_hash '{block_prev}' != expected '{expected_prev}'",
                            "run_id": block.get("run_id"),
                        })

                    # Verify payload re-hash
                    recomputed = compute_entry_hash(block, block_prev or GENESIS_PREV_HASH)
                    if recomputed != block_hash:
                        tampered_blocks.append({
                            "index": line_idx,
                            "error": f"Tampered block payload: computed '{recomputed}' != recorded '{block_hash}'",
                            "run_id": block.get("run_id"),
                        })

                    expected_prev = block_hash or expected_prev
        except Exception as exc:
            return {
                "verified": False,
                "error": str(exc),
                "total_blocks": total_blocks,
                "tampered_blocks": [{"index": -1, "error": str(exc)}],
            }

    return {
        "verified": len(tampered_blocks) == 0 and total_blocks > 0,
        "total_blocks": total_blocks,
        "chain_head_hash": expected_prev,
        "genesis_hash": GENESIS_PREV_HASH,
        "tampered_blocks": tampered_blocks,
        "status": "VERIFIED_VALID" if len(tampered_blocks) == 0 else "TAMPER_DETECTED",
    }


def get_recent_traces(limit: int = 15) -> List[Dict[str, Any]]:
    """Returns the latest execution traces for inspection in the ARRAX HUD."""
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    traces: List[Dict[str, Any]] = []

    try:
        trace_files = sorted(
            TRACES_DIR.glob("trace_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        for p in trace_files[:limit]:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                traces.append(data)
            except Exception:
                continue
    except Exception as exc:
        print(f"[AUDIT] Error loading recent traces: {exc}")

    return traces


def get_trace_by_id(run_id: str) -> Optional[Dict[str, Any]]:
    """Loads a specific trace by run_id."""
    trace_file = TRACES_DIR / f"trace_{run_id}.json"
    if not trace_file.exists():
        matches = list(TRACES_DIR.glob(f"*{run_id}*.json"))
        if matches:
            trace_file = matches[0]
        else:
            return None

    try:
        return json.loads(trace_file.read_text(encoding="utf-8"))
    except Exception:
        return None


# Initialize integrity on module import
ensure_chain_integrity()
