"""Bake registered arm drawings through their shoulder, elbow, cuff and hand landmarks."""
import cv2
import numpy as np
from PIL import Image

from tool_poses import matte


# Landmarks follow matching material, including the ribbing at each cuff and the
# back of the hand. The hanging hands continue below the original bust crop.
# Each row is shoulder seam ends, outer/inner elbow, crease, three cuff points,
# wrist, knuckles and fingertip group. Coordinates are in the 350-unit drawing.
LANDMARKS = {
    "rest": [
        [(79,268),(106,288),(58,319),(108,315),(78,319),(54,353),(84,348),(118,355),(87,358),(72,366),(91,368),(109,368),(78,376),(96,377)],
        [(270,268),(244,288),(294,319),(241,315),(269,319),(296,353),(266,348),(232,355),(262,358),(277,366),(257,368),(240,368),(271,376),(253,377)]],
    "hover": [
        [(74,279),(105,300),(43,317),(99,316),(65,305),(46,338),(69,316),(89,334),(68,329),(53,332),(66,330),(77,329),(57,345),(77,342)],
        [(282,279),(242,300),(299,316),(243,313),(272,301),(261,336),(248,320),(231,328),(247,330),(235,331),(229,330),(220,331),(225,344),(212,341)]],
    "mouse": [
        [(73,269),(107,295),(13,319),(85,313),(49,293),(29,336),(57,306),(79,328),(56,318),(42,326),(53,322),(63,320),(48,338),(72,332)],
        [(281,270),(242,294),(311,317),(242,308),(276,291),(254,328),(244,305),(230,309),(234,317),(220,315),(206,315),(197,317),(208,331),(189,329)]],
    "keys": [
        [(74,274),(106,296),(52,321),(104,306),(77,302),(100,333),(110,308),(119,314),(112,320),(124,321),(134,318),(144,319),(135,333),(149,331)],
        [(281,270),(242,294),(311,317),(242,308),(276,291),(254,328),(244,305),(230,309),(234,317),(220,315),(206,315),(197,317),(208,331),(189,329)]],
}
LANDMARKS["turn"]=[
    [(68,266),(101,288),(28,317),(93,309),(59,288),(57,329),(71,301),(83,303),
     (70,312),(78,313),(88,311),(96,311),(86,329),(103,326)],LANDMARKS["mouse"][1]]
OUTLINE = {
    "hover":[[(70,281),(73,278),(83,280),(98,289),(104,299),(103,310),(106,325),(102,337),(93,345),(89,345),(87,342),(83,343),(80,345),(77,345),(74,342),(71,345),(68,347),(64,345),(61,343),(58,346),(55,346),(51,341),(49,343),(44,344),(40,339),(40,330),(42,312),(49,303),(55,295),(60,287)],
             [(283,279),(288,291),(293,298),(297,307),(300,318),(299,332),(290,342),(279,345),(260,345),(252,343),(245,340),(242,340),(238,343),(233,346),(228,345),(226,343),(222,346),(218,347),(216,343),(213,345),(210,344),(210,340),(211,334),(216,328),(225,324),(232,322),(236,314),(242,307),(242,299),(252,288),(268,282)]],
    "mouse":[[(79,265),(89,266),(99,276),(109,294),(111,302),(108,314),(96,323),(89,337),(79,339),(78,335),(76,334),(73,332),(71,331),(69,327),(65,324),(61,323),(58,324),(59,330),(58,334),(55,335),(51,331),(48,327),(49,332),(50,337),(47,338),(44,336),(39,329),(39,331),(43,337),(44,339),(42,340),(38,338),(32,337),(23,337),(17,334),(12,326),(12,316),(20,304),(31,298),(43,294),(52,284),(62,275)],
             [(272,268),(280,270),(285,278),(289,286),(300,290),(310,297),(314,308),(313,327),(310,336),(307,339),(259,340),(251,336),(246,330),(238,326),(227,326),(220,325),(216,327),(211,332),(207,332),(204,331),(206,325),(202,330),(199,334),(195,334),(194,333),(195,328),(192,332),(189,334),(185,333),(185,329),(187,325),(182,331),(179,331),(180,327),(184,319),(194,314),(203,310),(219,307),(231,306),(243,297),(241,290),(240,279),(252,276)]],
    "keys":[[(80,274),(91,274),(101,285),(107,295),(110,302),(116,307),(126,310),(135,311),(143,316),(150,320),(154,327),(155,331),(153,333),(150,332),(146,326),(143,323),(147,331),(147,334),(144,335),(141,333),(136,326),(132,323),(137,332),(136,335),(133,335),(130,333),(125,326),(121,324),(126,330),(126,334),(123,335),(118,331),(114,327),(104,329),(99,335),(96,339),(81,340),(69,338),(62,333),(55,332),(48,326),(48,316),(50,303),(58,294),(63,285),(70,281)],
            []],
}
OUTLINE["turn"]=[[(74,259),(91,268),(101,281),(103,296),(108,307),(111,317),
                 (112,321),(110,322),(108,321),(104,317),(100,313),(98,312),
                 (102,319),(104,326),(103,327),(100,327),(97,323),(94,317),(90,314),
                 (89,314),(93,321),(95,329),(94,330),(91,330),(89,327),(84,319),
                 (80,317),(79,317),(82,321),(87,328),(86,330),(84,330),(81,327),
                 (76,321),(73,319),(73,322),(79,328),(79,332),(76,336),(73,337),
                 (69,333),(60,330),(54,328),(49,327),(44,328),(40,330),(37,334),
                 (32,332),(29,329),(27,323),(28,314),(29,309),(30,304),(32,301),
                 (37,298),(38,289),(42,282),(46,278),(48,273),(54,269),(59,267),(65,262)],[]]

