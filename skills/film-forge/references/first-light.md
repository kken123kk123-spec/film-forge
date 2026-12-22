# 《山湖初醒》｜自然风光制作

把山峰、河谷、岸线和倒影当成同一处空间。用同一组地形换取特写、俯拍与贴水镜头。如果用户要新风景，先选择地貌和季节，再改代码。默认的山湖为虚构地点，地形、植被与气象都是艺术化近似。

## 先跑静帧

原版着色器依赖 [Apple GPU 的共享纹理](https://developer.apple.com/documentation/metal/choosing-a-resource-storage-mode-for-intel-and-amd-gpus)。预览需要搭载 Apple 芯片的 Mac、Xcode Command Line Tools 中的 `clang++`、Python 3.10+ 和 Pillow。完整渲染另需 NumPy、SciPy、Bash、ffmpeg 和 ffprobe。FFmpeg 需支持 libx264、AAC、`loudnorm` 和 `-fps_mode`。测试环境为 Apple M4、Python 3.10、Pillow 9.5、NumPy 1.26、SciPy 1.15、FFmpeg 9.0.2。

从仓库根目录运行。独立包请在 `film-forge` 的上一级目录运行，把首行换成 `SKILL="$PWD/film-forge"`。若已安装到个人目录，可在任意空工作目录运行，把首行换成 `SKILL="$HOME/.agents/skills/film-forge"`。工程目录必须位于 Skill 文件夹之外且尚未创建。

```sh
SKILL="$PWD/skills/film-forge"
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install "Pillow>=9.1" numpy scipy
python3 "$SKILL/scripts/first_light.py" lake-study
```

打开 `lake-study/proof-lake.jpg`。12 格预览展示不同机位、材质变化与入夜。其他平台可给最后一行加上 `--mode copy` 提取源码，跨平台动画另见[解析方膜](field.md)。

字卡及海报使用 macOS 的宋体（Songti）、Hiragino Sans GB、Avenir Next、Baskerville。缺字时在工程副本里更改 `titles.py` 的 `font()` 映射，复查字距和安全区。纯风光版无需这些字体。着色器的噪声与色调映射见[公式与作者](credits.md)。

以下命令从默认配置新建工程。在同一终端选一条执行。

| 在新目录直接制作 | 成品 |
|---|---|
| `python3 "$SKILL/scripts/first_light.py" outdoors --mode nature` | nature.mp4 纯风光，含雪岭特写与林岸俯拍，无字 |
| `python3 "$SKILL/scripts/first_light.py" breakdown --mode guide` | social.mp4 八步造景，clean.mp4 为同一剪辑的无字版 |
| `python3 "$SKILL/scripts/first_light.py" all-cuts --mode film` | 上述三部、海报与剧照 gallery/、逐片质检目录 |

**沿用预览中的改动**时，进入 `lake-study`（README 示例中为 `preview`），调整 `look.json`，保留五个数值字段。运行 `python3 produce.py proof` 重新预览，满意后运行 `python3 produce.py nature` 或 `python3 produce.py film`。预览、分镜素材、画廊和音轨会按同名更新，制作入口遇到同名最终 MP4 会退出。改拍新版本时复制到新工程再做。

| look.json | 原值 | 作用 |
|---|---:|---|
| snowline | 1.55 | 0.6–3，降低后积雪向山脚延伸，极陡崖壁仍可露岩 |
| gold_bias | 0 | −0.6 到 0.6，调低变绿，调高金色树冠增多 |
| lake_wind | 1 | 0–3，影响反射方向的扰动，0 接近镜面 |
| mist | 1 | 0–3，山谷低雾的倍率，不影响远景大气透视 |
| cloud_drift | 0.017 | −0.2 到 0.2，控制云纹移动方向与速率 |

想看雪线对画面的影响，先只把 `snowline` 改为 `1.01`。再把 `gold_bias` 改为 `-0.26`，查看同一机位的初春版。换季后同步修改章节名称和说明。想重画山峰，在 `alpine.metal` 的 surface 里调整主峰和邻峰的中心与跨度。改湖岸形状后，沿相机轨迹逐段检查高度场与岸线交点。

## 越崖镜头的检查顺序

1. 确认主峰、崖顶和湖中小岛在开场、等高线及飞行中位置一致。右岸的角峰在 `alpine.metal` 的 surface 中由倾斜断层和坡脚林带形成。先检查几何轮廓，再去 `light.msl` 改岩层颜色和裂隙暗部。
2. 在 `camera.msl` 里分别调整相机位置 eye、偏航 yaw、俯仰 pitch、横滚 roll 与视角 focal。先看 14.85 秒时的遮挡，15.85 秒时裸岩的细节和 16.45 秒时崖顶退出的方向。pathTime 只调行进节奏，日照、树木和音频沿原时间推进。
3. 先导出 14–17.5 秒低清全帧。检查近崖快速下移时远山能否读清，树冠是否穿进镜头，贴水时反射是否露出天缝。只调视角很难产生同等的透视变化。过快会让近处裂隙糊成一片。
4. 调整日落时，检查 17.5、17.8、18.1、19.2 秒。太阳只在天空光线上着色，山脊遮挡太阳。光晕和炫光强度由时间包络控制，修改相机后要与遮挡时刻重新对齐。
5. `audio/score.py` 的 location 叠加风声、早期反射和水纹。14–17 秒的运镜改动大时，按飞近、擦过和离开三个时刻重排空间声像。检查耳机和单声道。

## 导演与工程分工

- **山湖**　`engine.mm` 生成固定种子的噪声、两张 4096² 地形和植被纹理。地面与树冠使用高度场，近看有轮廓和遮挡限制。树冠无法还原每根松针。避免把相机穿进树冠内部。
- **光照**　`light.msl` 的 sunFor 决定侧光、补光与日色。shade 计算法线、积雪和树冠。调侧光前先看第 5.5 秒白模与第 7.2 秒的分界线。
- **天气**　`weather.msl` 沿视线积分至首个表面，云和雾的移动速度分开。湖水从交点发出第二条光线，重新求与地形的交点。星空为方向域合成，没有对应具体日期和星图。
- **相机**　`camera.msl` 的 photo 以绝对时间控制升降、偏转、横滚和镜头视角。模式 0 为步骤版，模式 2 用于 2.50–13.50 秒的雪峰和湖岸插入镜头。模式 3 用独立的 150 帧时间轴，前 75 帧使晨光爬上雪坡，后 75 帧俯拍金色林岸。两份剪辑的湖岸飞行在 13.50 秒后汇合。陆地、水面和天空逐层合成，`post.metal` 做每像素四次时空采样、光晕和色调映射。14.53–17.68 秒的飞行提高到八次采样。
- **外景**　八步版以 75 帧为一拍，20 秒起依次出现雪脊、沙脊、海浪、湖岸俯拍，25 秒返回晨光。纯风光版在前段已使用雪脊特写与俯拍，因此在 20–25 秒保留两段各 150 帧的沙丘与海面。海面镜头的天空和远山固定，水面与相机运动。
- **剪辑和声音**　两个 JSON 使用整数帧，`landscape.json` 的 flight 从本段第 60 帧接入。配乐脚本在 48 kHz 下合成 30 秒双声道的钢琴、弦乐、风、水与鸟鸣。`titles.py` 用发布版字幕，只需带音轨的 clean.mp4 即可重排字幕。修改全片时长、帧率或画幅需要同时调整渲染参数、相机、字幕安全区、音乐、剪辑表和验收帧数。

## 小红书有字版与封面

在工程副本里使用 `python3 titles.py --test` 预览八句字卡和首尾画面。确认后运行 `python3 titles.py` 重制 social.mp4，会覆盖同名文件。字卡以 60 fps 的帧号为准，改词和出入点请看 `titles.py` 的 cards()。原版在 14.50–18.30 秒完全留白，等镜头越过岩壁、太阳落山才出第八句。2.5–14.5 秒的局部暗部连续保持，避免换字时湖面闪烁。改片时尽量把每句话留在同一行，同时检查缩到手机尺寸后的可读性。

`python3 cover.py` 生成 2160 × 2880 的 `gallery/cover-cyan.jpg`。加 `--colour gold` 可生成金色等高线版。封面在三维场景中另设机位，水中的每一条线都取自反射光线击中的地形高度。调整山势后重新渲染，留意主标题与山尖的距离。

## 局部重拍

以下命令从已复制的工程根目录运行。静帧参数依次为宽度、采样档、场景号和秒数。每次都会更新 `test.jpg`，请按需选一行。README 的 9.83 秒林岸俯拍使用模式 2，16.33 秒出崖与 25.23 秒晨光使用模式 0。

```sh
python3 lake_preview.py 512 3 0 16.33 25.23
python3 lake_preview.py 512 3 2 9.83
python3 lake_preview.py 512 3 3 0.1 0.75 1.5 2.30
```

下面依次渲染、剪辑和检查。只重算个别山湖镜头时，在第一行只保留对应镜头名。省略全部名称会渲染所有山湖段。

```sh
python3 render.py dawn build flight return summit inserts
bash dunes/render.sh
bash coast/render.sh
python3 audio/score.py
python3 cut.py landscape.json nature.mp4 --crf 15
python3 cut.py edit.json clean.mp4 --crf 14
python3 titles.py
python3 posters.py
python3 review.py social.mp4 social-qc --expect 1800 --audio --count 30
```

成片采用 SDR BT.709、1080 × 1350、60 fps、H.264 与 AAC 双声道。重点看星空转到雪峰或沙丘的明暗跳变、山峰与倒影的同步和第 15–17 秒的树冠和石壁边界。发行版组装时直接拼接了同规格的主镜头，只重新编码中段四个短镜头。复现命令用 cut.py 统一编码。因此编码和文件体积可能不同。不同系统、字体与 GPU 也会造成细微差异。

## 用其他工具处理镜头

[Blender 和 HyperFrames 示例](bridges.md)使用独立的 9∶16 星环片头。`scripts/plate_title.py` 会检查 9∶16 输入，不能直接读这部 4∶5 的山湖短片。山湖改字请在工程副本中运行 `python3 titles.py`。如果自行扩展 HyperFrames 模板，要同步修改比例检查、两层画布、字号和排版位置，在 1080 × 1350、60 fps 下对齐原音轨。替换成 Blender 镜头时保持原段帧数，导出同规格的有限范围视频，再接入剪辑表。
