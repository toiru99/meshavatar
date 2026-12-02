"""Build the installable Albiseo ZIP from this checkout."""
import argparse
import io
import json
import math
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import cv2
import numpy as np
from PIL import Image
from bake_tears import bake, RECT, FRAMES, COLUMNS, FPS
from framing import frame_image, frame_rig, scene
from eye_material import paint_gaze
from paint_parts import keep_foreground, separate


# Full-body clips for the public app, which hides the live mesh while a tool runs
# and stretches one flat frame to the pet's full size. It also caps the pixels a
# pack may hold, so each clip keeps few frames and makes them large. Each entry
# is frames, loop start, frames per second and the side of the figure in pixels.
FLAT = {
    "wave": (["neutral", "lift03", "lift05", "lift07", "lift10", "lift14", "lift18", "lift22",
              "wave4", "wave1", "wave0", "wave3", "lift18", "lift12", "lift06", "lift03"], 7, 10, 410),
    "read": (["neutral", *[f"readIn{i:02}" for i in range(2, 15, 2)], "read"], 8, 10, 410),
    "present": (["neutral", *[f"presentIn{i:02}" for i in range(2, 15, 2)], "present0"], 8, 10, 410),
    # The public app never plays the file-drop clip but still counts its pixels.
    "receive": (["neutral", "presentIn04", "presentIn08", "presentIn12", "present0", "present0",
                 "presentIn12", "presentIn08", "presentIn04"], 0, 10, 205),
    "write": (["neutral", "writeIn03", "writeIn06", "writeIn09", "writeIn12", "write0", "write1", "write2"], 5, 10, 410),
    "desk": (["neutral", *[f"deskIn{i:02}" for i in range(3, 19, 3)], "type1"], 7, 9, 410),
    "type": (["type1", "typeIn04", *[f"tap{i:02}" for i in range(0, 12, 2)]], 2, 8, 410),
    "click": (["type1", "mouse2", "type1", "mouse0"], 0, 16, 410),
    "scroll": (["type1", "wheel1", "wheel2", "wheel1"], 0, 13, 410),
    "drag": (["type1", "drag2", "drag3", "drag2"], 0, 10, 410),
}


