"""A video with no audio track must not crash the pipeline. Needs ffmpeg/ffprobe on PATH
(skipped otherwise). Transcription, frame dedup and the Anthropic call are mocked: no network.
Run:  python -m unittest discover -s tests"""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import main  # noqa: E402

HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class NoAudioTrack(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.video = self.tmp / "silent.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "testsrc=size=160x120:rate=10:duration=3", "-pix_fmt", "yuv420p",
                        str(self.video)], check=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_silent_video_is_evaluated_from_frames_only(self):
        work = self.tmp / "work"
        with mock.patch.object(main.config, "WORK_DIR", work), \
                mock.patch.object(main.transcribe, "transcribe",
                                  side_effect=AssertionError("nothing to transcribe")), \
                mock.patch.object(main.frames_mod, "dedupe_frames", side_effect=lambda f: f), \
                mock.patch.object(main.evaluate_mod, "evaluate",
                                  return_value="ok") as ev, \
                contextlib.redirect_stdout(io.StringIO()):
            out = main.run(str(self.video), None, "prompt", "system")
        segments, frames = ev.call_args[0][0], ev.call_args[0][1]
        self.assertEqual(segments, [])
        self.assertGreater(len(frames), 0)
        self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
