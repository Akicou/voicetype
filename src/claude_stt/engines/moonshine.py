"""Moonshine STT engine - fast local speech-to-text."""

from typing import Optional
import logging
import numpy as np

# Try to import moonshine
_moonshine_available = False
_transcribe_fn = None
_MoonshineModel = None

try:
    from moonshine_onnx.transcribe import transcribe as _transcribe_fn
    from moonshine_onnx import MoonshineOnnxModel as _MoonshineModel
    _moonshine_available = True
except ImportError:
    pass


def split_segments(
    audio: np.ndarray,
    sample_rate: int,
    max_seconds: float = 30.0,
    search_seconds: float = 5.0,
    min_seconds: float = 0.2,
) -> list[np.ndarray]:
    """Cut audio into pieces Moonshine accepts (it rejects >64s), at the quietest
    100ms frame in the last search_seconds before each max_seconds boundary."""
    max_len = int(max_seconds * sample_rate)
    search = int(search_seconds * sample_rate)
    frame = sample_rate // 10
    segments = []
    start = 0
    while len(audio) - start > max_len:
        window = audio[start + max_len - search : start + max_len]
        energy = np.square(window[: len(window) // frame * frame]).reshape(-1, frame).mean(axis=1)
        cut = start + max_len - search + int(np.argmin(energy)) * frame + frame // 2
        segments.append(audio[start:cut])
        start = cut
    segments.append(audio[start:])
    return [s for s in segments if len(s) >= min_seconds * sample_rate]


class MoonshineEngine:
    """Moonshine speech-to-text engine.

    Moonshine is optimized for fast, accurate ASR on resource-constrained devices.
    It processes audio ~5x faster than Whisper.

    Models:
        - moonshine/tiny: ~190MB, fastest
        - moonshine/base: ~400MB, better accuracy
    """

    def __init__(self, model_name: str = "moonshine/base"):
        """Initialize the Moonshine engine.

        Args:
            model_name: Model to use ("moonshine/tiny" or "moonshine/base").
        """
        self.model_name = model_name
        self._model: Optional[object] = None
        self._logger = logging.getLogger(__name__)

    def is_available(self) -> bool:
        """Check if Moonshine is available."""
        return _moonshine_available

    def load_model(self) -> bool:
        """Load the Moonshine model.

        The model will be downloaded automatically on first use if not cached.

        Returns:
            True if model loaded successfully.
        """
        if not self.is_available():
            return False

        if self._model is not None:
            return True

        try:
            self._model = _MoonshineModel(model_name=self.model_name)
            return True
        except Exception:
            self._logger.exception("Failed to load Moonshine model")
            return False

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe audio to text.

        Args:
            audio: Audio data as numpy array (float32, mono, 16kHz recommended).
            sample_rate: Sample rate of the audio.

        Returns:
            Transcribed text, or empty string if transcription fails.
        """
        if not self.load_model():
            return ""

        try:
            # Moonshine expects float32 audio normalized to [-1, 1]
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            # Normalize if needed
            max_val = np.abs(audio).max()
            if max_val > 1.0:
                audio = audio / max_val

            texts = []
            for segment in split_segments(audio, sample_rate):
                result = _transcribe_fn(segment, model=self._model)
                if isinstance(result, list) and result:
                    texts.append(result[0].strip())
                elif isinstance(result, str):
                    texts.append(result.strip())
            return " ".join(t for t in texts if t)

        except Exception:
            self._logger.exception("Transcription failed")
            return ""

    def transcribe_streaming(
        self,
        audio_chunks: list[np.ndarray],
        sample_rate: int = 16000,
    ) -> str:
        """Transcribe accumulated audio chunks.

        For streaming, we accumulate chunks and re-transcribe the whole buffer.
        This gives us updated results as more audio comes in.

        Args:
            audio_chunks: List of audio chunks.
            sample_rate: Sample rate.

        Returns:
            Current transcription of all audio so far.
        """
        if not audio_chunks:
            return ""

        # Concatenate all chunks
        audio = np.concatenate(audio_chunks)

        return self.transcribe(audio, sample_rate)
