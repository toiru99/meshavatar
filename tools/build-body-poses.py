"""Build whole poses while keeping exposed hair on the shared portrait."""
from pathlib import Path
import argparse
import json

import cv2
import numpy as np
from PIL import Image
from greeting import greeting_frames
from tool_poses import pickup_frames
from desk_skin import build_desk_skin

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


def changed_clothing(name):
    # Leave the collar, ribbon, centre placket and the resting arm exactly as
    # painted on the common portrait. Each boundary surrounds a complete gesture.
    lower = [(1253, 1253), (0, 1253)]
    if name == "wave":
        contour = [(0, 715), (435, 715), (460, 850), (430, 932), (409, 1070),
                   (435, 1161), (433, 1253), (0, 1253)]
    elif name in ("read", "present"):
        contour = [(0, 965), (320, 963), (409, 968), (438, 944), (440, 862),
                   (812, 862), (823, 939), (864, 967), (1253, 963)] + lower
    elif name == "write":
        contour = [(0, 1001), (305, 964), (416, 942), (438, 875), (466, 882),
                   (516, 970), (540, 1020), (790, 986), (817, 1016),
                   (887, 1032), (966, 966), (1253, 975)] + lower
    else:
        contour = [(0, 929), (294, 920), (368, 959), (402, 1097), (456, 1154),
                   (654, 1154), (691, 1101), (865, 1076), (915, 989),
                   (963, 937), (1253, 932)] + lower
    return cv2.GaussianBlur(polygon(contour), (0, 0), 5).astype(np.float32) / 255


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


def typing_frames(rest, keybed, hand):
    # The index and middle fingers curl along their own painted axes. Work in
    # a contact patch. The join is outside the displacement field on all sides.
    sl = np.s_[1112:1211, 640:803]
    px, py = x[sl], y[sl]
    alpha = hand[sl].astype(np.float32) / 255
    finger = rest[sl].astype(np.float32)
    finger[:, :, 3] *= alpha
    finger[:, :, :3] *= finger[:, :, 3:4] / 255
    under = keybed[sl].copy()
    # At the rear lip there is a narrow band above the rigid keys. Restore
    # just the few pixels a moving fingertip can uncover in that band.
    edge = (hand[sl] - cv2.erode(hand[sl], np.ones((15, 15), np.uint8))) > 0
    exposed = (edge & (py >= 1148) & (py < 1173)).astype(np.uint8)
    under[:, :, :3] = cv2.inpaint(under[:, :, :3].copy(), exposed, 3, cv2.INPAINT_TELEA)
    under = under.astype(np.float32)
    for tip_x, names in ((691, (0, 3, 4)), (725, (2, 5, 6))):
        axis_x = tip_x + (1188 - py) * .5
        bend = np.exp(-((px - axis_x) / 15)**2) * np.clip((py - 1132) / 55, 0, 1)
        for level, name in enumerate(names, 1):
            # Poses progress from contact to lift. Reversing them lands on
            # the original painted key. Wrist and inactive fingertips stay put.
            lift = bend * level * 3.4
            moving = cv2.remap(finger, px - px[0, 0] - .22*lift,
                               py - py[0, 0] + lift, cv2.INTER_LINEAR)
            fg = moving[:, :, 3:4] / 255
            rgb = moving[:, :, :3] + under[:, :, :3] * (1 - fg)
            # Outside the swept strip retain the exact original antialiasing.
            zone = np.clip(bend * 8, 0, 1) * np.clip((1205 - py) / 8, 0, 1)
            out = rest.copy()
            out[sl][:, :, :3] = np.rint(rest[sl][:, :, :3] * (1-zone[:, :, None]) +
                                         rgb * zone[:, :, None]).clip(0, 255).astype(np.uint8)
            yield f"type{name}", out


greet, write, book, desk = [read(src / (name + ".png")) for name in ("wave", "write", "read", "desk")]
area = upper_body_area()
hand = waving_hand(greet)
greet, write, book, desk = [soften_ink(im, name) for im, name in
                          zip((greet, write, book, desk), ("wave", "write", "read", "desk"))]
desk, keybed, keyboard_hand = keyboard_plane(desk)
work_areas = {name: changed_clothing(name) * area for name in ("wave", "read", "write", "desk")}
envelope = read(src / "present.png")
work_areas["present"] = changed_clothing("present") * area
poses = {"neutral": neutral, "read": book, "present0": envelope}

