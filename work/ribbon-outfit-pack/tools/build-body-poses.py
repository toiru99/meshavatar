"""Build whole poses while keeping exposed hair on the shared portrait."""
from pathlib import Path
import argparse
import json

import cv2
import numpy as np
from PIL import Image
from desk_skin import build_desk_skin
from prop_sleeves import offer_map, pen_matrix, write_grip_ownership
from desk_motion import DeskArms
from articulated_wave import GreetingRig
from generated_motion import AUTHORED
from wardrobe_motion import Wardrobe, PEN_HAND, polygon as scaled_polygon, over, cut, shifted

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
wardrobe = Wardrobe(neutral)
height, width = neutral.shape[:2]
y, x = np.indices((height, width), dtype=np.float32)


def field(cx, cy, rx, ry):
    return np.exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)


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


def soften_ink(image, name):
    # Reduce the width of the dark stroke from the alternate drawings without
    # blurring the lighter folds or the silhouette alpha.
    result = image.copy()
    rgb = image[:, :, :3].copy()
    rgb[image[:, :, 3] < 80] = (250, 240, 233)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    ridge = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    lighter = cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    correction = np.minimum(ridge.astype(float) * .43, (lighter - gray) * .52 + ridge * .08)
    # Keep the contact outlines of hands, pencil, pages, mouse and keys.
    protect = np.zeros_like(gray)
    if name == "wave":
        protect[:786] = 255
    elif name == "read":
        protect = polygon([(427,856),(837,856),(839,946),(874,975),(878,1105),
                           (811,1112),(769,1134),(513,1133),(422,1109),(401,1039)])
    elif name == "write":
        protect = polygon([(434,880),(471,886),(555,978),(565,1012),(790,980),
                           (828,1048),(850,1153),(793,1212),(687,1226),(443,1226),
                           (417,1104),(391,1077),(410,1000)])
    else:
        protect = polygon([(98,1100),(245,1082),(306,1159),(649,1160),(686,1110),
                           (815,1073),(874,1118),(935,1193),(949,1253),(80,1253)])
    correction *= 1 - cv2.GaussianBlur(protect, (0, 0), 3).astype(np.float32) / 255
    result[:, :, :3] = np.clip(rgb + correction[:, :, None], 0, 255).astype(np.uint8)
    return result


def keyboard_plane(desk):
    # Draw a single fixed key bed in perspective. Columns and rows are straight,
    # and the same texture is visible through the gaps between the fingers.
    from PIL import ImageDraw
    scale = 4
    x0, y0, w, h = 338, 1166, 596, 63
    board = Image.new("RGBA", (w * scale, h * scale))
    draw = ImageDraw.Draw(board)

    def project(col, row):
        left = 381 - 30 * row
        span = 503 + 67 * row
        return (round((left + col * span - x0) * scale),
                round((1172 + 48 * row - y0) * scale))

    def quad(l, t, r, b, color):
        draw.polygon([project(l, t), project(r, t), project(r, b), project(l, b)], fill=color)

    quad(-.005, -.06, 1.008, 1.07, "#cab5aa")
    quad(0, -.015, 1, 1.03, "#ddcbc1")
    layouts = [[1] * 13, [1.38] + [1] * 10 + [1.62], [1.65] + [1] * 9 + [2.35],
               [1.15, 1.1, 1.15, 5.7, 1.1, 1.1, 1.1, 1.6]]
    for row, widths in enumerate(layouts):
        col = 0
        for units in widths:
            l, r = col / sum(widths) + .002, (col + units) / sum(widths) - .003
            t, b = row / 4 + .010, (row + 1) / 4 - .014
            quad(l, t, r, b, "#bba69b")
            quad(l + .0011, t + .008, r - .0011, b - .042, "#f4e8df")
            quad(l + .004, t + .012, r - .004, t + .024, "#f9f1e9")
            col += units

    board = board.resize((w, h), Image.Resampling.LANCZOS)
    # The original hand and cuff sit over the key bed. Follow their actual
    # contact contour; keep the narrow spaces between the fingertips open.
    hand = polygon([(648, 1110), (911, 1103), (938, 1185), (926, 1203),
                    (911, 1192), (896, 1175), (865, 1172), (852, 1170),
                    (835, 1170), (820, 1166), (812, 1164), (790, 1172),
                    (779, 1183), (769, 1190), (759, 1192), (754, 1189),
                    (755, 1183), (764, 1165), (768, 1154), (751, 1168),
                    (742, 1185), (732, 1193), (724, 1194), (718, 1191),
                    (718, 1187), (725, 1165), (733, 1153), (718, 1166),
                    (707, 1183), (697, 1191), (690, 1191), (686, 1189),
                    (687, 1181), (695, 1159), (687, 1170), (678, 1183),
                    (670, 1187), (663, 1185), (662, 1180), (667, 1165)])
    # Fit the matte to the painted contact line using hard foreground and
    # background seeds on either side, as for the waving palm.
    sl = np.s_[1120:1210, 637:940]
    rough = hand[sl]
    kernel = np.ones((13, 13), np.uint8)
    labels = np.full(rough.shape, cv2.GC_BGD, np.uint8)
    labels[cv2.dilate(rough, kernel) > 0] = cv2.GC_PR_BGD
    labels[rough > 0] = cv2.GC_PR_FGD
    labels[cv2.erode(rough, kernel) > 0] = cv2.GC_FGD
    cv2.setRNGSeed(37)
    cv2.grabCut(desk[sl][:, :, :3].copy(), labels, None, np.zeros((1,65)), np.zeros((1,65)), 3, cv2.GC_INIT_WITH_MASK)
    hand[sl] = cv2.GaussianBlur((labels % 2 * 255).astype(np.uint8), (3, 3), .6)
    # Keep the unoccluded keys for repainting the small area under a lifted fingertip.
    keybed = Image.fromarray(desk)
    keybed.alpha_composite(board, (x0, y0))
    opacity = np.array(board.getchannel("A")).astype(float)
    board.putalpha(Image.fromarray(np.rint(opacity * (1 - hand[y0:y0+h, x0:x0+w] / 255)).astype(np.uint8)))
    fixed = Image.fromarray(desk)
    fixed.alpha_composite(board, (x0, y0))
    return np.array(fixed), np.array(keybed), hand


