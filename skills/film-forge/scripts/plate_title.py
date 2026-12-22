"""Build an editable 1080 x 1920 HyperFrames project from a local portrait MP4."""
import argparse
import html
import json
import math
import shutil
import subprocess
from pathlib import Path
from string import Template


def prepare():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plate", type=Path)
    p.add_argument("--out", required=True, type=Path, help="new project directory")
    p.add_argument("--title", default="星环之内")
    p.add_argument("--label", default="RING STUDY")
    p.add_argument("--cue", type=float, default=0, help="start in seconds")
    p.add_argument("--hold", type=float, default=3, help="length including fade, in seconds")
    p.add_argument("--gsap", type=Path, default=Path("node_modules/gsap/dist/gsap.min.js"))
    args = p.parse_args()
    plate = args.plate.resolve()
    if not plate.is_file():
        p.error("Pass the path to a local MP4 file")
    if args.out.exists():
        p.error("Choose an unused directory for --out")
    if not args.gsap.is_file():
        p.error("Install gsap locally in this directory, or pass --gsap path/to/gsap.min.js")
    metadata = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(plate)]))
    tracks = metadata["streams"]
    v = next((s for s in tracks if s["codec_type"] == "video"), None)
    if (not v or plate.suffix.lower() != ".mp4" or v.get("codec_name") != "h264"
            or v["width"] * 16 != v["height"] * 9
            or any(s.get("rotation", 0) for s in v.get("side_data_list", []))):
        p.error("Use H.264 MP4 at 9:16 in display orientation, e.g. 1080x1920")
    duration = float(v.get("duration", 0))
    if not (math.isfinite(duration) and 0 <= args.cue and 1.8 <= args.hold
            and args.cue + args.hold <= duration + 1e-6):
        p.error("Place the entire title within the plate. Use --hold >= 1.8 seconds")
    if not (args.title.isprintable() and 1 <= len(args.title.strip()) <= 5 and args.label.isascii() and args.label.isprintable()
            and 1 <= len(args.label.strip()) <= 20):
        p.error("Use 1–5 characters for the title and 1–20 ASCII characters for its label")
    source = Path(__file__).resolve().parents[1] / "assets" / "orbit-title.html"
    audio = ""
    if any(s["codec_type"] == "audio" for s in tracks):
        audio = (f'<audio id="sound" class="clip" src="plate.mp4" data-start="0" '
                 f'data-duration="{duration}" data-track-index="2" data-volume="1"></audio>')
    variables = dict(
        duration=duration, cue=args.cue, hold=args.hold, title=html.escape(args.title.strip()),
        label=html.escape(args.label.strip()), audio=audio)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "compositions").mkdir()
    shutil.copyfile(plate, args.out / "plate.mp4")
    shutil.copyfile(args.gsap, args.out / "gsap.min.js")
    for src, filename in [(source, "index.html"), (source.with_name("credit.html"), "compositions/credit.html")]:
        composition = Template(src.read_text(encoding="utf-8")).substitute(variables)
        (args.out / filename).write_text(composition, encoding="utf-8")
    print(f"Prepared {args.out} — {duration:.3f}s")


if __name__ == "__main__":
    prepare()
