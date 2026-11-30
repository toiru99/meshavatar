"""Build each pose from a complete painting in the same coordinates as the rig."""
from pathlib import Path
import argparse
import json
import cv2
import numpy as np
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base", type=Path, help="Studio's built/base.png")
parser.add_argument("output", type=Path, help="Destination for body-core.png and overlays/")
args = parser.parse_args()
src = Path(__file__).resolve().parents[1] / "characters/altangee-ribbon/gestures/poses"
target = args.output / "overlays"
target.mkdir(exist_ok=True, parents=True)
def read(path):
    return np.asarray(Image.open(path).convert("RGBA")).copy()
def save(path, pixels):
    pixels[pixels[:, :, 3] == 0] = 0
    Image.fromarray(pixels).save(path, compress_level=6)
neutral = read(args.base)
y, x = np.indices(neutral.shape[:2], dtype=np.float32)
def deform(paint, dx, dy):
    return cv2.remap(paint, (x-dx).astype(np.float32), (y-dy).astype(np.float32), cv2.INTER_LINEAR)
def field(cx, cy, rx, ry):
    return np.exp(-((x-cx)/rx)**2 - ((y-cy)/ry)**2)

greet, write, readbook, desk = (read(src / (name + ".png")) for name in ("wave", "write", "read", "desk"))
poses = {"neutral":neutral,"read":readbook}
for i in range(5):
    angle = np.deg2rad((i-2)*4.8) * field(365,670,160,225)
    dx = (np.cos(angle)-1)*(x-378) - np.sin(angle)*(y-788)
    dy = np.sin(angle)*(x-378) + (np.cos(angle)-1)*(y-788)
    poses["wave"+str(i)] = deform(greet, dx, dy)
for i in range(3):
    pen = (i-1)*field(498,1026,113,100)
    poses["write"+str(i)] = deform(write, pen*10, pen*3)
    keys = (i-1)*field(772,1174,111,83)
    mouse = (i-1)*field(212,1175,97,79)
    poses["type"+str(i)] = deform(desk, keys*1.5, keys*6)
    if i!=1:
        poses["mouse"+str(i)] = deform(desk, mouse*1.5, mouse*5)
edge = 420 + 350*np.exp(-((x-638)/190)**2)
weight = np.clip((y-edge+22)/44,0,1)
weight = weight**2*(3-2*weight)
common = np.minimum.reduce([im[:,:,3] for im in poses.values()])
common = cv2.erode(common, np.ones((7,7),np.uint8)).astype(np.float32)/255
core = neutral.copy()
core[:,:,3] = np.rint(core[:,:,3]*((1-weight)+weight*common))
save(args.output / "body-core.png",core)
for name, im in poses.items():
    piece = im.copy()
    piece[:,:,3] = np.rint(piece[:,:,3]*weight)
    save(target / (name+".png"),piece)
(target/"overlays.json").write_text(json.dumps({"version":1,"overlays":[{"name":key,"file":key+".png"} for key in poses]}, indent=2)+"\n")
