"""Offline tests for mapping the approved picture to real speech time."""

import importlib.util
import unittest

if importlib.util.find_spec("av") and importlib.util.find_spec("numpy"):
    import assemble_review as review
else:
    review = None


@unittest.skipUnless(review,"合片测试需使用项目 .venv")
class AssemblyTests(unittest.TestCase):
    def test_locked_v05_is_not_retimed(self):
        frames = 1447
        indices = review.picture_map([],[],frames,544.292,"09")
        self.assertEqual(list(indices),list(range(484*24,484*24+frames)))

    def test_answer_is_not_revealed_during_recorded_pause(self):
        cue = review.Cue
        old = [cue(0,1000,"问"),cue(1000,2000,"答")]
        new = [cue(0,2000,"问"),cue(5000,6000,"答")]
        indices = review.picture_map(old,new,144,2,"01")
        self.assertEqual(set(indices[48:120]),{23})
        self.assertGreaterEqual(indices[120],24)
        self.assertTrue(all(a<=b for a,b in zip(indices,indices[1:])))

    def test_provider_gap_is_not_filled_with_subtitles(self):
        cue = review.Cue
        raw = [dict(start=0,end=1,text="问题。"),dict(start=3,end=4,text="答案。")]
        old = [cue(0,2000,"问题。"),cue(2000,4000,"答案。")]
        self.assertEqual(review.short_cues(old,raw,review.np.zeros(review.SR*4)),
                         [cue(0,1000,"问题。"),cue(3000,4000,"答案。")])

    def test_changed_words_fail_before_render(self):
        with self.assertRaisesRegex(ValueError,"文字有差异"):
            review.short_cues([review.Cue(0,1000,"之一")],[dict(start=0,end=1,text="唯一")],[])


if __name__=="__main__":
    unittest.main()
