"""Bend the two hanging sleeves into each working pose before the hands make contact."""

import cv2
import numpy as np

from greeting import over, premultiply, smooth, straight

# Traces follow actual ink in the 350-unit character painting. The sleeve
# ends underneath the hand so they overlap slightly around the wrist.
# fmt: off
REST = (
    [(82,281),(96,288),(112,297),(109,301),(102,309),(99,317),(100,322),
     (105,328),(111,331),(115,335),(123,337),(123,341),(118,349),(72,349),
     (73,338),(75,323),(77,310),(79,297)],
    [(270,279),(276,312),(278,333),(279,349),(229,349),(225,344),(226,336),
     (233,332),(242,328),(247,322),(247,314),(244,308),(237,299),(238,296),
     (249,291),(261,285)],
)
ARMS = {
    "desk": (
        [(82,257),(94,266),(108,273),(104,285),(96,296),(93,307),(88,315),
         (90,323),(84,333),(77,338),(30,339),(18,336),(14,332),(10,324),
         (13,316),(19,309),(28,301),(38,292),(51,283),(63,273)],
        [(267,258),(277,269),(287,282),(297,289),(304,297),(310,304),
         (311,319),(311,332),(307,338),(291,339),(259,340),(253,335),
         (246,327),(233,321),(230,312),(232,306),(239,301),(245,296),
         (242,282),(241,271)]),
    "read": (
        [(75,269),(89,276),(105,280),(114,283),(113,292),(114,300),
         (122,311),(133,314),(133,323),(129,335),(122,341),(115,347),
         (66,347),(61,342),(57,333),(56,323),(57,313),(61,304),(69,298)],
        [(273,267),(276,285),(279,297),(284,305),(286,315),(289,327),
         (286,337),(281,346),(231,347),(219,340),(215,332),(214,318),
         (224,311),(235,299),(239,289),(239,283),(250,278),(262,273)]),
    "write": (
        [(75,265),(87,270),(102,277),(108,285),(113,297),(122,309),
         (119,321),(116,330),(113,341),(106,349),(56,349),(49,343),
         (44,333),(42,321),(42,310),(43,301),(48,293),(58,285),(65,276)],
        [(271,267),(279,281),(287,292),(294,302),(297,314),(299,330),
         (299,339),(291,349),(229,349),(226,338),(226,322),(232,314),
         (241,306),(242,300),(240,286),(241,277)]),
    "present": (
        [(77,268),(90,269),(103,278),(110,284),(109,297),(111,311),
         (125,321),(132,322),(132,338),(128,348),(64,348),(60,343),
         (58,334),(57,326),(59,314),(63,307),(68,298),(72,284)],
        [(269,267),(277,281),(280,296),(285,306),(289,316),(289,328),
         (284,341),(280,347),(222,348),(215,339),(214,324),(224,320),
         (237,308),(237,293),(240,283),(247,274),(258,270)]),
}
GRIPS = {
    "read": [(124,246),(145,245),(176,255),(199,248),(224,245),(226,273),
             (232,276),(236,281),(237,295),(236,302),(235,308),(230,313),
             (223,316),(215,314),(211,311),(207,307),(177,316),(143,309),
             (136,308),(130,314),(123,313),(119,309),(116,304),(116,284),
             (118,279),(124,275)],
    "write": [(123,251),(129,251),(145,269),(151,274),(157,283),(159,292),
              (177,295),(200,287),(222,283),(224,287),(218,311),(226,310),
              (231,314),(234,321),(234,333),(228,341),(217,342),(136,342),
              (130,309),(125,309),(119,310),(114,306),(111,300),(112,289),
              (117,280),(126,273),(132,272)],
    "present": [(128,254),(218,254),(218,277),(226,278),(234,284),(238,290),
                (236,301),(235,309),(232,316),(225,321),(218,318),(212,314),
                (209,304),(209,300),(139,300),(138,310),(132,318),(127,321),
                (119,318),(114,313),(110,303),(108,293),(112,284),(119,280),(128,276)],
}
DESK_HANDS = (
    [(30,318),(36,312),(46,309),(54,308),(64,309),(72,313),(77,318),
     (80,325),(82,333),(79,337),(74,337),(71,333),(68,329),(66,336),
     (62,337),(59,334),(57,331),(58,337),(54,339),(50,336),(46,331),
     (47,337),(43,338),(38,332),(36,327),(35,333),(32,335),(29,332)],
    [(184,329),(185,323),(191,317),(198,312),(210,308),(220,304),
     (232,303),(241,305),(248,307),(254,313),(254,321),(250,325),
     (241,326),(232,326),(221,326),(215,332),(211,334),(206,332),
     (201,334),(197,334),(194,332),(189,333),(185,332)],
)
# fmt: on


