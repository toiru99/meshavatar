"""Build whole poses while keeping exposed hair on the shared portrait."""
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
    return np.array(Image.open(path).convert("RGBA"))


def save(path, rgba):
    rgba[rgba[:, :, 3] == 0] = 0
    Image.fromarray(rgba).save(path, compress_level=6)


neutral = read(args.base)
height, width = neutral.shape[:2]
y, x = np.indices((height, width), dtype=np.float32)


def field(cx, cy, rx, ry):
    return np.exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)


def deform(paint, dx, dy):
    return cv2.remap(paint, (x - dx).astype(np.float32), (y - dy).astype(np.float32), cv2.INTER_LINEAR)


def polygon(points):
    mask = np.zeros((height, width), np.uint8)
    cv2.fillPoly(mask, [np.array(points, np.int32)], 255)
    return mask


def upper_body_area():
    # Stop below the head and ribbon. Preserve the outer hair on both sides
    # until the flared sleeves reach it, then include the complete elbow.
    area = polygon([(0, 1240), (100, 1080), (212, 902), (285, 807), (338, 744),
                    (432, 740), (507, 769), (755, 769), (831, 741), (920, 767),
                    (1047, 933), (1162, 1097), (1253, 1240), (1253, 1253), (0, 1253)])
    return cv2.GaussianBlur(area, (0, 0), 7).astype(np.float32) / 255


def waving_hand(paint):
    # Trace the palm, leaving the silhouette of the hair between the fingers
    # outside the matte. Refine the one-pixel ink edge with a seeded cut.
    outline = [(191,285),(181,252),(173,234),(152,211),(119,185),(114,179),(112,171),
               (115,165),(122,163),(131,168),(178,201),(183,203),(164,171),(130,123),
               (128,117),(130,110),(137,107),(145,110),(159,125),(201,182),(204,184),
               (184,145),(153,96),(154,89),(159,84),(165,84),(174,91),(188,110),
               (221,167),(226,175),(206,118),(201,94),(203,86),(210,83),(218,88),
               (226,101),(253,167),(263,199),(271,211),(280,190),(295,168),(305,162),
               (312,160),(317,163),(314,172),(300,193),(294,216),(291,239),(285,265),
               (277,280),(258,306),(242,333),(231,333),(215,327),(198,325),(185,324),
               (177,312),(186,301)]
    mask = polygon([(165 + px, 475 + py) for px, py in outline])
    region = np.s_[515:825, 255:510]
    rough = mask[region]
    kernel = np.ones((7, 7), np.uint8)
    labels = np.full(rough.shape, cv2.GC_BGD, np.uint8)
    labels[cv2.dilate(rough, kernel) > 0] = cv2.GC_PR_BGD
    labels[rough > 0] = cv2.GC_PR_FGD
    labels[cv2.erode(rough, kernel) > 0] = cv2.GC_FGD
    cv2.setRNGSeed(37)
    cv2.grabCut(paint[region][:, :, :3].copy(), labels, None, np.zeros((1,65)), np.zeros((1,65)), 3, cv2.GC_INIT_WITH_MASK)
    mask[region] = cv2.GaussianBlur(((labels % 2) * 255).astype(np.uint8), (3, 3), .65)
    hand = paint.copy()
    hand[:, :, 3] = np.minimum(mask, hand[:, :, 3])
    hand[hand[:, :, 3] == 0] = 0
    return hand


greet, write, book, desk = [read(src / (name + ".png")) for name in ("wave", "write", "read", "desk")]
area = upper_body_area()
hand = waving_hand(greet)
poses = {"neutral": neutral, "read": book}

# The shoulder, cuff and lower palm remain on the original complete sleeve.
# Only the raised fingers move. Outside them the portrait supplies the hair.
hands = {}
for i in range(5):
    name = f"wave{i}"
    fixed_wrist = np.clip((768 - y) / 95, 0, 1)
    angle = np.deg2rad((i - 2) * 3.6) * fixed_wrist
    dx = (np.cos(angle) - 1) * (x - 378) - np.sin(angle) * (y - 786)
    dy = np.sin(angle) * (x - 378) + (np.cos(angle) - 1) * (y - 786)
    hands[name] = deform(hand, dx, dy)
    poses[name] = greet

for i in range(3):
    pen = (i - 1) * field(498, 1026, 113, 100)
    keys = (i - 1) * field(772, 1174, 111, 83)
    mouse = (i - 1) * field(212, 1175, 97, 79)
    poses[f"write{i}"] = deform(write, pen * 10, pen * 3)
    poses[f"type{i}"] = deform(desk, keys * 1.5, keys * 6)
    if i != 1:
        poses[f"mouse{i}"] = deform(desk, mouse * 1.5, mouse * 5)

# Common opaque torso prevents gaps at the neck. Hair above and outside the
# wardrobe belongs solely to the neutral texture, including during a wave.
common = np.minimum.reduce([im[:, :, 3] for im in poses.values()])
common = cv2.erode(common, np.ones((7, 7), np.uint8)).astype(np.float32) / 255
core = neutral.copy()
core[:, :, 3] = np.rint(core[:, :, 3] * (1 - area + area * common))
save(args.output / "body-core.png", core)
for name, full in poses.items():
    piece = full.copy()
    piece[:, :, 3] = np.rint(piece[:, :, 3] * area)
    if name in hands:
        combined = Image.fromarray(piece)
        combined.alpha_composite(Image.fromarray(hands[name]))
        piece = np.array(combined)
    save(target / f"{name}.png", piece)

manifest = {"version": 1, "overlays": [{"name": name, "file": f"{name}.png"} for name in poses]}
(target / "overlays.json").write_text(json.dumps(manifest, indent=2) + "\n")
