"""Checks for the subtitle package, context-dependent readings and the S4 pause."""

import importlib.util
import unittest

if all(importlib.util.find_spec(m) for m in ("av","numpy","PIL")):
    import polish_review as p
else:
    p = None


@unittest.skipUnless(p,"请用项目 .venv 运行精修测试")
class PolishTests(unittest.TestCase):
    def test_two_readings_in_one_line(self):
        self.assertEqual(p.phonetics("两排数仍然从小到大，配对和仍然只数右下角。"),["shù","shǔ"])
        self.assertEqual(p.phonetics("减掉的行数和列数也相同。"),["háng","shù","shù"])

    def test_bcc_preserves_gap_and_milliseconds(self):
        result = p.bcc([p.Cue(710,1403,"第一行。"),p.Cue(1903,2999,"数一遍。")])["body"]
        self.assertEqual(result,[
            {"from":.710,"to":1.403,"location":2,"content":"第一行。"},
            {"from":1.903,"to":2.999,"location":2,"content":"数一遍。"}])

    def test_single_pickup_no_embedded_hold(self):
        spec = p.pickup_spec()
        self.assertEqual(len(spec["segments"]),1)
        self.assertEqual(p.build_request(spec)["text"],"".join(p.SAY))
        self.assertEqual(p.billing_units(p.build_request(spec)["text"]),48)

    def test_encoded_demo(self):
        out = p.HERE/"output/polish-v1"
        if not (out/"0530衔接-临时导听.mp4").exists():
            self.skipTest("本机尚未导出小样")
        report = p.read_json(out/"精修核验.json")["clip"]
        movie = out/"0530衔接-临时导听.mp4"
        self.assertAlmostEqual(report["return_to_gold"]-report["guide_end"],.5,places=3)
        signal = p.decode(movie)
        a,b = (round(report[t]*p.SR) for t in ("guide_end","return_to_gold"))
        self.assertLess(p.np.abs(signal[a+320:b-320].astype(int)).max(),4)
        self.assertGreater(signal[a-p.SR//2:a].std(),70)
        self.assertGreater(signal[b:b+p.SR//2].std(),70)


if __name__=="__main__":
    unittest.main()
