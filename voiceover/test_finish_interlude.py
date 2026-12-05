"""Regression checks on the exported S4 interlude, not just the editing timeline."""

import importlib.util
import unittest
import wave

if all(importlib.util.find_spec(m) for m in ("av", "manim", "numpy", "PIL", "scipy")):
    import finish_interlude as p
    from s4_interlude import ARRIVALS, center, visible_segment
else:
    p = None


@unittest.skipUnless(p, "请用项目 .venv")
class InterludeTests(unittest.TestCase):
    def setUp(self):
        self.out = p.HERE/"output/music-review-v2"
        if not (self.out/"验收.json").exists():
            self.skipTest("本机尚无留白版")

    def test_pause_and_captions(self):
        at, span = p.CUT*p.SR, p.SECONDS*p.SR
        old = p.read_voice()
        with wave.open(str(self.out/"全文旁白.wav")) as f:
            new = p.np.frombuffer(f.readframes(f.getnframes()), "<i2")
        self.assertTrue(p.np.array_equal(new[:at], old[:at]))
        self.assertFalse(new[at:at+span].any())
        self.assertTrue(p.np.array_equal(new[at+span:], old[at:]))
        cues = p.srt(self.out/"zh-Hans.srt")
        self.assertEqual(cues, p.retime(p.srt(p.BASE/"zh-Hans.srt")))
        self.assertEqual(p.bcc(cues), p.read_json(self.out/"zh-Hans.bcc"))
        self.assertTrue(all(c.end <= 323000 or c.start >= 331000 for c in cues))

    def test_delivered_gain_and_aac(self):
        def audio(path, t, length=2):
            return p.np.frombuffer(p.ff("-ss", t, "-i", path, "-t", length, "-map", "0:a:0",
                                         "-ac", 2, "-ar", p.SR, "-f", "f32le", "-"), "<f4").reshape(-1, 2)
        v = p.read_voice()
        for t in (3, 240, 322, 323, 325, 329, 331, 470, 522, 639):
            size = 1 if t in (322, 639) else 2
            bed = audio(self.out/p.STEM, t, size)
            reference = bed.copy()
            if t < 323 or t >= 331:
                old_t = t if t < 323 else t-8
                old = audio(p.BASE/p.STEM, old_t, size)
                ratio = p.np.linalg.norm(bed)/p.np.linalg.norm(old)
                self.assertGreater(ratio, 2)
                self.assertLess(ratio, 2.83)
                i = old_t*p.SR
                reference += v[i:i+len(bed), None]*(p.CENTER/32768)
            encoded = audio(self.out/p.MOVIES[1], t, size)
            self.assertGreater(p.np.corrcoef(reference.ravel(), encoded.ravel())[0, 1], .997)
        report = p.read_json(self.out/"验收.json")
        self.assertGreater(report["music_only"]["LUFS"]-report["score"]["LUFS"], 8)

    def test_path_visible_in_final_picture(self):
        def picture(t):
            return p.np.frombuffer(p.ff("-ss", f"{t:.6f}", "-i", self.out/p.MOVIES[1], "-map", "0:v",
                                        "-frames:v", 1, "-vf", "scale=640:360", "-pix_fmt", "rgb24", "-f",
                                        "rawvideo", "-"), "u1").reshape(360, 640, 3).astype(int)
        base = picture(p.CUT)
        for j, (a, b) in enumerate(zip(p.WORDS, p.WORDS[1:])):
            start, end = visible_segment(center(a), center(b))
            x, y, _ = (start+end)/2
            cx, cy = round(320+45*x), round(180-45*y)
            f = round((ARRIVALS[j]+.29+ARRIVALS[j+1])/2*p.FPS)
            delta = picture(p.CUT+f/p.FPS)-base
            self.assertGreater((delta[cy-6:cy+7, cx-7:cx+8, 2] > 15).sum(), 15)
        self.assertLess(abs(base-picture(p.CUT+p.SECONDS-.15)).mean(), .7)


if __name__ == "__main__":
    unittest.main()
