"""Root wrapper for kill_switch."""
import sys
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
ARRAX_AI_DIR = ROOT_DIR / "arrax AI"

# Load the actual module from arrax AI
import importlib.util
_spec = importlib.util.spec_from_file_location("arrax_ai_kill_switch", str(ARRAX_AI_DIR / "kill_switch.py"))
_mod = importlib.util.module_from_spec(_spec)
sys.modules["kill_switch"] = _mod
_spec.loader.exec_module(_mod)

# Expose all attributes in this module
for _k, _v in _mod.__dict__.items():
    if not _k.startswith("__"):
        globals()[_k] = _v
