import os
import tempfile
import unittest
from pathlib import Path

from claude_stt.config import Config


class ConfigTests(unittest.TestCase):
    def test_config_validation_clamps_invalid_values(self):
        config = Config(
            mode="bad",
            engine="nope",
            output_mode="wat",
            moonshine_model="moonshine/huge",
            max_recording_seconds=0,
            sample_rate=8000,
        ).validate()

        self.assertEqual(config.mode, "toggle")
        self.assertEqual(config.engine, "moonshine")
        self.assertEqual(config.output_mode, "auto")
        self.assertEqual(config.moonshine_model, "moonshine/huge")
        self.assertEqual(config.max_recording_seconds, 1)
        self.assertEqual(config.sample_rate, 16000)

    def test_save_without_audio_device_and_load_with_bom(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            os.environ["CLAUDE_STT_CONFIG_DIR"] = temp_dir
            try:
                self.assertTrue(Config(hotkey="ctrl+alt+a", audio_device=None).save())
                path = Config.get_config_path()
                path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
                loaded = Config.load()
                self.assertEqual(loaded.hotkey, "ctrl+alt+a")
                self.assertIsNone(loaded.audio_device)
            finally:
                os.environ.pop("CLAUDE_STT_CONFIG_DIR", None)

    def test_openrouter_engine_is_accepted(self):
        self.assertEqual(Config(engine="openrouter").validate().engine, "openrouter")


if __name__ == "__main__":
    unittest.main()
