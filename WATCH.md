# 山湖初醒 · First Light

[返回中文主页](README.md)　·　[English](README.en.md)　·　[发行页 · Release](https://github.com/kken123kk123-spec/film-forge/releases/tag/v1.3.0)　·　[下载 Skill](https://github.com/kken123kk123-spec/film-forge/releases/download/v1.3.0/film-forge.zip)

https://github.com/user-attachments/assets/d24c6ef6-e520-4a45-b04c-219641e51c73

*30 s · 4∶5 · Stereo*　[直接打开视频](https://github.com/user-attachments/assets/d24c6ef6-e520-4a45-b04c-219641e51c73) · 网页预览 30 fps，原片 60 fps。

## 第 15 秒怎么拍

<img src="media/cliff.jpg" alt="贴着右岸的岩壁爬升" width="48%"> <img src="media/sunset.jpg" alt="相机翻过岩角，太阳沉入山脊" width="48%">

前景的岩角越靠近相机，掠过画面的速度就越快。对照这三个时刻，能看出镜头转弯、风声反射和日落各自的节奏。

| 时刻 | 画面和声音 | 在哪里改 |
| --- | --- | --- |
| 13.5 s | 离开湖心，贴水向右转弯 | [camera.msl](skills/film-forge/assets/first-light/camera.msl) 中的 `eye`、`yaw` 和 `roll` |
| 15.8 s | 岩壁从右侧掠过，近处的反射声跟着移动 | [score.py](skills/film-forge/assets/first-light/audio/score.py) 中的 `wall()` |
| 17.8 s | 相机越过岩壁，太阳沉到山后 | [camera.msl](skills/film-forge/assets/first-light/camera.msl) 中的 `solar`、`disc` 与 `burn` |

## 给湖水换一种画法

<img src="media/cover.jpg" alt="封面的倒影由青色等高线组成" width="42%"> <img src="media/autumn.jpg" alt="湖水和秋林的俯拍" width="45%">

封面里的等高线和水面倒影用同一块地形计算。打开[封面脚本](skills/film-forge/assets/first-light/cover.py)，可以把湖中的蓝线换成金色。先按[山湖指南](skills/film-forge/references/first-light.md)生成 `preview` 副本，再从它的上级目录运行

```sh
python3 preview/cover.py --colour gold
```

生成的海报在 `preview/gallery/cover-gold.jpg`。调过山脊的高度后，再运行一次，湖中的线也会跟着变。
