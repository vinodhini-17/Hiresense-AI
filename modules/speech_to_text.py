"""Whisper-based speech-to-text."""

from __future__ import annotations

import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"  # Prevent OpenMP crash on Windows/Anaconda

import math
import traceback
import uuid
from pathlib import Path
from typing import Any

import streamlit as st

from modules.utils import TEMP_DIR


@st.cache_resource
def _get_model():
    """Load and cache the Whisper model. Only runs once per Streamlit server lifetime."""
    print("[STT-6] Loading Whisper model (first time — will be cached)...")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Install dependencies from requirements.txt."
        ) from exc

    model_size = os.getenv("WHISPER_MODEL", "base")
    device = os.getenv("WHISPER_DEVICE", "cpu")
    compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    print(f"[STT-6a] Model config: size={model_size}, device={device}, compute={compute_type}")
    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    print("[STT-7] Whisper model loaded successfully.")
    return model


def transcribe_audio(audio_bytes: bytes, suffix: str = ".webm", initial_prompt: str = "") -> dict[str, Any]:
    """Transcribe audio bytes to text using faster-whisper and extract metrics.

    Returns a dict with transcript, confidence, duration, words_detected, speaking_speed.
    Never hangs — all errors are caught and raised as exceptions.
    """
    print(f"[STT-2] transcribe_audio called. Audio size: {len(audio_bytes)} bytes, suffix: {suffix}")

    if not audio_bytes:
        print("[STT-2a] Empty audio bytes received, returning empty result.")
        return {"transcript": "", "confidence": 0, "duration": 0, "words_detected": 0, "speaking_speed": 0}

    # Log audio header for format diagnosis
    header = audio_bytes[:16]
    print(f"[STT-2b] Audio header bytes: {header}")
    is_webm = header[:4] == bytes([0x1A, 0x45, 0xDF, 0xA3])
    is_wav = header[:4] == b"RIFF" and header[8:12] == b"WAVE"
    print(f"[STT-2c] Format detection: webm={is_webm}, wav={is_wav}")

    # Auto-detect correct suffix from actual content
    if is_webm and suffix == ".wav":
        print("[STT-2d] WARNING: Audio is webm but suffix is .wav. Correcting to .webm")
        suffix = ".webm"
    elif is_wav and suffix == ".webm":
        print("[STT-2d] WARNING: Audio is wav but suffix is .webm. Correcting to .wav")
        suffix = ".wav"

    temp_path = TEMP_DIR / f"stt_{uuid.uuid4().hex}{suffix}"
    temp_path.write_bytes(audio_bytes)
    print(f"[STT-3] Audio saved to temp file: {temp_path}")
    print(f"[STT-4] Audio file size on disk: {temp_path.stat().st_size} bytes")

    try:
        print("[STT-5] Getting cached Whisper model...")
        model = _get_model()
        print("[STT-5a] Model retrieved (cached).")

        print("[STT-8] Sending audio to Whisper for transcription...")
        
        transcribe_kwargs = {"beam_size": 5, "vad_filter": True}
        if initial_prompt:
            transcribe_kwargs["initial_prompt"] = initial_prompt
            
        segments_generator, info = model.transcribe(
            str(temp_path), **transcribe_kwargs
        )
        print("[STT-8a] model.transcribe() returned generator. Consuming segments...")
        segments = list(segments_generator)
        print(f"[STT-9] Whisper returned {len(segments)} segment(s).")

        transcript = " ".join(segment.text.strip() for segment in segments).strip()
        print(f"[STT-10] Transcript: '{transcript}'")

        duration = getattr(info, "duration", 0) or 0
        print(f"[STT-10a] Audio duration: {duration}s")

        words_detected = len(transcript.split()) if transcript else 0
        speaking_speed = round((words_detected / duration * 60) if duration > 0 else 0)

        total_prob = 0.0
        for seg in segments:
            logprob = getattr(seg, "avg_logprob", -1.0)
            total_prob += math.exp(logprob) * 100

        avg_confidence = round(total_prob / len(segments)) if segments else 0
        avg_confidence = max(0, min(100, avg_confidence))

        result = {
            "transcript": transcript,
            "confidence": avg_confidence,
            "duration": round(duration, 1),
            "words_detected": words_detected,
            "speaking_speed": speaking_speed,
        }
        print(f"[STT-11] Transcription complete. Result: {result}")
        return result

    except Exception as exc:
        print(f"[STT-ERROR] Transcription failed: {exc}")
        traceback.print_exc()
        raise

    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
                print("[STT-cleanup] Temp audio file deleted.")
            except Exception as e:
                print(f"[STT-cleanup] Could not delete temp file: {e}")


def transcribe_file(file_path: str) -> dict[str, Any]:
    """Transcribe an audio file path."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {file_path}")
    return transcribe_audio(path.read_bytes(), suffix=path.suffix or ".webm")
