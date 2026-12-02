"""Build the portrait layers with separate, hand-registered ribbon and hair weights."""
import argparse
import hashlib
import json
import runpy
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFilter


def build(project):
    draft = json.loads((project / "rig.draft.json").read_bytes())
    # The Studio builder learns hair colours from strand centres. Cloth should
    # never change that palette or the weights of distant hair and face vertices.
    ribbons = {"ribbonFront", "ribbonBack", "ribbonOuter"}
    hair = [s for s in draft["strands"] if s["name"] not in ribbons]
    studio = Path(__file__).resolve().parents[1] / "studio/tools/build-layers.py"
    with TemporaryDirectory() as tmp:
        baseline = Path(tmp) / "rig.json"
        baseline.write_text(json.dumps({**draft, "strands": hair}), encoding="utf-8")
        runpy.run_path(str(studio))["build"](project, baseline)

    # Outlines on the original 1254px portrait. The knot and the loops above it are pinned.
    outlines = [
        [(903, 434), (911, 437), (898, 488), (894, 532), (838, 511), (857, 466)],
        [(908, 440), (918, 440), (920, 533), (930, 649), (883, 610), (883, 523)],
        [(921, 439), (936, 453), (962, 513), (982, 594), (951, 643), (937, 570)],
    ]
    mask_file = project / "built/hairmask.png"
    # The PSD material pass excludes skin, collar and cardigan. A colour
    # sample alone treats pale cloth and the cheeks as matching blonde hair.
    material_file = Path(__file__).resolve().parents[1] / "characters/altangee-ribbon/hair-material-mask.png"
    with Image.open(mask_file) as old, Image.open(project / "source.png") as source, Image.open(material_file) as material:
        paint = Image.new("L", old.size)
        for outline in outlines:
            ImageDraw.Draw(paint).polygon(outline, fill=255)
        weights = ImageChops.multiply(paint.filter(ImageFilter.GaussianBlur(2)), source.getchannel("A"))
        mask = ImageChops.multiply(ImageChops.lighter(old, weights), material.convert("L"))
    mask.save(mask_file)
    rig_file = project / "rig.json"
    rig = json.loads(rig_file.read_bytes())
    rig["strands"] = draft["strands"]
    rig_file.write_text(json.dumps(rig, indent=2) + "\n", encoding="utf-8")
    meta_file = project / "built/layers.json"
    meta = json.loads(meta_file.read_bytes())
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "albiseo"))
    from eye_material import write_eye_materials
    write_eye_materials(project/"built",rig,meta)
    meta["build"] = hashlib.sha256(meta["build"].encode() + rig_file.read_bytes() + mask.tobytes()).hexdigest()[:12]
    meta_file.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    build(parser.parse_args().project)