# Rotate the painted palm around the wrist crease. The lower edge stays
# inside the cuff, while the palm and all five fingers move together.
hands = {}
for half_step in range(9):
    whole = half_step // 2
    name = f"wave{whole}" + ("half" if half_step % 2 else "")
    wrist_weight = np.clip((802 - y) / 32, 0, 1)
    wrist_weight = wrist_weight ** 2 * (3 - 2 * wrist_weight)
    angle = np.float32(np.deg2rad((half_step - 4) * 1.8)) * wrist_weight
    px, py = x - 378, y - 788
    source_x = 378 + np.cos(angle) * px + np.sin(angle) * py
    source_y = 788 - np.sin(angle) * px + np.cos(angle) * py
    hands[name] = cv2.remap(hand, source_x, source_y, cv2.INTER_LINEAR)
poses["wave2"] = greet

for i in range(3):
    pen = (i - 1) * field(498, 1026, 113, 100)
    mouse = (i - 1) * field(200, 1132, 47, 24) * np.clip((1152 - y) / 12, 0, 1)
    poses[f"write{i}"] = deform(write, pen * 10, pen * 3)
    if i != 1:
        poses[f"mouse{i}"] = deform(desk, mouse * 1.5, mouse * 5)

poses["type1"] = desk
poses.update(typing_frames(desk, keybed, keyboard_hand))

# During the handoff the letter comes a little closer. Move the hands
# with its edges, feathering the displacement out through the sleeves.
offer = np.clip((y - 870) / 80, 0, 1) * np.exp(-((x - 624) / 410) ** 6)
for i in (1, 2):
    poses[f"present{i}"] = deform(envelope, (x - 624) * .025 * i * offer,
                                  ((y - 1070) * .022 - 9) * i * offer)

# Drag moves the mouse and gripping hand as a unit. Pin the key bed and
# the tabletop edge; the sleeve absorbs the motion near the wrist.
drag = np.clip((333 - x) / 33, 0, 1) * np.clip((x - 74) / 42, 0, 1)
drag *= np.clip((y - 1050) / 100, 0, 1) * np.clip((1251 - y) / 10, 0, 1)
for i in (1, 2, 3):
    poses[f"drag{i}"] = deform(desk, 8 * i * drag, 0 * drag)

# Common opaque torso prevents gaps at the neck. Hair above and outside the
# wardrobe belongs solely to the neutral texture, including during a wave.
common = np.minimum.reduce([im[:, :, 3] for im in poses.values()])
common = cv2.erode(common, np.ones((7, 7), np.uint8)).astype(np.float32) / 255
core = neutral.copy()
core[:, :, 3] = np.rint(core[:, :, 3] * (1 - area + area * common))
save(args.output / "body-core.png", core)
for name, full in poses.items():
    if name != "neutral":
        family = name.rstrip("0123456789")
        patch = work_areas["desk" if family in ("mouse", "type", "drag") else family]
        # Blend in premultiplied space so translucent boundaries retain their
        # original colour. Unchanged cloth uses the neutral portrait verbatim.
        amount = patch[:, :, None]
        blend_alpha = neutral[:, :, 3:4] * (1 - amount) + full[:, :, 3:4] * amount
        color = (neutral[:, :, :3] * (neutral[:, :, 3:4] * (1 - amount)) +
                 full[:, :, :3] * (full[:, :, 3:4] * amount)) / np.maximum(blend_alpha, .0001)
        full = np.concatenate((np.rint(color), np.rint(blend_alpha)), axis=2).astype(np.uint8)
    piece = full.copy()
    piece[:, :, 3] = np.rint(piece[:, :, 3] * area)
    if name in hands:
        combined = Image.fromarray(piece)
        combined.alpha_composite(Image.fromarray(hands[name]))
        piece = np.array(combined)
    if name != "wave2":
        save(target / f"{name}.png", piece)

# Every greeting frame replaces the neutral garment, including the resting arm.
rest = read(target / "neutral.png")
lift_names = []
for name, frame in greeting_frames(greet, hands, rest):
    save(target / f"{name}.png", frame)
    if name not in poses:
        lift_names.append(name)

for family, frame in (("read", "read"), ("write", "write1"), ("present", "present0"), ("desk", "type1")):
    for name, image in pickup_frames(family, rest, read(target / f"{frame}.png"),
                                     desk_art=(keybed, keyboard_hand) if family == "desk" else None):
        save(target / f"{name}.png", image)
        lift_names.append(name)

manifest = {"version": 1, "overlays": [{"name": name, "file": f"{name}.png"} for name in [*poses, *lift_names]]}
(target / "overlays.json").write_text(json.dumps(manifest, indent=2) + "\n")

build_desk_skin(rest, read(target / "type1.png"), keybed, keyboard_hand, args.output / "desk-skin.png")