def grid(count, cell):
    """Columns that waste the fewest cells while a sheet side stays within 2048 px."""
    return min(range(1, min(count, 2048 // cell) + 1),
               key=lambda columns: (columns * math.ceil(count / columns), abs(columns * columns - count)))


def png(image):
    data = io.BytesIO()
    image.save(data, format="PNG")
    return data.getvalue()


def display_paint(image, scale=1):
    """Recover fine ink at pet-window size without changing opacity or hue."""
    pixels = np.array(image.convert("RGBA"))
    rgb = pixels[:, :, :3].astype(np.float32)
    alpha = pixels[:, :, 3].astype(np.float32) / 255
    luma = rgb @ np.array([.2126, .7152, .0722], np.float32)
    radius = max(.55, 2.6 * scale)
    def blur(channel):
        return cv2.GaussianBlur(channel, (0, 0), radius)
    # Normalize by coverage so translucent hair and the alpha cutout have no dark fringe.
    detail = luma - blur(luma * alpha) / np.maximum(blur(alpha), .0001)
    delta = np.clip(detail * .72, -15, 6)
    delta *= np.clip((np.abs(detail) - 1) / 4, 0, 1) * np.minimum(1, alpha * 5)
    delta = np.clip(delta, -rgb.min(axis=2), 255 - rgb.max(axis=2))
    pixels[:, :, :3] = np.rint(rgb + delta[:, :, None]).astype(np.uint8)
    return Image.fromarray(pixels)


def speech_clip(avatar, dx, dy):
    layers = json.loads(avatar.read("built/sprites/sprites.json"))["layers"]
    x, y, w, h = layers["mouth_a"]
    frames = ["a_half", "a", "a_half", None, "i", "o", "a_half", None, "e", "u"]
    atlas = Image.new("RGBA", (4 * w, math.ceil(len(frames) / 4) * h))
    for i, shape in enumerate(frames):
        if shape is None:
            continue
        name = "mouth_" + shape
        if layers[name] != [x, y, w, h]:
            raise ValueError("Speech drawings must share the same portrait crop")
        image = Image.open(io.BytesIO(avatar.read(f"built/sprites/{name}.png")))
        atlas.paste(display_paint(image), (i % 4 * w, i // 4 * h))
    return atlas, dict(columns=4, frames=len(frames), fps=15, loopFrom=0), [x + dx, y + dy, w, h]


def gaze_portrait(face, rig, look):
    """Bake the live iris travel into the legacy full-body sheet, clipped at the lids."""
    result = np.array(face)
    travel = rig["view"].get("irisTravel", 7)
    for side, eye in enumerate(rig["eyes"]):
        left, right = eye["x0"], eye["x1"]
        top, bottom = np.array(eye["top"]), np.array(eye["bot"])
        y0, y1 = math.floor(top.min()) - 2, math.ceil(bottom.max()) + 3
        yy, xx = np.indices((y1-y0, right-left+1), np.float32)
        u = xx / (right-left)
        samples = np.linspace(0, 1, len(top))
        upper, lower = np.interp(u, samples, top), np.interp(u, samples, bottom)
        v = np.clip((yy + y0 - upper) / np.maximum(lower - upper, 1), 0, 1)
        weight = np.sqrt(4*u*(1-u) * 4*v*(1-v))
        edge = np.clip(np.minimum(yy+y0-upper-1, lower-yy-y0-1)/3, 0, 1)
        dx, dy = look[0]*travel*(.85 if side else 1), look[1]*travel*.6
        crop = result[y0:y1,left:right+1]
        shifted = cv2.remap(crop, (xx-dx*weight).astype(np.float32),
                            (yy-dy*weight).astype(np.float32), cv2.INTER_CUBIC,
                            borderMode=cv2.BORDER_REPLICATE)
        crop[:] = np.rint((1-edge[:,:,None])*crop + edge[:,:,None]*shifted).astype(np.uint8)
    return Image.fromarray(result)


def body_sheet(folder, frames, dx, dy, pieces, base):
    """Keep only the moving paint. Each cell uses the same source-space bounds."""
    bounds = []
    unique = list(dict.fromkeys(frames))
    for frame in unique:
        with Image.open(folder / (frame + ".png")) as image:
            bounds.append(image.getchannel("A").getbbox())
    x, y = min(b[0] for b in bounds), min(b[1] for b in bounds)
    right, bottom = max(b[2] for b in bounds), max(b[3] for b in bounds)
    width, height = right - x, bottom - y
    gutter = 2  # Isolate adjacent cells when Chromium filters a downscaled atlas.
    def layout(columns):
        rows = math.ceil(len(unique) / columns)
        slot = 512 if len(unique)>6 else 610
        scale = min(1, slot / width, (2048 // columns - 2 * gutter) / width, (2048 // rows - 2 * gutter) / height)
        return scale, -columns * rows, columns, rows
    scale, _, columns, rows = max(layout(c) for c in range(1, len(unique) + 1))
    size = max(1, int(width * scale)), max(1, int(height * scale))
    cell = size[0] + gutter * 2, size[1] + gutter * 2
    atlas = Image.new("RGBA", (cell[0] * columns, cell[1] * rows))
    for i, frame in enumerate(unique):
        mask_path = folder.parent / "ownership" / (frame + ".png")
        ownership = None
        if mask_path.is_file():
            with Image.open(mask_path) as mask:
                ownership = np.array(mask.convert("L"))
        with Image.open(folder / (frame + ".png")) as image:
            paint = keep_foreground(image, pieces, base, ownership).crop((x, y, right, bottom)).resize(size, Image.Resampling.LANCZOS)
        atlas.paste(display_paint(paint, scale), (i % columns * cell[0] + gutter, i // columns * cell[1] + gutter))
    spec = {"rect": [dx + x, dy + y, width, height], "gutter": gutter}
    if len(frames) > 1:
        spec["atlas"] = {"columns": columns, "order": [unique.index(name) for name in frames]}
    return atlas, spec


def build(repo, body, output, avatar_file=None):
    config = Path(__file__).parent
    root = tomllib.loads((config / "pet.toml").read_text(encoding="utf-8"))["id"] + "/"
    gestures = repo / "characters/altangee-ribbon/gestures"
    if not (repo / "studio/packages/runtime/src/engine/rig.js").is_file():
        raise SystemExit("Initialize the Studio sources with: git submodule update --init studio")
    lift = ["neutral", *[f"lift{i:02}" for i in (2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20, 22)]]
    wrist = ["wave3", "wave4", "wave3", "wave1", "wave0", "wave1"]
    def pickup(name):
        # Keep adjacent cels where the raised hands travel fastest.
        if name in ("read","write","present"):
            return ["neutral", *[f"{name}In{i:02}" for i in range(1, 15)]]
        return ["neutral", *[f"{name}In{i:02}" for i in range(1, 21)]]
    key_reach = ["type1", *[f"typeIn{i:02}" for i in range(1,8)]]
    sequences = {
        "wave": (lift + wrist + lift[::-1], len(lift)),
        "read": (pickup("read") + ["read"], len(pickup("read"))),
        "write": (pickup("write") + ["write0", "write1", "write2", "write1"], len(pickup("write"))),
        "present": (pickup("present") + ["present0", "present1", "present2", "present1"], len(pickup("present"))),
        # Catch the offered page at full reach, draw it in, and lower the hands.
        # The hand-off clip pauses outward; this one-shot always returns to rest.
        "receive": (pickup("present") + ["present2","present2","present1","present0"]
                    + pickup("present")[::-1], 0),
        "desk": (pickup("desk") + ["type1"], len(pickup("desk"))),
        "click": (["type1", "mouse2", "type1", "mouse0"], 0),
        "scroll": (["type1", "wheel1", "wheel2", "wheel1", "type1"], 0),
        "drag": (["type1", "drag1", "drag2", "drag3", "drag2", "drag1"], 0),
        "type": (key_reach + [f"tap{i:02}" for i in range(12)], len(key_reach)),
    }
    with ZipFile(avatar_file or repo / "dist/altangee-ribbon-v2.mavatar") as avatar, ZipFile(output, "x", ZIP_DEFLATED) as pack:
        pack.write(config / "pet.toml", root + "pet.toml")
        pack.write(config / "THIRD_PARTY_NOTICES.txt", root + "THIRD_PARTY_NOTICES.txt")
        with Image.open(io.BytesIO(avatar.read("source.png"))) as portrait:
            fallback = frame_image(display_paint(portrait)).resize((704, 704), Image.Resampling.LANCZOS)
            pack.writestr(root + "portrait.png", png(fallback))
        mesh = root + "mesh/"
        mappings = json.loads((config / "tools.json").read_bytes())
        if FLAT.keys() != sequences.keys():
            raise ValueError("Every motion needs both a layered sequence and a flat clip")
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
                image = Image.open(io.BytesIO(data))
                if p.name != "hairmask.png":
                    image = display_paint(image)
                if p.name in ("base.png", "hairmask.png"):
                    image = frame_image(image)
                data = png(image)
                pack.writestr(mesh + p.name, data)
        companion = Image.open(gestures / "companion.webp").convert("RGBA")
        pack.writestr(mesh + "companion.png", png(display_paint(companion)))
        friend_gaze = Image.open(gestures / "companion-gaze.webp").convert("RGBA")
        cell_width = 156
        cell_height = round(cell_width * companion.height / companion.width)
        friend_gaze = friend_gaze.resize((cell_width * 3, cell_height * 3), Image.Resampling.LANCZOS)
        pack.writestr(mesh + "companion-gaze.png", png(friend_gaze))
        core = Image.open(body / "body-core.png").convert("RGBA")
        eye_area = (435, 405, 825, 560)
        materials = [np.array(Image.open(io.BytesIO(avatar.read(name))).convert("RGBA"))
                     for name in ("built/eye0_rigid.png","built/eye1_rigid.png") if name in avatar.namelist()]
        if materials:
            if len(materials) != 2:
                raise ValueError("Both rigid eye materials are required")
            # A precomputed body cache can predate the new ownership of eyelash and hair ink.
            studio_base = Image.open(io.BytesIO(avatar.read("built/base.png"))).convert("RGBA")
            core.paste(studio_base.crop(eye_area), eye_area)
        base_paint = np.array(core)
        face = Image.open(io.BytesIO(avatar.read("source.png"))).convert("RGBA")
        under, pieces = separate(core, face, json.loads((config / "parts.json").read_bytes()))
        pack.writestr(mesh + "body-core.png", png(frame_image(display_paint(under))))
        parts = {}
        for name, (spec, (x, y, w, h), image, _, _) in pieces.items():
            pack.writestr(mesh + "part-" + name + ".png", png(display_paint(image)))
            parts[name] = {"anchor": spec["anchor"], "travel": spec["travel"], "rect": [x + dx, y + dy, w, h]}
        poses = {}
        looks = {
            "wave": [[-.28, .08], [0, -.08]],
            "read": [[-.06, .98]],
            "write": [[-.34, .98]],
            "present": [[0, .48], [0, -.12]],
            "receive": [[0, -.12], [0, .55]],
            "desk": [[-.24, .36], [.12, -.22]],
            "click": [[-.38, .34], [.17, -.20]],
            "scroll": [[.20, -.30], [.10, .02]],
            "drag": [[-.38, .34], [.30, .08]],
            "type": [[.16, .54], [.14, -.20]],
        }
        stances = json.loads((config / "stances.json").read_bytes())
        for name, (frames, _) in {"rest": (["neutral"], 0), **sequences}.items():
            atlas, poses[name] = body_sheet(body / "overlays", frames, dx, dy, pieces, base_paint)
            pack.writestr(mesh + "body-" + name + ".png", png(atlas))
            if name in stances:
                authored = stances[name]
                poses[name]["stance"] = authored["stance"]
                if "contact" in authored:
                    poses[name]["contact"] = [y + dy for y in authored["contact"]]
            if name in looks:
                poses[name]["look"] = looks[name]
                poses[name]["lift"] = {"wave": .9, "present": .58, "read": .42, "write": .36}.get(name, .2)
            if name in ("click", "scroll", "drag", "type"):
                poses[name]["entry"] = "desk"
        # Studio stores the eyes separately from the body. Restore the registered face
        # for full-body frames from the same source portrait.
        core.paste(face.crop(eye_area), eye_area)
        flat_cores = {}
        original_rig = json.loads(avatar.read("rig.json"))
        original_layout = json.loads(avatar.read("built/layers.json"))
        for name in ("read", "write"):
            artwork = core.copy()
            art_face = (paint_gaze(face, original_rig, looks[name][0], original_layout, materials) if materials
                        else gaze_portrait(face, original_rig, looks[name][0]))
            artwork.paste(art_face.crop(eye_area), eye_area)
            flat_cores[name] = artwork
        clips = {}
        for name, (frames, loop_from, fps, size) in FLAT.items():
            cell, left, top = scene(size)
            columns = grid(len(frames), cell)
            atlas = Image.new("RGBA", (cell * columns, cell * math.ceil(len(frames) / columns)))
            for i, frame in enumerate(frames):
                whole = gestures / "authored/full" / (frame + ".png")
                if whole.is_file():
                    # Generated footage of the entire figure: the head and hair move with the arm.
                    image = Image.open(whole).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
                else:
                    overlay = Image.open(body / "overlays" / (frame + ".png")).convert("RGBA")
                    image = Image.alpha_composite(flat_cores.get(name, core), overlay).resize((size, size), Image.Resampling.LANCZOS)
                atlas.paste(image, (i % columns * cell + left, i // columns * cell + top))
            pack.writestr(mesh + name + ".png", png(atlas))
            clips[name] = dict(columns=columns, frames=len(frames), fps=fps, loopFrom=loop_from)
        pack.writestr(mesh + "tears.png", bake(repo, json.loads(avatar.read("rig.json"))))
        clips["tears"] = dict(columns=COLUMNS, frames=FRAMES, fps=FPS, loopFrom=FRAMES - 1)
        mouth, clips["speech"], mouth_rect = speech_clip(avatar, dx, dy)
        pack.writestr(mesh + "speech.png", png(mouth))
        x, y, w, h = RECT
        pack.writestr(mesh + "motions.json", json.dumps(dict(companion=True, fullMotion=True, rigidEyes=bool(materials),
            companionMotion={"gaze": True, "hopMs": 3600},
            bodyLayers=poses, parts=parts, speech={"clip": "speech", "rect": mouth_rect, "vowels": {"open": 1, "wide": 4, "round": 5, "spread": 8, "purse": 9}},
            autoMotions=False, onChatOpen="wave", onFileDrop="receive",
            effects={"sad": {"clip": "tears", "rect": [x + dx, y + dy, w, h]}}, clips=clips)))


if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=repo.parents[1] / "dist/altangee-ribbon-albiseo-v2.zip")
    parser.add_argument("--avatar", type=Path, default=repo / "dist/altangee-ribbon-v2.mavatar")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        work = Path(temp)
        base = work / "base.png"
        with ZipFile(args.avatar) as avatar:
            base.write_bytes(avatar.read("built/base.png"))
        body = work / "body"
        subprocess.run([sys.executable, str(repo / "tools/build-body-poses.py"), str(base), str(body)], check=True)
        build(repo, body, work / "pack.zip", args.avatar)
        (work / "pack.zip").replace(args.output)
    print(args.output)
