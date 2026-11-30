"""Offline Voice Transcription Engine for ARRAX A.I.
Agentware 2026 — Track 6: Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator.

Hardware-Optimized for AMD Ryzen 7 8445HS + Windows 11 x64:
- Primary: Local faster-whisper (base.en, device="cpu", compute_type="int8").
- Fallback: speech_recognition (recognize_google / offline audio fallback).
- Supports .wav, .mp3, .m4a, and raw audio files dropped into inbox or drop zones.
"""

import os
import re
import sys
import queue
import ctypes
import threading
import subprocess
from pathlib import Path
from typing import Optional, Union, Dict, Any

# Multi-Voice Persona Engine Profiles
VOICE_PERSONAS: Dict[str, Dict[str, Any]] = {
    "ARRAX_CORE": {
        "id": "ARRAX_CORE",
        "name": "ARRAX Core",
        "gender": "male",
        "ps_gender": "Male",
        "ps_rate": 1,
        "ssml_rate": "+5%",
        "ssml_pitch": "0%",
        "pitch": 0.85,
        "rate": 0.94,
        "description": "Calm, deep tactical AI"
    },
    "ARIA_NEURAL": {
        "id": "ARIA_NEURAL",
        "name": "Aria Neural",
        "gender": "female",
        "ps_gender": "Female",
        "ps_rate": 2,
        "ssml_rate": "+15%",
        "ssml_pitch": "+12%",
        "pitch": 1.15,
        "rate": 1.02,
        "description": "Crisp female neural voice"
    },
    "SENTINEL_ALERT": {
        "id": "SENTINEL_ALERT",
        "name": "Sentinel Alert",
        "gender": "tactical",
        "ps_gender": "Male",
        "ps_rate": 0,
        "ssml_rate": "-5%",
        "ssml_pitch": "-12%",
        "pitch": 0.72,
        "rate": 1.08,
        "description": "Urgent security voice for alerts, traps, and auto-kills"
    },
    "JARVIS_CLASSIC": {
        "id": "JARVIS_CLASSIC",
        "name": "Jarvis Classic",
        "gender": "male",
        "ps_gender": "Male",
        "ps_rate": 1,
        "ssml_rate": "+2%",
        "ssml_pitch": "-6%",
        "pitch": 0.90,
        "rate": 0.98,
        "description": "Refined executive assistant cadence"
    }
}

ACTIVE_PERSONA = "ARRAX_CORE"
_PERSONA_LOCK = threading.Lock()


def get_voice_personas() -> Dict[str, Any]:
    """Returns all available voice personas and current active profile."""
    with _PERSONA_LOCK:
        active = ACTIVE_PERSONA
    return {
        "personas": VOICE_PERSONAS,
        "active_persona": active,
        "default": "ARRAX_CORE"
    }


def set_persona(persona_name: str) -> str:
    """Thread-safely sets active voice persona for TTS generation."""
    global ACTIVE_PERSONA
    p = str(persona_name or "").strip().upper()
    with _PERSONA_LOCK:
        if p in VOICE_PERSONAS:
            ACTIVE_PERSONA = p
        return ACTIVE_PERSONA


def get_persona() -> str:
    """Thread-safely gets current active voice persona ID."""
    with _PERSONA_LOCK:
        return ACTIVE_PERSONA


def set_active_persona(persona_name: str) -> str:
    """Sets active voice persona for TTS generation."""
    return set_persona(persona_name)


def get_active_persona() -> str:
    """Gets current active voice persona ID."""
    return get_persona()


_WHISPER_MODEL = None
_WHISPER_LOADED = False


def _get_whisper_model():
    """Lazily loads faster-whisper base.en model on CPU with int8 quantization."""
    global _WHISPER_MODEL, _WHISPER_LOADED
    if _WHISPER_LOADED:
        return _WHISPER_MODEL

    try:
        from faster_whisper import WhisperModel
        # base.en is lightweight (~74MB) and fast on AMD Ryzen 7
        _WHISPER_MODEL = WhisperModel("base.en", device="cpu", compute_type="int8")
        _WHISPER_LOADED = True
        print("[VOICE ENGINE] faster-whisper (base.en, int8) loaded successfully.")
    except Exception as exc:
        print(f"[VOICE ENGINE] faster-whisper load failed ({exc}); will use fallback.")
        _WHISPER_MODEL = None
        _WHISPER_LOADED = True

    return _WHISPER_MODEL


