"""Bidirectional displacement between adjacent source frames, in full-size pixels."""

import time

import cv2 as cv
import numpy as np

from look import START
from survey import MEDIA, B


def estimator():
    opt = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    opt.setFinestScale(1)
    return opt


def guide(img):
    return cv.cvtColor(
        cv.resize(img, (1100, 471), interpolation=cv.INTER_AREA), cv.COLOR_BGR2GRAY
    )


def displacement(opt, a, b):
    # DIS runs at half resolution. Store full-resolution pixels in units of 1/32.
    return np.rint(opt.calc(a, b, None) * 64.0).clip(-32765, 32765).astype(np.int16)


def motion(i):
    tic = time.monotonic()
    c = cv.VideoCapture(str(MEDIA / f"{i}.mp4"))
    opt = estimator()
    out = B / "motion"
    out.mkdir(exist_ok=True, parents=True)
    target = np.lib.format.open_memmap(
        out / f"{i}.npy", mode="w+", dtype=np.int16, shape=(146, 471, 1100, 4)
    )
    for k in range(START[i - 1] - 1):
        c.grab()
    prev = None
    for j in range(146):
        ok, img = c.read()
        if not ok:
            raise RuntimeError(i)
        cur = guide(img)
        if prev is not None:
            target[j - 1, :, :, :2] = displacement(opt, prev, cur)
            target[j, :, :, 2:] = displacement(opt, cur, prev)
        prev = cur
    target.flush()
    c.release()
    print(i, "seconds", round(time.monotonic() - tic, 1), flush=True)


if __name__ == "__main__":
    for i in range(1, 6):
        motion(i)
