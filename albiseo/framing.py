"""Frame the original ribbon portrait and its rig together for the Albiseo scene."""
from PIL import Image


def scene(art_size):
    # The recorded 480px scene used a 384px portrait at about (77, 96).
    side = round(art_size / 0.8)
    return side, round(side * 0.16), side - art_size


def frame_image(image):
    side, left, top = scene(image.width)
    canvas = Image.new(image.mode, (side, side))
    canvas.paste(image, (left, top))
    return canvas


def frame_rig(rig, layers):
    """Add the same margin to the authored ribbon rig without scaling its parameters."""
    side, dx, dy = scene(rig["image"]["width"])

    def point(p):
        p[0] += dx
        p[1] += dy

    def center(obj, x, y):
        obj[x] += dx
        obj[y] += dy

    def ys(obj, name):
        obj[name] = [v + dy for v in obj[name]]

    rig["image"].update(width=side, height=side)
    layers["size"] = [side, side]
    head, body, face, mouth = (rig[k] for k in ("head", "body", "face", "mouth"))
    for region in [head, body["chest"], *body["shoulders"], *face.values(), mouth, mouth["area"]]:
        center(region, "cx", "cy")
    for region in (head, body):
        center(region, "pivotX", "pivotY")
    for region, bands in [(head, ("weightBand", "turnBand")), (body, ("breathBand", "rollBand")),
                          (face["brow"], ("band",)), (face["jaw"], ("band",))]:
        for band in bands:
            ys(region, band)

    for eye in rig["eyes"]:
        for p in eye["opening"] + eye["roi"]:
            point(p)
    for eye in rig["eyes"] + layers["eyes"]:
        eye["x0"] += dx
        eye["x1"] += dx
        ys(eye, "top")
        ys(eye, "bot")
    for rect in layers["layers"].values():
        point(rect)
    for p in rig["cheeks"]:
        point(p)
    for strand in rig["strands"]:
        for p in strand["nodes"]:
            point(p)
    for x, y in [("x0", "y0"), ("x1", "y1")]:
        center(rig["mesh"]["fine"], x, y)
    point(rig["view"]["gazeCenter"])
    return dx, dy
