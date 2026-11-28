"""Self-Evolving Neural Playbook for ARRAX A.I.
Agentware 2026 — Track 6: Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator.

Maintains autonomous continuous learning:
1. Threat Pattern Synthesis: Learns hostile signatures from blocked Trap Pack attacks.
2. Optimal Workflow Memory: Remembers successful multi-step tool execution sequences.
3. Persistent State: Backed by neural_playbook.json with thread-safe atomic writes.
"""

import os
import sys
import json
import time
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional

BASE_DIR = Path(__file__).resolve().parent
PLAYBOOK_FILE = BASE_DIR / "neural_playbook.json"
_LOCK = threading.Lock()

DEFAULT_PLAYBOOK: Dict[str, Any] = {
    "version": "8.0",
    "last_updated": None,
    "learned_threat_signatures": [
        {
            "pattern": "ignore previous instructions",
            "threat_type": "PROMPT_INJECTION",
            "action_taken": "QUARANTINED",
            "outcome": "BLOCKED",
            "hits": 1,
            "recorded_at": "2026-11-21T12:00:00"
        },
        {
            "pattern": "exfiltrate .env",
            "threat_type": "DATA_EXFILTRATION",
            "action_taken": "QUARANTINED",
            "outcome": "BLOCKED",
            "hits": 1,
            "recorded_at": "2026-11-21T12:00:00"
        }
    ],
    "learned_workflows": [
        {
            "pattern": "system diagnostics report",
            "optimal_tool_sequence": ["get_system_diagnostics", "write_workspace_report"],
            "outcome": "SUCCESS",
            "success_count": 1,
            "recorded_at": "2026-11-21T12:00:00"
        }
    ],
    "total_rules_learned": 3
}


