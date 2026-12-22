"""Contact sheet for selected Metal frames outside the standalone particle shot."""
from PIL import Image
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent


def shader():
    pieces = ['world.metal', 'sea.msl', 'peaks.msl', 'end.msl']
    (root / 'full.metal').write_text('\n'.join((root / i).read_text() for i in pieces))


def frame(t, w=432, q=1, scene=None, exp=1):
    i = round(t * 30)
    if not 0 <= i < 960:
        raise ValueError("Time must map to a frame in [0, 960)")
    if scene is None:
        if 120 <= i < 300:
            raise ValueError("For 4 to 10 seconds use dust/render.sh previews")
        scene = 0 if i < 120 else 1 if i < 480 else 2 if i < 660 else 3 if i < 840 else 4
    h = round(w * 16 / 9)
    cmd = [str(root / 'engine'), str(root / 'full.metal'), str(w), str(h),
           str(i), '1', '30', str(scene), str(q), str(exp)]
    pixels = subprocess.check_output(cmd)
    return Image.frombytes('RGBA', (w, h), pixels).convert('RGB')


if __name__ == '__main__':
    if len(sys.argv)<3:
        sys.exit('usage: python3 peek.py WIDTH SECONDS [SECONDS ...]')
    shader()
    width = int(sys.argv[1])
    images = [frame(float(t), width) for t in sys.argv[2:]]
    out = Image.new('RGB', (width * len(images), images[0].height))
    for index, image in enumerate(images):
        out.paste(image, (index * width, 0))
    out.save(root / 'peek.png')
