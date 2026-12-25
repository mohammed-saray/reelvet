import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("reel_text", Path(__file__).parents[1] / "skills/reelvet/scripts/reel_text.py")
rv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rv)
LONG = " ".join(["useful"] * 30)
URL = "https://www.youtube.com/shorts/abc123"

class Capture(io.StringIO):
    def reconfigure(self, **kwargs):
        pass

class ReelTextTests(unittest.TestCase):
    def cli(self, url=URL, metadata=None, extra=(), available=None):
        meta = {"description": LONG, "uploader": "creator", "duration": 30}
        if metadata is not None:
            meta.update(metadata)
        out = Capture()
        with patch.object(sys, "argv", ["reel_text.py", url, *extra]), patch.object(rv, "meta", return_value=meta), patch.object(rv.shutil, "which", side_effect=available or (lambda _: "found")), contextlib.redirect_stdout(out):
            rv.main()
        return json.loads(out.getvalue())

    def test_caption_does_not_need_ffmpeg(self):
        data = self.cli(available=lambda tool: "found" if tool == "yt-dlp" else None)
        self.assertEqual(data["source"], "caption")
        self.assertEqual(data["caption"], LONG)

    def test_unapproved_url_rejected_before_fetch(self):
        for url in ("http://www.youtube.com/shorts/x", "https://example.com/watch", "https://youtube.com.evil.test/watch", "https://user@youtube.com/watch", "file:///tmp/video.mp4", "--config-location=bad"):
            with self.subTest(url=url):
                with self.assertRaises(SystemExit):
                    self.cli(url=url)

    def test_playlist_rejected(self):
        with self.assertRaises(SystemExit):
            self.cli(metadata={"_type": "playlist", "entries": []})

    def test_caption_reports_uploader(self):
        data = self.cli()
        self.assertEqual(data["uploader"], "creator")
        self.assertIsNone(data["transcript"])

    def test_long_video_does_not_download_audio(self):
        with patch.object(rv, "transcribe", return_value=("fixture", "en")) as transcription:
            with self.assertRaises(SystemExit):
                self.cli(metadata={"duration": 301, "description": ""})
            transcription.assert_not_called()

    def test_unknown_duration_does_not_download_audio(self):
        with patch.object(rv, "transcribe", return_value=("fixture", "en")) as transcription:
            with self.assertRaises(SystemExit):
                self.cli(metadata={"duration": None, "description": ""})
            transcription.assert_not_called()

    def test_auto_scratch_removes_audio_even_on_success(self):
        captured = []
        def fake_transcription(url, out, model):
            captured.append(Path(out))
            (Path(out) / "audio.mp3").write_bytes(b"fixture")
            return "hello", "en"
        with patch.object(rv, "transcribe", side_effect=fake_transcription):
            data = self.cli(metadata={"description": ""})
        self.assertEqual(data["transcript"], "hello")
        self.assertFalse(captured[0].exists())

    def test_auto_scratch_removes_audio_on_failure(self):
        captured = []
        def failure(url, out, model):
            captured.append(Path(out))
            (Path(out) / "audio.mp3").write_bytes(b"fixture")
            raise RuntimeError("failed")
        with patch.object(rv, "transcribe", side_effect=failure):
            with self.assertRaises(RuntimeError):
                self.cli(metadata={"description": ""})
        self.assertFalse(captured[0].exists())

    def test_external_command_has_finite_timeout(self):
        def fake_run(cmd, **kwargs):
            self.assertGreater(kwargs.get("timeout", 0), 0)
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        with patch.object(rv.subprocess, "run", side_effect=fake_run):
            rv.run(["example"])

    def test_caption_only_never_transcribes(self):
        with patch.object(rv, "transcribe") as transcription:
            data = self.cli(metadata={"description": ""}, extra=("--caption-only",))
        self.assertEqual(data["source"], "caption")
        self.assertTrue(data["transcript_needed"])
        transcription.assert_not_called()

    def test_bait_arabic_and_ordinary_caption(self):
        self.assertTrue(rv.needs_transcript("اكتب دليل بالكومنت " + LONG))
        self.assertFalse(rv.needs_transcript(LONG))

if __name__ == "__main__":
    unittest.main()
