"""Read back the two finished reels and compare every cut against the selected input frames."""

import json
import subprocess as sp
from fractions import Fraction

import numpy as np

from encode import MASTER, OUT
from look import LOOKS, START
from survey import MEDIA, B


def verify_timing(f):
    data = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=duration,start_time,nb_frames,time_base,width,height:packet=pts",
                "-of",
                "json",
                str(f),
            ]
        )
    )
    v = data["streams"][0]
    t = Fraction(v["time_base"])
    stamps = sorted(int(p["pts"]) * t for p in data["packets"])
    n = 720 if f.stem.startswith("Chroma") else 144
    if stamps != [Fraction(j, 24) for j in range(n)] or Fraction(v["duration"]) != n // 24:
        raise ValueError(f"Nonuniform timeline in {f.name}")
    return dict(size=[v["width"], v["height"]], frames=n, seconds=n / 24)


def read(f, high=62):
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-threads",
        "3",
        "-i",
        str(f),
        "-an",
        "-filter_threads",
        "2",
        "-vf",
        f"scale=144:{high}:flags=area,format=gray",
        "-f",
        "rawvideo",
        "-",
    ]
    a = np.frombuffer(sp.check_output(args), np.uint8).reshape(-1, high, 144)
    return a.astype("f")


def measure(film, ref):
    a, b = film[:, 2:-2, 2:-2], ref[:, 2:-2, 2:-2]
    a = a - a.mean(axis=(1, 2), keepdims=True)
    b = b - b.mean(axis=(1, 2), keepdims=True)
    norm = np.sqrt((a * a).sum(axis=(1, 2)) * (b * b).sum(axis=(1, 2)))
    corr = (a * b).sum(axis=(1, 2)) / norm
    if not np.all(np.isfinite(corr) & (corr >= 0.975)):
        raise AssertionError((np.argmin(corr), min(corr)))
    return round(float(corr.min()), 5)


if __name__ == "__main__":
    comparison = read(OUT / "Chroma-Comparison.mp4", 124)
    shots = np.vstack([read(MEDIA / f"{i}.mp4")[s : s + 144] for i, s in enumerate(START, 1)])
    film = read(OUT / "Chroma-Film.mp4")
    scores = {}
    for i in range(5):
        s = slice(144 * i, 144 * i + 144)
        scores[i + 1] = {
            "original_top_min_luma_correlation": measure(comparison[s, :62], shots[s]),
            "film_bottom_min_luma_correlation": measure(comparison[s, 62:], film[s]),
        }
    print(scores, flush=True)
    targets = [OUT / "Chroma-Film.mp4", OUT / "Chroma-Comparison.mp4"]
    for i, name in enumerate(LOOKS, 1):
        targets.extend(OUT / f"{prefix}-{i}-{name}.mp4" for prefix in ("Compare", "Film"))
    meta = {f.name: verify_timing(f) for f in targets}
    meta["Chroma-4K-ProRes-HQ.mov"] = verify_timing(MASTER / "Chroma-4K-ProRes-HQ.mov")
    print("timings verified", len(meta))
    (B / "checks.json").write_text(
        json.dumps(dict(timelines=meta, sampled_luma_agreement=scores), indent=2)
    )
