"""Offline checks of the score, the protected pause and the actual AAC audition."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

if all(importlib.util.find_spec(m) for m in ("av", "numpy", "PIL", "scipy")):
    import score_music as m
else:
    m = None


@unittest.skipUnless(m, "请用项目 .venv")
class MusicTests(unittest.TestCase):
    def test_score_is_repeatable_stereo(self):
        n = m.SR*9
        music = m.compose(n)
        self.assertEqual(music.shape, (n, 2))
        self.assertTrue(m.np.array_equal(music, m.compose(n)))
        self.assertTrue(m.np.isfinite(music).all())
        self.assertGreater(m.np.std(music[:, 0]-music[:, 1]), .005)

    def test_half_second_is_not_filled(self):
        hold = (2*m.SR, 5*m.SR//2)
        bed = m.np.ones((6*m.SR, 2), dtype="f4")
        voice = m.np.full(len(bed), 4000, dtype="<i2")
        m.automate(bed, voice, hold)
        self.assertFalse(bed[slice(*hold)].any())
        self.assertGreater(float(bed[4*m.SR, 0]), .25)
        self.assertLess(float(abs(m.np.diff(bed[:, 0])).max()), .001)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td, self.assertRaises(FileExistsError):
            m.deliver(Path(td))

    def test_delivered_audio(self):
        folder = m.HERE/"output/music-review-v1"
        if not (folder/"验收.json").exists():
            self.skipTest("本机尚无配乐版")
        def audio(path, start, duration):
            raw = m.ff("-ss", start, "-i", path, "-t", duration, "-map", "0:a:0",
                       "-ac", 2, "-ar", m.SR, "-f", "f32le", "-")
            return m.np.frombuffer(raw, "<f4").reshape(-1, 2)

        v = m.read_voice()
        a, b = m.AB
        duration = b-a
        reel = folder/"原声与配乐对照.mp4"
        stem = folder/f"{m.TITLE}-配乐分轨.flac"
        ref = audio(stem, a, duration)
        dry, wet = (audio(reel, t, duration) for t in (0, duration))
        # Avoid AAC transform windows at the jump between the two passes.
        delta = (wet-dry)[2048:-2048].ravel()
        self.assertGreater(m.np.corrcoef(delta, ref[2048:-2048].ravel())[0, 1], .97)
        for sec in (3, 240, 330, 439.5, 514, 629):
            bed = audio(stem, sec, 2)
            i = round(sec*m.SR)
            predicted = v[i:i+len(bed), None]*(m.CENTER/32768)+bed
            actual = audio(folder/m.MOVIES[0], sec, 2)
            self.assertGreater(m.np.corrcoef(predicted.ravel(), actual.ravel())[0, 1], .998)
        info = m.read_json(folder/"验收.json")
        s, e = info["hold_samples"]
        self.assertFalse(ref[s-a*m.SR:e-a*m.SR].any())
        self.assertGreater(info["unmixed_voice"]["LUFS"]-info["music_stem"]["LUFS"], 18)
        self.assertLess(info["unmixed_voice"]["LUFS"]-info["music_stem"]["LUFS"], 26)


if __name__ == "__main__":
    unittest.main()
