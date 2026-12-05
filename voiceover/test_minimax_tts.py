"""Offline checks only; no credentials or network calls."""

import argparse
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import minimax_tts as tts


class AuditionTests(unittest.TestCase):
    def setUp(self):
        self.spec = tts.read_json(tts.ROOT / "sample_v05.json")

    def test_request_conventions(self):
        request = tts.build_request(self.spec)
        self.assertEqual(request["voice_setting"]["voice_id"], "male-qn-daxuesheng")
        self.assertFalse(request["stream"])
        self.assertTrue(request["subtitle_enable"])
        self.assertEqual(request["output_format"], "hex")
        self.assertIn("<#0.8#>", request["text"])
        self.assertNotIn("Authorization", request)
        self.assertNotIn("API_KEY", json.dumps(request))

    def test_audio_response(self):
        response = {"base_resp": {"status_code": 0}, "data": {"audio": "494433"}}
        self.assertEqual(tts.decode_audio(response), b"ID3")
        for response in (
            {"base_resp": {"status_code": 1004}},
            {"base_resp": {"status_code": 0}, "data": {}},
            {"base_resp": {"status_code": 0}, "data": {"audio": "invalid"}},
        ):
            with self.assertRaises(tts.AuditionError):
                tts.decode_audio(response)

    def test_stable_cache_id(self):
        request = tts.build_request(self.spec)
        self.assertEqual(tts.fingerprint(request), tts.fingerprint(dict(reversed(list(request.items())))))
        changed = {**request, "text": request["text"] + "。"}
        self.assertNotEqual(tts.fingerprint(request), tts.fingerprint(changed))

    def test_dry_run_does_not_read_key_or_fetch(self):
        args = argparse.Namespace(sample=tts.ROOT / "sample_v05.json", run=False, retry=False)
        with patch.object(tts, "load_key") as load_key, patch.object(tts, "fetch") as fetch:
            with contextlib.redirect_stdout(io.StringIO()):
                tts.preview(args)
            load_key.assert_not_called()
            fetch.assert_not_called()

    def test_cached_result_does_not_read_key_or_fetch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sample = root / "sample.json"
            tts.write_json(sample, self.spec)
            output = root / "output" / self.spec["id"] / tts.fingerprint(tts.build_request(self.spec))
            output.mkdir(parents=True)
            tts.write_json(output / "manifest.json", {"test": True})
            (output / "audio.mp3").write_bytes(b"ID3")
            args = argparse.Namespace(sample=sample, run=True, retry=False)
            with patch.object(tts, "ROOT", root), patch.object(tts, "load_key") as load_key, patch.object(tts, "fetch") as fetch:
                with contextlib.redirect_stdout(io.StringIO()):
                    tts.preview(args)
                load_key.assert_not_called()
                fetch.assert_not_called()

    def test_pending_attempt_is_not_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sample = root / "sample.json"
            tts.write_json(sample, self.spec)
            output = root / "output" / self.spec["id"] / tts.fingerprint(tts.build_request(self.spec))
            output.mkdir(parents=True)
            tts.write_json(output / "request_attempt.json", {})
            args = argparse.Namespace(sample=sample, run=True, retry=False)
            with patch.object(tts, "ROOT", root), patch.object(tts, "load_key", return_value="test-only"), patch.object(tts, "fetch") as fetch:
                with contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(tts.AuditionError):
                        tts.preview(args)
                fetch.assert_not_called()

    def test_mocked_generation_saves_audio_and_subtitles_without_key(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sample = root / "sample.json"
            tts.write_json(sample, self.spec)
            response = {
                "base_resp": {"status_code": 0},
                "data": {
                    "audio": "494433",
                    "subtitle_file": "https://example.invalid/subtitles.json",
                },
                "extra_info": {"audio_length": 1000},
            }
            subtitles = [{"text": "测试", "start": 0, "end": 1000}]
            args = argparse.Namespace(sample=sample, run=True, retry=False)
            with patch.object(tts, "ROOT", root), patch.object(tts, "load_key", return_value="test-only-secret"), patch.object(tts, "fetch", side_effect=[
                json.dumps(response).encode(),
                json.dumps(subtitles).encode(),
            ]) as fetch:
                with contextlib.redirect_stdout(io.StringIO()) as captured:
                    tts.preview(args)
                self.assertEqual(fetch.call_count, 2)
                self.assertNotIn("Authorization", fetch.call_args_list[1].args[0].headers)
                self.assertNotIn("test-only-secret", captured.getvalue())
            output = root / "output" / self.spec["id"] / tts.fingerprint(tts.build_request(self.spec))
            self.assertEqual((output / "audio.mp3").read_bytes(), b"ID3")
            self.assertEqual(tts.read_json(output / "subtitles.raw.json"), subtitles)
            self.assertTrue(tts.read_json(output / "manifest.json")["subtitles_saved"])
            for path in output.glob("*.json"):
                self.assertNotIn("test-only-secret", path.read_text())

    def test_configure_refuses_noninteractive_input(self):
        with patch("sys.stdin.isatty", return_value=False), patch.object(tts.getpass, "getpass") as prompt:
            with self.assertRaises(tts.AuditionError):
                tts.configure()
            prompt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
