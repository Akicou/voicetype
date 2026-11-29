import base64
import io
import json
import os
import unittest
import wave
from unittest import mock

import numpy as np

from claude_stt.engines import openrouter


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class OpenRouterTests(unittest.TestCase):
    def test_transcribe_sends_wav_and_reads_text(self):
        audio = np.array([0.0, 0.5, -0.5, 2.0], dtype=np.float32)
        sent = {}

        def fake_urlopen(request, timeout):
            sent["url"] = request.full_url
            sent["auth"] = request.get_header("Authorization")
            sent["body"] = json.loads(request.data)
            return FakeResponse(b'{"text": " hello world "}')

        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "k"}), \
                mock.patch.object(openrouter.urllib.request, "urlopen", fake_urlopen):
            text = openrouter.OpenRouterEngine().transcribe(audio, 16000)

        self.assertEqual(text, "hello world")
        self.assertEqual(sent["url"], openrouter.API_URL)
        self.assertEqual(sent["auth"], "Bearer k")
        self.assertEqual(sent["body"]["model"], "x-ai/grok-stt-2.0")
        wav = base64.b64decode(sent["body"]["input_audio"]["data"])
        with wave.open(io.BytesIO(wav)) as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, 16000))
            frames = np.frombuffer(w.readframes(4), dtype="<i2")
        self.assertEqual(frames.tolist(), [0, 16383, -16383, 32767])

    def test_unavailable_without_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(openrouter.OpenRouterEngine().is_available())


if __name__ == "__main__":
    unittest.main()
