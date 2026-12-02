"""Turn generated footage of one entry motion into the cels the pack builder plays.

The footage starts on the kit's start.png and ends on its <motion>-end.png.
Only the paint that differs from the resting portrait is kept, so the head,
hair and dress stay the registered artwork.
"""
import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

from generated_motion import AUTHORED, HEAD, MOTIONS, ROOT, STEADY, UPPER_BODY, ZONES

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("motion", choices=MOTIONS)
parser.add_argument("footage", type=Path, help="Video, GIF or a folder of numbered stills")
parser.add_argument("body", type=Path, help="Output folder of build-body-poses.py")
parser.add_argument("--kit", type=Path, default=ROOT / "generation-kit")
parser.add_argument("--output", type=Path, default=AUTHORED, help="Folder the pack builder reads the cels from")
parser.add_argument("--first", type=int, help="Last footage frame that is still the resting pose")
parser.add_argument("--last", type=int, help="First footage frame that has reached the end pose")
parser.add_argument("--cels", help="Pick footage frames by hand: lift02=18,lift03=20,... Any cel of the motion may be named")
parser.add_argument("--preview", type=Path, help="Write a contact sheet of the cels here")
args = parser.parse_args()


def rgb(path):
    return np.array(Image.open(path).convert("RGB"))


def footage(path):
    if path.is_dir():
        return [rgb(p) for p in sorted(path.iterdir()) if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    with TemporaryDirectory() as temp:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-fps_mode", "passthrough",
                        str(Path(temp) / "%05d.png")], check=True)
        return [rgb(p) for p in sorted(Path(temp).iterdir())]


def gray(image):
    return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)


def placement(frame, still):
    """Where the generator put the kit still: uniform scale, rotation and shift."""
    finder = cv2.SIFT_create(4000)
    a, da = finder.detectAndCompute(gray(frame), None)
    b, db = finder.detectAndCompute(gray(still), None)
    pairs = [m for m, n in cv2.BFMatcher().knnMatch(da, db, k=2) if m.distance < .7 * n.distance]
    if len(pairs) >= 30:
        matrix, kept = cv2.estimateAffinePartial2D(np.float32([a[m.queryIdx].pt for m in pairs]),
                                                   np.float32([b[m.trainIdx].pt for m in pairs]),
                                                   ransacReprojThreshold=2)
        if matrix is not None and kept.sum() >= 30:
            return matrix
    raise SystemExit("The first footage frame does not match start.png. Generate from the kit still, "
                     "or pass a folder of stills already cropped to it.")


def polygon(shape, outlines):
    mask = np.zeros(shape, np.uint8)
    for points in outlines:
        cv2.fillPoly(mask, [np.array(points, np.int32)], 255)
    return cv2.GaussianBlur(mask, (0, 0), 7).astype(np.float32) / 255


names, last_name = MOTIONS[args.motion]
start, end = rgb(args.kit / "start.png"), rgb(args.kit / f"{args.motion}-end.png")
rest = np.array(Image.open(args.body / "overlays/neutral.png").convert("RGBA"))
height, width = start.shape[:2]
frames = footage(args.footage)
if len(frames) < len(names) + 2:
    raise SystemExit(f"{len(frames)} footage frames are too few for {len(names)} cels")

matrix = placement(frames[0], start)
key = start[4, 4].astype(np.float32)
placed = [cv2.warpAffine(f, matrix, (width, height), flags=cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=key.tolist()) for f in frames]

# The head never changes in an entry. It shows how the generator shifted the
# colours, and how far each frame drifted from the first.
head = np.zeros((height, width), bool)
head[HEAD[1]:HEAD[3], HEAD[0]:HEAD[2]] = True
steady = head & (np.abs(placed[0].astype(np.int16) - start).max(axis=2) < 40) & \
    (np.linalg.norm(start - key, axis=2) > 120)
grade = [np.polyfit(placed[0][steady][:, c].astype(np.float32), start[steady][:, c].astype(np.float32), 1)
         for c in range(3)]
x0, y0, x1, y1 = STEADY.get(args.motion, HEAD)
window = cv2.createHanningWindow((x1 - x0, y1 - y0), cv2.CV_32F)
anchor = gray(start)[y0:y1, x0:x1].astype(np.float32)


def toned(frame):
    color = frame.astype(np.float32)
    for c, (gain, offset) in enumerate(grade):
        color[:, :, c] = color[:, :, c] * gain + offset
    return np.clip(color, 0, 255)


