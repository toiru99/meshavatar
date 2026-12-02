"""Bend the neutral sleeve from its shoulder and elbow to the open waving hand."""
import cv2
import numpy as np

LIFT_STEPS = 22


def sleeve_matte(paint):
    # Follow the outline from the palm-side cuff around the elbow and back
    # along the sleeve to the other side of the cuff (local crop coordinates).
    outline = [(230,50),(242,46),(263,49),(272,69),(295,79),(317,95),(326,77),
               (341,72),(350,82),(344,95),(311,124),(301,162),(311,188),
               (321,216),(323,236),(318,261),(302,283),(282,302),(281,347),
               (278,379),(265,405),(239,440),(216,465),(197,472),(171,476),
               (146,475),(120,469),(99,456),(82,436),(69,413),(57,399),
               (52,381),(52,363),(55,347),(55,322),(66,295),(84,274),
               (110,251),(128,226),(140,190),(150,156),(167,137),(187,128),
               (213,123),(230,100),(233,89)]
    rough = np.zeros(paint.shape[:2], np.uint8)
    points = np.asarray(outline, np.int32) + [90, 715]
    cv2.fillPoly(rough, [points.astype(np.int32)], 255)
    sl = np.s_[740:1210, 130:457]
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    local = rough[sl]
    seeds = np.full(local.shape, cv2.GC_BGD, np.uint8)
    seeds[cv2.dilate(local, kernel) > 0] = cv2.GC_PR_BGD
    seeds[local > 0] = cv2.GC_PR_FGD
    seeds[cv2.erode(local, kernel) > 0] = cv2.GC_FGD
    cv2.setRNGSeed(89)
    cv2.grabCut(paint[sl][:, :, :3].copy(), seeds, None, np.zeros((1,65)),
                np.zeros((1,65)), 3, cv2.GC_INIT_WITH_MASK)
    rough[sl] = cv2.GaussianBlur((seeds % 2 * 255).astype(np.uint8), (3, 3), .6)
    return rough


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def premultiply(img):
    out = img.astype(np.float32)
    out[:, :, :3] *= out[:, :, 3:4] / 255
    return out


def over(front, back):
    return front + back * (1 - front[:, :, 3:4] / 255)


def straight(paint):
    result = paint.copy()
    result[:, :, :3] *= 255 / np.maximum(result[:, :, 3:4], 0.001)
    return np.rint(result).clip(0, 255).astype(np.uint8)