# Metacarpophalangeal joint, middle joint and pad of each visible finger,
# traced on the working paintings. The palm and cuff stay on their mark.
DIGITS = {
    "mouse": (((39,325),(39,333),(43,338)), ((45,322),(45,331),(49,336)),
              ((53,320),(54,328),(58,334)), ((63,319),(69,325),(73,331))),
    "turn": (((76,316),(81,323),(85,329)), ((81,311),(89,318),(94,329)),
             ((89,309),(97,316),(103,326)), ((99,311),(106,315),(110,321))),
    "leftKeys": (((117,321),(122,327),(125,333)), ((124,318),(131,324),(136,333)),
                 ((134,317),(141,323),(145,333)), ((144,317),(150,323),(153,331))),
    "rightKeys": (((203,315),(191,321),(185,329)), ((209,314),(198,322),(192,332)),
                  ((218,315),(205,323),(201,332)), ((226,317),(216,323),(210,331))),
}


def smooth(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def load(path):
    return np.array(Image.open(path).convert("RGBA"))


def premult(paint):
    color = paint.astype(np.float32)
    color[:, :, :3] *= color[:, :, 3:4] / 255
    return color


def straight(color):
    result = color.copy()
    result[:, :, :3] *= 255 / np.maximum(result[:, :, 3:4], .01)
    return np.rint(result).clip(0,255).astype(np.uint8)


def composite(back, front):
    return front + back * (1 - front[:, :, 3:4] / 255)


def prepare(paint, coverage):
    """Extend the edge ink under transparent texels and retain a single contour."""
    covered = coverage > .48
    outside, nearest = cv2.distanceTransformWithLabels((~covered).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    inside = cv2.distanceTransform(covered.astype(np.uint8), cv2.DIST_L2, 5)
    rgb = np.where(covered[:, :, None], paint[:, :, :3], paint[:, :, :3][covered][nearest-1])
    return np.dstack([rgb, np.clip(128 + (inside-outside)*3,-10000,10000)]).astype(np.float32)


def warp_map(points, source, px, py):
    """Inverse local similarity: the cuff steers the connected hand, without a cut joint."""
    if np.array_equal(points, source):
        return px, py
    a = points.astype(np.float32)
    b = source.astype(np.float32)
    dx = px[:, :, None] - a[:,0]
    dy = py[:, :, None] - a[:,1]
    w = (dx*dx + dy*dy + .3) ** (-1.65)
    w /= w.sum(axis=2, keepdims=True)
    ox, oy = w @ a[:,0], w @ a[:,1]
    tx, ty = w @ b[:,0], w @ b[:,1]
    # Fit a rotation around the weighted local joint centres. A small bounded
    # foreshortening permits the hand to turn in the picture plane.
    ux, uy = a[:,0]-ox[:,:,None], a[:,1]-oy[:,:,None]
    vx, vy = b[:,0]-tx[:,:,None], b[:,1]-ty[:,:,None]
    cos = (w*(ux*vx+uy*vy)).sum(axis=2)
    sin = (w*(ux*vy-uy*vx)).sum(axis=2)
    norm = np.maximum(np.sqrt(cos*cos+sin*sin),1e-6)
    scale = np.clip(norm / np.maximum((w*(ux*ux+uy*uy)).sum(axis=2),1e-6), .8, 1.2)
    cos, sin = cos/norm*scale, sin/norm*scale
    dx, dy = px-ox, py-oy
    return tx+cos*dx-sin*dy, ty+sin*dx+cos*dy


class DeskArms:
    def __init__(self, neutral, mouse, keybed, poses):
        self.scale = neutral.shape[1]/350
        self.top = round(245*self.scale)
        self.neutral = neutral
        self.rows = slice(self.top,None)
        self.mouse = mouse
        self.keys = load(poses/"keys.png")
        self.hover = load(poses/"desk-hover.png")
        turn = load(poses/"key-turn.png")
        self.crop = self.neutral[self.rows].shape[:2]
        self.paints = [dict(), dict()]
        self.landmarks = [dict(),dict()]
        garment = poses.parent/"garment"
        plate = premult(neutral[self.rows])
        under = premult(load(garment/"under.png")[self.rows])
        self.small = []
        for side,letter in enumerate(("l","r")):
            neutral_sleeve = load(garment/f"neutral-{letter}.png")[self.rows]
            yy,xx = np.indices(self.crop,dtype=np.float32)
            xx,yy=xx/self.scale,(yy+self.top)/self.scale
            local = xx if not side else 350-xx
            # Upper wrap stays over the shoulder; sleeve emerges from underneath it.
            split = 267 + np.clip(local-73,0,46)*.58
            gate = smooth((yy-split+2)/4)
            neutral_opacity = neutral_sleeve[:,:,3].astype(np.float32)/255*gate
            # Leave a backing under the shoulder seam. It is exposed when the
            # shoulder rotates outward, above the crossing elbow and cuff.
            removal=neutral_opacity*smooth((yy-split-27)/10)
            plate = plate*(1-removal[:,:,None])+under*removal[:,:,None]
            data={"rest": (neutral_sleeve,neutral_opacity)}
            for name,bitmap in (("hover",self.hover),("mouse",mouse),("turn",turn),("keys",self.keys)):
                if name in ("keys","turn") and side:
                    data[name] = data["mouse"]
                    continue
                # GrabCut preserves the painted silhouette between fingertip and key.
                outline=OUTLINE[name][side]
                mask=matte(bitmap,outline,self.scale,5)[self.rows]*gate*bitmap[self.rows,:,3]/255
                data[name]=(bitmap[self.rows],mask)
            for name,(bitmap,mask) in data.items():
                self.paints[side][name]=prepare(bitmap,mask)
                self.landmarks[side][name]=np.array(LANDMARKS[name][side],np.float32)
            # Adjacent legs of this mesh are connected all the way around the
            # elbow. Sampling a coarser registration grid only affects lookup cost.
            x0,x1=(0,175) if not side else (175,350)
            self.small.append(np.meshgrid(np.linspace(x0,x1,177,dtype=np.float32),np.linspace(self.top/self.scale,350,108,dtype=np.float32)))
        self.plate=plate
        self.board,self.shell=self.make_board(keybed)

    def make_board(self,keybed):
        s=self.scale
        keys=self.keys[self.rows]
        yy,xx=np.indices(self.crop,dtype=np.float32)
        x,y=xx/s,(yy+self.top)/s
        table=smooth((y-339)/.65)*smooth((x-10)/.8)*smooth((332-x)/.8)
        wood=np.repeat(keybed[self.rows,round(317*s):round(317*s)+1],self.crop[1],axis=1)
        surface=premult(wood)*table[:,:,None]
        def place(image,coords):
            mask=matte(image,coords,s,3)[self.rows]
            return premult(image[self.rows])*mask[:,:,None]
        board=[(95,340),(96,336),(104,326),(243,326),(249,330),(259,339),(260,345),(258,347),(98,347),(95,345)]
        mouse=[(37,339),(38,333),(42,328),(47,324),(52,322),(59,322),(66,323),(73,326),(78,330),(81,335),(82,340),(80,345),(74,347),(48,347),(41,345)]
        return composite(surface,place(keybed,board)),place(self.keys,mouse)

    def arm(self, side, start, end, t, slide=0):
        a,b=self.landmarks[side][start],self.landmarks[side][end]
        transfer=side==0 and start in ("mouse","turn") and end in ("turn","keys")
        if not side and start in ("mouse","turn","keys") and end in ("mouse","turn","keys"):
            def hand_landmarks(points,name):
                traced=DIGITS["leftKeys" if name=="keys" else name]
                return np.vstack((points[:9],np.asarray(traced,np.float32).reshape(-1,2)))
            a,b=hand_landmarks(a,start),hand_landmarks(b,end)
        p=a+(b-a)*t
        # Elbow leads the reach; distal joints follow a curved route above the keys.
        lift = 0 if np.array_equal(a,b) else np.sin(np.pi*t)
        p[2:5,1] -= (1.5 if start=="rest" else .8)*lift
        p[5:,1] -= (5 if transfer else 2.4)*lift
        if slide and side==0:
            p[2:5,0] += slide*.22
            p[5:,0] += slide
        ix,iy=self.small[side]
        x0=0 if side==0 else self.crop[1]//2
        width=self.crop[1]//2 if side==0 else self.crop[1]-x0
        if transfer:
            toward=p[[11,14,17,20]].mean(axis=0)-p[8]
            toward/=np.linalg.norm(toward)
        def glove_mask(x,y):
            u,v=x-p[8,0],y-p[8,1]
            return smooth((u*toward[0]+v*toward[1]+30)/7)*smooth((72-np.hypot(u,v))/9)
        def sample(name,origin):
            if np.array_equal(p,origin):
                raw=self.paints[side][name][:,x0:x0+width]
                return raw,(np.indices(raw.shape[:2],dtype=np.float32)[0]+self.top)/self.scale
            mx,my=warp_map(p,origin,ix,iy)
            if start=="rest" and name=="hover":
                # The hanging palm lives below the original crop. Its fingers
                # emerge together with the wrist rotation in the hover drawing.
                # Do not extrapolate individual fingertip shapes from that crop.
                to_tips=p[12:14].mean(axis=0)-p[8]
                from_tips=origin[12:14].mean(axis=0)-origin[8]
                to_tips/=np.linalg.norm(to_tips)
                from_tips/=np.linalg.norm(from_tips)
                cos=float(np.dot(to_tips,from_tips))
                sin=float(to_tips[0]*from_tips[1]-to_tips[1]*from_tips[0])
                u,v=ix-p[8,0],iy-p[8,1]
                palm=smooth((u*to_tips[0]+v*to_tips[1]+7)/6)*smooth((39-np.hypot(u,v))/8)
                mx=mx*(1-palm)+(origin[8,0]+cos*u-sin*v)*palm
                my=my*(1-palm)+(origin[8,1]+sin*u+cos*v)*palm
            if transfer:
                # Three separately painted grip angles. Keep each hand and
                # cuff intact during the reach, rotating about the wrist.
                direction=origin[[11,14,17,20]].mean(axis=0)-origin[8]
                direction/=np.linalg.norm(direction)
                angle=np.clip(np.arctan2(toward[0]*direction[1]-toward[1]*direction[0],np.dot(toward,direction)),-.2,.2)
                cos,sin=np.cos(angle),np.sin(angle)
                u,v=ix-p[8,0],iy-p[8,1]
                glove=glove_mask(ix,iy)
                mx=mx*(1-glove)+(origin[8,0]+cos*u-sin*v)*glove
                my=my*(1-glove)+(origin[8,1]+sin*u+cos*v)*glove
            maps=[cv2.resize(np.asarray(grid,np.float32),(width,self.crop[0]),interpolation=cv2.INTER_CUBIC) for grid in (mx,my)]
            return cv2.remap(self.paints[side][name],maps[0]*self.scale,maps[1]*self.scale-self.top,cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_REPLICATE),maps[1]
        first,first_y=sample(start,a)
        if t==0 and not (start=="rest" and end!="rest"):
            return self.solid(first)
        if t==1:
            return self.solid(sample(end,b)[0])
        second,second_y=sample(end,b)
        hand_view=first if t<.5 else second
        reveal=smooth((second_y-320)/5) if start=="rest" else None
        clean_fingers=second
        if not np.array_equal(a,b):
            # Correct the residual motion of ink between registered drawings.
            # Both samples now describe the same knuckle, cuff rib or crease.
            def gray(paint):
                alpha=np.clip((paint[:,:,3]-128)/3+.5,0,1)
                return np.uint8(np.clip(cv2.cvtColor(paint[:,:,:3],cv2.COLOR_RGB2GRAY)*alpha+118*(1-alpha),0,255))
            g0,g1=gray(first),gray(second)
            yy,xx=np.indices(g0.shape,dtype=np.float32)
            def align(paint,g,h,portion):
                flow=cv2.calcOpticalFlowFarneback(g,h,None,.5,4,23,4,7,1.5,0)
                return cv2.remap(paint,xx-flow[:,:,0]*np.float32(portion),yy-flow[:,:,1]*np.float32(portion),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            first,second=align(first,g0,g1,t),align(second,g1,g0,1-t)
            if reveal is not None:
                second=second*(1-reveal[:,:,None])+clean_fingers*reveal[:,:,None]
        # Introduce the foreshortened material from the shoulder outward. A
        # stroke of ink is represented once while fingers change viewing angle.
        seam=.15+.53*np.clip((first_y-271)/67,0,1)
        mix=smooth((t-seam)/.23)
        if start=="rest":
            # The new hand enters from beyond the painted bust. Its colour and
            # shape are known in the intermediate drawing, unlike the cropped rest.
            mix=np.maximum.reduce([mix,smooth((first_y-338)/6),reveal])
        mix=mix[:,:,None]
        ink=first*(1-mix)+second*mix
        if transfer:
            # Cloth folds can interpolate, but the spaces between four fingers
            # must show the actual surface behind them, never a second hand.
            yy,xx=np.indices(ink.shape[:2],dtype=np.float32)
            glove=glove_mask(xx/self.scale,(yy+self.top)/self.scale)[:,:,None]
            ink=ink*(1-glove)+hand_view*glove
        return self.solid(ink)

    @staticmethod
    def solid(ink):
        opacity=np.clip((ink[:,:,3:4]-128)/3+.5,0,1)
        rgb=ink[:,:,:3]*opacity
        return np.concatenate((rgb,255*opacity),axis=2)

    def stage(self,start,end,t,arrival=1,slide=0,flexes=()):
        if start=="rest" and t==0:
            self.owned=np.zeros(self.crop,np.uint8)
            return self.neutral.copy()
        # The keyboard, empty mouse shell and tabletop are one rigid plane.
        drop=round((1-smooth(arrival))*38*self.scale)
        shell=self.shell
        if slide:
            shell=cv2.warpAffine(shell,np.float32([[1,0,slide*self.scale],[0,1,0]]),(shell.shape[1],shell.shape[0]))
        furniture=composite(self.board,shell)
        board=np.zeros_like(furniture)
        if drop:
            if drop<len(board): board[drop:]=furniture[:-drop]
        else: board=furniture
        # These are the actual projected materials. Carry their coverage to
        # the packer so a pale knuckle cannot be mistaken for the hair below it.
        self.owned=np.rint(board[:,:,3]).clip(0,255).astype(np.uint8)
        out=composite(self.plate,board)
        for side in (0,1):
            part=self.arm(side,start,end,t,slide)
            if flexes:
                part=self.flex(part,side,start,flexes[side])
            x=0 if side==0 else out.shape[1]//2
            strip=self.owned[:,x:x+part.shape[1]]
            np.maximum(strip,np.rint(part[:,:,3]).clip(0,255).astype(np.uint8),out=strip)
            out[:,x:x+part.shape[1]]=composite(out[:,x:x+part.shape[1]],part)
        frame=self.neutral.copy()
        frame[self.rows]=straight(out)
        return frame

    def save_ownership(self,folder,name):
        matte=Image.new("L",(self.neutral.shape[1],self.neutral.shape[0]))
        matte.paste(Image.fromarray(self.owned),(0,self.top))
        matte.save(folder/f"{name}.png",compress_level=3)

    def pickup(self,t):
        if t<=.57:
            return self.stage("rest","hover",smooth(t/.57),smooth(t))
        return self.stage("hover","mouse",smooth((t-.57)/.43),smooth(t))

    def reach_keys(self,t):
        # The open hand turns in depth as it travels past the clear mouse.
        # Its intermediate is a separately drawn view of the bent fingers.
        if t<=.5:
            return self.stage("mouse","turn",t*2)
        return self.stage("turn","keys",(t-.5)*2)

    def flex(self,hand,side,pose,amounts):
        if not any(amounts):
            return hand
        name="rightKeys" if side else "leftKeys" if pose=="keys" else "mouse"
        digits=np.asarray(DIGITS[name],np.float32)
        src=digits.reshape(-1,2)
        dst=digits.copy()
        for finger,(base,joint,tip) in enumerate(digits):
            amount=amounts[finger]
            # Curl toward the resting palm in depth. The proximal hinge travels
            # less than the distal pad, which clears the cap before each stroke.
            dst[finger,1]=joint+np.float32([-.06*(joint[0]-base[0]),-1.05])*amount
            dst[finger,2]=tip+np.float32([-.13*(tip[0]-base[0]),-3])*amount
        lo=np.floor(src.min(axis=0)-7).astype(int)
        hi=np.ceil(src.max(axis=0)+7).astype(int)
        fixed=[(x,yy) for x in range(lo[0],hi[0]+1,5) for yy in (lo[1],hi[1])]
        fixed.extend((xx,y) for y in range(lo[1],hi[1]+1,5) for xx in (lo[0],hi[0]))
        a=np.vstack([src,fixed]).astype(np.float32)
        b=np.vstack([dst.reshape(-1,2),fixed]).astype(np.float32)
        x0=0 if not side else self.crop[1]//2
        xmin,ymin=np.rint(lo*self.scale).astype(int)-[x0,self.top]
        xmax,ymax=np.rint(hi*self.scale).astype(int)-[x0,self.top]
        yy,xx=np.mgrid[ymin:ymax,xmin:xmax].astype(np.float32)
        mx,my=warp_map(b,a,(xx+x0)/self.scale,(yy+self.top)/self.scale)
        out=hand.copy()
        out[ymin:ymax,xmin:xmax]=cv2.remap(hand,mx*self.scale-x0,my*self.scale-self.top,cv2.INTER_LINEAR)
        return out

    def cels(self):
        for i in range(21):
            yield f"deskIn{i:02}",self.pickup(i/20)
        yield "type1",self.reach_keys(0)
        for i in range(1,9):
            yield f"typeIn{i:02}",self.reach_keys(i/8)
        for phase in range(12):
            def taps(times):
                return tuple(max(0,1-min((phase-hit)%12,(hit-phase)%12)/2) if hit is not None else 0 for hit in times)
            # Offset both wrists' keystrokes and leave the ring or little finger
            # in contact to support the hand. Start/end at the two-hand home pose.
            flexes=(taps((None,3,8,None)),taps((5,10,None,None)))
            yield f"tap{phase:02}",self.stage("keys","keys",0,flexes=flexes)
        still=(0,0,0,0)
        for name,values in (("mouse0",(0,0,0,.62)),("mouse2",(0,0,0,-.48)),
                            ("wheel1",(0,0,.44,0)),("wheel2",(0,0,.94,0))):
            yield name,self.stage("mouse","mouse",0,flexes=(values,still))
        for i in range(1,4):
            yield f"drag{i}",self.stage("mouse","mouse",0,slide=2.3*i)
