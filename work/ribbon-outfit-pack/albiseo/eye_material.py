"""Split the approved portrait eyes into a fixed lit sclera and a rigid, complete iris."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def paint_gaze(face, rig, look, layout, materials):
    """Use the same translated iris over a stationary socket in the flat legacy sheets."""
    import cv2
    result=np.array(face)
    travel=rig["view"].get("irisTravel",7)
    room=[]
    for side,eye in enumerate(rig["eyes"]):
        x,_,w,_=layout["layers"][f"eye{side}_ball"]
        atlas=materials[side]
        _,columns=np.where(atlas[atlas.shape[0]//2:,:,3]>=128)
        origin=x-(atlas.shape[1]-w)/2
        space=[origin+columns.min()-eye["x0"],eye["x1"]-origin-columns.max()]
        room.append(np.clip(np.multiply(space,.68),travel*.15,travel))
    departure=min(travel*.75,2*np.min(room))
    for side,eye in enumerate(rig["eyes"]):
        left,right=eye["x0"],eye["x1"]
        top,bottom=np.asarray(eye["top"]),np.asarray(eye["bot"])
        y0,y1=int(np.floor(top.min()))-2,int(np.ceil(bottom.max()))+3
        yy,xx=np.indices((y1-y0,right-left+1),np.float32)
        samples=np.linspace(0,right-left,len(top))
        upper,lower=np.interp(xx,samples,top),np.interp(xx,samples,bottom)
        edge=np.clip(np.minimum(yy+y0-upper-1,lower-yy-y0-1)/3,0,1)[:,:,None]
        t=abs(look[0])
        target=room[side][int(look[0]>=0)]
        dx=np.sign(look[0])*(target*t*t*(3-2*t)+departure*t*(1-t)**2)
        dy=look[1]*travel*.6
        white,iris=np.split(materials[side],2,axis=0)
        rx,ry,rw,rh=layout["layers"][f"eye{side}_ball"]
        ax=(xx+left-rx+(white.shape[1]-rw)/2).astype(np.float32)
        ay=(yy+y0-ry+(white.shape[0]-rh)/2).astype(np.float32)
        socket=cv2.remap(white,ax,ay,cv2.INTER_LINEAR)
        edge*=socket[:,:,3:]/255
        iris=iris.astype(np.float32)/255
        iris[:,:,:3]*=iris[:,:,3:]
        disk=cv2.remap(iris,ax-np.float32(dx),ay-np.float32(dy),cv2.INTER_LINEAR)
        color=disk[:,:,:3]*255+socket[:,:,:3]*(1-disk[:,:,3:])
        crop=result[y0:y1,left:right+1,:3]
        crop[:]=np.rint((1-edge)*crop+edge*color).astype(np.uint8)
    return Image.fromarray(result)


# Points traced along the visible iris rim in each eye-ball crop, left edge then
# right edge. The lid hides the top and bottom, which are reconstructed in polar
# coordinates from the nearest visible arc at the same radius.
RIMS = [
    [(35,12),(32,16),(30,24),(29,32),(30,38),(32,44),(37,52),(45,60),
     (81,60),(88,52),(91,44),(92,38),(92,32),(91,24),(89,18),(86,12)],
    [(20,14),(17,20),(15,28),(15,35),(16,43),(19,52),(26,60),
     (62,60),(70,52),(75,43),(77,35),(77,28),(76,21),(73,14)],
]
PADDING = 12

# Boundary between moving eyelash ink and the long hair crossing its outer
# corner. Authored at 3x to preserve the one-pixel strands of the original.
UPPER_INK = [
    [(36,198),(74,194),(92,181),(124,149),(108,148),(98,139),(96,125),(103,130),(116,135),
     (137,132),(170,113),(182,104),(166,93),(160,82),(174,90),(196,98),(230,86),
     (233,62),(247,80),(265,86),(290,82),(309,83),(310,79),(318,83),(338,92),
     (370,105),(405,129),(442,163),(468,219),(451,211),(428,178),(390,156),
     (347,132),(304,127),(259,129),(223,140),(184,170),(151,200),(140,219),
     (146,243),(167,276),(176,287),(151,270),(120,248),(98,223),(89,215),(73,213),(38,208)],
    [(548,217),(552,189),(583,152),(610,125),(648,102),(683,84),(700,81),
     (715,84),(731,78),(746,59),(753,53),(752,73),(744,86),(782,91),
     (807,83),(821,73),(824,80),(815,95),(844,112),(860,114),(889,106),(899,101),
     (892,111),(878,124),(863,128),(882,144),(900,163),(912,174),(935,187),
     (950,185),(953,193),(930,198),(900,202),(886,222),(857,250),(837,268),
     (841,252),(850,236),(857,205),(854,190),(841,172),(811,151),(787,138),
     (750,127),(713,122),(674,125),(636,135),(608,154),(580,183),(562,201)]
]


def split_ink(art, rects, eye, side):
    names=[f"eye{side}_{k}" for k in ("low","crease","lash")]
    x=min(rects[n][0] for n in names); y=min(rects[n][1] for n in names)
    w=max(rects[n][0]+rects[n][2] for n in names)-x
    h=max(rects[n][1]+rects[n][3] for n in names)-y
    combined=Image.new("RGBA",(w,h))
    for n in names:
        combined.alpha_composite(art[n],(rects[n][0]-x,rects[n][1]-y))
    pixels=np.asarray(combined)
    # Reference image crop origins from the unpadded portrait (not the Albiseo margin).
    px,py=([446,677][side],443)
    coords=[(a-([22,527][side])+3*(px-x),b-18+3*(py-y)) for a,b in UPPER_INK[side]]
    mask=Image.new("L",(3*w,3*h))
    ImageDraw.Draw(mask).polygon(coords,fill=255)
    # Include the subpixel antialias around each spike. The original ball's
    # traced top edge is the dark *underside* of the lash, including the
    # one-pixel arc that otherwise stays on the skin during a blink.
    upper=np.asarray(mask.filter(ImageFilter.MaxFilter(7)).resize((w,h),Image.Resampling.LANCZOS))/255.
    yy,xx=np.indices((h,w))
    column=xx+x
    top=np.interp(column,np.linspace(eye["x0"],eye["x1"],len(eye["top"])),eye["top"])
    under=(column>=eye["x0"]-1)&(column<=eye["x1"]+1)&(yy+y>=top-4.0)&(yy+y<=top+4.5)
    upper=np.maximum(upper,under)
    # The thin copper eyelid crease crosses the dark tips of the lashes.
    # Preserve its pale ink on the skin while only the darker lashes blink.
    # The fade keeps the shared antialiased edge intact at rest.
    red,green,blue=pixels[:,:,:3].astype(np.float32).transpose(2,0,1)
    copper=np.clip((red-148)/25,0,1)*np.clip((green-101)/25,0,1)*np.clip((red-green-11)/12,0,1)
    above=yy+y<top-6
    upper*=1-copper*above
    # The outer hair on either side runs well below the canthus. Only the row
    # of short, painted lower lashes belongs to the lower lid.
    low=(yy+y>=526)&(xx+x>=([496,714][side]))&(xx+x<=([578,779][side]))
    weights=[(1-upper)*low,upper,(1-upper)*(~low)]
    def cut(weight):
        out=pixels.copy();out[...,3]=np.rint(pixels[...,3]*weight)
        out[out[...,3]==0]=0
        return Image.fromarray(out)
    corrected={names[0]:cut(weights[0]), names[1]:Image.new("RGBA",(w,h)), names[2]:cut(weights[1])}
    return corrected,cut(weights[2]),[x,y,w,h]


def _fitted_iris(points):
    pts = np.asarray(points, dtype=float)
    x, y = pts.T
    # Fit the ellipse including the small lean of the painted iris.
    a,b,c,d,e = np.linalg.lstsq(np.stack((x*x,x*y,y*y,x,y), axis=1), np.ones(len(x)),rcond=None)[0]
    quadratic = np.array([[a,b/2],[b/2,c]])
    centre = -np.linalg.solve(quadratic,[d,e])/2
    values, axes = np.linalg.eigh(quadratic/(1+centre@quadratic@centre))
    return centre, axes @ np.diag(1/np.sqrt(values)) @ axes.T


def materials(ball, eye, rect, side):
    original = np.array(ball.convert("RGBA"))
    h,w = original.shape[:2]
    dim = (w+2*PADDING,h+2*PADDING)
    yy,xx = np.indices(dim[::-1],float)
    xx -= PADDING
    yy -= PADDING
    centre, ellipse = _fitted_iris(RIMS[side])
    uv = np.stack((xx-centre[0],yy-centre[1]),axis=-1) @ np.linalg.inv(ellipse)
    radius = np.linalg.norm(uv,axis=-1)
    angle = np.arctan2(uv[...,1],uv[...,0])

    columns = np.linspace(eye["x0"]-rect[0],eye["x1"]-rect[0],len(eye["top"]))
    top = np.interp(xx,columns,np.array(eye["top"])-rect[1])
    bot = np.interp(xx,columns,np.array(eye["bot"])-rect[1])

    def sample(x,y):
        return original[np.clip(np.rint(y).astype(int),0,h-1),np.clip(np.rint(x).astype(int),0,w-1),:3]

    # Continue the painted upper-lid shadow underneath the moving iris. The
    # edge slopes down at the outer canthus; averaging by normalized eye height
    # flattened that slope into a horizontal band.
    painted=sample(xx,yy)
    alpha=np.zeros(xx.shape,np.uint8)
    alpha[PADDING:PADDING+h,PADDING:PADDING+w]=original[...,3]
    visible=(radius>1.055)&(alpha>220)&(yy>=top+1.6)&(yy<=bot-1.6)&(painted.min(axis=2)>139)
    edge=visible&(painted[...,1]>=219)&(painted[...,1]<=238)
    xs=np.unique(xx[edge])
    ys=np.array([np.median(yy[edge&(xx==x)]) for x in xs])
    curve=np.polyfit(xs,ys,2)
    inliers=abs(ys-np.polyval(curve,xs))<3
    curve=np.polyfit(xs[inliers],ys[inliers],2)
    depth=yy-np.polyval(curve,xx)
    bins=np.arange(-48,49,1.5)
    halves=[]
    for half in (xx<centre[0],xx>=centre[0]):
        values=[np.median(painted[mask],axis=0) if mask.any() else [np.nan]*3
                for at in bins for mask in [visible&half&(abs(depth-at)<1.5)]]
        profile=np.asarray(values)
        valid=~np.isnan(profile[:,0])
        halves.append(np.stack([np.interp(depth,bins[valid],profile[valid,k]) for k in range(3)],axis=-1))
    mix=np.clip((xx-columns[0])/(columns[-1]-columns[0]),0,1)[...,None]
    reconstructed=(1-mix)*halves[0]+mix*halves[1]
    # The visible white keeps the original paint and subpixel socket cutout.
    # Only replace the region previously hidden by the iris and its dark rim.
    # The pale fringe of the original iris extends beyond its opaque rim.
    # Do not leave that arc on the stationary white when the iris moves away.
    keep=np.clip((radius-1.12)/.17,0,1)*np.clip((painted.min(axis=2).astype(float)-120)/26,0,1)
    color=reconstructed*(1-keep[...,None])+painted*keep[...,None]
    white=np.empty((*xx.shape,4),np.uint8)
    white[...,:3]=np.clip(color,0,255).astype(np.uint8)
    white[...,3]=alpha

    # Preserve the painted pupil, catchlights and lower reflection in their
    # original positions. Reconstruct only the arcs that the lids originally hid.
    rgb = sample(xx,yy).copy()
    latent = (radius<=1.03) & ((yy<top+1.2) | (yy>bot-1.3))
    remaining = latent.copy()
    for degrees in range(2,181,2):
        if not remaining.any(): break
        for direction in (-1,1):
            phi=angle+np.radians(degrees*direction)
            targets=np.stack((np.cos(phi)*radius,np.sin(phi)*radius),axis=-1)@ellipse+centre
            tx,ty=targets[...,0],targets[...,1]
            t=np.interp(tx,columns,np.array(eye["top"])-rect[1])
            z=np.interp(tx,columns,np.array(eye["bot"])-rect[1])
            use=remaining & (ty>=t+1.6) & (ty<=z-1.6)
            rgb[use]=sample(tx[use],ty[use])
            remaining[use]=False
    iris=np.empty_like(white)
    iris[...,:3]=rgb
    iris[...,3]=np.rint(np.clip((1.009-radius)*33+0.5,0,1)*255).astype(np.uint8)
    iris[iris[...,3]==0]=0
    atlas=Image.new("RGBA",(dim[0],2*dim[1]))
    atlas.paste(Image.fromarray(white),(0,0))
    atlas.paste(Image.fromarray(iris),(0,dim[1]))
    return atlas


def write_eye_materials(folder, rig, layout):
    rects=layout["layers"]
    base=Image.open(folder/"base.png").convert("RGBA")
    for side,eye in enumerate(rig["eyes"]):
        key=f"eye{side}_ball"
        with Image.open(folder/(key+".png")) as ball:
            materials(ball,eye,rects[key],side).save(folder/f"eye{side}_rigid.png")
        names=[f"eye{side}_{k}" for k in ("low","crease","lash")]
        art={n:Image.open(folder/(n+".png")).convert("RGBA") for n in names}
        live,fixed,rect=split_ink(art,rects,eye,side)
        base.alpha_composite(fixed,tuple(rect[:2]))
        for n in names:
            rects[n]=rect.copy()
            live[n].save(folder/(n+".png"))
    base.save(folder/"base.png")
