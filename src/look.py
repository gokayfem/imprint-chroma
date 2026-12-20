"""Apply five GLSL color treatments to the original spatial resolution."""

import os
from pathlib import Path

import cv2 as cv
import moderngl as gl
import numpy as np
from scipy.interpolate import PchipInterpolator

from mattes import face
from survey import QA

HERE = Path(__file__).parent
W, H = 2200, 942
SIZE = (W, H)
# Per shot use a monotone tone scale in decoded video levels.
X = [0, 8, 16, 28, 48, 72, 96, 128, 160, 192, 216, 240, 255]
TONES = [
    [1, 5, 10, 22, 42, 68, 95, 135, 169, 200, 223, 245, 251],
    [1, 4, 11, 24, 50, 78, 108, 147, 181, 207, 219, 232, 242],
    [1, 5, 13, 29, 55, 85, 119, 157, 189, 213, 230, 247, 252],
    [1, 4, 10, 19, 36, 59, 85, 127, 171, 208, 230, 245, 252],
    [1, 4, 10, 22, 44, 78, 110, 148, 181, 210, 230, 244, 250],
]
LOOKS = ["Orbit", "The-Crossing", "Night-Train", "Breakwater", "The-Curtain"]
START = [4, 6, 4, 8, 6]


class Print:
    def __init__(self):
        opts = {"backend": os.environ["GL_BACKEND"]} if os.getenv("GL_BACKEND") else {}
        ctx = self.ctx = gl.create_standalone_context(require=330, **opts)
        self.p = ctx.program(
            vertex_shader=(HERE / "quad.vert").read_text(),
            fragment_shader=(HERE / "grade.frag").read_text(),
        )
        self.mesh = ctx.vertex_array(self.p, [])
        self.src = ctx.texture(SIZE, 3)
        self.src.repeat_x = self.src.repeat_y = False
        self.p["source"].value = 0
        film = np.array(
            [PchipInterpolator(X, row)(np.linspace(0, 255, 2048)) / 255 for row in TONES],
            dtype="f",
        )
        self.curves = ctx.texture((2048, 5), 1, film.tobytes(), dtype="f4")
        self.curves.filter = (gl.LINEAR, gl.LINEAR)
        self.curves.repeat_x = self.curves.repeat_y = False
        self.p["curves"].value = 1
        self.mask = ctx.texture((880, 377), 1)
        self.mask.filter = (gl.LINEAR, gl.LINEAR)
        self.mask.repeat_x = self.mask.repeat_y = False
        self.p["mask"].value = 2
        self.fb = ctx.simple_framebuffer(SIZE, components=4, dtype="f2")

    def grade(self, image, i, k, amount=1.0, precision=False):
        assert image.shape == (H, W, 3)
        self.src.write(cv.cvtColor(image, cv.COLOR_BGR2RGB).tobytes())
        self.src.use(0)
        self.src.build_mipmaps(max_level=8)
        self.curves.use(1)
        if i == 3:
            self.mask.write(face(k).tobytes())
        self.mask.use(2)
        self.fb.use()
        self.p["frame"].value = float(k)
        self.p["shot"].value = i
        self.p["strength"].value = amount
        self.mesh.render(vertices=3)
        if precision:
            return np.frombuffer(self.fb.read(components=3, dtype="f2"), np.float16).reshape(
                H, W, 3
            )
        rgb = np.frombuffer(self.fb.read(components=3), np.uint8).reshape(H, W, 3)
        return cv.cvtColor(rgb, cv.COLOR_RGB2BGR)


def test():
    p = Print()
    print(p.ctx.info["GL_RENDERER"])
    rows = []
    for i, keys in enumerate(
        [(10, 62, 112), (10, 62, 112), (10, 48, 136), (10, 75, 112), (15, 48, 112)], 1
    ):
        row = []
        for k in keys:
            a = cv.imread(str(QA / f"s{i}_{k}.png"))
            b = p.grade(a, i, k)
            pair = np.vstack([a, b])
            cv.imwrite(
                str(QA / f"p{i}_{k}.jpg"),
                cv.resize(pair, (1120, 960), interpolation=cv.INTER_AREA),
                [1, 98],
            )
            small = cv.resize(pair, (478, 410), interpolation=cv.INTER_AREA)
            row.append(small)
        cv.imwrite(str(QA / f"row{i}.jpg"), np.hstack(row), [1, 98])
        rows.append(np.hstack(row))
    for i in [0, 1]:
        cv.imwrite(
            str(QA / f"selection{i}.jpg"),
            np.vstack(rows[:3] if i == 0 else rows[3:]),
            [1, 98],
        )


if __name__ == "__main__":
    test()
