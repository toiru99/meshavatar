"""Bake a shoulder/elbow/wrist greeting from registered painted breakdowns.

Each drawing supplies the knit over the upper arm, the bent sleeve with its
cuff, and the hand. A forearm approaching the camera has a shorter projected
length than one held upright. The hand has its own pitch as the palm turns.
"""
from pathlib import Path
import json
import math

import cv2
import numpy as np
from PIL import Image


SCALE = 1254 / 500
ASSETS = Path(__file__).resolve().parents[1] / 'characters/altangee-ribbon/gestures'
KEYS = ('rest', 'low', 'turn', 'mid', 'high')
TIMES = np.array([0, .32, .53, .76, 1.])
# The frame is a bust crop. The resting wrist and fingertips continue below it.
REST_JOINTS = [(128,341), (109,456), (84,561), (79,597)]
PATCH = (0, 485, 690, 1254)
TEX = 512
# Palm pivots and fingertip correspondences in pinky-to-index order, then thumb.
# The thumb is tucked behind the other fingers in the two low drawings.
FINGERS = [
    [(177,493),(185,497),(194,492),(203,482)],
    [(231,404),(238,395),(243,383),(240,370)],
    [(149,312),(166,297),(183,287),(193,281),(192,315)],
    [(113,257),(120,235),(132,224),(151,223),(190,254)],
]


def rgba(image):
    return np.array(image.convert('RGBA'), dtype=np.uint8)


def premult(image):
    p = image.astype(np.float32)
    p[:,:,:3] *= p[:,:,3:4] / 255
    return p


def straight(p):
    out = p.copy()
    out[:,:,:3] *= 255 / np.maximum(out[:,:,3:4], .01)
    return np.rint(out).clip(0,255).astype(np.uint8)


def over(back, front):
    return front + back * (1 - front[:,:,3:4] / 255)


def polar(a,b):
    v = b-a
    return math.atan2(v[1],v[0]), float(np.linalg.norm(v))


def direction(angle):
    return np.array([math.cos(angle),math.sin(angle)])


def bone_matrix(kind, joints):
    # Convert 500px proof-sheet coordinates to a bone's texture coordinates.
    if kind=='shoulder':
        return np.array([[2.10,0,-71],[0,2.10,-560]], dtype=float)
    a,b = joints[1:3] if kind=='forearm' else joints[2:4]
    theta,length = polar(a,b)
    axis = direction(theta)
    side = np.array([-axis[1],axis[0]])
    # Along the arm accounts for perspective; cloth width is independent of it.
    basis = np.stack([axis*((226 if kind=='forearm' else 106)/length), side*2.36])
    return np.column_stack([basis, np.array([135,256]) - basis@a])


def local_material(pixels, offset, kind, joints):
    m = bone_matrix(kind,joints)
    m[:,2] += m[:,:2] @ (np.asarray(offset)/SCALE)
    m[:,:2] /= SCALE
    return cv2.warpAffine(premult(pixels),m,(TEX,TEX),flags=cv2.INTER_LINEAR)

def resting_forearm(sleeve,joints):
    # Trace the dangling material beneath the folded lapel on the original
    # costume. The elbow is already visible in this painting. Only the cuff
    # and the wrist continue below the bust crop.
    yy,xx=np.indices((round(615*SCALE),sleeve.shape[1]),dtype=np.float32)/SCALE
    source_y=np.minimum(yy,494)
    source_x=xx+(yy-source_y)*.23
    extended=cv2.remap(sleeve,source_x*SCALE,source_y*SCALE,cv2.INTER_LINEAR)
    outline=[(88,416),(102,433),(118,443),(124,454),(129,468),(130,483),
             (137,500),(126,613),(55,613),(70,499),(70,478),(71,463),
             (76,447),(82,429)]
    mask=np.zeros(xx.shape,np.uint8)
    cv2.fillPoly(mask,[np.rint(np.asarray(outline)*SCALE).astype(np.int32)],255)
    mask=cv2.GaussianBlur(mask,(0,0),1.4)
    extended[:,:,3]=np.minimum(extended[:,:,3],mask)
    mat=local_material(extended,(0,0),'forearm',joints)
    # The portion above the hinge belongs to the upper sleeve. The soft
    # material overlap lies *under* the painted crease and cannot pivot the lapel.
    weight=np.clip((np.arange(TEX,dtype=np.float32)-111)/62,0,1)
    return mat*(weight*weight*(3-2*weight))[None,:,None]

