#!/usr/bin/env python3
"""交错驻波 ｜ 用 NumPy 和 Pillow 绘制方膜振型，导出 MP4 时调用本机 FFmpeg。"""
import argparse
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ[key] = "1"

import numpy as np
from PIL import Image, ImageChops, ImageFilter


def basis(x, y, mode):
    """在 [-1, 1]² 上计算两种振型及其空间偏导数。四边的位移为零。"""
    p, q = (k * math.pi / 2 for k in mode)
    u, v = x + 1, y + 1
    a, b = np.sin(p*u), np.sin(q*v)
    c, d = np.sin(q*u), np.sin(p*v)
    shape = a*b, c*d
    dx = p*np.cos(p*u)*b, q*np.cos(q*u)*d
    dy = q*a*np.cos(q*v), p*c*np.cos(p*v)
    return shape, dx, dy


def fit(args):
    # 以两振型的包络估算全片构图，避免镜头随振幅忽大忽小。
    x, y = np.mgrid[-1:1:129j, -1:1:129j]
    a, b = basis(x, y, args.mode)[0]
    pitch = math.radians(args.elevation)
    z = args.amplitude * np.hypot(a, b) * math.cos(pitch)
    xmax = ymax = 0
    for angle in np.linspace(args.angle, args.angle + args.turn, 25):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        xmax = max(xmax, abs(c) + abs(s))
        ymax = max(ymax, (np.abs(x*s + y*c) * math.sin(pitch) + z).max())
    return min(args.width * 0.44 / xmax, args.height * 0.42 / ymax)


def backdrop(w, h):
    y, x = np.mgrid[-1:1:128j, -1:1:192j]
    fog = np.exp(-2.2 * (x*x + (y-0.1)**2))
    rgb = [base + gain*fog for base, gain in ((1, 4), (4, 10), (10, 18))]
    return Image.fromarray(np.stack(rgb, -1).astype("uint8")).resize((w, h), Image.Resampling.BICUBIC)


