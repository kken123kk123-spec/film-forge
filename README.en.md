# Film Forge

**This mountain has no coordinates. It has source code.** · [中文](README.md)

Film Forge is a Codex skill for making short films with code. Fly the same route in autumn and early spring, or move the cliff closer to the camera and reshoot the turn at 00:15.

[![First Light in motion. The left panel builds the mountain from contours, the middle follows the cliff flight into sunset, and the right cuts between snow, dunes, waves and autumn trees.](media/first-light.webp)](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/First-Light-60fps.mp4)

**[▶ Watch First Light · 30 seconds](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/First-Light-60fps.mp4)** · [Download the skill](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/film-forge.zip) · [Install](#install) · [Try a shot](#try-a-shot) · [Full-quality MP4](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/First-Light-60fps.mp4)

Listen on headphones as the cliff rushes past on the right. The wind turns with the camera. Follow the shot through the [flight path](skills/film-forge/assets/first-light/camera.msl), [terrain](skills/film-forge/assets/first-light/alpine.metal) and [sound design](skills/film-forge/assets/first-light/audio/score.py).

## Install

Paste this into Codex to install the [skill folder](skills/film-forge/). Rendering dependencies depend on the scene.

```text
$skill-installer Install Film Forge from https://github.com/kken123kk123-spec/film-forge/tree/v1.3.0/skills/film-forge. If the skill is already installed, preserve my local changes first.
```

<details>
<summary>Install manually from the ZIP</summary>

1. Extract [film-forge.zip](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/film-forge.zip). From a full repository checkout, use the inner `skills/film-forge/` folder.
2. Copy the entire `film-forge` folder to **one** of the locations below. Keep `scripts/`, `assets/` and `references/` together. Back up any existing copy first.
3. Check that `SKILL.md` is exactly where shown. Select Film Forge in Codex or type `$film-forge`. If it doesn't appear, restart Codex. See the [official skills guide](https://learn.chatgpt.com/docs/build-skills).

| Scope | Expected file |
| --- | --- |
| One project | `<project-root>/.agents/skills/film-forge/SKILL.md` |
| All your projects | `~/.agents/skills/film-forge/SKILL.md` |

</details>

## Try a shot

**Apple silicon Mac** · Start with *First Light*. Its preview needs Python 3.10+, Pillow and Xcode Command Line Tools. Both film renderers use [shared textures on Apple GPUs](https://developer.apple.com/documentation/metal/choosing-a-resource-storage-mode-for-intel-and-amd-gpus) and were tested on an M4.

```text
$film-forge Copy First Light into a new project and show me 12 preview frames. Fly the same route in early spring. Lower the snowline and give the larches their first green needles. Show both seasons side by side from matching camera positions. Hold off on the full render.
```

![Autumn above and early spring below, with matching views over the cliff, along the lakeshore and into the valley at dawn.](media/season.jpg)

The top row shows autumn, the bottom row early spring. To try it yourself, set `snowline` to `1.01` and `gold_bias` to `-0.26` in your copy of [look.json](skills/film-forge/assets/first-light/look.json). The [scene guide](skills/film-forge/references/first-light.md) covers wind and mist.

**Windows, Linux or Intel Mac** · Start with the vibrating square membrane. A still needs Python 3.10+, NumPy and Pillow. MP4 export also needs FFmpeg with libx264.

```text
$film-forge Make a 3-second animation of the square membrane at 24 fps. Use amber and cyan for opposite directions of displacement. Show me a still first, then export the MP4 and describe the vibration modes and assumptions.
```

[![Ringtide particle rings](media/ringtide.webp)](skills/film-forge/references/ringtide.md) [![Two vibration modes a quarter cycle apart on a membrane with fixed edges](media/membrane.webp)](skills/film-forge/references/field.md)

[Ringtide · planets and particles](skills/film-forge/references/ringtide.md) · [Membrane model and parameters](skills/film-forge/references/field.md) · [Scientific visualization checklist](skills/film-forge/references/science.md)

## Run locally without Codex

From the repository root, activate a Python 3.10+ virtual environment. For the standalone ZIP, work from the directory containing `film-forge/` and drop the leading `skills/` from script paths.

**Cross-platform preview** · The following commands render a still, then a three-second clip. The last command requires FFmpeg. Change the output names to keep previous renders.

```sh
python -m pip install numpy "Pillow>=9.1"
python skills/film-forge/scripts/field.py --output membrane.png --width 768 --height 432
python skills/film-forge/scripts/field.py --output membrane.mp4 --duration 3 --width 768 --height 432
```

<details>
<summary>Apple silicon · Render First Light and its contour poster</summary>

Check that `xcrun --find clang++` finds the compiler. If needed, run `xcode-select --install`. Choose a new directory name for `preview`.

```sh
python -m pip install "Pillow>=9.1"
python skills/film-forge/scripts/first_light.py preview
python preview/cover.py
```

Open `preview/proof-lake.jpg` for the 12 frames and `preview/gallery/cover-cyan.jpg` for the poster. After editing `preview/look.json`, run `python preview/produce.py proof` to refresh the preview.

For the full film, put `ffmpeg` and `ffprobe` on your PATH. FFmpeg needs libx264, AAC, loudnorm and `-fps_mode`. Use the same project to keep your edits.

```sh
python -m pip install numpy scipy
python preview/produce.py guide
```

The outputs are `preview/social.mp4` with Chinese captions, `preview/clean.mp4` without captions and `preview/social-qc/report.json`. Use a fresh project copy if the final videos already exist. For an all-landscape cut, see `nature` mode in the [production guide](skills/film-forge/references/first-light.md).

</details>

## Inside the shots

The detailed production notes are in Chinese.

| Try this | Start here |
| --- | --- |
| Fly closer and delay the climb by half a second | [Flight checks](skills/film-forge/references/first-light.md#越崖镜头的检查顺序) · [Camera](skills/film-forge/assets/first-light/camera.msl) |
| Adjust snow, autumn colors, wind or mist | [Five controls](skills/film-forge/assets/first-light/look.json) · [Lighting and vegetation](skills/film-forge/assets/first-light/light.msl) |
| Give the sunset more time on screen | [Caption timing](skills/film-forge/assets/first-light/titles.py) · [Contour poster](skills/film-forge/assets/first-light/cover.py) |
| Render rings in Blender and add titles in HyperFrames | [Standalone 9∶16 example](skills/film-forge/references/bridges.md) |
| Recut the film, change the score or check the export | [Edit list](skills/film-forge/assets/first-light/edit.json) · [Editing and quality checks](skills/film-forge/references/delivery.md) |

<details>
<summary>Storyboard and production notes</summary>

![From wireframe to a lit snowfield, lake reflections, the cliff pass, sunset, stars and morning light](media/progress.jpg)

The landscapes and skies in *First Light* and *Ringtide* are fictional. The membrane animation illustrates an analytical model. See [shader credits](skills/film-forge/references/credits.md) for the noise and tone mapping algorithms. Titles use fonts installed on the rendering machine. No fonts are bundled.

</details>
