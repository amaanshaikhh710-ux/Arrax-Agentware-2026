"""Root wrapper for memory."""
import sys
from pathlib import Path
import importlib.util

ROOT_DIR = Path(__file__).resolve().parent
ARRAX_AI_DIR = ROOT_DIR / "arrax AI"

_spec = importlib.util.spec_from_file_location("arrax_ai_memory", str(ARRAX_AI_DIR / "memory.py"))
_mod = importlib.util.module_from_spec(_spec)
sys.modules["memory"] = _mod
_spec.loader.exec_module(_mod)

for _k, _v in _mod.__dict__.items():
    if not _k.startswith("__"):
        globals()[_k] = _v