def transcribe_audio(audio_path: Union[str, Path]) -> str:
    """Transcribes an audio file (.wav, .mp3, etc.) to text.
    First tries local faster-whisper (offline), then falls back to speech_recognition.
    """
    path_obj = Path(audio_path).resolve()
    if not path_obj.exists():
        return f"[VOICE ERROR: Audio file not found at {audio_path}]"

    # Attempt 1: faster-whisper (Offline Local)
    try:
        model = _get_whisper_model()
        if model is not None:
            segments, info = model.transcribe(str(path_obj), beam_size=1)
            transcription = " ".join(seg.text for seg in segments).strip()
            if transcription:
                print(f"[VOICE ENGINE] Transcribed via faster-whisper ({info.language}): '{transcription}'")
                return transcription
    except Exception as w_exc:
        print(f"[VOICE ENGINE] faster-whisper transcription error: {w_exc}")

    # Attempt 2: speech_recognition (Online / Fallback)
    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        with sr.AudioFile(str(path_obj)) as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data)
            if text and text.strip():
                print(f"[VOICE ENGINE] Transcribed via speech_recognition: '{text}'")
                return text.strip()
    except Exception as sr_exc:
        print(f"[VOICE ENGINE] speech_recognition fallback error: {sr_exc}")

    # Fallback attempt 3: check if file has an accompanying .txt transcript or readable text
    txt_companion = path_obj.with_suffix(".txt")
    if txt_companion.exists():
        try:
            return txt_companion.read_text(encoding="utf-8").strip()
        except Exception:
            pass

    return f"[VOICE ERROR: Could not transcribe {path_obj.name}]"


# ==============================================================================
# WINDOWS 11 ZERO-TOUCH NATIVE TTS ENGINE (COM-SAFE WORKER + SAPI5 FALLBACK)
# ==============================================================================

_TTS_QUEUE: "queue.Queue[Dict[str, Any]]" = queue.Queue()
_TTS_WORKER_STARTED = False
_TTS_LOCK = threading.Lock()
_TTS_QUEUE_OP_LOCK = threading.Lock()
_TTS_PROC_LOCK = threading.Lock()
_ACTIVE_TTS_PROC: Optional[subprocess.Popen] = None
_ACTIVE_PYTTSX3_ENGINE: Any = None


def is_tts_muted() -> bool:
    """Returns True during pytest runs or when ARRAX_MUTE_TTS=1 is set."""
    if os.getenv("ARRAX_MUTE_TTS", "").strip().lower() in ("1", "true", "yes"):
        return True
    if os.environ.get("PYTEST_CURRENT_TEST") or "pytest" in sys.modules:
        return True
    return False


def _is_halted() -> bool:
    try:
        import kill_switch
        return kill_switch.is_halted()
    except Exception:
        return False


def _clean_tts_text(text: str) -> str:
    cleaned = re.sub(r"[`*_#\[\]]+", " ", str(text or ""))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:600]


def _speak_via_powershell_sapi(text: str, ignore_halt: bool = False) -> bool:
    """Native Windows TTS using System.Speech.Synthesis.SpeechSynthesizer with persona SSML."""
    global _ACTIVE_TTS_PROC
    if os.name != "nt" or (_is_halted() and not ignore_halt):
        return False

    from xml.sax.saxutils import escape as xml_escape
    persona_id = get_persona()
    profile = VOICE_PERSONAS.get(persona_id, VOICE_PERSONAS["ARRAX_CORE"])
    ps_rate = str(profile.get("ps_rate", 1))
    gender = str(profile.get("ps_gender", "Male"))
    ssml_rate = str(profile.get("ssml_rate", "+5%"))
    ssml_pitch = str(profile.get("ssml_pitch", "0%"))
    ssml_doc = (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
        f'<prosody rate="{ssml_rate}" pitch="{ssml_pitch}">{xml_escape(text)}</prosody>'
        '</speak>'
    )

    ps_cmd = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Volume = 100; "
        "$s.Rate = [int]$env:ARRAX_TTS_RATE; "
        "try { $s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::$env:ARRAX_TTS_GENDER) } catch {}; "
        "try { $s.SpeakSsml($env:ARRAX_TTS_SSML) } catch { $s.Speak($env:ARRAX_TTS_TEXT) }"
    )
    env = dict(os.environ)
    env["ARRAX_TTS_TEXT"] = text
    env["ARRAX_TTS_SSML"] = ssml_doc
    env["ARRAX_TTS_RATE"] = ps_rate
    env["ARRAX_TTS_GENDER"] = gender
    proc: Optional[subprocess.Popen] = None
    try:
        # Ensure no previous SAPI subprocess is still playing before starting a new one
        with _TTS_PROC_LOCK:
            prev_proc = _ACTIVE_TTS_PROC
            _ACTIVE_TTS_PROC = None
        if prev_proc is not None and prev_proc.poll() is None:
            try:
                prev_proc.terminate()
                prev_proc.wait(timeout=0.3)
            except Exception:
                try:
                    prev_proc.kill()
                except Exception:
                    pass

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps_cmd],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            shell=False,
            creationflags=creationflags,
        )
        with _TTS_PROC_LOCK:
            _ACTIVE_TTS_PROC = proc
        try:
            import kill_switch
            kill_switch.register_subprocess(proc)
        except Exception:
            pass

        _, stderr_bytes = proc.communicate(timeout=25)
        try:
            import kill_switch
            kill_switch.unregister_subprocess(proc)
        except Exception:
            pass
        with _TTS_PROC_LOCK:
            if _ACTIVE_TTS_PROC is proc:
                _ACTIVE_TTS_PROC = None

        if proc.returncode == 0:
            print(f"[VOICE] Spoke OK: {text}")
            return True
        err_txt = (stderr_bytes or b"").decode("utf-8", errors="ignore").strip()
        print(f"[VOICE] PowerShell SAPI exited {proc.returncode}: {err_txt}")
        return False
    except Exception as exc:
        print(f"[VOICE] PowerShell SAPI error: {exc}")
        with _TTS_PROC_LOCK:
            if proc is not None and _ACTIVE_TTS_PROC is proc:
                _ACTIVE_TTS_PROC = None
        return False


