"""Build Studio mood sprites by deforming Ribbon's original painted eyes and lip line."""

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

character = Path(__file__).resolve().parents[1] / "characters" / "altangee-ribbon"
sprites = character / "gestures" / "sprites"
manifest = sprites / "sprites.json"
sheet = json.loads(manifest.read_text())
left, top, width, height = sheet["layers"]["mouth_i"]
skin = np.array(
    Image.open(character / "source.png")
    .convert("RGBA")
    .crop((left, top, left + width, top + height))
)
y, x = np.indices((height, width), dtype=np.float32)
u = (x - 41) / 21
# Keep the crop boundary at the original skin colour as the mesh turns.
lip = np.exp(-(((y - 25) / 16) ** 4) - (u / 1.15) ** 8)
alpha = np.clip(np.minimum.reduce([x, width - 1 - x, y, height - 1 - y]) / 6, 0, 1)
for name, offset in {
    "mouth_sad": (7 - 17 * np.minimum(1, u**2)),
    "mouth_angry": (2 - 8 * np.minimum(1, u**2) - 4 * np.clip(u, -1, 1)),
}.items():
    art = cv2.remap(
        skin,
        x,
        (y + lip * offset).astype(np.float32),
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    art[:, :, 3] = np.rint(art[:, :, 3] * alpha)
    Image.fromarray(art).save(sprites / f"{name}.png")
    sheet["layers"][name] = [left, top, width, height]
# Expression eyes use Studio's eye ROI. Keep the margins in register with the
# face while changing the lash contour and the space around the iris.
portrait = Image.open(character / "source.png").convert("RGBA")
rig = json.loads((character / "rig.draft.json").read_text())
for side, eye in enumerate(rig["eyes"]):
    outline = np.array(eye["roi"])
    left, top = outline.min(axis=0) - 8
    right, bottom = outline.max(axis=0) + 9
    patch = np.array(portrait.crop((left, top, right, bottom)))
    y, x = np.indices(patch.shape[:2], dtype=np.float32)
    opening = np.array(eye["opening"])
    cx, cy = (opening.min(axis=0) + opening.max(axis=0)) / 2 - [left, top]
    u = (x - cx) / 49
    v = (y - cy) / 33
    inward = u if side == 0 else -u
    radius = np.hypot(u, v)
    feather = np.clip((1.53 - radius) / 0.25, 0, 1)
    alpha = np.rint(255 * feather)
    for mood in ("sad", "surprise"):
        if mood == "sad":
            # The inner corner rises and the outer lid droops.
            dx = 0 * x
            dy = (13 * inward + 5 * v - 3) * feather
        else:
            # Enlarge the eye opening while keeping a ring of sclera around the iris.
            iris = np.exp(-((u / 0.67) ** 4 + (v / 0.94) ** 4))
            dx = (x - cx) * 0.26 * iris * feather
            dy = (y - cy) * (0.30 * iris - 0.23) * feather
        img = cv2.remap(
            patch,
            (x + dx).astype(np.float32),
            (y + dy).astype(np.float32),
            cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE,
        )
        img[:, :, 3] = np.minimum(img[:, :, 3], alpha)
        name = f"eyes_{mood}_{side}"
        Image.fromarray(img).save(sprites / f"{name}.png")
        sheet["layers"][name] = [
            int(left),
            int(top),
            int(right - left),
            int(bottom - top),
        ]
manifest.write_text(json.dumps(sheet, indent=2) + "\n")