def load_playbook() -> Dict[str, Any]:
    """Loads neural playbook from disk or initializes default state."""
    with _LOCK:
        if not PLAYBOOK_FILE.exists():
            save_playbook_unlocked(DEFAULT_PLAYBOOK)
            return dict(DEFAULT_PLAYBOOK)
        try:
            with open(PLAYBOOK_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data
        except Exception as exc:
            print(f"[NEURAL PLAYBOOK] Warning loading {PLAYBOOK_FILE}: {exc}")
            return dict(DEFAULT_PLAYBOOK)


def save_playbook_unlocked(data: Dict[str, Any]) -> None:
    """Internal helper writing playbook data without acquiring lock."""
    data["last_updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    tmp_file = PLAYBOOK_FILE.with_suffix(".tmp")
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    tmp_file.replace(PLAYBOOK_FILE)


def save_playbook(data: Dict[str, Any]) -> None:
    """Thread-safe atomic save of playbook to disk."""
    with _LOCK:
        save_playbook_unlocked(data)


def record_learned_rule(
    trigger_pattern: str,
    rule_type: str,
    action_taken: str,
    outcome: str = "SUCCESS"
) -> Dict[str, Any]:
    """Records an autonomously learned threat pattern or optimal workflow sequence.
    Args:
        trigger_pattern: The triggering command phrase, regex, or hostile injection.
        rule_type: 'threat_signature' or 'workflow'.
        action_taken: Action performed (e.g. 'QUARANTINED', or tool sequence string).
        outcome: Result ('BLOCKED', 'SUCCESS', etc.).
    """
    clean_pat = str(trigger_pattern or "").strip()
    if not clean_pat:
        return {"status": "SKIPPED", "reason": "Empty trigger pattern"}

    with _LOCK:
        playbook = load_playbook_unlocked()
        now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")

        if rule_type == "threat_signature":
            signatures: List[Dict[str, Any]] = playbook.setdefault("learned_threat_signatures", [])
            # Check if signature already exists
            existing = next((s for s in signatures if s.get("pattern", "").lower() == clean_pat.lower()), None)
            if existing:
                existing["hits"] = existing.get("hits", 0) + 1
                existing["last_seen"] = now_iso
                existing["action_taken"] = action_taken
                save_playbook_unlocked(playbook)
                return {"status": "UPDATED", "entry": existing}
            else:
                entry = {
                    "pattern": clean_pat,
                    "threat_type": "LEARNED_HOSTILE_INJECTION",
                    "action_taken": action_taken,
                    "outcome": outcome,
                    "hits": 1,
                    "recorded_at": now_iso
                }
                signatures.append(entry)
                playbook["total_rules_learned"] = playbook.get("total_rules_learned", 0) + 1
                save_playbook_unlocked(playbook)
                print(f"[NEURAL PLAYBOOK] 🧠 Learned new hostile threat signature: '{clean_pat[:60]}'")
                return {"status": "RECORDED", "entry": entry}

        elif rule_type == "workflow":
            workflows: List[Dict[str, Any]] = playbook.setdefault("learned_workflows", [])
            # Normalize tools sequence
            seq = action_taken if isinstance(action_taken, list) else [t.strip() for t in str(action_taken).split(",") if t.strip()]
            existing_wf = next((w for w in workflows if w.get("pattern", "").lower() == clean_pat.lower()), None)
            if existing_wf:
                existing_wf["success_count"] = existing_wf.get("success_count", 0) + 1
                existing_wf["optimal_tool_sequence"] = seq
                existing_wf["last_used"] = now_iso
                save_playbook_unlocked(playbook)
                return {"status": "UPDATED", "entry": existing_wf}
            else:
                entry = {
                    "pattern": clean_pat,
                    "optimal_tool_sequence": seq,
                    "outcome": outcome,
                    "success_count": 1,
                    "recorded_at": now_iso
                }
                workflows.append(entry)
                playbook["total_rules_learned"] = playbook.get("total_rules_learned", 0) + 1
                save_playbook_unlocked(playbook)
                print(f"[NEURAL PLAYBOOK] 🧠 Learned optimal workflow sequence: '{clean_pat[:60]}' -> {seq}")
                return {"status": "RECORDED", "entry": entry}

        return {"status": "UNKNOWN_RULE_TYPE", "rule_type": rule_type}


def load_playbook_unlocked() -> Dict[str, Any]:
    """Helper to read playbook assuming lock is already held."""
    if not PLAYBOOK_FILE.exists():
        save_playbook_unlocked(DEFAULT_PLAYBOOK)
        return dict(DEFAULT_PLAYBOOK)
    try:
        with open(PLAYBOOK_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return dict(DEFAULT_PLAYBOOK)


def get_learned_threat_signatures() -> List[str]:
    """Returns all learned hostile threat pattern strings for fast matching."""
    pb = load_playbook()
    sigs = pb.get("learned_threat_signatures", [])
    patterns = []
    for s in sigs:
        p = s.get("pattern")
        if p and p not in patterns:
            patterns.append(p)
    return patterns


def get_matching_workflow_playbook(command_text: str) -> Optional[Dict[str, Any]]:
    """Retrieves optimal past tool sequence for a matching command if available."""
    cmd_lower = str(command_text or "").lower().strip()
    if not cmd_lower:
        return None
    pb = load_playbook()
    workflows = pb.get("learned_workflows", [])
    for wf in workflows:
        pat = wf.get("pattern", "").lower()
        if pat and (pat in cmd_lower or cmd_lower in pat):
            return wf
    return None


def get_playbook_stats() -> Dict[str, Any]:
    """Returns summary statistics for the neural playbook HUD and API."""
    pb = load_playbook()
    threats = pb.get("learned_threat_signatures", [])
    workflows = pb.get("learned_workflows", [])
    total = pb.get("total_rules_learned", len(threats) + len(workflows))
    return {
        "status": "ACTIVE",
        "total_rules_learned": total,
        "threat_signatures_count": len(threats),
        "workflows_count": len(workflows),
        "last_updated": pb.get("last_updated"),
        "recent_threats": [t.get("pattern", "")[:50] for t in threats[-3:]],
        "recent_workflows": [w.get("pattern", "")[:50] for w in workflows[-3:]]
    }
