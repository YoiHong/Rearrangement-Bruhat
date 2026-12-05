"""Offline regression tests for timestamp export."""

import unittest

from minimax_tts import AuditionError
from prepare_timing import align_segments, make_cues, render_srt, srt_clock


class TimingTests(unittest.TestCase):
    def test_clock_rounding_and_minute_carry(self):
        self.assertEqual(srt_clock(59.9999), "00:01:00,000")
        self.assertEqual(srt_clock(9.112743), "00:00:09,113")

    def test_millisecond_conversion(self):
        cues = make_cues([{"text": "测试", "time_begin": 1000, "time_end": 2000}], 3)
        self.assertEqual(cues[0], {"start": 1.0, "end": 2.0, "text": "测试"})
        self.assertIn("00:00:01,000 --> 00:00:02,000", render_srt(cues))

    def test_range_and_overlap_fail_closed(self):
        with self.assertRaises(AuditionError):
            make_cues([{"text": "测试", "time_begin": 0, "time_end": 4000}], 3)
        with self.assertRaises(AuditionError):
            make_cues([
                {"text": "一", "time_begin": 0, "time_end": 2000},
                {"text": "二", "time_begin": 1000, "time_end": 3000},
            ], 4)

    def test_two_cues_can_map_to_one_visual_segment(self):
        spec = {"segments": [{"id": "one", "text": "第一句。第二句。", "visual": "数点"}]}
        cues = [
            {"text": "第一句。", "start": 0, "end": 1},
            {"text": "第二句。", "start": 1.2, "end": 2},
        ]
        result = align_segments(spec, cues, 3)
        self.assertEqual(result[0]["cue_count"], 2)
        self.assertEqual(result[0]["speech_end"], 2)
        self.assertEqual(result[0]["pause_after_seconds"], 1)

    def test_mismatched_or_extra_text_is_rejected(self):
        spec = {"segments": [{"id": "one", "text": "原文", "visual": "数点"}]}
        for cues in (
            [{"text": "别的内容", "start": 0, "end": 1}],
            [{"text": "原文", "start": 0, "end": 1}, {"text": "多余", "start": 2, "end": 3}],
        ):
            with self.assertRaises(AuditionError):
                align_segments(spec, cues, 4)


if __name__ == "__main__":
    unittest.main()
