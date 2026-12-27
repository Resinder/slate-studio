"""Slate Studio — faces: how much a person in a picture looks like their own picture, and what can be done when it is not enough.
Finding and comparing is done on the processor by two small models that may be used for ads (YuNet and SFace, through OpenCV).
Without OpenCV or the models everything here is off, and scenes are drawn as they come."""
import functools, shutil, subprocess, tempfile, threading, uuid
from pathlib import Path
import numpy as np
import models
import pipeline as P
from config import MODELS, MODEL_SETS
try: import cv2
except ImportError: cv2 = None

SAME = 0.363        # from this on SFace takes two faces for one person (cosine; from its makers)
STRANGER = 0.2      # the same person in dark, coloured light can score as low as this; below it people see somebody else
LIKELY = 0.3        # good enough for somebody seen from the side in the dark
FAINT = 0.1         # below this it is probably somebody else in the picture
SMALL = (28, 64)    # pixels: narrower faces come out wrong when they are redrawn, wider ones lose their expression
SEEN = 832          # pixels: YuNet gets the picture this large at most. It was made for faces up to about 300 wide, and above 500 it hardly knows them
REDRAW = ("Replace the face of the person in image 1 with the face of the person in image 2. Same head pose, same expression, "
          "same lighting, same background, same film look.")
LOOKS = 9           # pictures of a video that are searched for a face
TMP = Path(tempfile.gettempdir())
LARGE = .04         # of the longer side of the picture: as wide is a face that people notice. Measured on 30 pictures of klein (1664 wide): the second face of the same person 84 to 100 pixels, once 47; heads in a crowd up to 54
AGAIN = 2           # times a picture is drawn anew that shows somebody twice
lock = threading.Lock()  # the detector keeps the size of the picture between two calls

def ready(): return cv2 is not None and models.has("faces")

@functools.cache
def nets():
    find,compare=(np.fromfile(MODELS/folder/Path(p).name,np.uint8) for s in MODEL_SETS if s["id"]=="faces" for _,p,folder,_ in s["files"])
    return cv2.FaceDetectorYN.create("onnx",find,np.empty(0,np.uint8),(320,320),0.6), cv2.FaceRecognizerSF.create("onnx",compare,np.empty(0,np.uint8))

def read(p): return cv2.imdecode(np.fromfile(p,np.uint8),cv2.IMREAD_COLOR)  # OpenCV itself cannot open paths with ü or ş in them
def write(im, name): f=TMP/f"slate_face_{name}.png"; cv2.imencode(".png",im)[1].tofile(f); return f

def find(im):
    """The faces in a picture, the largest first: [(what makes it recognisable, (x, y, width, height))]"""
    with lock:
        look,compare=nets(); k=min(1,SEEN/max(im.shape[:2])); small=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<1 else im
        look.setInputSize((small.shape[1],small.shape[0])); _,rows=look.detect(small)
        if rows is not None: rows[:,:14]/=k  # the box and the points; the last number is how sure it is
        return [(compare.feature(compare.alignCrop(im,r)).copy(),tuple(map(float,r[:4]))) for r in sorted([] if rows is None else rows,key=lambda r:-r[2]*r[3])]

