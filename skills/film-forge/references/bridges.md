# 可选工作流 · Blender 和 HyperFrames

示例把一段星环微缩景观拍成 3.2 秒竖屏片头。可以单独渲染 3D、单独叠加片名，或依次执行。以下命令在 macOS 终端运行，从 Skill 根目录开始。工程和依赖放在新建的工作目录中，避免改动已安装的 Skill。这里使用临时目录，长期保存时请换到项目内的空目录。

```sh
SKILL="$PWD"
DEMO=$(mktemp -d)
cd "$DEMO"
printf '%s\n' "$DEMO"
```

## 用 Blender 渲染

使用独立后台进程。脚本会创建空场景并在输出目录写入六位编号 PNG，同名帧会覆盖。已测试 Blender 4.5.15 LTS 的 Cycles，使用 Blender 内置 Python，不依赖第三方素材。

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" --background --factory-startup --python-exit-code 1 --threads 4 \
  --python "$SKILL/scripts/orbit.py" -- \
  --out still --start 15 --subframe 0.5 --width 270 --height 480 --samples 5
```

要预览整段，先渲染低分辨率帧，再用 FFmpeg 编码。正式出片可改为 `--width 1080 --height 1920 --samples 32`，按噪声和时间预算调整。Linux、Windows 请改用本机 Blender 可执行文件路径。

```sh
"$BLENDER" --background --factory-startup --python-exit-code 1 --threads 4 \
  --python "$SKILL/scripts/orbit.py" -- \
  --out mini --frames 96 --width 270 --height 480 --samples 5
ffmpeg -framerate 30 -i mini/%06d.png -frames:v 96 -c:v libx264 \
  -pix_fmt yuv420p -crf 14 -movflags +faststart plate.mp4
```

- 以 `(帧号 + 子帧) / fps` 独立求值，同一时刻的运动与渲染顺序无关。Cycles 降噪和浮点舍入可能导致少量像素略有差异。默认从第 0 帧开始，每秒 30 帧。用不同目录比较子帧，避免覆盖。改帧率时同步修改编码输入帧率和总帧数。
- `--seed` 固定粒子分布，`--count` 指定环粒近似数量，`--tilt` 调整相机横滚角，`--period` 指定半径为 2 个场景单位处的公转周期，单位为秒。
- 在 `scripts/orbit.py` 的 `belts` 调整各带的分布和材质，在最后的循环设置镜头。几何节点把同一颗低面数冰岩实例化到各点。按圆轨道近似令角速度与半径的 −3/2 次方成正比。厚度、灯光、物体尺度和镜头经艺术处理，未模拟碰撞或多体引力。科普使用时标注为示意动画。

## 用 HyperFrames 叠加片名

在同一工作目录中准备名为 `plate.mp4` 的 H.264 视频，正向 9∶16 画幅，默认片名需至少 3 秒。有音轨时另建同步音频轨，无声底片保持无声。已测试 Node 24.14、Python 3.10、HyperFrames 0.10.50、GSAP 3.14.2、FFmpeg 和 ffprobe。首次安装依赖、准备浏览器和检查器缓存可能需要网络，生成的工程仅引用本地素材和脚本。

```sh
npm init -y
npm install --save-exact hyperframes@0.10.50 gsap@3.14.2
python3 "$SKILL/scripts/plate_title.py" plate.mp4 --out edit \
  --title '星环之内' --label 'RING STUDY' --cue 0 --hold 3
npx --no-install hyperframes lint edit
npx --no-install hyperframes check edit
npx --no-install hyperframes render edit --workers 1 --fps 30 --quality high --output final.mp4
```

- 目标目录必须是新目录。脚本复制视频和本地 GSAP，生成 `edit/index.html` 与 `edit/compositions/credit.html`。修改前者的媒体和轨道，或修改后者的排字、轨道图形和动画。可用 `--gsap` 指向已有的本地库文件。
- `--cue` 为片名入场时间，`--hold` 为含出入场的时长，单位均为秒。时长至少 1.8 秒，结束时间应在底片内。四到五字片名建议至少留 3 秒，避免淡入淡出压缩阅读时间。标题可填 1–5 个汉字，副标可填 1–20 个可打印 ASCII 字符。
- 画布固定为 1080 × 1920。低清测试素材会放大，发布前换用足够清晰的底片。模板使用系统衬线和等宽字体。更换系统或文字后，检查是否缺字、碰到星环或超出目标平台安全区，必要时调整 `.scene-content` 的内边距和字号。
