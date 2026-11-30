"""Build nine gaze directions from the same drawing, preserving the character silhouette."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

art = Path(__file__).resolve().parents[1] / "characters/altangee-ribbon/gestures"
source = np.array(Image.open(art / "companion.webp").convert("RGBA"))
height, width = source.shape[:2]
rgb = source[:, :, :3].copy()
eyes = []
combined = np.zeros((height, width), dtype=np.uint8)
for left, right in [(151, 217), (232, 300)]:
    mask = np.zeros_like(combined)
    mask[50:126, left:right] = np.max(rgb[50:126, left:right], axis=2) < 190
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8)) * 255
    eyes.append(Image.fromarray(np.dstack((rgb, mask))))
    combined |= mask
clean = Image.fromarray(np.dstack((cv2.inpaint(rgb, combined, 5, cv2.INPAINT_TELEA), source[:, :, 3])))
sheet = Image.new("RGBA", (width * 3, height * 3))
for row, dy in enumerate((-12, 0, 14)):
    for col, dx in enumerate((-15, 0, 15)):
        frame = clean.copy()
        for eye, rest in zip(eyes, (-14, 10)):
            frame.alpha_composite(eye, (dx + rest, dy))
        sheet.paste(frame, (col * width, row * height))
sheet.save(art / "companion-gaze.webp", quality=95, method=6)
