"""Offline invariants for the original media and the five custom looks."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cv2 as cv
import numpy as np
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import encode
from check import measure
from flow import displacement, estimator, guide
from look import LOOKS, SIZE, START, TONES, X
from mattes import face
from preview import PICKS
from score import R, fade, secs
from survey import MEDIA


class Demo(unittest.TestCase):
    def test_inputs(self):
        files = (MEDIA / "SHA256SUMS.txt").read_text().splitlines()
        self.assertEqual(len(files), 11)
        for entry in files:
            digest, filename = entry.split()
            with (ROOT / filename).open("rb") as f:
                self.assertEqual(hashlib.file_digest(f, "sha256").hexdigest(), digest, filename)

    def test_plates(self):
        self.assertEqual(len(LOOKS), 5)
        for i, (start, pick) in enumerate(zip(START, PICKS, strict=True), 1):
            with self.subTest(i=i):
                cap = cv.VideoCapture(str(MEDIA / f"{i}.mp4"))
                try:
                    self.assertTrue(cap.isOpened())
                    self.assertEqual(cap.get(cv.CAP_PROP_FPS), 24)
                    self.assertEqual(cap.get(cv.CAP_PROP_FRAME_COUNT), 158)
                    self.assertTrue(1 <= start <= pick < start + 144 < 158)
                    ok, img = cap.read()
                    self.assertTrue(ok)
                    self.assertEqual(img.shape, (*SIZE[::-1], 3))
                    g = guide(img)
                    self.assertEqual(g.shape, (471, 1100))
                    self.assertLess(np.abs(displacement(estimator(), g, g)).mean(), 0.1)
                finally:
                    cap.release()

    def test_print_curves(self):
        self.assertEqual(len(TONES), len(LOOKS))
        for row in TONES:
            curve = PchipInterpolator(X, row)(np.linspace(0, 255, 2048))
            self.assertTrue(np.all(np.diff(curve) >= 0))
            self.assertTrue(0 < curve[0] < curve[-1] < 255)

    def test_moving_matte(self):
        first, middle, last = map(face, (4, 72, 147))
        for mask in (first, middle, last):
            self.assertEqual(mask.shape, (377, 880))
            self.assertEqual(mask.dtype, np.uint8)
            self.assertEqual(mask[157, 330], 255)
            self.assertEqual(mask[170, 720], 0)
            self.assertTrue(np.any((mask > 0) & (mask < 255)))
        self.assertGreater(cv.absdiff(last, first).mean(), 5)

    def test_luma_check_rejects_wrong_frame(self):
        a = np.random.default_rng(24).normal(size=(3, 62, 144))
        self.assertEqual(measure(a, a), 1.0)
        with self.assertRaises(AssertionError):
            measure(a, a[::-1])

    def test_comparison_keeps_exact_frame_times(self):
        from check import verify_timing

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            # A flat stand-in for the graded shot keeps this independent of the renderer.
            subprocess.run(
                [
                    *("ffmpeg", "-loglevel", "error"),
                    *("-f", "lavfi", "-i", "color=gray:s=512x220:r=24:d=6"),
                    *("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo:d=6"),
                    *("-map", "0:v", "-c:v", "prores_ks", "-pix_fmt", "yuv422p10le"),
                    *(str(work / "1.mov"), "-map", "1:a", str(work / "1.wav")),
                ],
                check=True,
            )
            with mock.patch.multiple(encode, M=work, A=work, OUT=work):
                encode.stack(1)
            timing = verify_timing(work / f"Compare-1-{LOOKS[0]}.mp4")
        self.assertEqual(timing, dict(size=[1920, 1644], frames=144, seconds=6))

    def test_edit_and_audio(self):
        self.assertEqual(R * secs, len(LOOKS) * 144 * (R // 24))
        np.testing.assert_allclose(fade(np.array([-1, 0, 0.5, 1, 2])), [0, 0, 0.5, 1, 1])
        timings = json.loads((ROOT / "checks.json").read_text())["timelines"]
        movies = json.loads((ROOT / "films.json").read_text())
        self.assertEqual(len(movies), 12)
        self.assertEqual(len(timings), 13)
        for item in movies:
            t = timings[item["file_name"]]
            self.assertEqual(t["size"], [item["width"], item["height"]])
            self.assertEqual(t["frames"], 24 * t["seconds"])
            self.assertEqual(
                t["frames"], 720 if item["file_name"].startswith("Chroma") else 144
            )

    def test_exports_carry_bt709_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            # A flat stand-in for the graded shot keeps this independent of the renderer.
            subprocess.run(
                [
                    *("ffmpeg", "-loglevel", "error"),
                    *("-f", "lavfi", "-i", "color=gray:s=512x220:r=24:d=6"),
                    *("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo:d=6"),
                    *("-map", "0:v", "-c:v", "prores_ks", "-pix_fmt", "yuv422p10le"),
                    *(str(work / "1.mov"), "-map", "1:a", str(work / "1.wav")),
                ],
                check=True,
            )
            with mock.patch.multiple(encode, M=work, A=work, OUT=work):
                encode.stack(1)
                encode.single(1)
            for prefix in ("Compare", "Film"):
                with self.subTest(prefix=prefix):
                    entries = "stream=color_space,color_transfer,color_primaries"
                    probe = subprocess.check_output(
                        [
                            *("ffprobe", "-v", "error", "-select_streams", "v:0"),
                            *("-show_entries", entries, "-of", "json"),
                            str(work / f"{prefix}-1-{LOOKS[0]}.mp4"),
                        ]
                    )
                    tags = json.loads(probe)["streams"][0]
                    for key in ("color_space", "color_transfer", "color_primaries"):
                        self.assertEqual(tags.get(key), "bt709", key)
