"""Edits stay local to the three approved lines and two visual accents."""

import importlib.util
import tempfile
import unittest
import wave
from pathlib import Path

if all(importlib.util.find_spec(m) for m in ("av", "numpy", "PIL")):
    import finish_diction as d
    from prepare_production import CACHE, LOCK_SHA
else:
    d = None


@unittest.skipUnless(d, "请用项目 .venv 运行精修测试")
class DictionTests(unittest.TestCase):
    def test_no_overwrite_or_stale_affirmation(self):
        with tempfile.TemporaryDirectory() as td, self.assertRaises(FileExistsError):
            d.deliver(Path(td))

    def test_picture_beats(self):
        mapping = d.frame_map() + d.GOP[0]
        self.assertTrue((d.np.diff(mapping) >= 0).all())
        self.assertEqual((mapping[0], mapping[-1]), (d.GOP[0], d.GOP[1]-1))
        for old, offset, new_onset in ((510.458, -9, 510.07), (513.375, 26, 514.46)):
            new = round(old*d.FPS) + offset
            self.assertEqual(mapping[new-d.GOP[0]], round(old*d.FPS))
            self.assertLess(abs(new/d.FPS-new_onset), 1/d.FPS)

    def test_master_and_locked_audio(self):
        if not (d.BASE/"全文旁白.wav").exists() or not all(
            list((d.HERE/"output"/f"proposed_ch{ch}_diction_v1").glob("*/audio.mp3")) for ch in d.TAKES
        ):
            self.skipTest("无本地录音缓存")
        with wave.open(str(d.BASE/"全文旁白.wav"), "rb") as f:
            old = d.np.frombuffer(f.readframes(f.getnframes()), "<i2")
        original = d.srt(d.BASE/"zh-Hans.srt")
        master, cues, edits = d.splice(old, original)
        self.assertEqual(len(master), len(old))
        old_lines = {t for _, _, lines, _ in d.TAKES.values() for t in lines}
        new_lines = {t for _, _, _, lines in d.TAKES.values() for _, _, t in lines}
        self.assertEqual([c for c in cues if c.text not in new_lines],
                         [c for c in original if c.text not in old_lines])
        self.assertFalse(old_lines.intersection(c.text for c in cues))
        cursor = 0
        for edit in edits:
            a, b, ch = edit["start_sample"], edit["end_sample"], edit["chapter"]
            voice, _ = d.load_take(ch)
            self.assertTrue(d.np.array_equal(master[cursor:a], old[cursor:a]))
            self.assertTrue(d.np.array_equal(master[a+256:b-256], voice[256:-256]))
            for onset, _, _ in d.TAKES[ch][3]:
                i = onset*d.SR//1000
                self.assertLess(abs(voice[i-1920:i-640].astype(int)).max(), 95)
                self.assertGreater(abs(voice[i:i+3200].astype(int)).max(), 300)
            cursor = b
        self.assertTrue(d.np.array_equal(master[cursor:], old[cursor:]))
        prev = d.read_json(d.BASE/"验收.json")
        a, b = prev["voice_end_sample"], prev["resume_sample"]
        self.assertEqual(b-a, d.SR//2)
        self.assertLessEqual(abs(master[a:b].astype(int)).max(), 96)
        self.assertEqual(d.sha(CACHE/"audio.mp3"), LOCK_SHA)
        v05 = d.decode(CACHE/"audio.mp3")
        start = round(439.5*d.SR)
        self.assertTrue(d.np.array_equal(master[start:start+len(v05)], v05))


if __name__ == "__main__":
    unittest.main()