def bloom(layer, scale, amount):
    w, h = layer.size
    small = layer.resize((max(1, w//scale), max(1, h//scale)), Image.Resampling.BOX)
    lut = [min(255, i*amount) for i in range(256)]
    small = small.filter(ImageFilter.GaussianBlur(2)).point(lut * 3)
    return small.resize((w, h), Image.Resampling.BILINEAR)


def scatter(w, h, x, y, colors):
    # 每个点按距离把光分配给相邻四个像素，减少跨像素跳动。
    ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    keep = (ix >= 0) & (iy >= 0) & (ix < w-1) & (iy < h-1)
    fx, fy = (x-ix)[keep], (y-iy)[keep]
    loc = (ix + w*iy)[keep]
    indices = np.concatenate((loc, loc+1, loc+w, loc+w+1))
    kernel = np.array([(1-fx)*(1-fy), fx*(1-fy), (1-fx)*fy, fx*fy], dtype=np.float32)
    channels = []
    for color in colors:
        values = (kernel * color[keep]).ravel()
        layer = np.bincount(indices, weights=values, minlength=w*h)
        channels.append(Image.fromarray(np.minimum(layer, 255).astype("uint8").reshape(h, w)))
    return Image.merge("RGB", channels)


class Field:
    def __init__(self, args):
        self.args = args
        self.scale = fit(args)
        self.back = backdrop(args.width, args.height)
        rng = np.random.default_rng(args.seed)
        # 规则网格、贴近膜面的光点和稀薄浮尘。仅在初始化时取随机数。
        n = getattr(args, "grid", None) or max(16, int(self.scale * 0.41))
        axis = np.linspace(-1, 1, n)
        grid = np.array(np.meshgrid(axis, axis, indexing="ij")).reshape(2, -1)
        size = n*n
        flecks = rng.uniform(-1, 1, (2, 2*size))
        self.x, self.y = np.hstack((grid, flecks)).astype(np.float32)
        offset = rng.normal(size=3*size) * np.repeat([0, 0.006, 0.075], size)
        energy = rng.lognormal(-0.22, 0.55, 3*size) * np.repeat([1.5, 0.55, 0.09], size)
        energy[rng.random(3*size) < 0.012] *= 6
        self.offset = offset.astype(np.float32)
        self.energy = energy.astype(np.float32)
        self.modes = basis(self.x, self.y, args.mode)

    def expose(self, t):
        """t 为归一化时间。先算膜面，再通过正交投影得到画面坐标。"""
        args = self.args
        w, h = args.width, args.height
        phase = math.tau * args.cycles * t
        a, b = args.amplitude * math.cos(phase), args.amplitude * math.sin(phase)
        z, zx, zy = (a*f + b*g for f, g in self.modes)

        angle = math.radians(args.angle + args.turn*t)
        c, s = math.cos(angle), math.sin(angle)
        pitch = math.radians(args.elevation)
        cp, sp = math.cos(pitch), math.sin(pitch)
        d = self.x*s + self.y*c
        x = w/2 + self.scale * (self.x*c - self.y*s)
        y = h/2 - self.scale * (d*sp + (z+self.offset)*cp)
        depth = -d*cp + z*sp

        # 用视线与法线夹角提亮褶皱边缘。青蓝和琥珀色分别对应负、正位移。
        normal = np.sqrt(1 + zx*zx + zy*zy)
        facing = np.abs((s*zx + c*zy)*cp + sp) / normal
        light = (0.84 + 0.52*(1-facing)**2) * np.clip(1 + 0.4*depth, 0.25, 2)
        power = self.energy * light
        warm = np.clip(0.5 + z*(1.55/args.amplitude), 0, 1)
        neutral = 4*warm*(1-warm)
        palette = (14 + 230*warm + 12*neutral, 172 - 64*warm + 28*neutral, 229 - 198*warm + 33*neutral)
        return scatter(w, h, x, y, (power*v for v in palette))

    def render(self, t):
        # 在半帧的曝光窗口内取样，再叠加近、远两层辉光。
        count = self.args.samples
        frame = 1 / (self.args.duration * self.args.fps)
        layer = None
        for i in range(count):
            dt = ((i+0.5)/count - 0.5) * frame * 0.5
            sample = self.expose(t + dt)
            layer = sample if layer is None else Image.blend(layer, sample, 1/(i+1))
        if self.scale > 270:
            layer = layer.filter(ImageFilter.GaussianBlur(min(1.35, self.scale*0.00105)))
        near = bloom(layer, max(2, round(self.scale*0.004)), 1.05)
        far = bloom(layer, max(4, round(self.scale*0.041)), 0.75)
        return ImageChops.screen(self.back, ImageChops.screen(layer, ImageChops.add(near, far)))


def video(scene):
    args = scene.args
    count = max(1, round(args.fps * args.duration))
    # 逐帧写入管道，编码成功后再替换目标文件。
    with tempfile.TemporaryDirectory(dir=args.output.parent) as folder:
        target = Path(folder) / "render.mp4"
        cmd = [
            "ffmpeg", "-v", "error", "-filter_threads", "1", "-f", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{args.width}x{args.height}", "-r", str(args.fps),
            "-i", "-", "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709", "-colorspace", "bt709",
            "-c:v", "libx264", "-threads", "2", "-crf", "16", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(target)
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            try:
                with encoder.stdin as stream:
                    for i in range(count):
                        stream.write(scene.render(i / (args.fps * args.duration)).tobytes())
            except BrokenPipeError:
                sys.exit("FFmpeg 提前关闭了管道，请检查上方编码错误。")
        if encoder.returncode:
            sys.exit(f"FFmpeg 导出失败，退出码 {encoder.returncode}")
        target.replace(args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add = parser.add_argument
    add("--output", required=True, type=Path, help="输出 .png 或 .mp4")
    add("--width", type=int, default=1280)
    add("--height", type=int, default=720)
    add("--fps", type=int, default=24)
    add("--duration", type=float, default=6, help="秒")
    add("--time", type=float, help="PNG 采样时间（秒，默认 0）")
    add("--samples", type=int, default=3, help="每帧的时间采样数，1 为瞬时快门")
    add("--seed", type=int, default=17)
    add("--grid", type=int, help="每边采样数，跨机位锁定相同网格与粒子")
    add("--angle", type=float, default=28, help="起始方位角（度）")
    add("--turn", type=float, default=24, help="镜头总转角（度）")
    add("--elevation", type=float, default=26, help="相机在膜面上方的仰角（度）")
    add("--mode", type=int, nargs=2, default=(2, 3), metavar=("M", "N"), help="振型阶数")
    add("--amplitude", type=float, default=0.39, help="位移显示倍率")
    add("--cycles", type=float, default=1, help="全片振动周期数")
    args = parser.parse_args()
    path = args.output
    mp4 = path.suffix.lower() == ".mp4"
    if not mp4 and path.suffix.lower() != ".png":
        parser.error("输出文件须为 .png 或 .mp4")
    if any(isinstance(v, float) and not math.isfinite(v) for v in vars(args).values()):
        parser.error("输入须为有限数值")
    if min(args.width, args.height) < 32 or args.seed < 0:
        parser.error("宽高至少为 32，种子须为非负整数")
    if args.grid is not None and not 8 <= args.grid <= 1024:
        parser.error("--grid 需在 8 至 1024 范围内")
    if args.samples < 1:
        parser.error("每帧采样数须为正整数")
    if min(args.duration, args.fps, args.amplitude, args.cycles) <= 0:
        parser.error("时长、帧率、振幅和周期数须为正数")
    if not 0 < args.elevation <= 90 or abs(args.turn) > 360:
        parser.error("仰角须在 (0, 90] 内，总转角绝对值不超过 360 度")
    m, n = args.mode
    if m == n or not (1 <= m <= 12 and 1 <= n <= 12):
        parser.error("振型阶数需为 1 至 12 内的两个不同整数")
    if args.time is not None and (mp4 or not 0 <= args.time <= args.duration):
        parser.error("--time 仅适用于 PNG，须在 0 至时长之间")
    if mp4 and (args.width % 2 or args.height % 2):
        parser.error("MP4 的宽高须为偶数")
    if mp4 and not shutil.which("ffmpeg"):
        parser.error("导出 MP4 需要在 PATH 中找到支持 libx264 的 ffmpeg")
    path.parent.mkdir(parents=True, exist_ok=True)
    scene = Field(args)
    if mp4:
        video(scene)
    else:
        scene.render((args.time or 0) / args.duration).save(path)
    print(path)


if __name__ == "__main__":
    main()
