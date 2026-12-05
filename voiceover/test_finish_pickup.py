"""Offline regression: a single insertion must leave all other recorded words intact."""

import importlib.util
import unittest
import wave

if all(importlib.util.find_spec(m) for m in ("av","numpy","PIL")):
    import finish_pickup as p
else:
    p = None


@unittest.skipUnless(p,"请使用项目 .venv")
class PickupTests(unittest.TestCase):
    def test_unedited_pcm_and_subtitles(self):
        if not (p.PICKUP/"audio.mp3").exists() or not (p.BASE/"全文旁白.wav").exists():
            self.skipTest("没有本地审核音轨")
        with wave.open(str(p.BASE/"全文旁白.wav"),"rb") as w:
            old = p.np.frombuffer(w.readframes(w.getnframes()),dtype="<i2")
        voice = p.approved_voice()
        original = p.srt(p.BASE/"zh-Hans.srt")
        master,cues,r = p.edit(old,voice,original)
        cut,start = r["cut_sample"],r["voice_sample"]
        extra = len(master)-len(old)
        self.assertTrue(p.np.array_equal(master[:cut],old[:cut]))
        self.assertTrue(p.np.array_equal(master[cut+extra:],old[cut:]))
        self.assertTrue(p.np.array_equal(master[start:start+len(voice)],voice))
        self.assertEqual([c.text for c in cues if c.text not in p.SAY],[c.text for c in original])
        self.assertEqual(r["resume_sample"]-r["voice_end_sample"],16000)
        delta = round(r["added_frames"]*1000/p.FPS)
        for c in original:
            if c.start>332000:
                self.assertIn(p.Cue(c.start+delta,c.end+delta,c.text),cues)

    def test_picture_holds_until_next_phrase(self):
        out = p.HERE/"output/pickup-review-v1"
        if not (out/"验收.json").exists():
            self.skipTest("本机尚未导出正式补录")
        report = p.read_json(out/"验收.json")
        def image(sec):
            return p.np.frombuffer(p.ff("-ss",f"{sec:.6f}","-i",out/"净画面.mp4","-frames:v",1,
                                        "-vf","scale=320:180,format=gray","-f","rawvideo","-"),
                                   dtype="u1").astype(float)
        end,resume = (report[k]/p.SR for k in ("voice_end_sample","resume_sample"))
        reference = image(end-1.0)
        for sec in (end+.05,resume-.08):
            self.assertLess(abs(reference-image(sec)).mean(),.5)
        self.assertGreater(abs(reference-image(resume+1.3)).mean(),2.)


if __name__=="__main__":
    unittest.main()
