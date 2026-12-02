"""Write the first and last still of every entry motion for a video generator."""
import argparse
import io
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from generated_motion import EYES, KEY, MOTIONS, ROOT

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("body", type=Path, help="Output folder of build-body-poses.py")
parser.add_argument("output", type=Path)
parser.add_argument("--avatar", type=Path, default=ROOT / "dist/altangee-ribbon-v2.mavatar")
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)

core = Image.open(args.body / "body-core.png").convert("RGBA")
with ZipFile(args.avatar) as avatar:
    face = Image.open(io.BytesIO(avatar.read("source.png"))).convert("RGBA")
core.paste(face.crop(EYES), EYES)


def still(name):
    frame = Image.new("RGBA", core.size, (*KEY, 255))
    frame.alpha_composite(core)
    frame.alpha_composite(Image.open(args.body / "overlays" / (name + ".png")).convert("RGBA"))
    return frame.convert("RGB")


start = still("neutral")
start.save(args.output / "start.png")
# Generators that only offer 16:9 get the same still centred on a wide backdrop.
wide = Image.new("RGB", (1920, 1080), KEY)
wide.paste(start.resize((1080, 1080), Image.Resampling.LANCZOS), (420, 0))
wide.save(args.output / "start-16x9.png")
for motion, (_, last) in MOTIONS.items():
    still(last).save(args.output / f"{motion}-end.png")
print(args.output)