def mouth(video, rate=25):
    """How much the mouth of the one person in a clip moves from picture to picture, rate times a second, beside what the head does; None when there is not one face that is seen well enough all the time."""
    w,h=P.ff_size(video); k=min(1,640/max(w,h)); w,h=(round(x*k/2)*2 for x in (w,h)); at=[]; few=5  # every fifth picture is searched, between them a face goes straight
    raw=subprocess.run([P.FFMPEG,"-v","error","-i",str(video),"-vf",f"fps={rate},scale={w}:{h}:flags=area","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True,check=True).stdout
    ims=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3); looked=[*range(0,len(ims)-1,few),len(ims)-1] if len(ims)>few else []
    for n in looked:
        with lock: look=nets()[0]; look.setInputSize((w//2,h//2)); _,rows=look.detect(cv2.resize(ims[n],(w//2,h//2),interpolation=cv2.INTER_AREA))
        rows=sorted([] if rows is None else rows[:,:14]*2,key=lambda r:-r[2]*r[3])
        if not rows or rows[0][2]<SMALL[1] or len(rows)>1 and rows[1][2]>rows[0][2]/2: return None
        at.append(rows[0][4:14])  # the eyes, the nose and the corners of the mouth
    if not at: return None
    at=np.pad(np.array(at),((1,1),(0,0)),"edge"); at=(at[:-2]+2*at[1:-1]+at[2:])/4  # the points tremble
    pts=np.stack([np.interp(np.arange(len(ims)),looked,x) for x in at.T],1).reshape(-1,5,2); was=None; out=[]
    for im,p in zip(ims,pts):
        eyes,lips=p[:2].mean(0),p[3:].mean(0); turn=np.arctan2(*(p[1]-p[0])[::-1]); size=np.linalg.norm(lips-eyes); grey=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); now=[]
        for mid in (lips+(lips-eyes)*.12,eyes):  # the mouth, and the eyes for what the whole head does
            m=cv2.getRotationMatrix2D(tuple(map(float,mid)),float(np.degrees(turn)),float(32/size)); m[:,2]+=np.array([24,14])-mid; x=cv2.warpAffine(grey,m,(48,28),flags=cv2.INTER_AREA).astype(np.float32); now.append((x-x.mean())/(x.std()+4))
        if was: d=[np.abs(a-b).mean() for a,b in zip(now,was)]; out.append(max(0,d[0]-.5*d[1]))
        was=now
    return np.array([out[0],*out])

def alike(a, b): return float(np.dot(a.ravel(),b.ravel())/(np.linalg.norm(a)*np.linalg.norm(b)))

@functools.lru_cache(256)
def known(pic):
    """The face in a cast member's picture, or None. A changed picture always gets a new name."""
    return next(iter(find(read(pic))),None)

def shown(video, out, person=True):
    """One picture of a video, as a file: where a face is largest, or without a person or a face the one in the middle."""
    sec=P.ff_dur(video,seen=True); best=0; name=TMP/f"slate_shown_{uuid.uuid4().hex[:8]}.png"
    P.frame_at(video,sec/2,out)
    try:
        for n in range(LOOKS if person and ready() else 0):
            im=read(P.frame_at(video,sec*(n+.5)/LOOKS,name)); size=max((b[2]*b[3] for _,b in find(im)),default=0)
            if size>best: best=size; shutil.copy(name,out)
    finally: name.unlink(missing_ok=True)
    return out

def square(im, box, size):
    """The square around a face, size times as large, inside the picture: x, y, side"""
    H,W=im.shape[:2]; x,y,w,h=box; side=int(min(max(w,h)*size,H,W))
    return int(np.clip(x+w/2-side/2,0,W-side)), int(np.clip(y+h/2-side/2,0,H-side)), side
def cut(im, box, size): x,y,n=square(im,box,size); return im[y:y+n,x:x+n]

def close_up(pic):
    """A file with only the face of a cast member's picture, or None. With it as another reference the face comes out much closer."""
    k=known(pic); return k and write(cut(read(pic),k[1],2.2),Path(pic).stem)

def who(people, seen):
    """Whose face is which: {person: (likeness, box)}. The surest pairs first; a face belongs to one person only."""
    pairs=sorted(((alike(k[0],f),p,n) for p,pic in people.items() if (k:=known(pic)) for n,(f,_) in enumerate(seen)),reverse=True); got={}; taken=set()
    for score,p,n in pairs:
        if p not in got and n not in taken: got[p]=(score,seen[n][1]); taken.add(n)
    return got

def doubles(people, seen, got, large=None):
    """How many faces show somebody who is in the picture already. got: see who(). large: only one person belongs into the picture, so every further face at least this wide is theirs too.
    Likeness does not tell it: measured, a double seen from the side scores -0.14 to 0.29 with their own picture, somebody else 0.00 to 0.24.
    shortcut: a double without a face, turned away or tiny, is not seen; count bodies when that is common."""
    ours={p:k[0] for p,pic in people.items() if (k:=known(pic))}; mine={box:p for p,(_,box) in got.items()}; times=dict.fromkeys(ours,0)
    for f,box in seen if ours else []:
        p=mine.get(box) or max(ours,key=lambda p:alike(ours[p],f))
        if box[2]>=SMALL[0] and (box in mine or alike(ours[p],f)>=SAME): times[p]+=1
    return max(sum(max(0,n-1) for n in times.values()),sum(box[2]>=large for _,box in seen)-1 if large else 0)

def at(im, point, reach, pic):
    """How much the largest face within reach of this point looks like the person's own picture; 0 when there is none."""
    k=known(pic); part=cut(im,(point[0]-reach,point[1]-reach,2*reach,2*reach),1); part=cv2.resize(part,(640,640),interpolation=cv2.INTER_CUBIC)  # enlarged: small faces from the side are missed otherwise
    return 1. if not k else max((alike(k[0],f) for f,_ in find(part)[:1]),default=0.)

def redrawn(im, box, pic):
    """The picture with this one face drawn anew, large, after the person's own, and set back with a soft edge."""
    x,y,n=square(im,box,2.6); part=im[y:y+n,x:x+n]
    new=read(P.klein(REDRAW,[write(cv2.resize(part,(512,512),interpolation=cv2.INTER_LANCZOS4),"part"),close_up(pic)],512,512))
    new=cv2.resize(new,(n,n),interpolation=cv2.INTER_AREA); edge=max(2,round(n*.11)); m=np.zeros((n,n),np.float32); m[edge:-edge,edge:-edge]=1
    m=cv2.GaussianBlur(m,(0,0),edge/2)[...,None]; out=im.copy(); out[y:y+n,x:x+n]=np.rint(new*m+part*(1-m)).astype(np.uint8); return out

def likest(draw, people, alone=False):
    """Draw a picture and make sure of the faces -> its file, {person: likeness}. people: {person: their picture}. alone: nobody else is meant to be in it.
    One that shows somebody twice is drawn again first, and the one with the fewest doubles stays. Small faces are drawn anew one by one; when a larger one is a stranger's, the whole picture is drawn once more."""
    pic=draw()
    if not people: return pic,{}
    def judged(pic): im=read(pic); seen=find(im); got=who(people,seen); return pic,im,got,(-doubles(people,seen,got,alone and LARGE*max(im.shape[:2])),sum(s for s,_ in got.values()))
    pic,im,got,good=judged(pic); changed=False
    for _ in range(AGAIN):
        if not good[0]: break
        pic,im,got,good=max((pic,im,got,good),judged(draw()),key=lambda x:x[3])
    for p in [p for p,(score,box) in got.items() if FAINT<=score<SAME and SMALL[0]<=box[2]<SMALL[1]]:
        score,box=got[p]; new=redrawn(im,box,people[p]); then=who(people,find(new)); light=cut(im,box,1).mean()
        if then.keys()>=got.keys() and then[p][0]>score and abs(cut(new,box,1).mean()-light)<=light*.15: im,got,changed=new,then,True
    if changed: pic=write(im,"done")
    if any(score<STRANGER and box[2]>=SMALL[1] for score,box in got.values()):
        other,_,then,better=judged(draw())
        if better>(good[0],sum(s for s,_ in got.values())): pic,got=other,then
    return pic,{p:round(s,2) for p,(s,_) in got.items()}
