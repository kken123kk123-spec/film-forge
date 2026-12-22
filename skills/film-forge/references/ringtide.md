# 《环潮》制作工程

这是一部虚构海洋卫星的视觉短片。太阳方位、角速度、潮汐、行星大小和行程按镜头设计，无观测数据含义。用作模板时先复制工程，再修改镜头与配乐。分辨率为 1080 × 1920，30 fps，32 秒。工程全由源码组成，不依赖原片或图库。

## 跑通一张图

原版着色器依赖 [Apple GPU 的共享纹理](https://developer.apple.com/documentation/metal/choosing-a-resource-storage-mode-for-intel-and-amd-gpus)。预览需要搭载 Apple 芯片的 Mac、Xcode Command Line Tools 中的 `clang++`、Python 3.10+、Pillow、Bash、ffmpeg 和 ffprobe。完整渲染另需 NumPy、SciPy，FFmpeg 需支持 libx264、AAC、`loudnorm` 和 `-fps_mode`。测试环境为 M4、Python 3.10.8、NumPy 1.26.4、SciPy 1.15.3、Pillow 9.5.0、FFmpeg 9.0.2。其他平台可独立运行配乐、剪辑工具和[方膜示例](field.md)。

从仓库根目录运行。独立包请在 `film-forge` 的上一级目录运行，把首行换成 `SKILL="$PWD/film-forge"`。若已安装到个人目录，可在任意空工作目录运行，把首行换成 `SKILL="$HOME/.agents/skills/film-forge"`。每次选择 Skill 文件夹之外的新目录。

```sh
SKILL="$PWD/skills/film-forge"
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install "Pillow>=9.1" numpy scipy
python3 "$SKILL/scripts/ringtide.py" first-look
```

先看 `first-look/peek.png` 和 `first-look/dust/preview-00.jpg`。继续制作时在同一终端选一条命令。每条都会从默认配置开始。完整工程建议至少预留 1 GB 空间，实际用量随内容变化。

| 命令 | 结果 |
|---|---|
| `python3 "$SKILL/scripts/ringtide.py" low-res --mode draft` | 360 × 640 无字小样，检查剪辑、音乐和时序 |
| `python3 "$SKILL/scripts/ringtide.py" ringtide --mode film` | 完整底片、`audio/score.wav`、无字片 `clean.mp4`、带中文标题的 `social.mp4` 和 `review/` |
| `python3 "$SKILL/scripts/ringtide.py" study --mode copy` | 仅复制源码，进入 `study` 后即可改拍 |

字卡使用 macOS 的宋体（Songti）、Hiragino Sans GB、Avenir Next、Menlo。横版封面另用 Didot，图文页另用 Baskerville。缺字时在工作副本的 `titles.py` 里调整 `font()` 映射并复查排版。着色器的噪声与色调映射见[公式与作者](credits.md)。

## 改拍一镜

| 时间 | 文件与参数 | 检查 |
|---|---|---|
| 0–4 秒 | sea.msl 的 ocean、sea 分别控制机位和风浪。first 选择夜景 | 海面反射、流星和山脊轮廓 |
| 4–10 秒 | dust/dust.metal 的 spin 控制粒子相位、拉远与景深。render.sh 默认 450 万粒子，12 个快门采样 | 最后一帧椭圆轴线与行星第一帧对齐。改变数量后同步修改字卡 |
| 10–16 秒 | world.metal 的 systemView、rings 和 orbit 分别控制遮挡、环带密度与相机 | 检查光源方向与阴影，近景卫星的视差 |
| 16–22 秒 | peaks.msl 的 land、mist 和 reveal 控制地形、雾密度和等高线转场 | 关注近景净空、云层噪点和轮廓闪烁 |
| 22–28 秒 | sea.msl 的 rise 和 pitch 控制日出和仰角 | 26 秒配乐强拍附近的反光 |
| 28–32 秒 | world.metal 中 tail 为真时的轨道。titles.py 的 cards 控制排版 | 尾卡可读时长、平台按钮遮挡、命令拼写 |

先进入工作副本，例如执行 `cd study`。也可以在预览副本 `first-look` 中继续制作，保留对源码的修改。

```sh
python3 render.py
bash dust/render.sh
python3 audio/score.py
python3 cut.py edit.json clean.mp4 --crf 15
python3 titles.py --test
python3 titles.py
python3 review.py social.mp4 review --audio --expect 960 --count 25
```

render.py、render.sh、score.py 和 titles.py 会重写对应输出，cut.py 要求使用尚不存在的输出名。可用 `python3 render.py peaks` 单独重渲山体，其他段名为 sea、orbit、dawn、coda。编译后 `python3 peek.py 540 0 10.5 17.4 26` 预览主渲染器的四帧。粒子镜头由独立渲染器负责，使用 `START=93 STOP=94 bash dust/render.sh previews` 看局部第 93 帧。主引擎运行时会重新生成 full.metal，改拍请编辑对应的着色器源文件。

edit.json 通过帧数衔接镜头。配乐为 120 BPM，16 小节，段落在第 0、4、10、16、22、28 秒变化。改变镜头长度时同步编辑 render.py 的 plates、着色器中的时间、edit.json、audio/score.py 的事件和 titles.py。需要纯画面时保留 clean.mp4。首次在其他设备上运行先看预览，GPU、字体和编码器版本会造成细微差异。

## 封面与图文

在完整工作副本内运行 `python3 covers.py`，它会重新计算适合横竖构图的行星和海面，生成 covers 目录中的 9∶16、3∶4 和 16∶9 封面。得到完整 1080 × 1920 的 clean.mp4 后，运行 `python3 carousel.py` 生成其余四张图文页。两步均单独执行，film 模式不会覆盖已有封面。排版使用内置示例的时间点和标题，改拍后请同步更新。