def matte(image, outline, scale, radius):
    rough = np.zeros(image.shape[:2], np.uint8)
    cv2.fillPoly(rough, [np.rint(np.asarray(outline) * scale).astype(np.int32)], 255)
    # Keep the traced silhouette and refine its fringe against the painted ink.
    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (radius * 2 + 1, radius * 2 + 1)
    )
    seeds = np.full_like(rough, cv2.GC_BGD)
    seeds[cv2.dilate(rough, kernel) > 0] = cv2.GC_PR_BGD
    seeds[rough > 0] = cv2.GC_PR_FGD
    seeds[cv2.erode(rough, kernel) > 0] = cv2.GC_FGD
    ys, xs = np.nonzero(seeds)
    sl = np.s_[max(0, ys.min() - 3) : ys.max() + 4, max(0, xs.min() - 3) : xs.max() + 4]
    local = seeds[sl].copy()
    cv2.setRNGSeed(37)
    cv2.grabCut(
        image[sl][:, :, :3].copy(),
        local,
        None,
        np.zeros((1, 65)),
        np.zeros((1, 65)),
        2,
        cv2.GC_INIT_WITH_MASK,
    )
    rough[sl] = (local % 2) * 255
    return cv2.GaussianBlur(rough, (3, 3), 0.65).astype(np.float32) / 255


