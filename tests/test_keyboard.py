import unittest
from unittest import mock

from claude_stt.config import Config
from claude_stt import keyboard


class KeyboardOutputTests(unittest.TestCase):
    def test_output_falls_back_when_pynput_missing(self):
        original_available = keyboard._PYNPUT_AVAILABLE
        original_clipboard = keyboard._output_via_clipboard
        original_checked = keyboard._injection_checked_at
        original_capable = keyboard._injection_capable
        try:
            keyboard._PYNPUT_AVAILABLE = False
            keyboard._injection_checked_at = None
            keyboard._injection_capable = None
            captured = {}

            def fake_clipboard(text, config):
                captured["text"] = text
                return True

            keyboard._output_via_clipboard = fake_clipboard
            config = Config(output_mode="auto")
            result = keyboard.output_text("hello", config=config)
            self.assertTrue(result)
            self.assertEqual(captured["text"], "hello")
        finally:
            keyboard._PYNPUT_AVAILABLE = original_available
            keyboard._output_via_clipboard = original_clipboard
            keyboard._injection_checked_at = original_checked
            keyboard._injection_capable = original_capable

    @unittest.skipIf(keyboard.Key is None, "pynput unavailable")
    def test_auto_submit_presses_enter_after_typing(self):
        calls = []
        fake_kb = mock.Mock()
        fake_kb.type.side_effect = lambda text: calls.append(("type", text))
        fake_kb.press.side_effect = lambda key: calls.append(("press", key))
        with mock.patch.object(keyboard, "_PYNPUT_AVAILABLE", True),                 mock.patch.object(keyboard, "is_wayland", return_value=False),                 mock.patch.object(keyboard, "get_keyboard", return_value=fake_kb),                 mock.patch.object(keyboard.time, "sleep"):
            config = Config(output_mode="injection", auto_submit=True, sound_effects=False)
            self.assertTrue(keyboard.output_text("hi", config=config))
            config.auto_submit = False
            self.assertTrue(keyboard.output_text("again", config=config))

        self.assertEqual(calls, [("type", "hi"), ("press", keyboard.Key.enter), ("type", "again")])


if __name__ == "__main__":
    unittest.main()