graded = []
for frame in placed:
    (dx, dy), _ = cv2.phaseCorrelate(anchor, gray(frame)[y0:y1, x0:x1].astype(np.float32), window)
    if max(abs(dx), abs(dy)) < 14:
        frame = cv2.warpAffine(frame, np.float32([[1, 0, -dx], [0, 1, -dy]]), (width, height),
                               flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    graded.append(toned(frame))

zone = np.maximum(polygon((height, width), [UPPER_BODY]), polygon((height, width), ZONES.get(args.motion, [])))
watch = zone > .5


def distance(a, b):
    return float(np.abs(a - b).max(axis=2)[watch].mean())


if args.cels:
    chosen = dict(item.split("=") for item in args.cels.split(","))
    names, picks = list(chosen), [int(v) for v in chosen.values()]
    first, last = min(picks), max(picks)
else:
    picks = None
from_start = np.array([distance(f, start) for f in graded]) if picks is None else None
if picks is None:
    to_end = np.array([distance(f, end) for f in graded])
    progress = from_start / np.maximum(from_start + to_end, 1e-6)
    progress = (progress - progress.min()) / max(progress.max() - progress.min(), 1e-6)
    first = args.first if args.first is not None else int(np.flatnonzero(progress < .04)[-1])
    last = args.last if args.last is not None else first + 1 + int(np.argmax(progress[first + 1:] > .96))
    if last - first <= len(names):
        raise SystemExit(f"The motion spans footage frames {first}..{last}: too short for {len(names)} cels. "
                         "Generate at a higher frame rate, or pass --first/--last or --cels.")
    picks = [round(first + (last - first) * (i + 1) / (len(names) + 1)) for i in range(len(names))]


def moving(frame):
    """Paint that is no longer the resting portrait, with room for its soft edge."""
    change = cv2.GaussianBlur(np.abs(frame - start).max(axis=2), (0, 0), 2)
    mask = cv2.morphologyEx((change > 26).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 5) * zone


def keyed(frame):
    """Straight RGBA with the flat backdrop removed from colour and coverage."""
    away = np.linalg.norm(frame - key, axis=2)
    # No paint on the character has more green than red. Any excess is backdrop
    # showing through an edge, also where the colour is already far from the key.
    spill = frame[:, :, 1] - np.maximum(frame[:, :, 0], frame[:, :, 2])
    alpha = np.minimum(np.clip((away - 45) / 70, 0, 1), 1 - np.clip((spill - 6) / 90, 0, 1))
    color = (frame - key * (1 - alpha[:, :, None])) / np.maximum(alpha[:, :, None], .05)
    color[:, :, 1] = np.minimum(color[:, :, 1], np.maximum(color[:, :, 0], color[:, :, 2]))
    return np.dstack([np.clip(color, 0, 255), alpha * 255])


mattes = [moving(graded[k]) for k in picks]
cels = []
for i, k in enumerate(picks):
    # A matte that also covers its neighbours cannot flicker at the rim.
    matte = np.maximum.reduce(mattes[max(0, i - 1):i + 2])[:, :, None]
    new = keyed(graded[k])
    old = rest.astype(np.float32)
    old[:, :, :3] *= old[:, :, 3:4] / 255
    new[:, :, :3] *= new[:, :, 3:4] / 255
    cel = old * (1 - matte) + new * matte
    cel[:, :, :3] *= 255 / np.maximum(cel[:, :, 3:4], .01)
    cels.append(np.rint(cel).clip(0, 255).astype(np.uint8))

touched = np.maximum.reduce(mattes) > .002
ys, xs = np.nonzero(touched)
left, top, right, bottom = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
args.output.mkdir(parents=True, exist_ok=True)
index_path = args.output / "cels.json"
index = json.loads(index_path.read_text()) if index_path.is_file() else {}
for name, cel in zip(names, cels):
    patch = cel[top:bottom, left:right].copy()
    patch[patch[:, :, 3] == 0] = 0
    Image.fromarray(patch).save(args.output / f"{name}.png", compress_level=6)
    index[name] = [left, top]
index_path.write_text(json.dumps(dict(sorted(index.items())), indent=1) + "\n")
# The public app replaces the whole pet with a flat frame while a tool runs.
# There the footage is used entire, so the head and hair keep their small
# natural motion instead of freezing. Half size is ample for a 248 px frame.
whole = args.output / "full"
whole.mkdir(exist_ok=True)
for name, k in zip(names, picks):
    # Sliding every frame onto the head would cancel the head's own motion.
    # Only a motion with a declared steady area is slid at all.
    source = graded[k] if args.motion in STEADY else toned(placed[k])
    frame = Image.fromarray(np.rint(keyed(source)).astype(np.uint8))
    frame.resize((width // 2, height // 2), Image.Resampling.LANCZOS).save(whole / f"{name}.png", compress_level=6)
print(f"{args.motion}: footage frames {first}..{last} of {len(frames)}, "
      f"cels from {picks[0]}..{picks[-1]}, patch {right - left}x{bottom - top} at ({left},{top})")

if args.preview:
    core = Image.open(args.body / "body-core.png").convert("RGBA")
    tiles = []
    for cel in cels:
        tile = Image.new("RGBA", core.size, (120, 150, 170, 255))
        tile.alpha_composite(core)
        tile.alpha_composite(Image.fromarray(cel))
        tiles.append(tile.crop((0, 380, width, height)).resize((width // 3, (height - 380) // 3), Image.Resampling.LANCZOS))
    columns = 7
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * columns, h * -(-len(tiles) // columns)))
    for i, tile in enumerate(tiles):
        sheet.paste(tile.convert("RGB"), (i % columns * w, i // columns * h))
    sheet.save(args.preview)
