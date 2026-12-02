"""Build an editable portrait from the ribbon illustration and its registered rig.

Run with Python, Pillow, numpy, opencv-python-headless and psd-tools[composite].
The Studio file supplies original-pixel eye contours and the alternative mouth drawings.
"""
import argparse
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image
from psd_tools import PSDImage
from tool_poses import DESK_HANDS, matte


POSE_FRAMES = {"desk":"type1","wave":"wave2","read":"read","write":"write1","present":"present0"}


def rgba(path):
    return np.array(Image.open(path).convert("RGBA"))


def traced(size, contour):
    mask = np.zeros(size, np.uint8)
    cv2.fillPoly(mask, [np.asarray(contour, np.int32)], 255, lineType=cv2.LINE_AA)
    return mask


def ellipse(size, cx, cy, rx, ry):
    mask = np.zeros(size, np.uint8)
    cv2.ellipse(mask, (cx, cy), (rx, ry), 0, 0, 360, 255, -1, cv2.LINE_AA)
    return mask


def refine(image, mask, band):
    """Snap the traced band to the local color edge; the interior and exterior stay fixed."""
    hard = (mask > 127).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*band+1, 2*band+1))
    outer = cv2.dilate(hard, kernel)
    x, y, w, h = cv2.boundingRect(outer)
    y0, y1 = max(y-2, 0), min(y+h+2, mask.shape[0])
    x0, x1 = max(x-2, 0), min(x+w+2, mask.shape[1])
    region = np.s_[y0:y1, x0:x1]
    labels = np.zeros((y1-y0, x1-x0), np.uint8)
    labels[outer[region] > 0] = cv2.GC_PR_BGD
    labels[hard[region] > 0] = cv2.GC_PR_FGD
    labels[cv2.erode(hard, kernel)[region] > 0] = cv2.GC_FGD
    if not np.any(labels == cv2.GC_FGD):
        return mask
    cv2.setRNGSeed(23)
    cv2.grabCut(image[region][:, :, :3].copy(), labels, None,
                np.zeros((1,65), np.float64), np.zeros((1,65), np.float64), 2, cv2.GC_INIT_WITH_MASK)
    result = np.zeros_like(mask)
    result[region] = cv2.GaussianBlur((labels % 2) * 255, (3,3), .55)
    return result