class StartingFold:
    """Move the original hanging cardigan into its first painted elbow fold."""
    def __init__(self,rest):
        self.rest=rest
        self.region=np.s_[940:1254,90:455]
        neutral=rgba(Image.open(ASSETS.parent/'source.png'))
        folded=neutral.copy()
        folded[self.region]=rgba(Image.open(ASSETS/'greeting'/'rest-fold.png'))
        self.paint=folded
        self.textures=[premult(n[self.region]) for n in (neutral,folded)]
        y,x=np.indices((314,365),dtype=np.float32)
        self.y,self.x=(y+940)/SCALE,(x+90)/SCALE
        self.uvy=y
        ys=[396,412,424,439,452,464,479,493,502]
        self.left=[np.interp(self.y,ys,v).astype(np.float32) for v in
                   ([109,102,99,95,91,87,80,73,69],[98,89,85,79,74,71,70,70,71])]
        self.right=[np.interp(self.y,ys,v).astype(np.float32) for v in
                    ([110,104,113,128,143,154,155,158,161],[99,91,104,120,132,140,143,146,150])]
    def plane(self,t):
        # The outer contour rolls outward gradually while the inner seam is
        # tucked beneath the lapel. Both paintings meet at the same two edges
        # on every scanline, including the top where the width goes to zero.
        t=np.clip(t,0,1)
        left=self.left[0]*(1-t)+self.left[1]*t
        right=self.right[0]*(1-t)+self.right[1]*t
        u=(self.x-left)/np.maximum(1,right-left)
        samples=[cv2.remap(tex,((a+u*(b-a))*SCALE-90).astype(np.float32),
                           self.uvy,cv2.INTER_LINEAR) for tex,a,b in zip(self.textures,self.left,self.right)]
        fade=np.clip((self.y-411)/21,0,1)*np.clip((self.x-left+.5)*1.5,0,1)*np.clip((right-self.x)/4,0,1)
        return (samples[0]*(1-t)+samples[1]*t)*fade[:,:,None]
    def initial(self,t):
        a=self.rest.copy()
        a[self.region]=straight(over(premult(a[self.region]),self.plane(t)))
        return a

class InitialSleeve:
    """Roll the resting cardigan's own surface over the elbow as it bends."""
    def __init__(self,rest,low):
        self.a,self.b=rest,low
        self.yy,self.xx=np.indices((TEX,TEX),dtype=np.float32)
        def bounds(tex):
            occupied=tex[:,:,3]>80
            ends=[occupied.argmax(axis=0),TEX-1-occupied[::-1].argmax(axis=0)]
            valid=np.flatnonzero(occupied.any(axis=0))
            return [np.interp(np.arange(TEX),valid,edge[valid])[None,:].astype(np.float32) for edge in ends]
        self.bounds=[bounds(tex) for tex in (rest,low)]

    def sample(self,u):
        ease=lambda z: np.clip(z,0,1)**2*(3-2*np.clip(z,0,1))
        roll=ease((u-.10)/.79)
        # By the time the wrist enters the shot it already has its painted
        # ribbed cuff. The exposed proximal cloth starts on the original ink.
        amount=np.maximum(roll,ease((self.xx-246)/80)).astype(np.float32)
        (a0,a1),(b0,b1)=self.bounds
        left=a0*(1-amount)+b0*amount; right=a1*(1-amount)+b1*amount
        fraction=(self.yy-left)/np.maximum(right-left,1)
        def project(tex,lo,hi):
            return cv2.remap(tex,self.xx,lo+fraction*(hi-lo),cv2.INTER_LINEAR)
        a,b=project(self.a,a0,a1),project(self.b,b0,b1)
        # Only one outline is present because each station shares its two
        # projected fabric edges. The shaded interior rolls over those edges.
        ink=ease((amount-.42)/.16)[:,:,None]
        mixed=a*(1-ink)+b*ink
        alpha=mixed[:,:,3:4]
        # Opacity describes the cloth silhouette, not how much of either
        # painting is turned toward the viewer. The growing interior is opaque.
        edge=np.clip((alpha-20)*2.6,0,255)
        mixed[:,:,:3]*=edge/np.maximum(alpha,.001)
        mixed[:,:,3:4]=edge
        return mixed


class FabricInterval:
    """Match painted creases and finger lines after the bones are registered."""
    def __init__(self, before, after):
        self.before,self.after=before,after
        def ink(tex):
            composite=tex[:,:,:3]+128*(1-tex[:,:,3:4]/255)
            return cv2.cvtColor(composite.clip(0,255).astype(np.uint8),cv2.COLOR_RGB2GRAY)
        v0,v1=ink(before),ink(after)
        # The dominant shoulder, forearm and hand motion was removed up front;
        # this field describes changes in drawings (e.g. folds closing).
        flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        flow.setFinestScale(0)
        self.forward = flow.calc(v0,v1,None)
        self.backward = flow.calc(v1,v0,None)
        for field in (self.forward,self.backward):
            field[:]=cv2.GaussianBlur(field,(0,0),6)
            norm=np.linalg.norm(field,axis=2,keepdims=True)
            field*=np.minimum(1,10/np.maximum(norm,.001))
        yy,xx=np.indices((TEX,TEX),dtype=np.float32)
        self.uv=np.dstack([xx,yy])

    def sample(self,t):
        if t<=0:return self.before
        if t>=1:return self.after
        # Ink for one exposure comes from exactly one drawing. At occlusions
        # (especially a knuckle passing another finger), mixing two pictures
        # creates extra fingers. Keep small cloth flow after bone registration.
        src,flow,dt=(self.before,self.forward,t) if t<.5 else (self.after,self.backward,1-t)
        return cv2.remap(src,self.uv-dt*flow,None,cv2.INTER_LINEAR)

