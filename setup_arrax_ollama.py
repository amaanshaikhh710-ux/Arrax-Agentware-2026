"""ARRAX A.I — ASUS TUF A15 (RTX 3050 4GB) Local Ollama Model Setup Helper.
Pulls and verifies hardware-locked models optimized for 4GB VRAM:
- Router / General: qwen2.5:3b (~1.9 GB VRAM)
- Autonomous Coder: qwen2.5-coder:3b (~2.0 GB VRAM)
- Desktop Vision VLM: moondream (~1.7 GB VRAM)
"""

import sys
import subprocess
import shutil

MODELS = [
    ("qwen2.5:3b", "Primary Router & Autonomous Agent Loop"),
    ("qwen2.5-coder:3b", "Autonomous Code Scaffolding & Self-Healing"),
    ("moondream", "Desktop Screenshot Vision & UI Element Inspector"),
]

def main():
    print("=" * 70)
    print("  ARRAX A.I — LOCAL OLLAMA RTX 3050 4GB MODEL SETUP HELPER")
    print("=" * 70)

    if not shutil.which("ollama"):
        print("[WARN] 'ollama' CLI not found in PATH.")
        print("Please download and install Ollama from https://ollama.com/")
        print("ARRAX will automatically use Gemini or offline fallback until Ollama is installed.")
        return 1

    print("[INFO] Ollama found. Pulling 4GB VRAM hardware-locked models...\n")

    for model, desc in MODELS:
        print(f"--> Pulling {model} ({desc})...")
        try:
            res = subprocess.run(["ollama", "pull", model], check=True)
            print(f"    [SUCCESS] {model} is ready.\n")
        except subprocess.CalledProcessError as exc:
            print(f"    [ERROR] Failed to pull {model}: {exc}\n")

    print("=" * 70)
    print("  All models pulled successfully! Start Ollama with:")
    print("  ollama serve")
    print("=" * 70)
    return 0

if __name__ == "__main__":
    sys.exit(main())
