"""How a picture is composed, as the user drew it: a few strokes, or a photo or a comic panel of which only the lines stay. The picture model gets it beside the pictures of the cast (film.draw),
and where the people are in it can be put on the stage (placed). Everybody has a colour of their own in it, one of stage.COLOURS; all else is grey, so who is where is read off the picture itself."""
import math, re
import cv2, numpy as np
import stage

HUES = [int(cv2.cvtColor(np.uint8([[c]]),cv2.COLOR_BGR2HSV)[0,0,0]) for _,c in stage.COLOURS]
LONG = 1280   # pixels of the longer side
CUT = .97     # who reaches this far down in the frame goes on below it

def lines(im):
    """A photo as a drawing in grey: only where things are, nothing of how they look."""
    k=LONG/max(im.shape[:2]); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC); g=im
    for _ in range(3): g=cv2.bilateralFilter(g,9,40,9)
    g=cv2.cvtColor(g,cv2.COLOR_BGR2GRAY).astype(np.float32); s=max(g.shape)/800
    near,far=(cv2.GaussianBlur(g,(0,0),r*s) for r in (1,1.7)); x=near-.97*far  # the difference of two blurs is below zero along an edge, on its dark side
    ink=np.clip((x-.03*far)/-5-.12,0,1); return np.rint(255-215*cv2.GaussianBlur(ink,(0,0),.6*s)).astype(np.uint8)

def fitted(im, w, h):
    """The drawing as a picture of w×h: whole, on white. The film can have got another format since."""
    H,W=im.shape[:2]
    if abs(W/H/(w/h)-1)<.02: return im,(1,0,1,0)
    k=min(w/W,h/H); a,b=round(W*k),round(H*k); x,y=(w-a)//2,(h-b)//2; out=np.full((h,w,3),255,np.uint8); out[y:y+b,x:x+a]=cv2.resize(im,(a,b),interpolation=cv2.INTER_AREA)
    return out,(a/w,x/w,b/h,y/h)
def moved(p, how): sx,ox,sy,oy=how; return {**p,"x":p["x"]*sx+ox,"y":p["y"]*sy+oy,"size":p["size"]*sy}

def figures(im):
    """{number of the colour: (left, top, right, bottom)} of everybody in the drawing, in shares of it."""
    k=min(1,640/max(im.shape[:2])); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); h,w=im.shape[:2]; hue,full,_=cv2.split(cv2.cvtColor(im,cv2.COLOR_BGR2HSV)); far=np.stack([np.minimum(d:=abs(hue.astype(int)-x),180-d) for x in HUES]); who=np.where((full>60)&(far.min(0)<14),far.argmin(0),-1); out={}
    for n in range(len(HUES)):
        m=who==n; xs,ys=(np.flatnonzero(m.sum(a)>1) for a in (0,1))
        if m.sum()>w*h*2e-4 and len(xs) and len(ys): out[n]=(float(xs[0]/w),float(ys[0]/h),float((xs[-1]+1)/w),float((ys[-1]+1)/h))
    return out

def checked(raw, known=None):
    """{who: the cast member of each colour, found: whom the pose reader saw in the photo} as the page or a file said it, with nothing impossible left. known: the ids of the cast."""
    raw=raw if isinstance(raw,dict) else {}; who=raw.get("who") if isinstance(raw.get("who"),list) else []; who=[w if isinstance(w,str) and re.fullmatch("[0-9a-f]{6}",w) and (known is None or w in known) else "" for w in who[:len(HUES)]]; who+=[""]*(len(HUES)-len(who))
    who=["" if w in who[:n] else w for n,w in enumerate(who)]; found={}
    for p in raw["found"][:len(HUES)] if isinstance(raw.get("found"),list) else []:
        if not isinstance(p,dict) or type(p.get("colour")) is not int or not 0<=p["colour"]<len(HUES) or not all(stage.real(p.get(k)) and -3<=p[k]<=4 for k in ("x","y","size")) or p["size"]<=.005: continue
        s=stage.checked([p])[0]; found[p["colour"]]={"colour":p["colour"],**{k:round(float(p[k]),4) for k in ("x","y","size")},**{k:s[k] for k in ("pose","limbs","turn") if k in s}}
    return {"who":who,"found":list(found.values())}

