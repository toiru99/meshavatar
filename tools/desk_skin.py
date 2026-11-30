"""Export material for the interactive desk rig. All panels share source UV coordinates."""

import numpy as np
import cv2
from PIL import Image
from tool_poses import ARMS, DESK_HANDS, REST, matte
from greeting import premultiply, over, straight, smooth


def sleeve_material(rgba, opacity):
    # Store ink across the edge and the signed distance to the silhouette in
    # alpha. Interpolating distances keeps the in-between sleeve opaque.
    inside = (opacity * rgba[:, :, 3] >= 116).astype(np.uint8)
    dist_in = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
    dist_out, nearest = cv2.distanceTransformWithLabels(
        1 - inside, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    fill = rgba[:, :, :3][inside > 0][nearest - 1]
    out = rgba.copy()
    out[:, :, :3] = np.where(inside[:, :, None] > 0, rgba[:, :, :3], fill)
    out[:, :, 3] = np.clip(128 + (dist_in - dist_out) * 3, 3, 253).astype(np.uint8)
    return out


def build_desk_skin(neutral, contact, keybed, key_hand, output):
    h, w = neutral.shape[:2]
    scale = w / 350
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    x, y = xx / scale, yy / scale
    old = np.maximum.reduce([matte(neutral, p, scale, 6) for p in REST])
    sleeves = np.maximum.reduce([matte(contact, p, scale, 13) for p in ARMS["desk"]])
    left = matte(contact, DESK_HANDS[0], scale, 8)
    mouse = matte(
        contact,
        [
            (39, 334),
            (42, 327),
            (49, 322),
            (62, 319),
            (69, 320),
            (78, 325),
            (82, 332),
            (83, 340),
            (82, 345),
            (76, 347),
            (64, 348),
            (50, 348),
            (44, 346),
            (40, 344),
        ],
        scale,
        5,
    )
    right = matte(
        contact,
        [
            (185, 330),
            (188, 324),
            (193, 318),
            (199, 315),
            (206, 311.5),
            (212, 310.7),
            (218, 311),
            (221, 309),
            (225, 309),
            (230, 310.5),
            (234, 309.5),
            (237, 310),
            (240, 308),
            (248, 308),
            (254, 314),
            (254, 322),
            (249, 327),
            (240, 328),
            (233, 327),
            (223, 326),
            (217, 329),
            (213, 333),
            (208, 332),
            (203, 334),
            (198, 334),
            (195, 332),
            (190, 333),
            (185, 332),
        ],
        scale,
        4,
    )
    fingertips = smooth((y - 325) / 2) * smooth((x - 177) / 5)
    right = right * (1 - fingertips) + key_hand / np.float32(255) * fingertips
    hand = np.maximum.reduce([left, mouse, right])
    table = (
        smooth((y - 338.15) / 0.65)
        * smooth((x - 12) / 0.7)
        * smooth((330.4 - x) / 0.75)
    ).astype(np.float32)
    keys = np.zeros((h, w), np.uint8)
    outline = [
        (95, 338),
        (103, 326),
        (244, 326),
        (251, 328),
        (259, 339),
        (259, 345.5),
        (257, 348),
        (97, 348),
        (95, 346),
    ]
    cv2.fillPoly(keys, [np.rint(np.array(outline) * scale).astype(np.int32)], 255)
    keys = cv2.GaussianBlur(keys, (3, 3), 0.65) / np.float32(255)
    board = (
        premultiply(
            np.repeat(
                contact[:, round(318 * scale) : round(318 * scale) + 1], w, axis=1
            )
        )
        * table[:, :, None]
    )
    board = over(premultiply(keybed) * keys[:, :, None], board)
    # Seal the cuff/hand seam. Keep the real finger gaps clear above the keys.
    active = cv2.dilate(np.maximum(sleeves, hand), np.ones((9, 9), np.uint8))
    active = cv2.GaussianBlur(active, (3, 3), 0.7)
    active = np.maximum(active * (1 - np.maximum(table, keys)), hand)
    rest = premultiply(neutral)
    sample_x = np.where(
        x < 175, 321 + (xx - 327) * 0.24, 948 + (xx - 932) * 0.24
    ).astype(np.float32)
    cloth = cv2.remap(rest, sample_x, np.minimum(yy, 1233), cv2.INTER_LINEAR)
    # Underpaint only where the original sleeves are vacated. The original
    # hair lock follows its silhouette along the inside edge of each arm.
    plate = cloth * cv2.dilate(old, np.ones((7, 7), np.uint8))[:, :, None]
    # Cloth under the front lock and cape is continued from the clean
    # interior of the hanging sleeve. Their dark ink stays on its own layer.
    seam = np.maximum(
        smooth((x - 94) / 7) * (x < 150), smooth((258 - x) / 8) * (x > 200)
    )
    seam = np.maximum(seam, smooth((295 - y) / 11)) * (old > 0.001)
    cloth_img = straight(cloth)
    material = neutral.copy()
    material[:, :, :3] = (
        neutral[:, :, :3] * (1 - seam[:, :, None])
        + cloth_img[:, :, :3] * seam[:, :, None]
    )
    hanging = sleeve_material(material, old)
    hanging[1234:] = hanging[1233]
    # The cape and the two loose locks cross in front of the shoulder. Keep
    # their ink on the portrait while the elbow uncovers the shirt beneath.
    cape_edge = np.interp(
        x[0],
        [0, 64, 70, 78, 90, 103, 111, 121, 137, 211, 231, 240, 249, 264, 278, 283, 350],
        [
            246,
            251,
            269,
            275,
            282,
            289,
            294,
            297,
            274,
            274,
            297,
            292,
            289,
            282,
            269,
            251,
            246,
        ],
    )
    cape = smooth((cape_edge - y) / 1.4) * smooth((y - 249) / 5)
    # Preserve the centre of the blouse and its complete loose locks. The
    # outside contour follows the furthest strand at each height. The folded
    # forearms are drawn in front of this panel as their wrists approach.
    rows = [245, 260, 273, 282, 292, 302, 312, 320, 329, 336, 341, 349]
    left = np.interp(
        y[:, 0], rows, [94, 100, 110, 117, 116, 109, 100, 98, 101, 109, 119, 118]
    )[:, None]
    right = np.interp(
        y[:, 0], rows, [251, 239, 234, 232, 238, 247, 254, 257, 254, 248, 229, 230]
    )[:, None]
    centre = (
        smooth((x - left + 1) / 2) * smooth((right - x + 1) / 2) * smooth((y - 253) / 9)
    )
    front = rest * np.maximum(cape, centre)[:, :, None]
    panels = (
        straight(plate),
        hanging,
        sleeve_material(contact, active),
        straight(board),
        straight(front),
    )
    top = int(h * 0.70)
    atlas = np.concatenate([panel[top:] for panel in panels])
    Image.fromarray(atlas).save(output)
