"""Root wrapper for snapshot_manager."""
import sys
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ARRAX_AI_DIR = ROOT_DIR / "arrax AI"

import importlib.util
_spec = importlib.util.spec_from_file_location("arrax_ai_snapshot_manager", str(ARRAX_AI_DIR / "snapshot_manager.py"))
_mod = importlib.util.module_from_spec(_spec)
sys.modules["snapshot_manager"] = _mod
_spec.loader.exec_module(_mod)

for _k, _v in _mod.__dict__.items():
    if not _k.startswith("__"):
        globals()[_k] = _v
