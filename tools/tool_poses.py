"""Handheld props enter with their fingers and cuffs on the same drawing."""
import cv2
import numpy as np
from PIL import Image


# Traces in the 350 px pose sheet. Fingers, paper and distal sleeves are one
# silhouette, so that a page cannot slide out from between the fingertips.
OUTLINES = {
    "read": [(125,246),(147,247),(176,256),(197,249),(224,246),(225,274),
             (239,283),(249,294),(275,295),(289,308),(289,335),(281,348),
             (230,348),(214,331),(208,313),(209,306),(180,316),(145,308),
             (142,318),(133,330),(121,347),(62,348),(53,332),(60,307),
             (77,301),(110,299),(117,283),(125,275)],
    "write": [(123,252),(130,252),(145,271),(152,279),(159,294),(169,295),
              (184,300),(203,290),(222,284),(223,295),(219,310),(231,313),
              (242,319),(265,312),(282,318),(298,342),(292,349),(227,349),
              (213,342),(194,342),(135,342),(128,317),(122,317),(119,325),
              (103,341),(91,349),(46,349),(41,335),(55,315),(91,308),
              (103,299),(109,285),(120,277),(132,274)],
    "present": [(129,255),(217,255),(218,277),(227,278),(236,286),(240,301),
                (252,302),(276,308),(289,328),(287,345),(276,349),(227,349),
                (214,332),(210,311),(202,302),(145,302),(140,313),(134,326),
                (123,343),(116,349),(64,349),(57,338),(66,317),(84,306),
                (106,302),(109,286),(119,277),(129,277)],
    "desk": [(8,336),(17,318),(28,307),(45,301),(68,303),(84,313),(88,330),
             (93,329),(101,327),(184,326),(195,313),(209,306),(229,304),
             (245,306),(256,313),(277,304),(302,308),(319,325),(323,337),
             (331,339),(331,350),(10,350)],
}


def matte(pose, family):
    h, w = pose.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [np.rint(np.array(OUTLINES[family]) * [w/350, h/350]).astype(np.int32)], 255)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))
    labels = np.full(mask.shape, cv2.GC_BGD, np.uint8)
    labels[cv2.dilate(mask, kernel) > 0] = cv2.GC_PR_BGD
    labels[mask > 0] = cv2.GC_PR_FGD
    labels[cv2.erode(mask, kernel) > 0] = cv2.GC_FGD
    sl = np.s_[820:, :]
    cv2.setRNGSeed(91)
    cv2.grabCut(pose[sl][:, :, :3].copy(), labels[sl], None, np.zeros((1, 65)),
                np.zeros((1, 65)), 2, cv2.GC_INIT_WITH_MASK)
    return cv2.GaussianBlur((labels % 2 * 255).astype(np.uint8), (3, 3), .7)


def pickup_frames(family, neutral, held):
    h, w = held.shape[:2]
    mask = matte(held, family)
    item = held.astype(np.float32)
    item[:, :, 3] *= mask / 255
    item[:, :, :3] *= item[:, :, 3:4] / 255
    # Only restore the newly uncovered portions of the held picture. Keep
    # unchanged hair and clothing on the renderer's shared neutral layer.
    different = np.max(np.abs(held.astype(np.int16) - neutral), axis=2) > 2
    background = held.copy()
    background[:, :, 3] = np.rint(held[:, :, 3] * (1 - mask / 255) * different)
    anchor, travel, side, angle = {
        "read": ((628,1090),395,-20,4.5), "write": ((612,1155),370,26,-3.4),
        "present": ((623,1055),370,-7,1.9), "desk": ((627,1220),185,0,0),
    }[family]

    for i in range(1, 11):
        t = .5 - .5 * np.cos(np.pi * i / 11)
        transform = cv2.getRotationMatrix2D(anchor, angle * (1-t), 1)
        transform[:, 2] += [side * np.sin(np.pi*t), travel * (1-t)]
        moved = cv2.warpAffine(item, transform, (w, h), flags=cv2.INTER_LINEAR)
        moved[:, :, :3] *= 255 / np.maximum(.001, moved[:, :, 3:4])
        under = background.copy()
        under[:, :, 3] = np.rint(under[:, :, 3] * t**2)
        frame = Image.fromarray(under)
        frame.alpha_composite(Image.fromarray(np.rint(np.clip(moved, 0, 255)).astype(np.uint8)))
        yield f"{family}In{i:02d}", np.array(frame)
