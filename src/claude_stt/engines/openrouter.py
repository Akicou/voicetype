"""OpenRouter STT engine - cloud speech-to-text (e.g. x-ai/grok-stt-2.0)."""

import base64
import io
import json
import logging
import os
import urllib.error
import urllib.request
import wave

import numpy as np

API_URL = "https://openrouter.ai/api/v1/audio/transcriptions"


def to_wav_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
    """Encode float audio in [-1, 1] as 16-bit mono WAV."""
    pcm = (np.clip(audio.reshape(-1), -1.0, 1.0) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


class OpenRouterEngine:
    """Sends each finished recording to OpenRouter's transcription endpoint."""

    def __init__(self, model: str = "x-ai/grok-stt-2.0", timeout: float = 60.0):
        self.model = model
        self.timeout = timeout
        self._logger = logging.getLogger(__name__)

    @property
    def api_key(self) -> str:
        return os.environ.get("OPENROUTER_API_KEY", "").strip()

    def is_available(self) -> bool:
        return bool(self.api_key)

    def load_model(self) -> bool:
        return self.is_available()

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        if not self.is_available():
            self._logger.error("OPENROUTER_API_KEY is not set")
            return ""

        body = json.dumps({
            "model": self.model,
            "input_audio": {
                "data": base64.b64encode(to_wav_bytes(audio, sample_rate)).decode("ascii"),
                "format": "wav",
            },
        }).encode("utf-8")
        request = urllib.request.Request(
            API_URL,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "X-Title": "voicetype",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            self._logger.error("OpenRouter returned HTTP %s: %s", exc.code, detail)
            return ""
        except (urllib.error.URLError, TimeoutError, ValueError):
            self._logger.exception("OpenRouter request failed")
            return ""

        return str(payload.get("text") or "").strip()
