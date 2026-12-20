"""Extract the aligned stills and a short animated README from the comparison exports."""

import subprocess
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

from encode import OUT
from look import LOOKS, START
from preview import PICKS
from survey import ROOT


def gallery(folder):
    dest = ROOT / "docs"
    frames = []
    for i, (look, pick, start) in enumerate(zip(LOOKS, PICKS, START, strict=True), 1):
        clip = folder / f"Compare-{i}-{look}.mp4"
        n = pick - start
        # Crop two lines from each edge, including the divider. Both halves match exactly.
        for label, y in (("source", 2), ("grade", 824)):
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-ss",
                    f"{n / 24:.7f}",
                    "-i",
                    str(clip),
                    "-frames:v",
                    "1",
                    "-vf",
                    f"crop=1920:818:0:{y},scale=in_color_matrix=bt709:out_color_matrix=bt601:out_range=full,format=yuvj444p",
                    "-q:v",
                    "2",
                    str(dest / f"{label}-{i}.jpg"),
                ],
                check=True,
            )
        pos = min(n - 24, 144 - 48)
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-ss",
                str(pos / 24),
                "-i",
                str(clip),
                "-an",
                "-vf",
                "select=not(mod(n\\,3)),scale=640:548:flags=area:in_color_matrix=bt709",
                "-fps_mode",
                "passthrough",
                "-frames:v",
                "16",
                "-pix_fmt",
                "bgr24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        frames.extend(np.frombuffer(raw, np.uint8).reshape(16, 548, 640, 3))
    anim = cv.Animation()
    anim.frames = frames
    anim.durations = [125] * len(frames)
    anim.loop_count = 0
    if not cv.imwriteanimation(
        str(dest / "comparison.webp"), anim, [cv.IMWRITE_WEBP_QUALITY, 79]
    ):
        raise OSError("WebP export failed")


if __name__ == "__main__":
    gallery(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
