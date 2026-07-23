"""Text-to-speech for Streamlit playback (Edge-TTS with offline fallback)."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path

from modules.utils import TEMP_DIR

DEFAULT_VOICE = "en-US-JennyNeural"


async def _synthesize_edge(text: str, voice: str, output_path: Path) -> None:
    import edge_tts

    communicator = edge_tts.Communicate(text=text, voice=voice)
    await communicator.save(str(output_path))


def _synthesize_pyttsx3(text: str, output_path: Path) -> None:
    import pyttsx3

    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    wav_path = output_path.with_suffix(".wav")
    engine.save_to_file(text, str(wav_path))
    engine.runAndWait()
    if wav_path.exists():
        output_path.write_bytes(wav_path.read_bytes())
        wav_path.unlink(missing_ok=True)


def text_to_speech_file(text: str, voice: str = DEFAULT_VOICE) -> str:
    """Convert text to an audio file in temp/ and return the path."""
    if not text.strip():
        raise ValueError("Cannot synthesize empty text.")

    output_path = TEMP_DIR / f"tts_{uuid.uuid4().hex}.mp3"
    try:
        asyncio.run(_synthesize_edge(text, voice, output_path))
        if output_path.exists() and output_path.stat().st_size > 0:
            return str(output_path)
    except Exception:
        pass

    try:
        _synthesize_pyttsx3(text, output_path)
        if output_path.exists() and output_path.stat().st_size > 0:
            return str(output_path)
    except Exception as exc:
        raise RuntimeError(
            "Text-to-speech failed. Edge-TTS requires internet; install pyttsx3 for offline fallback."
        ) from exc

    raise RuntimeError("Text-to-speech produced no audio output.")


def get_audio_bytes(file_path: str) -> bytes:
    """Read generated audio bytes for Streamlit playback/download."""
    return Path(file_path).read_bytes()
