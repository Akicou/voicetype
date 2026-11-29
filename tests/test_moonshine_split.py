import unittest

import numpy as np

from claude_stt.engines.moonshine import split_segments


class SplitSegmentsTests(unittest.TestCase):
    def test_long_audio_is_cut_at_quiet_point_under_limit(self):
        sr = 16000
        audio = np.full(70 * sr, 0.5, dtype=np.float32)
        audio[27 * sr : int(27.1 * sr)] = 0.0  # a pause inside the first search window

        segments = split_segments(audio, sr)

        self.assertEqual(sum(len(s) for s in segments), len(audio))
        self.assertTrue(all(len(s) <= 30 * sr for s in segments))
        self.assertAlmostEqual(len(segments[0]) / sr, 27.05, places=2)

    def test_short_audio_is_untouched(self):
        audio = np.ones(16000 * 5, dtype=np.float32)
        self.assertEqual(len(split_segments(audio, 16000)), 1)


if __name__ == "__main__":
    unittest.main()
