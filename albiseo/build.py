"""Build the installable Albiseo ZIP from this checkout."""
import argparse
import io
import json
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image
from bake_tears import bake, RECT, FRAMES, COLUMNS, FPS
from framing import frame_image, frame_rig, scene


def png(image):
    data = io.BytesIO()
    image.save(data, format="PNG")
    return data.getvalue()


def speech_clip(avatar, dx, dy):
    layers = json.loads(avatar.read("built/sprites/sprites.json"))["layers"]
    x, y, w, h = layers["mouth_a"]
    frames = ["a_half", "a", "a_half", None, "i", "o", "a_half", None]
    atlas = Image.new("RGBA", (4 * w, 2 * h))
    for i, shape in enumerate(frames):
        if shape is None:
            continue
        name = "mouth_" + shape
        if layers[name] != [x, y, w, h]:
            raise ValueError("Speech drawings must share the same portrait crop")
        image = Image.open(io.BytesIO(avatar.read(f"built/sprites/{name}.png")))
        atlas.paste(image, (i % 4 * w, i // 4 * h))
    return atlas, dict(columns=4, frames=len(frames), fps=15, loopFrom=0), [x + dx, y + dy, w, h]


def build(repo, body, output):
    config = Path(__file__).parent
    root = "altangee-ribbon/"
    gestures = repo / "characters/altangee-ribbon/gestures"
    if not (repo / "studio/packages/runtime/src/engine/rig.js").is_file():
        raise SystemExit("Initialize the Studio sources with: git submodule update --init studio")
    lift = [f"lift{i:02}" for i in (2, 5, 8, 12, 16, 20, 22)]
    wrist = ["wave2", "wave3", "wave4", "wave3", "wave2", "wave1", "wave0", "wave1", "wave2"]
    def pickup(name):
        return [f"{name}In{i:02}" for i in (2, 6, 10, 14)]
    sequences = {
        "wave": (lift + wrist * 2 + lift[::-1], len(lift)),
        "read": (pickup("read") + ["read"], 4),
        "write": (pickup("write") + ["write0", "write1", "write2", "write1"], 4),
        "present": (pickup("present") + ["present0", "present1", "present2", "present1"], 4),
        "desk": (pickup("desk") + ["deskIn20", "type1"], 5),
        "click": (["type1", "mouse2", "type1", "mouse0"], 0),
        "scroll": (["type1", "drag1", "drag2", "drag3", "drag2", "drag1"], 0),
        "type": (["type1", "type0", "type3", "type4", "type1", "type2", "type5", "type6"], 0),
    }
    with ZipFile(repo / "dist/altangee-ribbon.mavatar") as avatar, ZipFile(output, "x", ZIP_DEFLATED) as pack:
        pack.write(config / "pet.toml", root + "pet.toml")
        pack.write(config / "THIRD_PARTY_NOTICES.txt", root + "THIRD_PARTY_NOTICES.txt")
        with Image.open(repo / "dist/portrait.png") as portrait:
            fallback = frame_image(portrait).resize(portrait.size, Image.Resampling.LANCZOS)
            pack.writestr(root + "portrait.png", png(fallback))
        mesh = root + "mesh/"
        mappings = json.loads((config / "tools.json").read_bytes())
        unknown = set(mappings.values()) - sequences.keys()
        if unknown:
            raise ValueError(f"Unknown tool animation(s): {sorted(unknown)}")
        pack.write(config / "tools.json", mesh + "tools.json")
        rig = json.loads(avatar.read("rig.json"))
        layers = json.loads(avatar.read("built/layers.json"))
        dx, dy = frame_rig(rig, layers)
        pack.writestr(mesh + "rig.json", json.dumps(rig))
        pack.writestr(mesh + "layers.json", json.dumps(layers))
        for name in avatar.namelist():
            p = Path(name)
            if p.parent == Path("built") and p.suffix == ".png":
                data = avatar.read(name)
                if p.name in ("base.png", "hairmask.png"):
                    data = png(frame_image(Image.open(io.BytesIO(data))))
                pack.writestr(mesh + p.name, data)
        companion = Image.open(gestures / "companion.webp").convert("RGBA")
        pack.writestr(mesh + "companion.png", png(companion))
        core = Image.open(body / "body-core.png").convert("RGBA")
        # Studio stores the eyes separately from the body. Restore the registered face
        # for full-body frames from the same source portrait.
        face = Image.open(io.BytesIO(avatar.read("source.png"))).convert("RGBA")
        eye_area = (435, 405, 825, 560)
        core.paste(face.crop(eye_area), eye_area)
        clips = {}
        size = 272  # Six framed wave cells must fit a 2048px texture.
        cell, left, top = scene(size)
        for name, (frames, loop_from) in sequences.items():
            columns = math.ceil(math.sqrt(len(frames)))
            atlas = Image.new("RGBA", (cell * columns, cell * math.ceil(len(frames) / columns)))
            for i, frame in enumerate(frames):
                overlay = Image.open(body / "overlays" / (frame + ".png")).convert("RGBA")
                image = Image.alpha_composite(core, overlay).resize((size, size), Image.Resampling.LANCZOS)
                atlas.paste(image, (i % columns * cell + left, i // columns * cell + top))
            pack.writestr(mesh + name + ".png", png(atlas))
            clips[name] = dict(columns=columns, frames=len(frames), fps=16, loopFrom=loop_from)
        pack.writestr(mesh + "tears.png", bake(repo, json.loads(avatar.read("rig.json"))))
        clips["tears"] = dict(columns=COLUMNS, frames=FRAMES, fps=FPS, loopFrom=FRAMES - 1)
        mouth, clips["speech"], mouth_rect = speech_clip(avatar, dx, dy)
        pack.writestr(mesh + "speech.png", png(mouth))
        x, y, w, h = RECT
        pack.writestr(mesh + "motions.json", json.dumps(dict(companion=True, fullMotion=True,
            speech={"clip": "speech", "rect": mouth_rect},
            autoMotions=False, onChatOpen="wave", effects={"sad": {"clip": "tears", "rect": [x + dx, y + dy, w, h]}}, clips=clips)))


if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=repo / "dist/altangee-ribbon-albiseo.zip")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        work = Path(temp)
        base = work / "base.png"
        with ZipFile(repo / "dist/altangee-ribbon.mavatar") as avatar:
            base.write_bytes(avatar.read("built/base.png"))
        body = work / "body"
        subprocess.run([sys.executable, str(repo / "tools/build-body-poses.py"), str(base), str(body)], check=True)
        build(repo, body, work / "pack.zip")
        (work / "pack.zip").replace(args.output)
    print(args.output)
