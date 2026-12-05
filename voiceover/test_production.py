"""Offline checks for editorial subtitles and the chapter recording requests."""

from pathlib import Path
from contextlib import redirect_stdout
from decimal import Decimal
from io import StringIO
import tempfile
import unittest

import prepare_production as prod
from minimax_tts import build_request, fingerprint, read_json


class ProductionTests(unittest.TestCase):
    def test_authorized_reference_usage(self):
        payload = build_request(read_json(prod.HERE/"sample_v05.json"))
        self.assertEqual(prod.billing_units(payload["text"]),479)

    def test_locked_chapter_has_no_request(self):
        with self.assertRaisesRegex(ValueError,"只读复用"):
            prod.request_spec("09",[],[],{})

    def test_existing_review_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as path:
            with self.assertRaises(FileExistsError):
                prod.prepare(Path("not-opened.mp4"), Path(path))

    def test_spoken_names_do_not_change_subtitle(self):
        text = "这是强 Bruhat 序。看 Hasse 图。"
        spec = prod.request_spec("07",[text],[prod.Cue(0,3000,text)],
                                 read_json(prod.HERE/"sample_v05.json"))
        self.assertEqual(spec["segments"][0]["display_text"],text)
        self.assertEqual(build_request(spec)["text"],"这是强布吕阿序。看哈塞图。")

    def test_thinking_pause_occurs_once(self):
        a,b = "消去这些，留下的是什么？","第一幅图的左上角，点数也不会少。"
        spec = prod.request_spec("10",[a+b],[prod.Cue(0,3000,a),prod.Cue(5000,8000,b)],
                                 read_json(prod.HERE/"sample_v05.json"))
        self.assertEqual(build_request(spec)["text"],a+"\n<#2#>\n"+b)

    @unittest.skipUnless(prod.MOVIE.is_file(), "已审 MP4 不在本机")
    def test_entire_subtitle_edit_and_all_source_gaps(self):
        old = prod.track(prod.MOVIE)
        new = prod.refine(old)
        self.assertEqual((len(old),len(new)),(129,183))
        for cue in old:
            children = [c for c in new if c.start>=cue.start and c.end<=cue.end]
            self.assertEqual("".join(c.text for c in children),cue.text)
            self.assertEqual((children[0].start,children[-1].end),(cue.start,cue.end))
            self.assertTrue(all(a.end==b.start for a,b in zip(children,children[1:])))
        self.assertIn(prod.Cue(527728,531660,"再删掉左边两列，又删掉了两个。"),new)

    @unittest.skipUnless(all(p.is_file() for p in (prod.MOVIE, prod.CH07_CACHE/"audio.mp3",
                                                   prod.CACHE/"audio.mp3")), "本机审核素材不全")
    def test_recording_package(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            out = Path(tmp)/"recording"
            prod.prepare(prod.MOVIE,out,recording=True)
            manifest = read_json(out/"录音清单.json")
            rows = {r["chapter"]:r for r in manifest["chapters"]}
            new = ["01","02","03","04","05","06","08","10","11"]
            self.assertEqual(list(rows),[f"{n:02}" for n in range(1,12)])
            self.assertEqual(sorted(p.name for p in (out/"requests").iterdir()),
                             [f"ch{n}.json" for n in new])
            for n,sha,t in [("07",prod.CH07_SHA,70.920),("09",prod.LOCK_SHA,60.264)]:
                row = rows[n]
                self.assertEqual((row["action"],row["audio_sha256"],row["duration_seconds"],
                                  row["units"],Decimal(row["estimate_cny"])),("reuse",sha,t,0,0))
            for n in new:
                spec = read_json(out/"requests"/f"ch{n}.json")
                payload = build_request(spec)
                self.assertEqual((rows[n]["fingerprint"],rows[n]["units"]),
                                 (fingerprint(payload),prod.billing_units(payload["text"])))
                self.assertEqual((spec["model"],spec["voice_id"],spec["speed"]),
                                 ("speech-2.8-hd","male-qn-daxuesheng",1.0))
                self.assertNotRegex(payload["text"],"Bruhat|布吕阿")
            batches = manifest["batches"]
            self.assertEqual([n for b in batches for n in b["chapters"]],new)
            for b in batches:
                self.assertEqual(b["units"],sum(rows[n]["units"] for n in b["chapters"]))
                self.assertEqual(Decimal(b["estimate_cny"]),prod.RATE*b["units"])
            self.assertEqual((manifest["units_total"],manifest["estimate_cny"]),
                             (sum(b["units"] for b in batches),"1.3923"))
            captions = prod.track(out/"subtitle-review.mp4")
            self.assertEqual(len(captions),183)
            text = "".join(c.text for c in captions)
            sheet = (out/"全片录音稿.md").read_text(encoding="utf-8")
            for _,old,updated in prod.RECORDING_EDITS:
                for material in (sheet,text):
                    self.assertIn(updated,material)
                    self.assertNotIn(old,material)
            self.assertIn("这就是强 Bruhat 序。",text)


if __name__=="__main__":
    unittest.main()
