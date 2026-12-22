# Film Forge

**这座雪山没有坐标，只有源代码。**　[English](README.en.md)

Film Forge 是一个用代码拍短片的 Codex Skill。你可以沿着同一条航线，把湖边的秋林换成初春，也可以挪动山崖，重新拍第 15 秒。

[![《山湖初醒》动态预览。左侧是等高线到雪山的造景过程，中间是贴崖飞行与日落，右侧是雪脊、沙丘、海浪和秋林。](media/first-light.webp)](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/First-Light-60fps.mp4)

**[▶ 看《山湖初醒》全片 · 30 秒](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/First-Light-60fps.mp4)**　·　[下载 Skill](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/film-forge.zip)　·　[安装](#安装)　·　[试拍](#试拍)　·　[下载 60 fps 原片](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/First-Light-60fps.mp4)

戴耳机听第 15 秒。镜头掠过右岸，风声跟着转向。你可以分别打开[相机轨迹](skills/film-forge/assets/first-light/camera.msl)、[地形](skills/film-forge/assets/first-light/alpine.metal)和[声音脚本](skills/film-forge/assets/first-light/audio/score.py)，看看这个弯是怎么拐出来的。

## 安装

把下面这句发给 Codex。它会安装仓库里的 [`film-forge`](skills/film-forge/) 文件夹。渲染依赖按需另装。

```text
$skill-installer 请从 https://github.com/kken123kk123-spec/film-forge/tree/v1.3.0/skills/film-forge 安装 Film Forge。如果已有同名 Skill，请先保留本地改动。
```

<details>
<summary>也可以手动安装，适合只想下载独立 ZIP 的人</summary>

1. 下载 [film-forge.zip](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/film-forge.zip) 并解压。若下载了整个仓库，请取其中的 `skills/film-forge/`。
2. 把整个 `film-forge` 文件夹放到下表中的一个位置。保留 `scripts/`、`references/` 和 `assets/`。已有同名目录时请先备份。
3. 确认路径中只有一层 `film-forge`。在 Codex 选择 Film Forge，或输入 `$film-forge`。找不到时重启 Codex，参见 [Codex Skill 文档](https://learn.chatgpt.com/docs/build-skills)。

| 生效范围 | 安装后应能找到 |
| --- | --- |
| 当前项目 | `<项目根目录>/.agents/skills/film-forge/SKILL.md` |
| 个人所有项目 | `~/.agents/skills/film-forge/SKILL.md` |

</details>

## 试拍

**有 Apple 芯片 Mac**，从《山湖初醒》开始。预览需要 Python 3.10+、Pillow 和 Xcode Command Line Tools。两部影片的原版渲染器使用 [Apple GPU 的共享纹理](https://developer.apple.com/documentation/metal/choosing-a-resource-storage-mode-for-intel-and-amd-gpus)，已在 M4 测试。

```text
$film-forge 复制《山湖初醒》到新工程，先出 12 帧预览。再沿原来的航线拍初春，雪线低一点，落叶松刚冒新绿。用同一机位对照两季，先不用渲染整片。
```

![上排是秋天，下排是初春。依次比较越崖、俯视湖岸、晨光中的山谷。](media/season.jpg)

上排是秋天，下排是初春。想手动复现，在副本的 [look.json](skills/film-forge/assets/first-light/look.json) 里把 `snowline` 改为 `1.01`，`gold_bias` 改为 `-0.26`，再设定 `mist = 0.41`、`lake_wind = 0.5`、`cloud_drift = 0.01`。完整范围见[换季说明](skills/film-forge/references/first-light.md)。

**用 Windows、Linux 或 Intel Mac**，可以从方膜动画开始。静帧需要 Python 3.10+、NumPy 和 Pillow，视频再加支持 libx264 的 FFmpeg。

```text
$film-forge 用方膜示例做一条 3 秒、24 fps 的短片。用琥珀色和青蓝色区分位移方向，先给我一张静帧，再导出 MP4，附上振型和假设。
```

[![《环潮》星环镜头](media/ringtide.webp)](skills/film-forge/references/ringtide.md) [![四边固定的方膜，两种振型相差四分之一周期](media/membrane.webp)](skills/film-forge/references/field.md)

[《环潮》星球与粒子](skills/film-forge/references/ringtide.md)　·　[方膜振动的模型与参数](skills/film-forge/references/field.md)　·　[科学可视化检查表](skills/film-forge/references/science.md)

## 本地运行

不打开 Codex 也能用随附的脚本。以下命令从仓库根目录运行，使用 Python 3.10+。独立 ZIP 用户请在解压后的 `film-forge` 文件夹旁运行，将脚本路径中的 `skills/film-forge/` 换成 `film-forge/`。

<details>
<summary>Apple 芯片 Mac · 预览雪山、导出 3∶4 封面、渲染有声短片</summary>

先确认 `xcrun --find clang++` 可以找到编译器。若未安装开发工具，可运行 `xcode-select --install`。以下命令会新建 `preview`，请使用尚不存在的目录名。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install "Pillow>=9.1"
python3 skills/film-forge/scripts/first_light.py preview
python3 preview/cover.py
```

打开 `preview/proof-lake.jpg` 看 12 帧预览，海报在 `preview/gallery/cover-cyan.jpg`。编辑 `preview/look.json` 后可运行 `python3 preview/produce.py proof` 重新预览。

要继续拍完整的 30 秒，先确认 `ffmpeg` 和 `ffprobe` 在 PATH 中。FFmpeg 需支持 libx264、AAC、loudnorm 和 `-fps_mode`。保持上面的虚拟环境处于激活状态。

```sh
python3 -m pip install numpy scipy
python3 preview/produce.py guide
```

带字版在 `preview/social.mp4`，同剪辑无字版在 `preview/clean.mp4`，质检报告在 `preview/social-qc/report.json`。已有成片时请换一个工程副本。若想直接拍纯风光片，选择 `nature` 模式，见[完整制作说明](skills/film-forge/references/first-light.md)。

</details>

<details>
<summary>macOS、Linux 和 Windows · 先出一张静帧，再做 3 秒方膜动画</summary>

已有 Python 3.10+ 时，在 macOS 或 Linux 终端运行

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy "Pillow>=9.1"
python3 skills/film-forge/scripts/field.py --output membrane.png --width 768 --height 432
python3 skills/film-forge/scripts/field.py --output membrane.mp4 --duration 3 --width 768 --height 432
```

在 Windows PowerShell 运行

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy "Pillow>=9.1"
.\.venv\Scripts\python.exe skills/film-forge/scripts/field.py --output membrane.png --width 768 --height 432
.\.venv\Scripts\python.exe skills/film-forge/scripts/field.py --output membrane.mp4 --duration 3 --width 768 --height 432
```

最后一行需要 FFmpeg。方膜示例会替换同名输出，请在空目录试拍或先换文件名。

</details>

## 拆开镜头

| 想试的改动 | 可以从这里下手 |
| --- | --- |
| 再靠近一点，再晚半秒拉升 | [越崖镜头检查顺序](skills/film-forge/references/first-light.md#越崖镜头的检查顺序) · [相机](skills/film-forge/assets/first-light/camera.msl) |
| 改变雪线、秋色、风或低雾 | [五个景观参数](skills/film-forge/assets/first-light/look.json) · [照明与植被](skills/film-forge/assets/first-light/light.msl) |
| 重排八句字幕，给落日多留一点时间 | [字幕时间表](skills/film-forge/assets/first-light/titles.py) · [等高线倒影封面](skills/film-forge/assets/first-light/cover.py) |
| 用 Blender 建模，给星环做 HyperFrames 片头 | [9∶16 独立示例](skills/film-forge/references/bridges.md) |
| 换剪辑、配乐或检查最终文件 | [分镜表](skills/film-forge/assets/first-light/edit.json) · [剪辑与验收](skills/film-forge/references/delivery.md) |

<details>
<summary>看造景分镜与制作说明</summary>

![从地形线框、白模和侧光到积雪、湖面、贴崖、日落、星空与晨光](media/progress.jpg)

《山湖初醒》和《环潮》中的地点与天象均为艺术创作。方膜演示来自解析模型，不代表实测数据。着色器使用的常见噪声和色调映射算法见[公式与作者](skills/film-forge/references/credits.md)。字体取自渲染机器，发行包不包含字体文件。

</details>