# ---------------- from the drawing to the stage ----------------
TALL = 1.75
SIZES = ((.2,"extreme wide"),(.57,"wide"),(1.25,"full"),(2.83,"medium"),(7,"close-up"),(math.inf,"extreme close-up"))  # how much of the frame's height somebody would fill from head to toe
def guessed(box, w, h):
    """Somebody who is only drawn: {x, y, size, pose}. x, y: where the head is, or the middle of who lies; size: a metre there, both in shares of the frame.
    shortcut: they stand or lie; what the arms and legs do is set on the stage, or comes from a photo."""
    a,b,c,d=box; wide,high=(c-a)*w,(d-b)*h
    if wide>1.4*high and d<CUT: return {"x":(a+c)/2,"y":(b+d)/2,"size":wide/1.8/h,"pose":"lie on the back"}
    m=max(wide/.55,high/1.8) if d>=CUT else high/1.87  # of who is cut off by the frame the shoulders tell the size
    return {"x":(a+c)/2,"y":b+.12*m/h,"size":m/h,"pose":"stand"}

def placed(im, said, scene, w, h):
    """{stage, shot, aim}: the people of the drawing on the stage of this scene, seen by its camera as they were drawn. None when nobody is in it. said: see checked()."""
    im,how=fitted(im,w,h); found={p["colour"]:moved(p,how) for p in said["found"]}; folk=[]
    for n,box in sorted((figures(im)|{n:None for n in found}).items()): folk.append((said["who"][n],found.get(n) or guessed(box,w,h)))
    if not folk: return None
    biggest=max(p["size"] for _,p in folk)*TALL; shot=next(s for most,s in SIZES if biggest<most); lying=lambda p: p["pose"].startswith("lie")
    people=stage.checked([{"id":"abcdefgh"[n],"who":who,"x":(p["x"]-.5)*w/h/p["size"],"z":0,**{k:p[k] for k in ("pose","limbs") if k in p}} for n,(who,p) in enumerate(folk)])
    want=np.array([(p["x"]*w,p["y"]*h,p["size"]*h) for _,p in folk]); speaker=scene.get("speaker",""); see=lambda: stage.camera(bodies,shot,scene.get("angle",""),scene.get("lens",""),w,h,"static",speaker)
    for turn in range(60):  # the camera of the stage goes where the people are, so both are found step by step
        bodies=[stage.Body(p) for p in people]; cam=see()
        for p,(_,one) in zip(people,folk): p["turn"]=math.degrees(math.atan2(cam["pos"][0]-p["x"],cam["pos"][2]-p["z"]))+one.get("turn",0)  # a photo says how somebody is turned to the camera
        bodies=[stage.Body(p) for p in people]; cam=see(); at=np.array([stage.project(cam,b.J["pelvis" if lying(p) else "head"]) for b,(_,p) in zip(bodies,folk)]); mid=np.array([w/2,h/2])
        zoom=float(np.clip(np.exp(np.mean(np.log(want[:,2]*at[:,2]/cam["k"]))),.2,5)); off=(want[:,:2]-mid-zoom*(at[:,:2]-mid)).mean(0)
        if turn==59: break
        side=(want[:,0]-w/2-zoom*(at[:,0]-w/2)-off[0])*at[:,2]/zoom/cam["k"]; deep=zoom*cam["k"]/want[:,2]-at[:,2]; f=stage.unit(cam["f"]*[1,0,1]) if abs(cam["f"][1])<.95 else stage.unit(cam["up"]*[1,0,1]); right=stage.unit(cam["right"]*[1,0,1])
        new=np.array([(p["x"],p["z"]) for p in people])+.6*(side[:,None]*right[[0,2]]+deep[:,None]*f[[0,2]]); new-=new.mean(0)
        for p,(x,z) in zip(people,new): p["x"],p["z"]=(float(np.clip(v,-8,8)) for v in (x,z))
    return {"stage":stage.checked(people),"shot":shot,"aim":stage.aimed([off[0]/w,off[1]/h,zoom])}

# ---------------- in words ----------------
def told(im, names, beside=False):
    """What the picture model hears about the drawing, which is image 1. names: {number of the colour: who that is}. beside: it is image 2, and the mannequins of the stage are image 1."""
    if beside: return "Image 2 is a rough drawing of the same picture. Take from it only where the place, its lines and the things in it are, and how large. The people are where image 1 has them. Nothing of its strokes, colours, paper or writing is to be seen. "
    at=figures(im); side=lambda b: "on the left" if (x:=(b[0]+b[2])/2)<.4 else "on the right" if x>.6 else "in the middle"
    return "Image 1 is a rough drawing that only says how the picture is composed. Draw a finished picture with exactly this composition: everybody and everything at the same place in the frame, equally large, in front of or behind each other as there, cut off by the frame where they are there, and the horizon at the same height. "\
        +"".join(f"The figure drawn in {stage.COLOURS[n][0]}, {side(b)}, is {names.get(n) or 'somebody who fits the scene'}. " for n,b in at.items())\
        +"The colours of the drawing only say who is who. Take nothing else from image 1: not its strokes, its colours, its style, its paper, and no writing or speech balloons. "
