"""Build working cels from a single torso and independently articulated inked arms."""
import json
from pathlib import Path

import cv2
import numpy as np


# Outlines use the artwork at 350 px. The wrist and prop are always one drawing.
LEFT = {
    "desk": [(79,265),(91,265),(106,274),(111,283),(111,291),(100,307),(90,321),(86,334),(78,341),(27,342),(16,337),(13,329),(16,314),(26,303),(39,291),(58,282)],
    "read": [(80,267),(94,270),(106,280),(112,290),(123,303),(137,317),(135,334),(128,349),(64,349),(59,342),(55,326),(57,309),(66,294)],
    "write": [(73,260),(89,266),(105,273),(115,281),(119,292),(109,300),(97,311),(88,326),(75,333),(44,333),(32,329),(28,319),(29,306),(38,290),(54,275)],
    "present": [(79,264),(93,270),(108,280),(112,291),(123,304),(132,315),(131,336),(124,349),(64,349),(58,339),(57,323),(60,308),(68,293)],
    "wave": [(90,218),(98,218),(107,221),(114,224),(114,235),(112,244),(119,256),(121,271),(116,285),(111,307),(98,327),(80,341),(65,343),(51,337),(43,325),(41,309),(44,295),(52,279),(64,263),(73,250),(83,237)],
}
RIGHT = {
    "desk": [(261,264),(271,264),(287,279),(303,289),(311,302),(313,317),(311,331),(306,338),(262,340),(249,337),(241,329),(229,321),(231,310),(243,300),(247,292),(242,283),(240,273)],
    "read": [(350-x,y) for x,y in LEFT["read"]],
    "present": [(350-x,y) for x,y in LEFT["present"]],
    "write": [(350-x,y) for x,y in LEFT["write"]],
}
PEN_HAND = [(102,274),(106,271),(111,274),(124,298),(131,300),(138,303),(139,309),(136,315),(141,331),(138,331),(131,321),(125,326),(118,329),(99,329),(88,326),(85,319),(89,306),(99,297),(111,290)]
WRITE_OTHER = [(231,324),(232,318),(240,311),(249,304),(263,301),(273,301),(283,307),(286,313),(284,321),(278,327),(260,330),(238,331)]
PAPER = [(62,344),(78,319),(101,314),(164,313),(177,316),(192,314),(216,313),(256,315),(267,320),(287,343),(287,347),(179,348),(174,347),(62,347)]
READ = [(125,245),(153,250),(176,260),(202,250),(226,245),(227,274),(235,281),(238,292),(235,304),(228,315),(215,315),(210,309),(178,318),(143,311),(136,312),(129,317),(119,311),(115,304),(115,288),(119,280),(125,275)]
PRESENT = [(128,254),(218,254),(218,278),(228,278),(235,284),(238,292),(236,301),(231,315),(224,321),(217,318),(210,306),(209,301),(139,301),(138,314),(130,322),(120,319),(111,309),(107,297),(110,289),(120,280),(128,277)]
DESK = [[(27,325),(30,315),(43,308),(58,307),(69,309),(76,314),(83,327),(85,340),(82,345),(77,348),(49,348),(42,344),(40,339),(30,335)],[(183,333),(186,321),(193,314),(210,306),(221,301),(236,301),(249,304),(255,311),(256,321),(249,327),(223,329),(213,335),(205,335),(201,334),(196,336),(189,335)]]
def polygon(shape, points, factor=1):
    mask = np.zeros(shape, np.uint8)
    cv2.fillPoly(mask, [np.rint(np.asarray(points)*factor).astype(np.int32)], 255,lineType=cv2.LINE_AA)
    return cv2.GaussianBlur(mask,(3,3),.65)


def over(back, front, mask=None):
    a = front[:,:,3].astype(np.float32)/255
    if mask is not None: a *= mask.astype(np.float32)/255
    dest = back[:,:,3].astype(np.float32)/255
    complete = a+dest*(1-a)
    rgb = (front[:,:,:3]*a[:,:,None] + back[:,:,:3]*(dest*(1-a))[:,:,None])/np.maximum(complete[:,:,None],1e-6)
    return np.dstack((np.rint(rgb),np.rint(255*complete))).clip(0,255).astype(np.uint8)


def cut(paint, mask):
    result = paint.copy()
    result[:,:,3] = np.rint(result[:,:,3].astype(np.float32)*mask/255)
    return result


