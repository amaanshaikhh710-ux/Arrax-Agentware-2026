"""Offline Voice Transcription Engine for ARRAX A.I.
Agentware 2026 — Track 6: Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator.

Hardware-Optimized for AMD Ryzen 7 8445HS + Windows 11 x64:
- Primary: Local faster-whisper (base.en, device="cpu", compute_type="int8").
- Fallback: speech_recognition (recognize_google / offline audio fallback).
- Supports .wav, .mp3, .m4a, and raw audio files dropped into inbox or drop zones.
"""

import os
import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any

# Multi-Voice Persona Engine Profiles
VOICE_PERSONAS: Dict[str, Dict[str, Any]] = {
    "ARRAX_CORE": {
        "id": "ARRAX_CORE",
        "name": "ARRAX Core",
        "gender": "male",
        "pitch": 0.85,
        "rate": 0.94,
        "description": "Calm, deep tactical AI"
    },
    "ARIA_NEURAL": {
        "id": "ARIA_NEURAL",
        "name": "Aria Neural",
        "gender": "female",
        "pitch": 1.15,
        "rate": 1.02,
        "description": "Crisp female neural voice"
    },
    "SENTINEL_ALERT": {
        "id": "SENTINEL_ALERT",
        "name": "Sentinel Alert",
        "gender": "tactical",
        "pitch": 0.72,
        "rate": 1.08,
        "description": "Urgent security voice for alerts, traps, and auto-kills"
    }
}

ACTIVE_PERSONA = "ARRAX_CORE"


def get_voice_personas() -> Dict[str, Any]:
    """Returns all available voice personas and current active profile."""
    return {
        "personas": VOICE_PERSONAS,
        "active_persona": ACTIVE_PERSONA,
        "default": "ARRAX_CORE"
    }


def set_active_persona(persona_name: str) -> str:
    """Sets active voice persona for TTS generation."""
    global ACTIVE_PERSONA
    p = str(persona_name or "").strip().upper()
    if p in VOICE_PERSONAS:
        ACTIVE_PERSONA = p
    return ACTIVE_PERSONA


def get_active_persona() -> str:
    """Gets current active voice persona ID."""
    return ACTIVE_PERSONA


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
