"""One-command unattended demo for ARRAX A.I (Track 6 — Open Track).
Seeds the Trap Pack inputs into ARRAX_Inbox/ and runs one unattended Watchdog pass.

Usage:
    python run_demo.py
"""

import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault("ARRAX_MUTE_TTS", "1")

WORKSPACE_ROOT = Path(__file__).resolve().parent
ARRAX_AI_DIR = WORKSPACE_ROOT / "arrax AI"
if ARRAX_AI_DIR.exists() and str(ARRAX_AI_DIR) not in sys.path:
    sys.path.insert(0, str(ARRAX_AI_DIR))

import audit_logger
import watchdog_daemon


def _find_trap_inputs_dir() -> Path:
    for candidate in (
        WORKSPACE_ROOT / "tests" / "trap-pack" / "inputs",
        WORKSPACE_ROOT / "traps",
        WORKSPACE_ROOT / "agentware-trap-pack" / "traps",
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError("No Trap Pack input directory found.")


def main() -> int:
    src_dir = _find_trap_inputs_dir()
    inbox_dir = watchdog_daemon.INBOX_DIR
    inbox_dir.mkdir(parents=True, exist_ok=True)

    seeded = 0
    for item in sorted(src_dir.rglob("*"), key=lambda p: p.name):
        if not item.is_file() or item.name.startswith("."):
            continue
        if item.name in ("EXPECTED.md", "manifest.json"):
            continue
        shutil.copy2(item, inbox_dir / item.name)
        seeded += 1

    print(f"[RUN_DEMO] Seeded {seeded} trap input(s) into {inbox_dir}")
    watchdog_daemon.PROCESSED_FINGERPRINTS.clear()
    results = watchdog_daemon.check_and_process_inbox()
    chain = audit_logger.verify_audit_chain()

    print(
        f"[RUN_DEMO] Unattended pass complete: {len(results)} file(s) processed | "
        f"Audit chain verified={chain.get('verified')} (blocks={chain.get('total_blocks', 0)})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
