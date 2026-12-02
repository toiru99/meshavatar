import cv2
import numpy as np
from PIL import Image


def separate(core, portrait, declarations):
    """Make independently deformable paint and reconstruct the surface exposed at its edge."""
    core = np.array(core)
    original = np.array(portrait.convert("RGBA"))
    pieces = {}
    for name, spec in declarations.items():
        points = np.asarray(spec["outline"], np.int32)
        x, y, w, h = cv2.boundingRect(points)
        x, y, w, h = x - 3, y - 3, w + 6, h + 6
        roi = np.s_[y:y+h, x:x+w]
        local = points - [x, y]
        shape = np.zeros((h, w), np.uint8)
        cv2.fillPoly(shape, [local.astype(np.int32)], 255, lineType=cv2.LINE_AA)
        mask = cv2.GaussianBlur(shape, (0, 0), .7).astype(np.float32) / 255
        mask *= np.clip(np.arange(h) / max(1, spec["rootFade"]), 0, 1)[:, None]
        paint = original[roi].copy()
        reference = paint[:, :, :3].copy()
        paint[:, :, 3] = np.rint(paint[:, :, 3] * mask).astype(np.uint8)
        # At rest translucent border pixels sit on matching source ink. Only the
        # opaque interior needs an underpaint for when the loose tip bends away.
        interior = (mask > .99).astype(np.uint8)
        under = cv2.inpaint(core[roi][:, :, :3].copy(), interior, 4, cv2.INPAINT_TELEA)
        core[roi][:, :, :3] = under
        pieces[name] = (spec, (x, y, w, h), Image.fromarray(paint), reference, mask)
    return Image.fromarray(core), pieces


def keep_foreground(image, pieces, base, ownership=None):
    """Leave hands, books and tools above the rigged paint, including during pickups."""
    out = np.array(image)
    if ownership is not None:
        owned = np.rint(out[:,:,3] * (ownership.astype(np.float32)/255)).astype(np.uint8)
    # The live mesh owns the parts that match the shared portrait exactly.
    # In particular, avoid baking stationary front locks over their moving rig.
    common = (base[:,:,3] >= 252) & (out[:,:,3] >= 248)
    delta = np.max(abs(out[:,:,:3].astype(np.int16) - base[:,:,:3]),axis=2)
    same = np.clip((7-delta)/5,0,1) * common
    out[:,:,3] = np.rint(out[:,:,3]*(1-same)).astype(np.uint8)
    for _, (x, y, w, h), _, reference, mask in pieces.values():
        crop = out[y:y+h, x:x+w]
        if not np.any(crop[:, :, 3]):
            continue
        distance = np.max(abs(crop[:, :, :3].astype(np.int16) - reference), axis=2)
        shared = np.clip((20 - distance) / 14, 0, 1)
        crop[:, :, 3] = np.rint(crop[:, :, 3] * (1 - mask * shared)).astype(np.uint8)
    if ownership is not None:
        np.maximum(out[:,:,3], owned, out=out[:,:,3])
    return Image.fromarray(out)
