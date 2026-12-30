# Imprint Chroma

Five six-second films graded with GLSL. Each shot has its own tone curve, color selections and moving masks. The source clips, sound stems and code needed to finish the film are in this repository.

**[Watch the 4K film](https://v3b.fal.media/files/b/0ab72743/FhZzdn7kCfYjQB4ISY7NF_Chroma-Film.mp4)** · **[Watch the top/bottom comparison](https://v3b.fal.media/files/b/0ab72743/qTP4feheeeygilGkF4ykp_Chroma-Comparison.mp4)** · [Download the viewer](https://github.com/gokayfem/imprint-chroma/releases/latest/download/Chroma-Viewer.html)

[![Five animated comparisons with each original frame above the matching grade](docs/comparison.webp)](https://v3b.fal.media/files/b/0ab72743/qTP4feheeeygilGkF4ykp_Chroma-Comparison.mp4)

*Source on top, finished grade below. The preview samples two seconds from each shot. The comparison reel runs at 24 fps with sound.*

| Shot | Grading challenge | 6-second clips |
| --- | --- | --- |
| 00:00 Orbit | Moving iris windows follow the sunrise across a visor. | [Film](https://v3b.fal.media/files/b/0ab72746/qL4pdEXVcOK6h6MrRcYk6_Film-1-Orbit.mp4) · [Compare](https://v3b.fal.media/files/b/0ab7273f/3WCX4xSqghJHS3pblFjOC_Compare-1-Orbit.mp4) |
| 00:06 The Crossing | Separate the black horse from sunlit sandstone and airborne dust. | [Film](https://v3b.fal.media/files/b/0ab72746/Vie0B8SDVtcu0yEbEeCyK_Film-2-The-Crossing.mp4) · [Compare](https://v3b.fal.media/files/b/0ab7273f/nAfgtZB9zMFFE6djcURDH_Compare-2-The-Crossing.mp4) |
| 00:12 Night Train | Light a changing profile without lifting the passing red reflection. | [Film](https://v3b.fal.media/files/b/0ab72746/yHPDwr9rsM_JgoIVPbwDT_Film-3-Night-Train.mp4) · [Compare](https://v3b.fal.media/files/b/0ab72741/be0zB1Wx4Y8Ufu8HrAhH5_Compare-3-Night-Train.mp4) |
| 00:18 Breakwater | Preserve the yellow oilskin as the sea and sky turn cold. | [Film](https://v3b.fal.media/files/b/0ab7274a/aVy_xqL8ImKP17aokbcrT_Film-4-Breakwater.mp4) · [Compare](https://v3b.fal.media/files/b/0ab72741/qXBI16hciSpkStog_kHMk_Compare-4-Breakwater.mp4) |
| 00:24 The Curtain | Keep texture in deep red silk under an amber spotlight. | [Film](https://v3b.fal.media/files/b/0ab7274a/ltv6MJTQL1o_SZmkpMgJs_Film-5-The-Curtain.mp4) · [Compare](https://v3b.fal.media/files/b/0ab72743/yWuBgbIkTVbStiGE7FzzB_Compare-5-The-Curtain.mp4) |

## Explore the grades

Open [index.html](index.html) from a local checkout or open the downloaded `Chroma-Viewer.html` in a browser. Select **Stack**, **Wipe** or **Graded**. Use the arrow keys to move between shots and drag up or down in Wipe. The ten stills work offline. The movie links stream the full exports.

[Download all 12 MP4s and their checksums](https://github.com/gokayfem/imprint-chroma/releases/latest).

## Render locally

Use Python 3.12, FFmpeg and ffprobe, plus an OpenGL 3.3 context with support for 4096-pixel textures. The full build needs about 10 GB free. The preview runs without the full motion cache. No API keys or generation calls are needed.

```sh
git clone https://github.com/gokayfem/imprint-chroma.git
cd imprint-chroma
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python pipeline.py preview
```

On a headless Linux machine, install Mesa EGL and run `export GL_BACKEND=egl` before rendering. See [installation and render options](docs/pipeline.md#setup) for details.

The preview renders five frame pairs to `work/previews/`. Each passes through motion compensation, the shot grade, diffusion and the 10-bit finishing shader.

```sh
python pipeline.py
```

The full command writes these files.

| Location | Contents |
| --- | --- |
| `output/Chroma-Film.mp4` | 30 seconds, 3840 × 1644, H.264 and stereo AAC |
| `output/Chroma-Comparison.mp4` | Same edit, two 1920 × 822 views stacked vertically |
| `output/Film-*.mp4` and `output/Compare-*.mp4` | Five films and five matching comparisons |
| `work/masters/Chroma-4K-ProRes-HQ.mov` | 4096 × 1754 ProRes 422 HQ, 10-bit video and 24-bit stereo PCM |
| `work/checks.json` | Frame counts, presentation timestamps checked against 24 fps and minimum image correlations |

The AI source clips are **2200 × 942**. The finishing shader upscales the graded picture to 4096 × 1754. The pipeline works with decoded SDR pictures and delivers BT.709 SDR. The 4K dimensions describe the finish.

## How the image is built

1. [OpenCV motion estimation](src/flow.py) measures each frame against both neighbors. [The temporal shader](src/temporal.frag) rejects poor matches, reduces chroma noise and integrates short movement trails.
2. [The grading shader](src/grade.frag) uses [tone curves](src/look.py), hue and luminance keys, local contrast and animated windows. Night Train also uses a [keyframed face matte](src/mattes.py).
3. [Highlight extraction](src/optical.frag) and [the final pass](src/scan.frag) handle diffusion, warm halation, cubic reconstruction and moving grain. The GPU packs 10-bit RGB for FFmpeg.
4. [The sound mix](src/score.py) combines production ambience from the generated clips, five effects, an instrumental cue and synthesized transitions. [Encoding](src/encode.py) builds the master and web copies.
5. [Verification](src/check.py) checks presentation times on all 13 exports and compares both halves of all 720 frames with the matching source and film.

Read the [pipeline guide](docs/pipeline.md) to change a look, adapt the masks, run individual stages or reproduce the gallery.

## Provenance and checks

The plates were generated with MiniMax H3 Max. The effects and score were generated with ElevenLabs. [Video recipes](recipes.json) and [sound recipes](sound.json) record the model inputs. Reuse the files in [media](media) to reproduce this edit. A new generation can change the composition and timing.

[Input hashes](media/SHA256SUMS.txt) · [Reference export hashes and URLs](films.json) · [Reference render report](checks.json)

Run `python -m unittest discover -s tests -v` for offline tests. The Linux workflow also renders all five sample pairs through Mesa and rebuilds the sound mix. GPU arithmetic, decoding and platform encoders can change file hashes between builds.

## License

[MIT](LICENSE) covers the code and documentation. The generated footage, audio, exported movies and stills are demonstration media, outside the code license. Check applicable rights and provider terms before reusing those assets.

## Citation

If you use this repository in your work, please cite it using the BibTeX below or the [citation metadata](CITATION.cff). Please also cite any third-party work you use.

Repository maintained by [Gökay Aydoğan](https://www.researchgate.net/profile/Goekay-Aydogan-2) at [fal.ai](https://fal.ai) ([ORCID](https://orcid.org/0000-0002-2343-9433) · [gokay@fal.ai](mailto:gokay@fal.ai)).

<details>
<summary>📚 <i>BibTeX</i></summary>

```bibtex
@misc{aydogan2026imprintchroma,
  author       = {Gökay Aydoğan},
  title        = {{Imprint Chroma}},
  year         = {2026},
  howpublished = {\url{https://github.com/gokayfem/imprint-chroma}},
  note         = {GitHub repository, fal.ai},
  url          = {https://github.com/gokayfem/imprint-chroma}
}
```

</details>
