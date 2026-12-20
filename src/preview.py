"""Inspect one complete shader pass per shot without building the flow cache."""

import cv2 as cv
import numpy as np

from finish import Finish, unpack
from flow import displacement, estimator, guide
from look import LOOKS
from survey import MEDIA, B

PICKS = [88, 62, 136, 84, 103]


def sample(renderer, i, k):
    cap = cv.VideoCapture(str(MEDIA / f"{i}.mp4"))
    try:
        for _ in range(k - 1):
            cap.grab()
        images = []
        for tex in renderer.triplet:
            ok, bgr = cap.read()
            if not ok:
                raise RuntimeError(f"Cannot decode shot {i} near frame {k}")
            images.append(bgr)
            tex.write(cv.cvtColor(bgr, cv.COLOR_BGR2RGB).tobytes())
    finally:
        cap.release()
    prev, cur, after = map(guide, images)
    opt = estimator()
    flow = np.dstack([displacement(opt, cur, after), displacement(opt, cur, prev)])
    result = unpack(renderer.produce(i, k, flow))
    pair = [
        cv.resize(img, (1280, 548), interpolation=cv.INTER_AREA) for img in (images[1], result)
    ]
    if pair[1].std() < 5 or cv.absdiff(*pair).mean() < 1:
        raise RuntimeError(f"Empty or unchanged render at shot {i}")
    return np.vstack(pair)


if __name__ == "__main__":
    folder = B / "previews"
    folder.mkdir(exist_ok=True, parents=True)
    renderer = Finish()
    print(renderer.ctx.info["GL_RENDERER"])
    for i, (look, frame) in enumerate(zip(LOOKS, PICKS, strict=True), 1):
        path = folder / f"{i}-{look}.jpg"
        if not cv.imwrite(str(path), sample(renderer, i, frame), [cv.IMWRITE_JPEG_QUALITY, 96]):
            raise OSError(path)
        print(path)
