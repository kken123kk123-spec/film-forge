# 剪辑与验收

在项目工作目录调用脚本，SKILL 指向安装目录。需要 Python 3.10+、带 libx264 的 FFmpeg、ffprobe，联系表另需 Pillow。以下数据只是说明格式，可替换为任意外部渲染器输出的底片。

```json
{
  "fps": 30,
  "music": "score.wav",
  "shots": [
    {"name": "先见轮廓", "file": "shape.mp4", "frames": 60},
    {"name": "再见表面", "file": "light.mp4", "in": 15, "frames": 90}
  ]
}
```

保存为 edit.json。这里给出 5 秒、150 帧的时间线。所有媒体路径相对 JSON 文件。in 是从 0 起算的入点帧，frames 是使用的帧数。每段应为相同偶数分辨率、方形像素、无旋转、同整数固定帧率、标准动态范围 BT.709 有限范围视频。脚本按顺序硬切，舍弃各片自带的声音。需要声音时传入已混好的单条音轨，长度误差至多一帧，尾部会裁切或补静音。无声作品删去 music，并把下方的 --audio 换成 --silent，后者会拒绝任何音轨。两者都不传时只报告音轨状态。

```sh
python3 "$SKILL/scripts/cut.py" edit.json --check
python3 "$SKILL/scripts/cut.py" edit.json final.mp4 --crf 15
python3 "$SKILL/scripts/review.py" final.mp4 review --expect 150 --audio --count 15
```

cut.py 在编码前检查轨道帧数，拒绝覆盖现有输出。review.py 会完整解码视频并对音频测响度，写入 review/contact.jpg 和 review/report.json。选用新目录或允许覆盖这两个检查文件。解码失败、帧数或音轨异常要返工。缩略图的亮度和相邻帧差用于定位深黑、过亮、近似静止及亮度剧变，数组内是从 0 开始的帧号。艺术停顿或剪切也可能被标记，需检查上下文。抽样不能发现所有闪烁、缺字或内容错误。

为每个技术镜头保留一条修复记录，例如「第 302 至 326 帧，远景星环在闪。保持机位，按像素足迹平滑最窄的环缝」。用导出成片在目标尺寸回看，尤其注意重编码后的高频纹理、字幕与音乐起止。以平台目标为准调整响度，手机扬声器还要听单声道下是否丢失主体。
