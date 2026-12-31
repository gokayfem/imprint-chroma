"""Make a ProRes master, 4K web film and aligned comparison without titles."""

import concurrent.futures as cf
import subprocess as sp
import time

from look import LOOKS, START
from survey import MEDIA, ROOT, B

OUT = ROOT / "output"
M = B / "mux"
MASTER = B / "masters"
A = B / "wav"
FLAGS = "lanczos+accurate_rnd+full_chroma_int"
COLOR = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
# FFmpeg 7.1 and 8 take these from the frames and ignore the output options above.
TAGS = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
AUDIO = ["-c:a", "aac", "-b:a", "288k", "-ar", "48000"]


def run(*args):
    sp.run(
        [
            "ffmpeg",
            "-y",
            "-nostdin",
            "-loglevel",
            "error",
            "-filter_complex_threads",
            "4",
            *map(str, args),
        ],
        check=True,
    )


def video(crf, rate, threads=5):
    return [
        *COLOR,
        "-c:v",
        "libx264",
        "-crf",
        str(crf),
        "-threads",
        str(threads),
        "-maxrate",
        f"{rate}M",
        "-bufsize",
        f"{rate + 6}M",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-x264-params",
        "aq-mode=3:aq-strength=0.82:deblock=-1,-1:rc-lookahead=36:scenecut=0:keyint=144:min-keyint=144",
        "-movflags",
        "+faststart",
    ]


def combine():
    (M / "edit.txt").write_text("".join(f"file '{i}.mov'\n" for i in range(1, 6)))
    run(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        M / "edit.txt",
        "-i",
        A / "Chroma.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        *COLOR,
        "-c:a",
        "pcm_s24le",
        "-movflags",
        "+faststart",
        MASTER / "Chroma-4K-ProRes-HQ.mov",
    )


def film():
    run(
        "-threads",
        "4",
        "-i",
        MASTER / "Chroma-4K-ProRes-HQ.mov",
        "-vf",
        f"scale=3840:1644:flags={FLAGS},format=yuv420p,{TAGS}",
        *video(15.4, 20, 7),
        *AUDIO,
        OUT / "Chroma-Film.mp4",
    )
    print("Film done", flush=True)


def stack(i):
    n = START[i - 1]
    proc = f"[0:v]trim=start_frame={n}:end_frame={n + 144},setpts=PTS-STARTPTS,fps=24,scale=1920:822:in_color_matrix=bt601:out_color_matrix=bt709:flags={FLAGS},format=yuv420p,setsar=1[top];[1:v]scale=1920:822:flags={FLAGS},format=yuv420p,setsar=1[bot];[top][bot]vstack,drawbox=x=0:y=821:w=iw:h=2:color=black:t=fill[pair]"
    run(
        "-threads",
        "3",
        "-i",
        MEDIA / f"{i}.mp4",
        "-threads",
        "3",
        "-i",
        M / f"{i}.mov",
        "-i",
        A / f"{i}.wav",
        "-filter_complex",
        f"{proc};[pair]{TAGS}[tagged]",
        "-map",
        "[tagged]",
        "-map",
        "2:a:0",
        *video(15.1, 19, 5),
        *AUDIO,
        OUT / f"Compare-{i}-{LOOKS[i - 1]}.mp4",
    )
    print("Pair", i, flush=True)


def single(i):
    run(
        "-threads",
        "3",
        "-i",
        M / f"{i}.mov",
        "-i",
        A / f"{i}.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-filter_threads",
        "3",
        "-vf",
        f"scale=3840:1644:flags={FLAGS},format=yuv420p,{TAGS}",
        *video(15, 58),
        *AUDIO,
        OUT / f"Film-{i}-{LOOKS[i - 1]}.mp4",
    )
    print("Single", i, flush=True)


def assemble():
    shots = sorted(OUT.glob("Compare-*.mp4"))
    if len(shots) != 5:
        raise RuntimeError(shots)
    (M / "pair.txt").write_text(
        "".join(f"file '{p.absolute()}'\nduration 6.0\n" for p in shots)
    )
    run(
        "-copyts",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        M / "pair.txt",
        "-i",
        A / "Chroma.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        *COLOR,
        *AUDIO,
        "-movflags",
        "+faststart",
        OUT / "Chroma-Comparison.mp4",
    )
    print("Comparison done", flush=True)


def main():
    start = time.monotonic()
    for p in [OUT, M, MASTER]:
        p.mkdir(parents=True, exist_ok=True)
    combine()
    with cf.ThreadPoolExecutor(2) as pool:
        mainfilm = pool.submit(film)
        ordered = [pool.submit(stack, i) for i in range(1, 6)]
        for task in ordered:
            task.result()
        assemble()
        mainfilm.result()
        print("Reel seconds", round(time.monotonic() - start, 2), flush=True)
        for done in pool.map(single, range(1, 6)):
            pass
    print("All seconds", round(time.monotonic() - start, 2), flush=True)


if __name__ == "__main__":
    main()
