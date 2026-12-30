"""Motion-consistent floating point grade and wide 4K finishing pass."""

import subprocess as sp
import sys
import time

import cv2 as cv
import moderngl as gl
import numpy as np

from look import HERE, SIZE, START, Print
from mattes import face
from survey import MEDIA, QA, B

FINAL = (4096, 1754)


def smooth(tex):
    tex.repeat_x = tex.repeat_y = False
    tex.filter = gl.LINEAR, gl.LINEAR
    return tex


class Finish(Print):
    def __init__(self):
        super().__init__()
        ctx = self.ctx

        def stage(name, tex):
            program = ctx.program(
                vertex_shader=(HERE / "quad.vert").read_text(),
                fragment_shader=(HERE / name).read_text(),
            )
            for index, key in enumerate(tex):
                program[key].value = index
            return program, ctx.vertex_array(program, [])

        self.triplet = [smooth(ctx.texture(SIZE, 3)) for _ in range(3)]
        self.flow = ctx.texture((1100, 471), 4, dtype="i2")
        self.flow.filter = (gl.NEAREST, gl.NEAREST)
        self.temp, self.tmesh = stage(
            "temporal.frag", ["here", "prev", "nextFrame", "displacements"]
        )
        self.pre = smooth(ctx.texture(SIZE, 4, dtype="f2"))
        self.prebuf = ctx.framebuffer([self.pre])
        self.p["finish"].value = 1
        self.neg = smooth(ctx.texture(SIZE, 4, dtype="f2"))
        self.printbuf = ctx.framebuffer([self.neg])
        self.high, self.hmesh = stage("optical.frag", ["negative"])
        self.glow = smooth(ctx.texture(SIZE, 4, dtype="f2"))
        self.lightbuf = ctx.framebuffer([self.glow])
        self.scan, self.smesh = stage("scan.frag", ["negative", "light"])
        self.fb4 = ctx.framebuffer([ctx.texture(FINAL, 4, dtype="u1")])

    def produce(self, i, k, flow, amount=1.0):
        self.flow.write(flow.tobytes())
        self.flow.use(3)
        for n, idx in enumerate([1, 0, 2]):
            self.triplet[idx].use(n)
        self.temp["shot"].value = i
        self.prebuf.use()
        self.tmesh.render(vertices=3)
        self.pre.use(0)
        self.pre.build_mipmaps(max_level=8)
        self.curves.use(1)
        if i == 3:
            self.mask.write(face(k).tobytes())
        self.mask.use(2)
        self.p["shot"].value = i
        self.p["frame"].value = float(k)
        self.p["strength"].value = 1.0
        self.printbuf.use()
        self.mesh.render(vertices=3)
        self.neg.use(0)
        self.neg.build_mipmaps(max_level=4)
        self.lightbuf.use()
        self.hmesh.render(vertices=3)
        self.glow.use(1)
        self.glow.build_mipmaps(max_level=8)
        self.fb4.use()
        self.scan["optics"].value = amount
        self.scan["shot"].value = i
        self.scan["frame"].value = float(k)
        self.smesh.render(vertices=3)
        return self.fb4.read(components=4, dtype="u1")

    def render(self, i, picks=None):
        c = cv.VideoCapture(str(MEDIA / f"{i}.mp4"))
        offset = START[i - 1]
        flow = np.load(B / f"motion/{i}.npy", mmap_mode="r")
        for _ in range(offset - 1):
            c.grab()

        def read(tex):
            ok, img = c.read()
            if not ok:
                raise ValueError("Missing source frame")
            tex.write(cv.cvtColor(img, cv.COLOR_BGR2RGB).tobytes())

        for tex in self.triplet[:2]:
            read(tex)
        for j in range(144):
            read(self.triplet[2])
            k = offset + j
            if picks is None or k in picks:
                yield k, self.produce(i, k, flow[j + 1])
            self.triplet.append(self.triplet.pop(0))
        c.release()


def unpack(out):
    a = np.frombuffer(out, dtype="<u4").reshape(FINAL[::-1])
    return np.stack([((a >> s) & 1023) >> 2 for s in (0, 10, 20)], axis=2).astype("uint8")


def prores(path):
    codec = (
        ["-c:v", "prores_videotoolbox", "-profile:v", "hq", "-allow_sw", "1"]
        if sys.platform == "darwin"
        else ["-c:v", "prores_ks", "-profile:v", "3"]
    )
    pf = "p210le" if sys.platform == "darwin" else "yuv422p10le"
    return sp.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-s",
            "4096x1754",
            "-pix_fmt",
            "x2rgb10le",
            "-framerate",
            "24",
            "-i",
            "-",
            "-vf",
            "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format="
            + pf
            + ",setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            *codec,
            str(path),
        ],
        stdin=sp.PIPE,
    )


def main(test):
    p = Finish()
    for i in range(1, 6):
        t = time.monotonic()
        if test:
            for k, data in p.render(i, [36, 75, 112]):
                img = unpack(data)
                cv.imwrite(
                    str(QA / f"final{i}_{k}.jpg"),
                    cv.resize(img, (1200, 514), interpolation=cv.INTER_AREA),
                    [1, 97],
                )
                print(i, k, np.round(img.mean(axis=(0, 1)), 2), flush=True)
        else:
            (B / "mux").mkdir(exist_ok=True, parents=True)
            proc = prores(B / f"mux/{i}.mov")
            try:
                for k, data in p.render(i):
                    proc.stdin.write(data)
            finally:
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError(i)
        print(i, "Elapsed", round(time.monotonic() - t, 1), flush=True)


if __name__ == "__main__":
    main("--test" in sys.argv)