def hand_ink(interval,index,u,joints):
    if not index or u<=0 or u>=1:
        return interval.sample(u)
    a,b=FINGERS[index-1:index+1]
    count=min(len(a),len(b))
    def controls(source,p):
        m=bone_matrix('hand',source)
        # The wrist and both palm corners stay on the wrist. Only the distal
        # ends turn or open when the fingers move around one another.
        anchors=np.array([[135,256],[164,223],[164,287],[218,242],[222,271]],float)
        return np.vstack((anchors, np.array(p[:count])@m[:,:2].T+m[:,2]))
    pa,pb=controls(joints[index],a),controls(joints[index+1],b)
    target=(1-u)*pa+u*pb
    src=interval.before if u<.5 else interval.after
    delta=(pa if u<.5 else pb)-target
    # Fit a smooth inverse deformation to the painted landmarks. Regularising
    # nearby tips prevents a hidden finger from reversing another finger's ink.
    sigma=44.
    def radial(sample):
        d=(sample[...,None,:]-target)/sigma
        return np.exp(-.5*(d*d).sum(axis=-1))
    weights=np.linalg.solve(radial(target)+np.eye(len(target))*.13,delta)
    coords=interval.uv[::8,::8]
    movement=cv2.resize((radial(coords)@weights).astype(np.float32),(TEX,TEX))
    return cv2.remap(src,interval.uv+movement,None,cv2.INTER_LINEAR)


