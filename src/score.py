"""Stereo film score, separated Foley and designed perspective."""

import subprocess as sp

import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile

from survey import MEDIA, B

R = 48000
secs = 30
rng = np.random.default_rng(1994)


def load(f):
    data = sp.check_output(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            str(MEDIA / f),
            "-vn",
            "-ar",
            str(R),
            "-ac",
            "2",
            "-f",
            "f32le",
            "-",
        ]
    )
    return np.frombuffer(data, np.float32).reshape(-1, 2).astype("d")


def band(a, lo, hi):
    return signal.sosfilt(signal.butter(3, [lo, hi], "bandpass", fs=R, output="sos"), a, axis=0)


def db(x):
    return 10 ** (np.array(x) / 20)


def fade(t):
    return np.sin(np.clip(t, 0, 1) * np.pi * 0.5) ** 2


def mix():
    folder = B / "wav"
    folder.mkdir(exist_ok=True, parents=True)
    time = np.arange(R * secs) / R
    music = load("score.mp3")[: len(time)]
    music *= db(
        np.interp(
            time,
            [0, 1, 4, 7, 8, 13, 16, 19, 21, 23, 24.7, 27, 30],
            [4, 5, 6.2, 4.8, 2.7, 3.6, 4.6, 1.1, 3.3, 4, 1.7, 5.2, 0],
        )
    )[:, None]
    live = np.zeros_like(music)

    def place(clip, start, vol, attack, release, pan=0):
        t = np.arange(len(clip)) / R
        env = db(vol) * fade(t / max(0.001, attack)) * fade((t[-1] - t) / max(0.001, release))
        off = round(start * R)
        a = max(0, -off)
        b = min(len(clip), len(live) - off)
        clip = clip * env[:, None]
        balance = np.stack(
            [
                np.sqrt(1.0 - np.broadcast_to(pan, t.shape)),
                np.sqrt(1.0 + np.broadcast_to(pan, t.shape)),
            ],
            axis=1,
        )
        live[a + off : b + off] += clip[a:b] * balance[a:b]

    # Retain native ambience as a floor. The cloth and horse clips include faint
    # musical notes, so use less of those two beneath the original orchestral cue.
    for i in range(1, 6):
        src = load(f"{i}.mp4")
        start = [0, 5.71, 11.63, 17.68, 23.65][i - 1]
        place(band(src, 41, 14800), start, [6, -21, -10, -10, -22][i - 1], 0.48, 0.7)
    # Six-second spatial effects. Each is shaped to its own acoustic distance.
    fx = [band(load(f"fx{i}.mp3"), 35, 15300) for i in range(1, 6)]
    place(fx[0], 0.34, 17.3, 0.23, 1.10)
    hoof = fx[1]
    hoof = hoof / (1.0 + np.abs(hoof) * 2.85)
    place(hoof, 5.76, 1.9, 0.33, 0.84, np.linspace(-0.18, 0.14, len(hoof)))
    place(fx[2], 11.86, 11.0, 0.34, 0.62)
    place(fx[3], 17.67, -9.4, 0.54, 1.1, 0.18)
    fabric = fx[4].copy()
    fabric *= db(
        np.interp(
            np.arange(len(fabric)) / R,
            [0, 2, 2.4, 3.0, 3.25, 4.6, 5.1],
            [5.0, 3.0, -4.0, -11.0, -4.0, -8.0, -17.0],
        )
    )[:, None]
    place(fabric, 23.95, 1.1, 0.17, 1.38, -0.04)

    def rise(start, length, low, high, peak, pan=0.0):
        t = np.arange(int(R * length)) / R
        a = band(rng.normal(size=(len(t), 2)), low, high)
        a /= a.std()
        place(a, start, peak, length * 0.67, length * 0.33, np.linspace(-pan, pan, len(t)))

    def impact(start, frequency, gain, tau):
        t = np.arange(int(2.3 * R)) / R
        p = 2 * np.pi * frequency * (t - 0.067 * np.exp(-16 * t))
        wave = np.cos(p) * 0.73 + np.sin(1.998 * p) * 0.3
        place(
            np.stack([wave, wave], axis=1) * np.exp(-t[:, None] / tau),
            start,
            gain,
            0.025,
            0.61,
        )

    impact(0.21, 40, -21, 0.93)
    rise(1.65, 3.2, 170, 650, -40.0, 0.54)
    rise(4.43, 2.54, 44, 135, -27.6, 0.24)
    impact(5.99, 46, -17.3, 0.55)
    rise(10.36, 2.22, 53, 195, -34, 0.31)
    rise(13.14, 1.65, 73, 472, -27.0, -0.6)
    rise(13.31, 1.51, 320, 4900, -37.0, -0.77)
    impact(14.1, 37.0, -18, 0.36)
    rise(17.7, 2.5, 31, 164, -32.0, 0.16)
    impact(19.25, 45.0, -17.5, 0.73)
    rise(23.01, 2.05, 131, 741, -34.0, 0.36)
    impact(24.12, 49.0, -19.0, 0.81)
    # Controlled sub, gentle peak limiter. Leave headroom for AAC delivery.
    music[26 * R :] += (
        0.24
        * music[round(25.57 * R) : round(29.57 * R)]
        * fade(np.arange(4 * R)[:, None] / (R * 0.48))
    )
    x = band(live + music, 25, 19900)
    x *= db(3.85)
    envelope = ndimage.maximum_filter1d(np.max(np.abs(x), axis=1), size=5100)
    reduction = ndimage.gaussian_filter1d(
        np.minimum(1.0, 0.815 / (envelope[::48] + 0.00001)), 16
    )
    x *= np.interp(time, np.arange(len(reduction)) * 0.001, reduction)[:, None]
    x *= fade(time / 0.039)[:, None] * fade((secs - time) / 0.26)[:, None]
    x *= min(1.2, 0.854 / np.abs(x).max())
    print("peak", np.max(np.abs(x)), "RMS", 20 * np.log10(x.std()))

    def write(name, v):
        wavfile.write(folder / (name + ".wav"), R, np.round(v * 2147483647).astype("<i4"))

    write("Chroma", x)
    for k in range(5):
        ix = np.arange(6 * R) / R
        env = fade(ix / (0.045 if k == 0 else 0.29)) * fade(
            (6.0 - ix) / (0.54 if k < 4 else 0.25)
        )
        write(str(k + 1), x[k * 6 * R : (k + 1) * 6 * R] * env[:, None])


if __name__ == "__main__":
    mix()