def pickup_frames(family, neutral, held, *, desk_art=None):
    height, width = neutral.shape[:2]
    scale = width / 350
    yy, xx = np.mgrid[:height, :width].astype(np.float32)
    x, y = xx / scale, yy / scale
    start, end = premultiply(neutral), premultiply(held)
    old = [matte(neutral, outline, scale, 6) for outline in REST]
    new = [matte(held, outline, scale, 13) for outline in ARMS[family]]
    is_desk = family == "desk"
    grip_outlines = DESK_HANDS if is_desk else [GRIPS[family]]
    grip = np.maximum.reduce(
        [matte(held, outline, scale, 9) for outline in grip_outlines]
    )
    fringe = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))
    target = np.maximum.reduce([*new, grip])
    target = cv2.GaussianBlur(cv2.dilate(target, fringe), (0, 0), 1.3)
    if is_desk:
        keybed, key_hand = desk_art

        def polygon(points):
            edge = np.zeros((height, width), np.uint8)
            cv2.fillPoly(
                edge, [np.rint(np.asarray(points) * scale).astype(np.int32)], 255
            )
            return cv2.GaussianBlur(edge, (3, 3), 0.65).astype(np.float32) / 255

        # An empty desktop is visible before the hands get there. Restore
        # the tabletop from an unobscured column of the original painting.
        table = (
            smooth((y - 338.15) / 0.65)
            * smooth((x - 12) / 0.7)
            * smooth((330.4 - x) / 0.75)
        )
        table = table.astype(np.float32)
        tabletop = np.repeat(
            held[:, round(318 * scale) : round(318 * scale) + 1], width, axis=1
        )
        board = premultiply(tabletop) * table[:, :, None]
        keyboard = polygon(
            [
                (95, 338),
                (103, 326.0),
                (244, 326.0),
                (251, 328),
                (259, 339),
                (259, 345.5),
                (257, 348),
                (97, 348),
                (95, 346),
            ]
        )
        board = over(premultiply(keybed) * keyboard[:, :, None], board)
        # Keep the mouse in the left palm as it is set on the desk. Only
        # the typing fingers need to uncover key faces underneath them.
        mouse = matte(
            held,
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
        desk_pixels = np.maximum(keyboard, table)
        fingers = np.maximum.reduce([grip, mouse, key_hand.astype(np.float32) / 255])
        target = np.maximum(target * (1 - desk_pixels), fingers)
        grip = fingers
    mask = np.maximum.reduce(old)
    erase = cv2.GaussianBlur(cv2.dilate(mask, np.ones((9, 9), np.uint8)), (0, 0), 1.3)
    fabric_x = np.where(
        x < 175, 321 + (xx - 327) * 0.24, 948 + (xx - 932) * 0.24
    ).astype(np.float32)
    fabric = cv2.remap(start, fabric_x, np.minimum(yy, 1233), cv2.INTER_LINEAR)
    # Uncover clean cloth rather than a second arm or a stationary prop.
    plate = start * (1 - erase[:, :, None]) + fabric * erase[:, :, None]
    # Broad, smooth fields carry the cloth at the elbow outwards without
    # changing topology at the tiny notches where the front hair overlaps it.
    elbow_y = smooth((y - 267) / 73)
    elbow_field = np.exp(-(((x - 86) / 33) ** 2)) - np.exp(-(((x - 264) / 33) ** 2))
    reach = {"desk": 25, "read": 11, "write": 18, "present": 10}[family]
    surface = end * target[:, :, None]
    travel = {"desk": 58, "read": 108, "write": 108, "present": 99}[family]
    # Where the held object crosses the body, all neighbouring vertices
    # travel together. On either side the upper arm bends from its shoulder.
    if is_desk:
        grip_y = np.interp(
            x[0],
            [0, 15, 31, 74, 90, 105, 175, 187, 223, 251, 265, 310, 350],
            [328, 322, 308, 308, 324, 324, 324, 315, 303, 303, 318, 335, 335],
        )
    else:
        grip_y = np.full(width, {"read": 243, "write": 249, "present": 251}[family])
        outer = np.maximum(smooth((110 - x[0]) / 38), smooth((x[0] - 238) / 33))
        grip_y = grip_y + (322 - grip_y) * outer
    pin = np.minimum(grip_y - 14, np.where((x[0] > 114) & (x[0] < 237), 218, 262))
    source_rows = np.arange(height, dtype=np.float32) / scale
    fold = smooth((y - pin) / (grip_y - pin))
    count = 20 if is_desk else 14
    if is_desk:
        # In the bottom half the hanging sleeves are narrow. Align their
        # outside and inside edges before unpacking the folded forearms.
        rest_edges = np.array([0, 74, 116, 175, 233, 277, 350])
        desk_edges = np.array([0, 16, 90, 175, 217, 309, 350])
        elbow_span = smooth((y - 264) / 56)
    for cell in range(1, count + 1):
        t = cell / (count + 1)
        spread = smooth(t / 0.70)
        lift = smooth((t - 0.14) / 0.80)
        hover = 0
        if is_desk:
            lift = smooth((t - 0.12) / 0.58)
            wrist = np.maximum(
                np.exp(-(((x[0] - 57) / 34) ** 4)), np.exp(-(((x[0] - 216) / 42) ** 4))
            )
            hover = (
                -9 * wrist * smooth((t - 0.43) / 0.23) * (1 - smooth((t - 0.76) / 0.21))
            )
        dy = (1 - lift) * travel + hover
        projected = y + dy * fold
        sy = np.empty_like(yy)
        for col in range(width):
            sy[:, col] = np.interp(source_rows, projected[:, col], source_rows) * scale
        # From the first frame the hanging sleeve, including its outer ink
        # line, moves in one piece. The sleeve opens before the grip arrives.
        shift = reach * spread * elbow_y * (1 - smooth((t - 0.40) / 0.34))
        rest_x = xx + scale * shift * elbow_field
        base = cv2.remap(start, rest_x.astype(np.float32), yy, cv2.INTER_LINEAR)
        under = cv2.remap(plate, rest_x.astype(np.float32), yy, cv2.INTER_LINEAR)
        end_x = xx - scale * reach * (1 - spread) * elbow_y * elbow_field
        if is_desk:
            # From their hanging columns, the wrists swing out over the
            # mouse and keys. The elbows open before the fingertips land.
            open_arm = smooth((t - 0.14) / 0.43)
            moving_edges = rest_edges + (desk_edges - rest_edges) * open_arm
            edge_map = np.interp(x[0], moving_edges, desk_edges) - x[0]
            end_x = xx + scale * edge_map * elbow_span
            inward = 18 * np.exp(-(((x - 65) / 50) ** 4)) + 18 * np.exp(
                -(((x - 229) / 53) ** 4)
            )
            end_x -= (
                scale
                * inward
                * smooth((y - 275) / 43)
                * (1 - smooth((t - 0.32) / 0.43))
                * open_arm
            )
        active = cv2.remap(surface, end_x.astype(np.float32), sy, cv2.INTER_LINEAR)
        # Turn the sleeve over where the folded drawing comes forward.
        # Keep the free arm fully painted as the old ink recedes.
        turn = smooth((t - 0.18) / 0.48)
        if is_desk:
            # Finish turning the sleeves before the first fingertip crosses
            # the crop. The visible wrist now has a fully opaque cuff.
            turn = smooth((t - 0.10) / 0.27)
        reveal = smooth((turn - 0.25 * (y - 260) / 89) / 0.75)[:, :, None]
        frame = base * (1 - reveal) + under * reveal
        # Bring the background into exact registration only once the moving
        # painting has reached its destination.
        settled = smooth((t - 0.84) / 0.16)
        if is_desk:
            board_y = scale * 32 * (1 - smooth((t - 0.36) / 0.32))
            desk = cv2.warpAffine(
                board, np.float32([[1, 0, 0], [0, 1, board_y]]), (width, height)
            )
            frame = over(desk, frame)
        moving_grip = cv2.remap(grip, end_x.astype(np.float32), sy, cv2.INTER_LINEAR)
        frame = over(active * np.maximum(reveal, moving_grip[:, :, None]), frame)
        entry = smooth(t / 0.13)
        frame = (start * (1 - entry) + frame * entry) * (1 - settled) + end * settled
        yield f"{family}In{cell:02d}", straight(frame)