class GreetingRig:
    def __init__(self,rest):
        x0,y0,x1,y1=PATCH
        self.rest=rest
        self.output_slice=np.s_[y0:y1,x0:x1]
        self.static=premult(rest[self.output_slice])
        sleeve=rgba(Image.open(ASSETS/'garment'/'neutral-l.png'))
        self.static*=1-sleeve[self.output_slice][:,:,3:4].astype(float)/255
        seam=(sleeve[self.output_slice][:,:,3]>190).astype(np.uint8)
        self.edge_weight=np.clip(cv2.distanceTransform(seam,cv2.DIST_L2,5)/32,0,1)
        # The separated PSD sleeve includes art under the front hair curl.
        # Keep the visible curl between upper sleeve and approaching forearm.
        source=rgba(Image.open(ASSETS.parent/'source.png'))[self.output_slice]
        under=rgba(Image.open(ASSETS/'garment'/'under.png'))[self.output_slice]
        diff=np.abs(source[:,:,:3].astype(np.int16)-under[:,:,:3]).max(axis=2)
        opacity=np.minimum(sleeve[self.output_slice][:,:,3],under[:,:,3])*np.clip((22-diff)/16,0,1)
        opacity*=np.clip((np.arange(x0,x1)/SCALE-105)/10,0,1)
        self.front=source.copy();self.front[:,:,3]=np.minimum(source[:,:,3],opacity)
        self.front=premult(self.front)
        manifest=json.loads((ASSETS/'greeting'/'joints.json').read_text())
        keys=[REST_JOINTS]+[manifest[n]['joints'] for n in KEYS[1:]]
        self.joints=np.asarray(keys,float)
        self.controls=[]
        tex={name:[] for name in ('shoulder','forearm','hand')}
        for idx,pts in enumerate(keys):
            j=np.asarray(pts,dtype=float)
            axes=[polar(j[i],j[i+1]) for i in range(3)]
            self.controls.append([*j[0],*(v for pair in axes for v in pair)])
            for kind in tex:
                if not idx and kind=='shoulder':
                    tex[kind].append(local_material(sleeve,(0,0),kind,j));continue
                if not idx and kind=='forearm':
                    # Filled once the first fold's elbow has been posed.
                    tex[kind].append(None);continue
                # The resting hand stays below the cropped portrait.
                k=KEYS[max(1,idx)]
                pix=rgba(Image.open(ASSETS/'greeting'/f'{k}-{kind}.png'))
                tex[kind].append(local_material(pix,manifest[k][kind],kind,np.array(manifest[k]['joints'])))
        self.controls=np.asarray(self.controls)
        self.controls[:,2::2]=np.unwrap(self.controls[:,2::2],axis=0)
        self.slopes=np.gradient(self.controls,TIMES,axis=0)
        self.slopes[[0,-1]]=0
        self.start=StartingFold(rest)
        _,_,early_joints=self.skeleton(.14)
        tex['forearm'][0]=resting_forearm(self.start.paint,early_joints)
        self.material={
            kind:[(InitialSleeve if i==0 and kind=='forearm' else FabricInterval)(a,b)
                  for i,(a,b) in enumerate(zip(v,v[1:]))]
            for kind,v in tex.items()}
        yy,xx=np.indices((y1-y0,x1-x0),dtype=np.float32)
        self.world=np.dstack([(xx+x0)/SCALE,(yy+y0)/SCALE])

    def skeleton(self,t,sway=0):
        i=min(3,max(0,int(np.searchsorted(TIMES,t,side='right')-1)))
        span=TIMES[i+1]-TIMES[i]; u=np.clip((t-TIMES[i])/span,0,1)
        # Hermite tangents are shared at each breakdown so the joints pass
        # through it with a continuous velocity during lift and lowering.
        a,b=self.controls[i:i+2]; da,db=self.slopes[i:i+2]; u2=u*u;u3=u2*u
        pose=(2*u3-3*u2+1)*a+(u3-2*u2+u)*span*da+(-2*u3+3*u2)*b+(u3-u2)*span*db
        pts=[pose[:2]]
        for n,(angle,length) in enumerate(zip(pose[2::2],pose[3::2])):
            # The wrist and the forearm share a small greeting beat. The palm
            # retains its own orientation and never acts as the sleeve hinge.
            angle+=math.radians((0,2.8,7.2)[n]*sway)
            pts.append(pts[-1]+length*direction(angle))
        return i,float(u),np.array(pts)

    def frame(self,t,sway=0):
        self.hand_coverage=None
        if t<=0: return self.rest.copy()
        if t<=.14:
            return self.start.initial(t/.14)
        i,u,pts=self.skeleton(t,sway)
        x0,y0,x1,y1=PATCH
        patch=self.static.copy()
        for kind,intervals in self.material.items():
            material=intervals[i]
            bend=float(np.clip((t-.14)/(.32-.14),0,1)) if i==0 else u
            mat=hand_ink(material,i,u,self.joints) if kind=='hand' else material.sample(bend)
            if kind=='shoulder':
                elbow=pts[1]
                key=self.joints[i+int(u>=.5),1]
                if i==0 and u<.78:
                    mat=material.before
                    key=self.joints[0,1]
                # The lower side of the upper sleeve follows the elbow. The
                # shoulder seam and the lapel at the chest stay anchored.
                w=np.clip((self.world[:,:,1]-348)/max(30,elbow[1]-348),0,1)
                w*=w*(3-2*w)*np.clip((130-self.world[:,:,0])/32,0,1)
                # The dress leaves the frame at the waist. Secure the paint
                # on that cropped boundary so a lift cannot expose an edge.
                w*=np.clip((499-self.world[:,:,1])/42,0,1)
                if i==0: w*=self.edge_weight*.65
                world=self.world-(elbow-key)*w[:,:,None]
                m=bone_matrix(kind,pts)
                uv=(world@m[:,:2].T+m[:,2]).astype(np.float32)
                plane=cv2.remap(mat,uv,None,cv2.INTER_LINEAR)
            else:
                m=cv2.invertAffineTransform(bone_matrix(kind,pts))*SCALE
                m[:,2]-=[x0,y0]
                plane=cv2.warpAffine(mat,m,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR)
            patch=over(patch,plane)
            if kind=='hand':
                self.hand_coverage=np.rint(plane[:,:,3]).clip(0,255).astype(np.uint8)
            if kind=='shoulder':
                patch=over(patch,self.front)
                if i==0:
                    ri=np.s_[940-y0:1254-y0,90:455]
                    patch[ri]=over(patch[ri],self.start.plane(1)*max(0,1-2*bend))
        out=self.rest.copy();out[self.output_slice]=straight(patch)
        return out

    def save_ownership(self,folder,name):
        whole=Image.new('L',(self.rest.shape[1],self.rest.shape[0]))
        if self.hand_coverage is not None:
            whole.paste(Image.fromarray(self.hand_coverage),PATCH[:2])
        whole.save(folder/f'{name}.png',compress_level=3)

    def cels(self):
        for i in range(1,23): yield f'lift{i:02d}',self.frame(i/22)
        for half in range(9):
            name='wave'+str(half//2)+('half' if half%2 else '')
            yield name,self.frame(1,(half-4)/4)