def shifted(paint, m):
    # Rigid transform preserves scale and line width throughout the pickup.
    # Translucent texels are filtered premultiplied to preserve ink at the edges.
    src = paint.astype(np.float32)
    src[:,:,:3] *= src[:,:,3:4]/255
    image = cv2.warpAffine(src,m,(paint.shape[1],paint.shape[0]),flags=cv2.INTER_LINEAR)
    image[:,:,:3] *= 255/np.maximum(1,image[:,:,3:4])
    return np.rint(image).clip(0,255).astype(np.uint8)


def ease(v):
    v = np.clip(v,0,1)
    return v*v*(3-2*v)


class Wardrobe:
    def __init__(self, neutral):
        self.neutral = neutral
        self.shape = neutral.shape[:2]
        self.scale = self.shape[1]/350
        self.yp, self.xp = np.indices(self.shape,dtype=np.float32)/self.scale
        lines = json.loads(Path(__file__).with_name('psd-parts.json').read_bytes())
        locks = np.maximum(polygon(self.shape,lines["front_lock_l"]),polygon(self.shape,lines["front_lock_r"]))
        self.old = [np.minimum(polygon(self.shape,lines["cardigan_"+side]),255-locks) for side in ("l","r")]
        self.locks = locks
        self.masks = {}
        for family in LEFT:
            l = polygon(self.shape,LEFT[family],self.scale)
            r = polygon(self.shape,RIGHT[family],self.scale) if family in RIGHT else np.zeros(self.shape,np.uint8)
            props = {"desk":DESK,"read":[READ],"write":[PEN_HAND,WRITE_OTHER],"present":[PRESENT],"wave":[]}[family]
            grip = np.zeros(self.shape,np.uint8)
            for pts in props:
                grip=np.maximum(grip,polygon(self.shape,pts,self.scale))
            self.masks[family] = l,r,grip

    def surface(self,family,paint):
        if family not in ("desk","write"): return np.zeros_like(paint)
        x,y = self.xp,self.yp
        if family=="write":
            paper=polygon(self.shape,PAPER,self.scale)
            table = 255*ease((y-326)/2)
            mask=np.maximum(table,paper).astype(np.uint8)
            shelf=paint.copy()
            # Under a hand sample the paper from the same ruled line on that leaf.
            columns = np.where(x[0]<177, round(154*self.scale), round(204*self.scale))
            repl = shelf[:,columns].copy()
            inside = paper/255
            table_paint = np.repeat(paint[:,round(12*self.scale):round(12*self.scale)+1],self.shape[1],axis=1)
            empty = (repl*inside[:,:,None]+table_paint*(1-inside[:,:,None])).astype(np.uint8)
            arms=np.maximum.reduce(self.masks["write"])
            replace=cv2.dilate(arms,np.ones((5,5),np.uint8))/255
            shelf=np.rint(shelf*(1-replace[:,:,None])+empty*replace[:,:,None]).astype(np.uint8)
            return cut(shelf,mask)
        board=polygon(self.shape,[(95,338),(102,325),(244,325),(252,328),(260,339),(260,347),(94,347)],self.scale)
        table=np.rint(255*ease((y-338)/1)*ease((x-10)/1)*ease((332-x)/1)).astype(np.uint8)
        shelf=np.repeat(paint[:,round(317*self.scale):round(317*self.scale)+1],self.shape[1],axis=1)
        return over(cut(shelf,table),cut(paint,board))

    def pose(self,family,paint,front=None,surface=None):
        neutral=self.neutral
        left,right,grip=self.masks[family]
        if front is not None: grip = np.maximum(grip,front)
        chosen = self.old[:1] if family=="wave" else self.old
        old = cv2.dilate(np.maximum.reduce(chosen),np.ones((7,7),np.uint8))
        # Only uncovered transparent air from the action replaces the original
        # sleeve edge. The immutable dress front and locks always come from neutral.
        frame=neutral.copy()
        frame[:,:,3]=np.rint(frame[:,:,3].astype(np.float32)*(1-old/255*(1-paint[:,:,3]/255)))
        frame=over(frame,self.surface(family,paint) if surface is None else surface)
        arms=np.maximum(left,right)
        # A loose lock in front of the shoulder stays on the canonical mesh.
        same=np.max(abs(paint[:,:,:3].astype(np.int16)-neutral[:,:,:3]),axis=2)
        exposed=np.rint(self.locks*np.clip((34-same)/23,0,1)).astype(np.uint8)
        arms=np.minimum(arms,255-exposed)
        return over(frame,paint,np.maximum(arms,grip))

    def transition(self, family, rest, held):
        from prop_sleeves import lift_prop
        source = Path(__file__).resolve().parents[1] / "characters/altangee-ribbon/gestures/garment/under.png"
        under = cv2.cvtColor(cv2.imread(str(source), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
        yield from lift_prop(self, family, rest, held, under, self.surface(family, held))