def hand_mask(image, outline, scale):
    # Near a cuff, the approximate action rig outline often includes a little
    # fabric. Seed from the painted skin inside it and let the ink edge decide.
    rough = traced(image.shape[:2], (np.asarray(outline)*scale).round())
    x,y,w,h = cv2.boundingRect(rough)
    region = np.s_[max(0,y-12):y+h+12,max(0,x-12):x+w+12]
    inner = rough[region]
    rgb = image[region][:,:,:3].copy()
    red,green,blue = cv2.split(rgb.astype(np.int16))
    skin = (red>240)&(green>214)&(blue>202)&(green-blue<14)&(red-green>6)
    tight = cv2.erode(inner,np.ones((9,9),np.uint8))
    seeds = np.zeros_like(inner)
    seeds[cv2.dilate(inner,np.ones((17,17),np.uint8))>0] = cv2.GC_PR_BGD
    seeds[(inner>0)&((green-blue)<16)&(red>176)] = cv2.GC_PR_FGD
    seeds[(tight>220)&skin] = cv2.GC_FGD
    if not np.any(seeds==cv2.GC_FGD):
        return np.rint(matte(image,outline,scale,6)*255).astype(np.uint8)
    cv2.setRNGSeed(17)
    cv2.grabCut(rgb,seeds,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),3,cv2.GC_INIT_WITH_MASK)
    count,labels,stats,_ = cv2.connectedComponentsWithStats(seeds%2)
    silhouette = labels == (1 + np.argmax(stats[1:,cv2.CC_STAT_AREA])) if count>1 else seeds%2
    stroke = cv2.dilate(silhouette.astype(np.uint8)*255,
                        cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
    result = np.zeros(image.shape[:2],np.uint8)
    result[region] = cv2.GaussianBlur(stroke,(3,3),.55)
    return result


def fill_prop_under_hand(paint, original, object_mask, hands):
    """Continue the book, envelope or key bed into the portion hidden by the palm."""
    x,y,w,h = cv2.boundingRect(object_mask)
    sl = np.s_[y:y+h,x:x+w]
    inside = object_mask[sl] > 180
    hand = hands[sl]
    # The edge of a photographed/painted hand mixes the skin with the object.
    # Use examples from a few pixels farther inside its visible surface instead.
    clean = inside & (cv2.dilate(hand,np.ones((13,13),np.uint8))<8) & (original[sl][:,:,3]>230)
    hidden = inside & (hand>248)
    if not np.any(hidden) or not np.any(clean):
        return
    _, labels = cv2.distanceTransformWithLabels((~clean).astype(np.uint8),cv2.DIST_L2,5,
                                                  labelType=cv2.DIST_LABEL_PIXEL)
    colors = np.zeros((int(labels.max())+1,3),np.uint8)
    colors[labels[clean]] = original[sl][:,:,:3][clean]
    continuation = cv2.GaussianBlur(colors[labels],(7,7),2)
    paint[sl][:,:,:3][hidden] = continuation[hidden]


class Stack:
    def __init__(self, portrait):
        self.paint = portrait.copy()
        self.layers = []

    def peel(self, group, name, mask, overlap, fill=None):
        """Remove front paint, retaining a reconstructed edge underneath for later deformation."""
        paint = self.paint
        x, y, w, h = cv2.boundingRect(mask)
        if not w or not h:
            raise ValueError(name)
        region = np.s_[y:y+h, x:x+w]
        matte = mask[region].astype(np.float32) / 255
        original = paint[region].copy()
        piece = original.copy()
        top = np.rint(original[:,:,3].astype(np.float32) * matte).astype(np.uint8)
        piece[:,:,3] = top
        im = Image.fromarray(piece)
        box = im.getchannel("A").getbbox()
        if box is None:
            raise ValueError("Empty isolated part: " + name)
        self.layers.append((group, name, x+box[0], y+box[1], im.crop(box)))

        # Fractional paint is backed by its original edge. Together those two alpha
        # values reconstruct the original coverage, even at a transparent hair tip.
        alpha = original[:,:,3].astype(np.float32)
        lower = (alpha - top) * 255 / np.maximum(255.0-top.astype(np.float32), 1)
        # The supplied render uses alpha 252–254 even on solid skin and fabric.
        # Treat solid interiors as paint so a hidden eye or moved curl reveals
        # an actual reconstructed surface instead of a transparent cut-out.
        cut = ((original[:,:,3] >= 249) & (matte > .995)).astype(np.uint8)
        if np.any(cut):
            if fill is None:
                pad = 4
                y0, x0 = max(0,y-pad), max(0,x-pad)
                y1, x1 = min(paint.shape[0],y+h+pad), min(paint.shape[1],x+w+pad)
                full_mask = np.zeros((y1-y0,x1-x0),np.uint8)
                inner = np.s_[y-y0:y-y0+h,x-x0:x-x0+w]
                full_mask[inner] = cut
                surrounding = paint[y0:y1,x0:x1]
                # Ignore invisible pixels while synthesizing the loose edge's underside.
                cover = (surrounding[:,:,3] < 16).astype(np.uint8)
                rgb = cv2.inpaint(surrounding[:,:,:3].copy(), full_mask | cover, 4, cv2.INPAINT_TELEA)[inner]
            else:
                rgb = np.broadcast_to(np.asarray(fill,dtype=np.uint8), original[:,:,:3].shape)
            distance = cv2.distanceTransform(np.pad(cut, 1), cv2.DIST_L2, 3)[1:-1,1:-1]
            support = (cut > 0) & (distance <= overlap)
            if overlap < max(w,h):
                remaining = (self.paint[:,:,3] > 220) & ~((mask > 126))
                reach = cv2.distanceTransform((~remaining).astype(np.uint8),cv2.DIST_L2,3)[region]
                support &= reach <= overlap
            lower[support] = alpha[support]
            paint[region][:,:,:3][support] = rgb[support]
        paint[region][:,:,3] = np.clip(np.rint(lower),0,255).astype(np.uint8)
        paint[region][paint[region][:,:,3] == 0] = 0


def insert(parent, name, picture, x=0, y=0):
    return parent.create_pixel_layer(picture, name=name, top=int(y), left=int(x))


def paste_alternatives(doc, avatar, sprites):
    root = doc.create_group(name="Expression alternatives - enable one")
    config = json.loads((sprites / "sprites.json").read_bytes())["layers"]
    for name, (x, y, _, _) in config.items():
        with avatar.open("built/sprites/" + name + ".png") as fp:
            image = Image.open(fp).convert("RGBA")
        layer = insert(root, name.replace("_"," "), image, x, y)
        layer.visible = False


def add_pose_foregrounds(doc, folder):
    if not folder:
        return
    # Coordinates use the same 350-unit source frame as the production arm rig.
    book_hand = [(115,292),(118,284),(127,278),(133,275),(139,275),(145,278),(149,282),
                 (147,284),(152,287),(151,290),(148,291),(151,294),(147,297),(147,301),
                 (139,303),(134,304),(130,313),(125,315),(119,312),(115,305)]
    envelope_hand = [(109,292),(114,285),(122,279),(130,277),(137,280),(141,286),
                     (139,290),(135,290),(139,294),(137,298),(136,305),(133,312),
                     (129,318),(122,318),(116,313),(112,305)]
    hands = {
        "desk": DESK_HANDS,
        "read": [book_hand, [(352-x,y) for x,y in book_hand]],
        "present": [envelope_hand, [(352-x,y) for x,y in envelope_hand]],
        "write": [
            [(86,321),(87,311),(92,303),(99,296),(108,291),(114,290),(119,293),
             (125,297),(129,301),(136,302),(138,305),(138,311),(135,317),(132,319),
             (128,320),(129,324),(125,326),(121,325),(118,328),(110,329),(103,329),
             (98,328),(93,327)],
            [(231,324),(232,319),(238,313),(244,306),(254,303),(263,301),(272,302),
             (280,305),(285,309),(286,315),(283,321),(277,326),(269,327),(260,327),
             (255,330),(248,329),(243,331),(240,329),(235,329)]
        ]
    }
    groups = doc.create_group(name="Gestures - enable one group")
    for name,frame in POSE_FRAMES.items():
        pixels = rgba(folder / (frame + ".png"))
        box = Image.fromarray(pixels[:,:,3]).getbbox()
        if not box or (box[1] < 200 and box[3]-box[1] > 1000):
            raise ValueError("Expected an isolated gesture foreground: " + frame)
        group = groups.create_group(name=name.title())
        stack = Stack(pixels)
        scale = pixels.shape[1] / 350
        grips = np.zeros(pixels.shape[:2],np.uint8)
        def detach(label, contour):
            outline = traced(pixels.shape[:2],np.asarray(contour)*scale)
            edge = np.rint(matte(pixels,contour,scale,6)*255).astype(np.uint8)
            mask = np.where(cv2.dilate(grips,np.ones((15,15),np.uint8))>0,outline,edge)
            fill_prop_under_hand(stack.paint,pixels,outline,grips)
            stack.peel(name,label,mask,12)
        if name == "wave":
            # The native wave foreground already cuts all five fingers out of the hair.
            mask = np.zeros(pixels.shape[:2],np.uint8)
            mask[530:796,262:507] = 255
            stack.peel(name,"Open hand",mask,9)
        else:
            for side, contour in zip(("L","R"),hands[name]):
                mask = hand_mask(pixels,contour,scale)
                grips = np.maximum(grips,mask)
                stack.peel(name,"Hand "+side,mask,200)
            if name == "desk":
                detach("Mouse",[(37,333),(44,324),(63,318),(74,321),(81,329),
                                (84,340),(82,346),(71,349),(47,349),(38,344)])
                detach("Keyboard",[(94,338),(103,326),(244,326),(251,328),
                                    (260,339),(258,347),(95,347)])
            elif name == "write":
                detach("Pen",[(102,274),(106,272),(110,277),(116,284),(137,321),
                              (140,330),(137,328),(132,323),(106,284),(102,280)])
                detach("Open lined notebook",
                       [(62,344),(75,327),(79,319),(100,316),(165,314),(176,316),
                        (180,319),(191,315),(216,314),(255,316),(264,320),
                        (287,344),(287,347),(179,348),(174,347),(62,347)])
            else:
                if name == "read":
                    detach("Book",[(126,247),(131,242),(144,242),(159,247),(173,254),(176,256),
                                   (181,253),(195,246),(212,241),(220,242),(225,246),(223,305),
                                   (181,315),(176,316),(130,306)])
                else:
                    detach("Envelope",[(129,255),(135,253),(212,253),(219,255),(219,300),(129,300)])
        lower = Image.fromarray(stack.paint)
        lb = lower.getchannel("A").getbbox()
        insert(group,"Sleeves and foreground",lower.crop(lb),lb[0],lb[1])
        for _,label,x,y,image in reversed(stack.layers):
            insert(group,label,image,x,y)
        group.visible = False


def build(args):
    root = Path(__file__).resolve().parents[1]
    declarations = json.loads((Path(__file__).with_name("psd-parts.json")).read_bytes())
    runtime = json.loads((root / "albiseo/parts.json").read_bytes())
    sprites = root / "characters/altangee-ribbon/gestures/sprites"
    portrait = rgba(args.portrait)
    size = portrait.shape[:2]
    if size != (1254,1254):
        raise ValueError("Contours are registered to 1254 x 1254 artwork")
    stack = Stack(portrait)
    def cut(group, name, outline, band, overlap):
        rough = traced(size, outline)
        stack.peel(group, name, refine(portrait, rough, band) if band else rough, overlap)

    cut("Hair accessories","Inner chocolate ribbon tail",
        [[882,529],[896,537],[903,504],[907,473],[915,473],[921,522],
         [934,646],[930,650],[880,611]],2,10)
    cut("Hair accessories","Outer chocolate ribbon tail",
        [[921,471],[928,473],[934,504],[947,532],[960,520],[969,548],[983,599],
         [947,647],[942,636],[934,573],[927,531]],2,10)
    cut("Hair accessories","Tied ribbon and butter tips",declarations["bow"],4,16)
    for n,poly in enumerate(([[428,324],[433,322],[486,356],[489,363],[483,367],[427,330]],
                            [[411,360],[416,358],[474,390],[478,395],[473,400],[409,367]]),1):
        cut("Hair accessories",f"Gold pin {n}",poly,0,18)
    for side in ("l","r"):
        cut("Front locks","Cheek curl "+side.upper(),declarations["front_lock_"+side],10,24)
    cut("Front locks","Loose central fringe",declarations["fringe"],3,13)
    cut("Brows","Left eyebrow",[[445,439],[468,420],[495,407],[518,399],[539,395],[559,394],
        [574,400],[555,399],[532,401],[512,406],[486,412],[462,426]],0,12)
    cut("Brows","Right eyebrow",[[690,400],[705,395],[720,395],[744,398],[766,404],[791,417],
        [811,434],[786,418],[760,409],[740,404],[718,401],[700,400]],0,12)
    cut("Hair cap","Crown curl",[[595,133],[580,110],[571,90],[568,64],[573,42],[587,24],
        [606,11],[635,4],[661,4],[685,12],[705,28],[715,47],[714,62],[708,75],
        [698,84],[687,83],[705,70],[708,55],[704,42],[690,31],[673,28],[652,29],
        [634,36],[617,50],[606,72],[604,97],[608,114],[619,132]],2,10)
    cut("Hair cap","Face-framing fringe and crown",declarations["front_hair"],7,18)

    with ZipFile(args.avatar) as avatar:
        layout = json.loads(avatar.read("built/layers.json"))["layers"]
        rig = json.loads(avatar.read("rig.json"))
        for i, (cx,cy) in enumerate(((542,507),(733,506))):
            group = "Eye "+("L" if i==0 else "R")
            for source, label in (("lash", "Upper lashes"), ("crease","Lid crease"), ("low","Lower lash line")):
                key = f"eye{i}_{source}"
                x,y,w,h = layout[key]
                ref = rgba(BytesIO(avatar.read("built/"+key+".png")))[:,:,3]
                mask = np.zeros(size,np.uint8)
                mask[y:y+h,x:x+w] = np.clip(ref.astype(float)*2.1,0,255).astype(np.uint8)
                stack.peel(group,label,mask,24)
            opening = traced(size,rig["eyes"][i]["opening"])
            iris = np.minimum(ellipse(size,cx,cy,32,40),opening)
            stack.peel(group,"Iris and highlights",iris,120,[247,239,237])
            stack.peel(group,"Eye white",opening,120)
            # Keep original painted skin gradation and small eye-edge pixels on
            # their own plate. Hiding the eye group now exposes unpainted skin
            # over the complete socket as it would with a layered source file.
            socket = ellipse(size, int(rig["face"]["eyeA" if i == 0 else "eyeB"]["cx"]), 505, 82, 54)
            skin = np.median(portrait[554:564,cx-8:cx+8,:3],axis=(0,1)).astype(np.uint8)
            stack.peel(group,"Eye socket edge",socket,160,skin)
        stack.peel("Face","Closed lips",ellipse(size,638,616,28,8),32)
        cut("Face","Face and neck",declarations["face"],7,18)
        for side in ("l","r"):
            cut("Collar","Lace tip "+side.upper(),runtime["collar_"+side]["outline"],3,12)
        cut("Collar","Cream collar and clasp",declarations["collar_closed"],6,16)
        for side in ("l","r"):
            cut("Cardigan","Sleeve "+side.upper(),declarations["cardigan_"+side],10,20)
        cut("Dress","Bodice and under-blouse",declarations["bodice"],9,12)
        doc = PSDImage.new("RGBA",(size[1],size[0]),color=(0,0,0,0))
        # psd-tools creates new RGB+A files with an unlabelled extra channel.
        # Mark that channel as merged transparency before adding the first layer.
        doc._merged_alpha = True
        image = Image.fromarray(stack.paint)
        box = image.getchannel("A").getbbox()
        insert(doc,"Back hair and stray curls",image.crop(box),box[0],box[1])
        groups = {}
        for group,name,x,y,im in reversed(stack.layers):
            if group not in groups:
                groups[group] = doc.create_group(name=group)
            insert(groups[group],name,im,x,y)
        add_pose_foregrounds(doc,args.foregrounds)
        paste_alternatives(doc,avatar,sprites)
        doc.save(args.output)

    # Independent neutral render from layers read back from disk, excluding hidden variants.
    readback = PSDImage.open(args.output)
    merged = Image.new("RGBA",readback.size)
    count = 0
    visible = 0
    largest = 0
    for layer in readback.descendants():
        if not layer.is_group():
            count += 1
            if layer.is_visible():
                im = layer.topil()
                merged.alpha_composite(im,(layer.left,layer.top))
                visible += 1
                largest = max(largest,np.count_nonzero(np.asarray(im.getchannel("A"))))
    actual = np.array(merged)
    opaque = portrait[:,:,3]>128
    delta = abs(actual[:,:,:3].astype(np.int16)-portrait[:,:,:3])
    print("PSD",readback.size,"pixel layers",count,"visible",visible,"groups",sum(l.is_group() for l in readback.descendants()),
          "bytes",args.output.stat().st_size,"largest layer / visible area",round(largest/np.count_nonzero(portrait[:,:,3]),3))
    print("Neutral RGB mean / P99 (visible)",round(float(np.mean(delta[opaque])),4),np.percentile(delta[opaque],99),
          "max alpha error",abs(actual[:,:,3].astype(np.int16)-portrait[:,:,3]).max())
    if args.foregrounds:
        gestures = next(group for group in readback if group.name.startswith("Gestures"))
        for pose in gestures:
            assert not pose.visible
            assembled = Image.new("RGBA",readback.size)
            for item in pose:
                assembled.alpha_composite(item.topil(),(item.left,item.top))
            authored = rgba(args.foregrounds / (POSE_FRAMES[pose.name.lower()] + ".png"))
            area = authored[:,:,3]>128
            diff = abs(np.array(assembled).astype(np.int16)-authored)
            mean = float(np.mean(diff[:,:,:3][area]))
            print(pose.name,"foreground mean RGB error",round(mean,4))
            if mean>1 or diff[:,:,3].max()>6:
                raise ValueError("Editable pose mismatch: " + pose.name)
    if args.preview:
        merged.save(args.preview)
    if np.mean(delta[opaque]) > 1 or abs(actual[:,:,3].astype(np.int16)-portrait[:,:,3]).max() > 6:
        raise ValueError("Neutral composite mismatch")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("portrait",type=Path)
    p.add_argument("avatar",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--foregrounds",type=Path,help="Optional registered overlays/ from tools/build-body-poses.py")
    p.add_argument("--preview",type=Path)
    build(p.parse_args())

