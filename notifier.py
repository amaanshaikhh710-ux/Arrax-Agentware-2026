import sys
from pathlib import Path

ARRAX_AI_DIR = Path(__file__).resolve().parent / "arrax AI"
if str(ARRAX_AI_DIR) not in sys.path:
    sys.path.insert(0, str(ARRAX_AI_DIR))

from notifier import *
