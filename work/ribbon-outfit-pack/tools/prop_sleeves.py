"""Register the two sleeve drawings, then raise the single painted grip on their cuff path."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from desk_motion import composite, load, premult, prepare, smooth, straight, warp_map

# Coordinates on the 350-unit drawing: shoulder seam, outer elbow, inner elbow,
# prominent knit crease, outside/inside of the gathered cuff and wrist.
REST = [(81,269),(105,285),(52,336),(111,336),(80,327)]
TARGET = {
    "read": [(81,269),(105,285),(58,331),(126,342),(77,315),(108,312),(134,322),(126,310)],
    "present": [(81,269),(105,285),(58,333),(126,345),(79,322),(109,319),(134,327),(124,317)],
    "write": [(79,266),(106,281),(29,319),(89,326),(49,301),(83,324),(103,300),(94,311)],
}
RIGHT_WRITE = [(271,264),(241,281),(314,319),(267,328),(297,299),(278,326),(261,302),(274,312)]

def arm_map(origin, dest, px, py, scale, size, top, xoff):
    u,v=warp_map(dest,origin,px,py)
    width,height=size
    uv=cv2.resize(np.dstack((u,v)),(width,height),interpolation=cv2.INTER_CUBIC)
    uv*=scale
    uv[:,:,0]-=xoff
    uv[:,:,1]-=top
    return uv

def solid(material):
    opacity=np.clip((material[:,:,3:4]-128)/3+.5,0,1)
    return np.concatenate((material[:,:,:3]*opacity,255*opacity),axis=2)

def align_folds(first, second, mix):
    # After landmark registration, follow the remaining short motion of the ink
    # between drawings. Spare the solid silhouette when aligning internal folds.
    shape=first.shape[:2]
    grid_y,grid_x=np.indices(shape,dtype=np.float32)
    def gray(material):
        alpha=np.clip((material[:,:,3]-128)/3+.5,0,1)
        rgb=cv2.cvtColor(material[:,:,:3],cv2.COLOR_RGB2GRAY)
        return cv2.resize((rgb*alpha+155*(1-alpha)).astype(np.uint8),None,fx=.5,fy=.5)
    def sample(material,a,b,weight):
        flow=cv2.calcOpticalFlowFarneback(a,b,None,.5,4,19,4,7,1.5,0)
        flow=cv2.resize(flow,(shape[1],shape[0]),interpolation=cv2.INTER_CUBIC)*2
        return cv2.remap(material[:,:,:3],grid_x-flow[:,:,0]*weight,
                         grid_y-flow[:,:,1]*weight,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    a,b=gray(first),gray(second)
    early=sample(first,a,b,mix)
    late=sample(second,b,a,1-mix)
    # Follow one crease as its shadow moves. Mixing both drawings' dark
    # strokes equally makes two cuffs visible around the middle of a pickup.
    amount=mix[:,:,None]
    broad0=cv2.GaussianBlur(early,(0,0),5)
    broad1=cv2.GaussianBlur(late,(0,0),5)
    detail=smooth((amount-.38)/.24)
    pigment=broad0*(1-amount)+broad1*amount+(early-broad0)*(1-detail)+(late-broad1)*detail
    distance=first[:,:,3]*(1-mix)+second[:,:,3]*mix
    return solid(np.dstack((pigment,distance)))

GARMENT = Path(__file__).resolve().parents[1]/"characters/altangee-ribbon/gestures/garment"
LIFT = {"read":110,"present":105,"write":79}

def grip_mask(wardrobe, family):
    grip=np.array(Image.open(GARMENT/(family+"-grip.png")).convert("L"))
    x=wardrobe.xp[0]
    if family=="read":
        top_edge=np.interp(x,[125,130,136,150,165,175,185,200,215,222,226],
                           [248,246,245,247,251,257,251,247,245,246,248])
        grip=np.rint(grip*smooth((wardrobe.yp-top_edge+0.35)/.7)).astype(np.uint8)
    elif family=="present":
        grip=np.rint(grip*smooth((wardrobe.yp-254.3)/.6)).astype(np.uint8)
    return grip

def offer_map(x, y, i):
    weight = np.clip((y - 870) / 80, 0, 1) * np.exp(-((x - 624) / 410) ** 6) * i
    return (x - (x-624)*.025*weight).astype(np.float32), (y - ((y-1070)*.022-9)*weight).astype(np.float32)

def pen_matrix(i):
    transform = cv2.getRotationMatrix2D((500,1182), (i-1)*.4, 1)
    transform[:,2] += [(i-1)*5,(1-i)*1.25]
    return transform

def write_grip_ownership(wardrobe, folder):
    """The carried paint stays in front even where skin happens to match a hair texture."""
    folder.mkdir(parents=True, exist_ok=True)
    for family, distance in LIFT.items():
        grip = grip_mask(wardrobe, family)
        height, width = grip.shape
        def save(name, alpha):
            Image.fromarray(alpha).save(folder/(name+".png"))
        for i in range(1, 15):
            dy = wardrobe.scale*distance*(1-smooth(i/14))
            save(f"{family}In{i:02}", cv2.warpAffine(grip,np.float32([[1,0,0],[0,1,dy]]),(width,height)))
        if family == "read":
            save("read",grip)
        elif family == "present":
            y,x=np.indices(grip.shape,dtype=np.float32)
            for i in range(3):
                save(f"present{i}",cv2.remap(grip,*offer_map(x,y,i),cv2.INTER_LINEAR))
        else:
            pen=grip.copy()
            pen[:,width//2:]=0
            for i in range(3):
                moving=cv2.warpAffine(pen,pen_matrix(i),(width,height))
                moving[:,width//2:]=grip[:,width//2:]
                save(f"write{i}",moving)

def lift_prop(wardrobe,family,rest,held,under,surface):
    scale=wardrobe.scale
    top=round(235*scale)
    height,width=rest.shape[:2]
    rows=slice(top,None)
    yy=wardrobe.yp[rows]
    root=GARMENT
    grip=grip_mask(wardrobe,family)
    out0=premult(rest[rows])
    out1=premult(held[rows])
    backing=premult(under[rows])
    coverage=rest[rows,:,3:4].astype(np.float32)/255
    backing*=coverage
    arms=[]
    source=out0.copy()
    lift=LIFT[family]
    for side,mask in enumerate(wardrobe.masks[family][:2]):
        region=slice(0,width//2) if side==0 else slice(width//2,width)
        xoff=region.start
        local=wardrobe.xp[rows,region]
        if side: local=350-local
        seam=267+np.clip(local-73,0,44)*.52
        gate=smooth((yy[:,region]-seam+3)/6)
        neutral=load(root/("neutral-r.png" if side else "neutral-l.png"))[rows,region]
        locks=wardrobe.locks[rows,region].astype(np.float32)/255
        alpha=neutral[:,:,3].astype(np.float32)/255*gate*(1-locks)
        source[:,region]=source[:,region]*(1-alpha[:,:,None])+backing[:,region]*alpha[:,:,None]
        target_mask=mask[rows,region].astype(np.float32)/255*gate*held[rows,region,3]/255
        change=np.max(abs(held[rows,region,:3].astype(np.int16)-rest[rows,region,:3]),axis=2)
        still_lock=locks*np.clip((42-change)/26,0,1)
        target_mask*=1-still_lock
        # Continue fabric under the hand so the wrist has a painted overlap.
        neutral_material=prepare(neutral,alpha)
        target_paint=held[rows,region].copy()
        hidden=(grip[rows,region]>64)&(target_mask>.1)
        target_paint[:,:,:3]=cv2.inpaint(target_paint[:,:,:3].copy(),hidden.astype(np.uint8),5,cv2.INPAINT_TELEA)
        target_material=prepare(target_paint,target_mask)
        dest=np.array(TARGET[family] if not side or family!="write" else RIGHT_WRITE,np.float32)
        initial=np.array(REST,np.float32)
        if side:
            initial[:,0]=350-initial[:,0]
            if family!="write":dest[:,0]=350-dest[:,0]
        initial=np.vstack([initial,dest[5:]+[0,lift]]).astype(np.float32)
        px,py=np.meshgrid(np.linspace((xoff+.5)/scale,(region.stop-.5)/scale,176,dtype=np.float32),
                          np.linspace((top+.5)/scale,(height-.5)/scale,117,dtype=np.float32))
        arms.append((region,px,py,initial,dest,neutral_material,target_material))
    grip_paint=out1*grip[rows,:,None].astype(np.float32)/255
    table=premult(surface[rows])
    def move_down(image,dy):
        return cv2.warpAffine(image,np.float32([[1,0,0],[0,1,dy]]), (width,height-top),flags=cv2.INTER_LINEAR)
    def draw(t):
        stage=source.copy()
        if family=="write":
            stage=composite(stage,move_down(table,40*scale*(1-smooth(min(1,t/.85)))))
        for region,px,py,a,b,material0,material1 in arms:
            width_side=region.stop-region.start
            points=a+(b-a)*t
            points[2:5,1]-=2*np.sin(np.pi*t)
            def sample(paint,key):
                uv=arm_map(key,points,px,py,scale,(width_side,height-top),top,region.start)
                return cv2.remap(paint,uv,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),uv[:,:,1]
            first,from_y=sample(material0,a)
            second,_=sample(material1,b)
            mix=np.maximum(t,smooth((from_y+top-345*scale)/(5*scale)))
            arm=align_folds(first,second,mix) if 0<t<1 else solid(first if t==0 else second)
            stage[:,region]=composite(stage[:,region],arm)
        return stage
    # Register the projected cloth to the exact ink at both ends. This also
    # preserves the authored tabletop, collar and forelocks at hand contact.
    at_rest=draw(0)
    at_hold=composite(draw(1),grip_paint)
    for idx in range(1,15):
        if idx==14:
            yield family+"In14",held
            continue
        t=float(smooth(idx/14))
        frame=draw(t)
        frame+=(out0-at_rest)*(1-smooth(t/.28))
        # World-space registration belongs underneath the moving hand. Adding
        # it on top draws a stationary copy of the final finger lines on skin.
        fixed_ink=1-grip[rows,:,None].astype(np.float32)/255
        frame+=(out1-at_hold)*fixed_ink*smooth((t-.68)/.32)
        frame=composite(np.clip(frame,0,255),move_down(grip_paint,scale*lift*(1-t)))
        result=rest.copy()
        result[rows]=straight(np.clip(frame,0,255))
        yield f"{family}In{idx:02d}",result