greet, write, book, desk = [read(src / (name + ".png")) for name in ("wave", "write", "read", "desk")]
area = upper_body_area()
greet, write, book, desk = [soften_ink(im, name) for im, name in
                          zip((greet, write, book, desk), ("wave", "write", "read", "desk"))]
desk, keybed, keyboard_hand = keyboard_plane(desk)
envelope = read(src / "present.png")
poses = {"neutral": neutral, "read": book, "present0": envelope}

pen_mask = scaled_polygon((height,width), PEN_HAND, width/350)
ink = cut(write,pen_mask)
pen_plate = write.copy()
pen_plate[:,:,:3] = cv2.inpaint(write[:,:,:3].copy(),pen_mask,3,cv2.INPAINT_TELEA)
for i in range(3):
    # A short stroke sits on the left page; tabletop, notebook and resting
    # hand stay locked to the same texel in every writing frame.
    if i == 1:
        poses["write1"] = write
    else:
        stroke = shifted(ink,pen_matrix(i))
        poses[f"write{i}"] = over(pen_plate,stroke)

desk_rig = DeskArms(neutral,desk,keybed,src)

# During the handoff the letter comes a little closer. Move the hands
# with its edges, feathering the displacement out through the sleeves.
for i in (1, 2):
    poses[f"present{i}"] = cv2.remap(envelope,*offer_map(x,y,i),cv2.INTER_LINEAR)

# Common opaque torso prevents gaps at the neck. Hair above and outside the
# wardrobe belongs solely to the neutral texture, including during a wave.
common = np.minimum.reduce([im[:, :, 3] for im in (*poses.values(), greet)])
common = cv2.erode(common, np.ones((7, 7), np.uint8)).astype(np.float32) / 255
core = neutral.copy()
core[:, :, 3] = np.rint(core[:, :, 3] * (1 - area + area * common))
# The seated sleeves can leave an area that is occupied in both endpoint
# drawings. Use the PSD's cardigan-free backing behind their moving paint.
backing = read(src.parent / "garment" / "under.png")
cloth = (np.maximum(*wardrobe.old).astype(np.float32) / 255 * area)[:, :, None]
core = np.rint(core * (1 - cloth) + backing * cloth).astype(np.uint8)
save(args.output / "body-core.png", core)
# Moving material is local to the hand, sleeve and prop. Working poses share
# the same neckline, body seam and front locks at all times.
for name, full in poses.items():
    family = name.rstrip("0123456789")
    if name == "neutral":
        full = neutral
    else:
        full = wardrobe.pose(family, full)
    piece = full.copy()
    piece[:,:,3] = np.rint(piece[:,:,3]*area)
    save(target / f"{name}.png",piece)

rest = read(target / "neutral.png")
lift_names = []
ownership = args.output / "ownership"
ownership.mkdir(exist_ok=True)
greeting = GreetingRig(rest)
for name, image in greeting.cels():
    greeting.save_ownership(ownership,name)
    save(target/f"{name}.png",image)
    lift_names.append(name)
for family, frame in (("read","read"),("write","write1"),("present","present0")):
    for name,image in wardrobe.transition(family,rest,read(target/f"{frame}.png")):
        save(target/f"{name}.png",image)
        lift_names.append(name)

# Every desk drawing shares the same base registration. Mask the complete
# lower body, where a swept elbow can extend outside the neutral upper-body mask.
desk_coverage = np.maximum(area,np.clip((y/desk_rig.scale-259)/6,0,1))
for name,image in desk_rig.cels():
    desk_rig.save_ownership(ownership,name)
    image[:,:,3]=np.rint(image[:,:,3].astype(np.float32)*desk_coverage)
    save(target/f"{name}.png",image)
    lift_names.append(name)

# Entries with generated in-betweens replace the procedural cels. Their hand
# coverage is unknown, so the layered sheets keep the whole patch in front.
if (AUTHORED / "cels.json").is_file():
    for name, (left, top) in json.loads((AUTHORED / "cels.json").read_text()).items():
        cel, patch = read(target / f"{name}.png"), read(AUTHORED / f"{name}.png")
        cel[top:top + patch.shape[0], left:left + patch.shape[1]] = patch
        save(target / f"{name}.png", cel)
        (ownership / f"{name}.png").unlink(missing_ok=True)

manifest = {"version": 1, "overlays": [{"name": name, "file": f"{name}.png"} for name in [*poses, *lift_names]]}
(target / "overlays.json").write_text(json.dumps(manifest, indent=2) + "\n")

build_desk_skin(rest, read(target / "type1.png"), keybed, keyboard_hand, args.output / "desk-skin.png")
write_grip_ownership(wardrobe, args.output / "ownership")
