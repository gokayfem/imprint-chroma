# Rebuilding and changing the film

## Setup

Use a 64-bit Python 3.12 environment. Install the five pinned dependencies from [requirements.txt](../requirements.txt). FFmpeg must provide `libx264`, AAC and a ProRes encoder. The macOS path uses `prores_videotoolbox` with software fallback enabled. Other platforms use `prores_ks`.

On macOS with Homebrew, run `brew install python@3.12 ffmpeg`. On Ubuntu 24.04 a headless build can use these packages and environment variables.

```sh
sudo apt-get update
sudo apt-get install -y python3.12-venv ffmpeg libegl1 libegl-mesa0 libgl1-mesa-dri
export GL_BACKEND=egl
# Optional on machines without a GPU
export LIBGL_ALWAYS_SOFTWARE=1
```

Run the following from the checkout root.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python pipeline.py preview
```

Use `export CHROMA_WORK="/path/with/space"` to move caches, previews, checks, WAVs and the ProRes master to another volume. Keep the same setting across stages. The MP4s always go in `output/`. Running a stage again replaces its own outputs. A software OpenGL context can be slow at 4K.

## Edit decisions

Frame numbers start at zero. All five clips contain 158 decoded frames. Each cut uses 144 consecutive frames, with an extra neighbor on either side for temporal processing.

| Cut | Time in film | Source frames, inclusive | Inspection frame |
| --- | --- | --- | --- |
| Orbit | 00–06 s | 4–147 | 88 |
| The Crossing | 06–12 s | 6–149 | 62 |
| Night Train | 12–18 s | 4–147 | 136 |
| Breakwater | 18–24 s | 8–151 | 84 |
| The Curtain | 24–30 s | 6–149 | 103 |

The `START` array in [look.py](../src/look.py) gives the first visible frame. Both comparison and film use this edit. In [preview.py](../src/preview.py), `PICKS` selects one frame from each shot. Change these indices to inspect a different moment.

## Stages

`python pipeline.py` runs the five commands below in order. Each can also run independently once its inputs exist.

| Command | Input | Writes under the work directory |
| --- | --- | --- |
| `python pipeline.py flow` | Five source clips | `motion/1.npy` through `5.npy`, about 3 GB total |
| `python pipeline.py finish` | Source and motion files | `mux/1.mov` through `5.mov` |
| `python pipeline.py score` | Clip audio, effects and music | `wav/Chroma.wav` and five shorter mixes |
| `python pipeline.py encode` | Shot masters and mixes | `masters/Chroma-4K-ProRes-HQ.mov` and the twelve MP4s under `output/` |
| `python pipeline.py check` | Source, MP4s and master | `checks.json` |

After a color change, run `preview`, `finish`, `encode` and `check`. After an audio change, run `score`, `encode` and `check`. Recompute flow whenever the input frames or trim positions change. There is no automatic cache invalidation between individual commands.

## Grading one shot

Try changing Orbit first. The locations below refer to [grade.frag](../src/grade.frag) unless specified.

1. In [look.py](../src/look.py), `X` gives decoded input levels and each row of `TONES` gives the output levels. In the first row, lower the value at input 128 from 135 to 125. Keep the row increasing. A monotone cubic interpolator samples it into 2,048 entries.
2. Render `python pipeline.py preview` and inspect `previews/1-Orbit.jpg`. The darker midtones affect the entire face. The bright visor reflections have their own highlight treatment.
3. In the `shot==1` branch, change the `iris` coefficient in `light` from `.121` to `.08`. Render again to judge just the eye lift. The two centers use normalized coordinates, with the first uploaded row at the top. The time parameter `t` follows the source frame counter.
4. Scrub the final result at the start, midpoint and end. Exposure and moving windows can look right on a single frame and drift during the push in.

The other shots illustrate different forms of isolation. The Crossing uses a warm color difference and a broad light window. Night Train rasterizes a feathered head outline from eight keyframes and excludes red reflections. Breakwater restricts the oilskin adjustment to the left of frame. The Curtain separates red silk from tungsten lamps and shapes a diagonal beam.

## How the passes fit together

- **Motion** uses DIS at 1100 × 471. The four signed channels store displacement from the current image to the next and previous images, respectively. Each unit is 1/32 of a full-resolution pixel. [temporal.frag](../src/temporal.frag) resamples both neighbors. A residual weight reduces their contribution at occlusions. The separate shutter pass caps its reach at 2.9 source pixels.
- **Color** is display-referred SDR. OpenCV supplies decoded RGB after channel reordering. The film uses half-float render targets between stages. The comparison top converts the source clips using the same assumed BT.601 decode matrix, then writes BT.709. Check that assumption when bringing in footage with different color metadata.
- **Optics** extract highlights with an approximate power function, then scatter light at several scales. [scan.frag](../src/scan.frag) reconstructs the wider raster with a bounded cubic filter, adds contrast and grain, and packs little-endian `x2rgb10le`. Rendering to 10 bits reduces rounding in the finish. The model supplied compressed source frames.
- **Sound** mixes at 48 kHz. Backgrounds and effects overlap picture cuts. The full film and comparison share one continuous mix. Individual clips have short fades at their boundaries.
- **Verification** reads each video packet timestamp and checks the 24 fps sequence with rational arithmetic. It also downsamples each half of the comparison to 144 × 62 luma samples per frame. The cropped interior is compared with the corresponding source or film. A correlation below 0.975 fails the check. This catches gross framing and timing errors. Inspect color and fine texture at viewing resolution.

## Adapting the project

For the shortest path, replace a numbered clip with a 2200 × 942 constant-rate 24 fps clip containing audio and 158 frames. Work on a separate branch so the original is recoverable. Set a suitable trim and inspection frame and retune that shot's color selections and windows. For Night Train, redraw `keys` in [mattes.py](../src/mattes.py) on the 880 × 377 guide. Keep the same point order at every keyframe.

The supplied masks are specific to the five compositions. To change resolution, also update texture sizes in the shaders, the guide and motion dimensions, the target sizes in [finish.py](../src/finish.py) and the FFmpeg filters in [encode.py](../src/encode.py). Different durations require a new edit and mix. The source checksum test deliberately flags replaced media.

## Gallery and release files

Run `python src/gallery.py` after encoding to extract the ten stills and animated README preview. Stills omit two edge lines on each side of a panel to remove the comparison rule. The animation samples every third frame for two seconds per shot. If you change the inspection frames or published URLs, update the corresponding labels and links in [index.html](../index.html). Run `python src/viewer.py` to embed the stills in `output/Chroma-Viewer.html`.

The reference [report](../checks.json) and [manifest](../films.json) describe the published render. They stay unchanged when you render locally. For exact download checks, use the SHA-256 list in the [release](https://github.com/gokayfem/imprint-chroma/releases/latest).