def greeting_frames(paint, palms, rest):
    # Material coordinates follow the sleeve as it hangs in the neutral art.
    # Continue that drawing below the crop to the cuff and hand. Both bones
    # sample this same material, including the overlap around their shared elbow.
    h, w = rest.shape[:2]
    rest_y = 1148
    rest_x = 327
    x0, x1, y0, y1 = 105, 555, 915, 1820
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    s = yy - rest_y
    # Edges of the existing sleeve under the cape and in front of the blouse.
    # The lock beside the inside edge stays attached to the portrait.
    # fmt: off
    outline = [
        (289, 1009), (299, 1015), (299, 1018), (336, 1032), (337, 1035),
        (368, 1045), (369, 1052), (386, 1060), (404, 1065), (398, 1075),
        (385, 1088), (372, 1102), (364, 1115), (358, 1131), (356, 1145),
        (359, 1159), (369, 1170), (381, 1178), (394, 1182), (403, 1194),
        (415, 1202), (426, 1207), (418, 1202), (412, 1195), (424, 1203),
        (434, 1207), (444, 1201), (442, 1213), (436, 1227), (426, 1242),
        (426, 1255), (261, 1255), (261, 1241), (263, 1217), (266, 1187),
        (269, 1159), (273, 1131), (278, 1101), (283, 1073), (288, 1048),
        (294, 1025), (298, 1015),
    ]
    # fmt: on
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [np.asarray(outline, np.int32)], 255)
    mask = cv2.GaussianBlur(mask, (3, 3), 0.65)
    masked = rest.copy()
    masked[:, :, 3] = np.minimum(mask, rest[:, :, 3])
    neutral = premultiply(rest)
    sleeve = premultiply(masked)
    # Continue the neutral colours into the footprint the sleeve vacates.
    # Solve on a small grid so the plate has a quiet cloth shadow; all of
    # the original locks outside this footprint keep their painted contour.
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    raised_mask = sleeve_matte(paint)
    fill = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    rgb = rest[:, :, :3].copy()
    # Extend the cloth past the portrait's bottom ink line during filling.
    rgb[1234:] = rgb[1233]
    sl = np.s_[930:, 205:465]
    small = cv2.resize(rgb[sl], None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    holes = cv2.resize(fill[sl], (small.shape[1], small.shape[0])) > 0
    plate_rgb = cv2.inpaint(small, holes.astype(np.uint8), 4, cv2.INPAINT_TELEA).astype(np.float32)
    for _ in range(180):
        plate_rgb[holes] = cv2.blur(plate_rgb, (3, 3))[holes]
    clean = rest.copy()
    clean[sl][:, :, :3] = cv2.resize(
        plate_rgb, (rgb[sl].shape[1], rgb[sl].shape[0]), interpolation=cv2.INTER_CUBIC
    ).clip(0, 255)
    # Keep both edges of the hair lock at the inner elbow. Only the old
    # fabric is replaced, with folds sampled from within the same blouse.
    fabric = cv2.remap(rgb, 321 + (gx - rest_x) * 0.24, np.minimum(gy, 1233), cv2.INTER_LINEAR)
    clean[sl][:, :, :3] = 0.70 * fabric[sl] + 0.30 * clean[sl][:, :, :3]
    erase = mask.astype(np.float32)[:, :, None] / 255
    plate = neutral * (1 - erase) + premultiply(clean) * erase

    # The reference ends in a drawn horizontal crop line. Continue the clean
    # fabric above it into the offscreen cuff rather than folding that line.
    rest_material = cv2.remap(sleeve, xx, np.minimum(yy, 1233), cv2.INTER_LINEAR)
    raised_elbow = np.array([262, 1111], np.float32)
    axis = np.array([116, -305], np.float32)
    axis /= np.linalg.norm(axis)
    cross = np.array([axis[1], -axis[0]])
    width = xx - rest_x
    ax = raised_elbow[0] + s * axis[0] + width * cross[0]
    ay = raised_elbow[1] + s * axis[1] + width * cross[1]
    front = paint.copy()
    front[:, :, 3] = np.minimum(paint[:, :, 3], raised_mask)

    def posed_material(palm):
        arm = over(premultiply(palm), premultiply(front))
        return cv2.remap(arm, ax, ay, cv2.INTER_LINEAR)

    neutral_arm = posed_material(palms["wave2"])

    def bounds(material):
        ink = material[:, :, 3] > 96
        left = ink.argmax(axis=1).astype(np.float32)[:, None]
        right = (ink.shape[1] - 1 - ink[:, ::-1].argmax(axis=1)).astype(np.float32)[:, None]
        return left, right

    left0, right0 = bounds(rest_material)

    def pose(t, lifted):
        # The shoulder stays in place. The elbow advances a short distance in
        # front of the torso; the wrist follows a foreshortened arc around it.
        # Draw the elbow slightly inwards as it comes forward so the open
        # fingers clear the side of the portrait before the palm turns up.
        tuck = 85 * np.sin(np.pi * t) ** 2
        elbow = np.array([rest_x - 32 * t + tuck, rest_y - 37 * t], np.float32)
        ux = gx - x0 - (elbow[0] - rest_x) * smooth((gy - 1002) / (elbow[1] - 1002))
        uy = gy - y0 - (elbow[1] - rest_y) * smooth((gy - 1002) / (elbow[1] - 1002))
        cap = 65 - 45 * smooth(t / 0.48)
        dist = ((xx - rest_x) / 94) ** 2 + (np.maximum(s, 0) / cap) ** 2
        upper = rest_material * (1 - smooth((dist - 0.94) / 0.06) * smooth(s / 12))[:, :, None]
        top = cv2.remap(upper, ux, uy, cv2.INTER_LINEAR)
        # The bend is mainly towards the viewer: the wrist enters beside its
        # own sleeve. Only a fraction of the out-of-plane arc travels sideways.
        # Rotate at a controlled angular rate even while the forearm points
        # towards the viewer. Normalising a projected vector here used to
        # spin the open palm almost a quarter turn in two drawings.
        turn = (np.arctan2(axis[0], axis[1]) - 2 * np.pi) * t
        forward = np.array([np.sin(turn), np.cos(turn)])
        foreshorten = np.sin(np.pi * t) ** 2
        depth = 1 - 0.51 * foreshorten
        across = np.array([forward[1], -forward[0]])
        dx, dy = gx - elbow[0], gy - elbow[1]
        src_x = rest_x + dx * across[0] + dy * across[1] - x0
        # The hand opens towards the viewer while the forearm foreshortens.
        # Integrate its scale outwards from the cuff so the wrist stays joined.
        along = dx * forward[0] + dy * forward[1]
        wrist = 305
        hand_scale = 1 - 0.44 * foreshorten
        along_material = np.interp(
            along,
            [
                -500 * depth,
                (wrist - 32) * depth,
                wrist * depth + 32 * hand_scale,
                wrist * depth + 465 * hand_scale,
            ],
            [-500, wrist - 32, wrist + 32, wrist + 465],
        )
        src_y = rest_y + along_material - y0
        # When extended, the camera sees the fabric of the resting arm. Bending
        # rolls its folds towards the viewer, revealing the painted inside face.
        roll = smooth((t - 0.10) / 0.56)
        beyond_crop = smooth((yy - 1233) / 78)
        blend = np.maximum(roll, beyond_crop)[:, :, None]
        # Register both cloth outlines at each cross-section before the folds
        # roll over. This keeps a single opaque, inked contour throughout.
        left1, right1 = bounds(lifted)
        left = left0 + (left1 - left0) * blend[:, :, 0]
        right = right0 + (right1 - right0) * blend[:, :, 0]
        across_row = (xx - x0 - left) / np.maximum(1, right - left)
        neutral_map = left0 + across_row * (right0 - left0)
        raised_map = left1 + across_row * (right1 - left1)
        old = cv2.remap(rest_material, neutral_map.astype(np.float32), yy - y0, cv2.INTER_LINEAR)
        new = cv2.remap(lifted, raised_map.astype(np.float32), yy - y0, cv2.INTER_LINEAR)
        # Only the neutral forearm rotates about the elbow. Its upper sleeve
        # stays with the shoulder even when the inside face starts to show.
        at_joint = smooth((s + 38) / 42)[:, :, None]
        outer = old * at_joint * (1 - blend) + new * blend
        moving = cv2.remap(outer, src_x.astype(np.float32), src_y.astype(np.float32), cv2.INTER_LINEAR)
        arm = over(moving, top)
        alpha = arm[:, :, 3].astype(np.float32)
        inside = cv2.erode(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
        edge = ((alpha - inside) / 255 * 0.62 * smooth(t / 0.34) * smooth((gy - 1030) / 60))[:, :, None]
        ink = np.array([160, 134, 127], np.float32) * alpha[:, :, None] / 255
        arm[:, :, :3] += (np.minimum(arm[:, :, :3], ink) - arm[:, :, :3]) * edge
        frame = over(arm, plate)
        # Preserve the neutral antialiasing at the initial subpixel of travel.
        entry = smooth(t / 0.09)
        # The original drawing is cropped at this baseline, including the
        # offscreen wrist. Hold its bottom edge while the hand passes it.
        frame[1243:] = neutral[1243:]
        return straight(neutral * (1 - entry) + frame * entry)

    for i in range(1, LIFT_STEPS + 1):
        t = 0.5 - 0.5 * np.cos(np.pi * i / (LIFT_STEPS + 1))
        yield f"lift{i:02d}", pose(t, neutral_arm)
    for name, palm in palms.items():
        yield name, pose(1, posed_material(palm))
