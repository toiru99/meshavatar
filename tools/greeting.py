"""Bake the greeting from a connected forearm, pivoting at the elbow."""
import cv2
import numpy as np
from PIL import Image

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


def greeting_frames(paint, palms, raised):
    sleeve = paint.copy()
    sleeve[:, :, 3] = np.minimum(sleeve[:, :, 3], sleeve_matte(paint))
    def arm_layer(palm):
        limb = Image.fromarray(sleeve)
        limb.alpha_composite(Image.fromarray(palm))
        rgba = np.array(limb)
        # Reconstruct the very fine ink edge where removing surrounding hair
        # also removed the outside half of the original antialiased contour.
        alpha = rgba[:, :, 3]
        inside = cv2.erode(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
        edge = ((alpha - inside) / 255 * .54)[:, :, None]
        rgb = rgba[:, :, :3]
        rgba[:, :, :3] = rgb * (1 - edge) + np.minimum(rgb, [164, 138, 130]) * edge
        return rgba

    arm = arm_layer(palms["wave2"])
    # Filtering premultiplied RGBA keeps a pale edge when the palm crosses
    # dark hair. The same transform carries skin, cuff and sleeve.
    arm = arm.astype(np.float32)
    arm[:, :, :3] *= arm[:, :, 3:4] / 255
    height, width = paint.shape[:2]
    y, x = np.indices((height, width), dtype=np.float32)
    elbow = np.array([262., 1111.])
    forearm = np.array([378., 806.]) - elbow
    forearm /= np.linalg.norm(forearm)
    across = np.array([-forearm[1], forearm[0]])
    basis = np.column_stack((forearm, across))
    # Only the space vacated below the bending elbow needs a different
    # background. The upper arm, shoulder and hair stay on the portrait.
    below = np.clip((y - 1110) / 95, 0, 1) * np.clip((469 - x) / 30, 0, 1)
    def with_background(front, elbow_y):
        reveal = below * np.clip((y - elbow_y - 28) / 36, 0, 1)
        layer = raised.copy()
        layer[:, :, 3] = np.rint(layer[:, :, 3] * reveal)
        result = Image.fromarray(layer)
        result.alpha_composite(Image.fromarray(front))
        return np.array(result)

    for i in range(1, LIFT_STEPS + 1):
        t = .5 - .5 * np.cos(np.pi * i / (LIFT_STEPS + 1))
        # Flex about the elbow. As it bends toward the viewer the forearm
        # projects shorter; the palm turns from fingers down to fingers up.
        # The elbow reaches the lower sleeve before the fingers enter view.
        rest_angle = np.deg2rad(99)
        raised_angle = np.arctan2(forearm[1],forearm[0]) + 2*np.pi
        phase = rest_angle + (raised_angle - rest_angle)*t
        direction = np.array([np.cos(phase),np.sin(phase)])
        cross = np.array([-direction[1], direction[0]])
        depth = 1 - .58 * np.sin(np.pi*t)**2
        width_scale = 1 - .13 * np.sin(np.pi*t)
        linear = np.column_stack((direction*depth,cross*width_scale)) @ basis.T
        pivot = elbow + np.array([64,235])*(1-t)**2
        # Tuck the elbow inward during the swing to keep every fingertip inside the canvas.
        pivot[0] += 76 * np.sin(np.pi*t)**2
        transform = np.column_stack((linear, pivot - linear @ elbow))
        moved = cv2.warpAffine(arm, transform, (width, height), flags=cv2.INTER_LINEAR)
        moved[:, :, :3] *= 255 / np.maximum(moved[:, :, 3:4], .001)
        moved = np.rint(np.clip(moved, 0, 255)).astype(np.uint8)

        # As the elbow uncovers the lower sleeve, reveal the hair and
        # blouse already painted behind it in the fully raised pose.
        yield f"lift{i:02d}", with_background(moved, pivot[1])

    for name, palm in palms.items():
        yield name, with_background(arm_layer(palm), elbow[1])
