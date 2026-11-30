"""Move the sleeves continuously from the shoulders to the held prop."""
import cv2
import numpy as np


def smoothstep(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def pickup_frames(family, neutral, held):
    # At the cuffs and beyond, every point travels the same distance so the
    # book, keyboard and hands retain their shape. Fabric above the cuffs
    # takes up the difference and the shoulders remain pinned.
    pin, rigid, travel = {
        "read": (752, 862, 399), "write": (764, 885, 377),
        "present": (762, 902, 359), "desk": (828, 1074, 191),
    }[family]
    height, width = held.shape[:2]
    rows = np.arange(height, dtype=np.float32)
    x = np.broadcast_to(np.arange(width, dtype=np.float32), (height, width))
    weights = smoothstep((rows - pin) / (rigid - pin))
    def premultiply(img):
        out = img.astype(np.float32)
        out[:, :, :3] *= out[:, :, 3:4] / 255
        return out
    start, end = premultiply(neutral), premultiply(held)
    # Only move paint belonging to this pose. The hair, placket and ribbon
    # between the sleeves share neutral pixels and stay attached to the torso.
    difference = np.max(np.abs(end - start), axis=2)
    painted = (difference > 3).astype(np.float32)
    painted = cv2.dilate(painted, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
    painted = cv2.GaussianBlur(painted, (0, 0), 3)
    # Inside the torso, trace the top edge of the prop and hands. The alternate
    # drawings also contain a collar and buttons above that edge. Those details
    # belong to the stationary portrait even where their ink differs slightly.
    contours = {
        "read": [(395, pin), (445, 880), (481, 875), (525, 880), (569, 891),
                 (604, 904), (630, 930), (655, 904), (700, 889), (746, 878),
                 (777, 875), (812, 883), (860, pin)],
        "desk": [(350, pin), (414, 1149), (634, 1149), (690, 1097),
                 (751, 1071), (839, 1065), (910, pin)],
        "present": [(408, pin), (465, 907), (771, 907), (849, pin)],
        "write": [(389, pin), (445, 882), (471, 887), (538, 989),
                  (652, 1000), (777, 980), (863, pin)],
    }
    cols, top = zip(*contours[family])
    edge = np.interp(x[0], cols, top, left=pin, right=pin)
    painted *= smoothstep((rows[:, None] - edge[None, :] + 3) / 5)
    stationary_detail = (end - start) * (1 - painted[:, :, None])
    steps = 20 if family == "desk" else 14
    for i in range(1, steps + 1):
        t = .5 - .5 * np.cos(np.pi * i / (steps + 1))
        dst = rows + travel * (1-t) * weights
        source = np.interp(rows, dst, rows).astype(np.float32)
        y = np.broadcast_to(source[:, None], x.shape)
        moved = cv2.remap(end, x, y, cv2.INTER_LINEAR)
        # Reveal the connected sleeve from the lower edge. The top of the
        # transition stays above the hands once they appear in the crop.
        seam = height - (height - pin + 80) * t
        mix = smoothstep((rows - seam) / 70)[:, None, None]
        moving_paint = cv2.remap(painted, x, y, cv2.INTER_LINEAR)
        mix = mix * moving_paint[:, :, None]
        result = start * (1-mix) + moved * mix
        result += stationary_detail * smoothstep((t - .92) / .08)
        result[:, :, :3] *= 255 / np.maximum(result[:, :, 3:4], .001)
        yield f"{family}In{i:02d}", np.rint(result).clip(0, 255).astype(np.uint8)
