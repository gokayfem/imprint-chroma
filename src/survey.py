import os
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
B = Path(os.environ.get("CHROMA_WORK", ROOT / "work")).expanduser().resolve()
QA = B / "qa"
QA.mkdir(exist_ok=True, parents=True)
cv.setNumThreads(4)


def sample(i):
    c = cv.VideoCapture(str(MEDIA / f"{i}.mp4"))
    row = []
    measurements = []
    last = None
    for k in range(158):
        ok, img = c.read()
        assert ok
        small = cv.resize(img, (440, 188), interpolation=cv.INTER_AREA)
        mono = cv.cvtColor(small, cv.COLOR_BGR2GRAY)
        d = 0 if last is None else cv.absdiff(mono, last).mean()
        measurements.append(
            [
                d,
                mono.mean(),
                *np.percentile(mono, [0.5, 5, 25, 50, 75, 95, 99.5]),
                *small.mean(axis=(0, 1))[::-1],
            ]
        )
        last = mono
        if k in (0, 36, 75, 112, 157):
            row.append(cv.resize(img, (366, 156), interpolation=cv.INTER_AREA))
        if k in (
            0,
            6,
            10,
            15,
            24,
            28,
            36,
            45,
            48,
            56,
            62,
            72,
            75,
            82,
            90,
            96,
            106,
            112,
            120,
            128,
            136,
            144,
            151,
            157,
        ):
            cv.imwrite(str(QA / f"s{i}_{k}.png"), img)
    c.release()
    m = np.array(measurements)
    print(
        i,
        "frame delta peak",
        round(m[:, 0].max(), 2),
        m[:, 0].argmax(),
        "mean",
        np.round(m.mean(axis=0), 1),
        "luminance range",
        m[:, 1].min().round(1),
        m[:, 1].max().round(1),
    )
    np.savetxt(QA / f"{i}.tsv", m, fmt="%.3f")
    return np.hstack(row)


if __name__ == "__main__":
    rows = [sample(i) for i in range(1, 6)]
    cv.imwrite(str(QA / "shots.jpg"), np.vstack(rows), [1, 97])
