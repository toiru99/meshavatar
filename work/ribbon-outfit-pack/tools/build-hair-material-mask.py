"""Create the neutral hair/ribbon material matte from the registered editable master PSD."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from psd_tools import PSDImage
from scipy.ndimage import distance_transform_edt


def build(master, destination):
    psd = PSDImage.open(master)
    if psd.size != (1254, 1254):
        raise ValueError("The material matte must use original portrait coordinates.")
    hair_groups = {"Back hair and stray curls", "Hair cap", "Front locks", "Hair accessories"}
    if not hair_groups.issubset({layer.name for layer in psd if layer.visible}):
        raise ValueError("The neutral hair and ribbon layers must be visible in the master.")
    hair = np.zeros((psd.height, psd.width), dtype=np.float32)
    nonhair = np.zeros_like(hair)
    for group in psd:
        if not group.visible:
            continue
        is_hair = float(group.name in hair_groups)
        for layer in (group if group.is_group() else [group]):
            if not layer.visible or layer.is_group():
                continue
            alpha = np.asarray(layer.topil().getchannel("A"), dtype=np.float32) / 255
            region = np.s_[layer.top:layer.bottom, layer.left:layer.right]
            hair[region] = alpha * is_hair + (1 - alpha) * hair[region]
            nonhair[region] = alpha * (1 - is_hair) + (1 - alpha) * nonhair[region]
    # Base vertices are 7 px apart on the face and 14 px on the body. Fade
    # only next to another material so triangle interpolation cannot drag a
    # cheek or sleeve. A curl dangling into transparent space keeps its tip.
    yy, xx = np.ogrid[:psd.height, :psd.width]
    fine = (xx>=365) & (xx<=925) & (yy>=94) & (yy<=735)
    cell = np.where(fine, 7., 14.)
    distance = distance_transform_edt(nonhair < .5)
    t = np.clip((distance - .45 * cell) / (.75 * cell), 0, 1)
    matte = hair * (t*t*(3-2*t))
    Image.fromarray(np.rint(matte*255).astype(np.uint8)).save(destination, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("destination", type=Path)
    args=parser.parse_args()
    build(args.master,args.destination)