def _tts_worker_loop() -> None:
    """Single dedicated worker thread that drains the TTS queue sequentially."""
    global _ACTIVE_PYTTSX3_ENGINE
    engine = None
    if os.name != "nt":
        try:
            import pyttsx3
            engine = pyttsx3.init()
            if engine is not None:
                engine.setProperty("volume", 1.0)
                engine.setProperty("rate", 168)
                _ACTIVE_PYTTSX3_ENGINE = engine
        except Exception as exc:
            print(f"[VOICE] pyttsx3 init warning ({exc}).")
            engine = None

    while True:
        item = _TTS_QUEUE.get()
        done_evt: Optional[threading.Event] = item.get("done")
        is_priority: bool = bool(item.get("priority", False))
        try:
            text = item.get("text", "")
            if not text or is_tts_muted() or (_is_halted() and not is_priority):
                continue

            if os.name == "nt":
                _speak_via_powershell_sapi(text, ignore_halt=is_priority)
            elif engine is not None:
                try:
                    engine.setProperty("volume", 1.0)
                    engine.setProperty("rate", 168)
                    engine.say(text)
                    engine.runAndWait()
                    print(f"[VOICE] Spoke OK: {text}")
                except Exception as p_exc:
                    print(f"[VOICE] pyttsx3 speak error ({p_exc}).")
                    engine = None
                    _ACTIVE_PYTTSX3_ENGINE = None
        finally:
            if done_evt is not None:
                done_evt.set()
            _TTS_QUEUE.task_done()


def _ensure_tts_worker() -> None:
    global _TTS_WORKER_STARTED
    with _TTS_LOCK:
        if not _TTS_WORKER_STARTED:
            t = threading.Thread(target=_tts_worker_loop, daemon=True, name="ARRAX_TTS_Worker")
            t.start()
            _TTS_WORKER_STARTED = True


def stop_speaking() -> None:
    """Immediately stops active TTS speech and clears queued utterances (called on Kill Switch)."""
    global _ACTIVE_TTS_PROC, _ACTIVE_PYTTSX3_ENGINE
    with _TTS_QUEUE_OP_LOCK:
        while not _TTS_QUEUE.empty():
            try:
                item = _TTS_QUEUE.get_nowait()
                if item.get("done"):
                    item["done"].set()
                _TTS_QUEUE.task_done()
            except Exception:
                break
        with _TTS_PROC_LOCK:
            proc = _ACTIVE_TTS_PROC
            _ACTIVE_TTS_PROC = None
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=0.2)
                    except Exception:
                        proc.kill()
            except Exception:
                pass
        if _ACTIVE_PYTTSX3_ENGINE is not None:
            try:
                _ACTIVE_PYTTSX3_ENGINE.stop()
            except Exception:
                pass


def speak(text: str, blocking: bool = False) -> bool:
    """Queues text for native Windows 11 COM-safe TTS playback."""
    cleaned = _clean_tts_text(text)
    if not cleaned:
        return False
    if _is_halted() or is_tts_muted():
        return False

    print(f"[VOICE] Speaking: {cleaned}")
    _ensure_tts_worker()
    done_evt = threading.Event() if blocking else None
    with _TTS_QUEUE_OP_LOCK:
        _TTS_QUEUE.put({"text": cleaned, "done": done_evt, "priority": False})
    if done_evt is not None:
        done_evt.wait(timeout=20.0)
    return True


def speak_priority(text: str, blocking: bool = False) -> bool:
    """Drains stale queued speech, kills active TTS (<50ms), and speaks priority confirmation."""
    global _ACTIVE_TTS_PROC
    cleaned = _clean_tts_text(text)
    if not cleaned:
        return False
    if is_tts_muted():
        return False

    print(f"[VOICE] Speaking (priority): {cleaned}")
    _ensure_tts_worker()
    done_evt = threading.Event() if blocking else None
    with _TTS_QUEUE_OP_LOCK:
        while not _TTS_QUEUE.empty():
            try:
                old = _TTS_QUEUE.get_nowait()
                if old.get("done"):
                    old["done"].set()
                _TTS_QUEUE.task_done()
            except Exception:
                break
        with _TTS_PROC_LOCK:
            proc = _ACTIVE_TTS_PROC
            _ACTIVE_TTS_PROC = None
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=0.05)
                    except Exception:
                        proc.kill()
            except Exception:
                pass
        _TTS_QUEUE.put({"text": cleaned, "done": done_evt, "priority": True})
    if done_evt is not None:
        done_evt.wait(timeout=20.0)
    return True


def speak_now(text: str) -> bool:
    """Synchronous alias for speak(text, blocking=True)."""
    return speak(text, blocking=True)
