"""Slate Studio — moved: which way does the camera go in a finished clip, and does the storyboard say so? Measured, no model is asked: points of the picture are
followed from frame to frame, and what most of them do together is the camera. A video model pulls back when it needs room for something the first picture does not show."""
import re, subprocess
import cv2, numpy as np
import pipeline as P
from config import FFMPEG

SIDE, RATE = 256, 12          # the longer side of the pictures that are compared, and how many of them a second
LEAST = {"z":.07,"x":.1,"y":.1}   # what counts as a movement at all: the logarithm of the size, and shares of the picture's width and height
CLEAR = 1.4                   # so many times that is a fault, when the camera should stand or go the other way
EXTRA = {"z":.35,"x":.8,"y":.8}   # what is too much beside the move that was asked for: who comes closer or walks around somebody also moves the place behind, and changes its size
WAYS = {"z":("in","out"),"x":("right","left"),"y":("up","down")}
RIM = np.array([3,3,3,3, 3,1,1,3, 3,1,1,3, 2,1,1,2])   # what each part of the picture tells about the camera: people stand in the middle and below
AXIS = {d:a for a,ds in WAYS.items() for d in ds}
OTHER = {d:b for ds in WAYS.values() for d,b in (ds,ds[::-1])}
# which ways a move may go, the one it is named after first. None: it goes with somebody, or over a place, and every way can be right
MEANT = {"static":["still"],"handheld":["still"],"dolly in":["in"],"slow zoom":["in"],"crash zoom":["in"],"dolly out":["out"],"zoom out":["out"],
    "pan left":["left"],"truck left":["left"],"pan right":["right"],"truck right":["right"],"whip pan":["right"],"tilt up":["up"],"tilt down":["down"],
    "crane up":["up","down","out"],"crane down":["down","up","in"],"orbit":["round","left","right"],"tracking":None,"leading":None,"aerial":None}  # a crane that rises and looks down moves the picture both ways
DOES = {"in":"moves closer","out":"pulls back","left":"pans to the left","right":"pans to the right","up":"tilts up","down":"tilts down"}
NAMED = {"in":"dolly in","out":"dolly out","left":"pan left","right":"pan right","up":"tilt up","down":"tilt down"}
# said on top of the camera's words when a take went another way. Only what it should do: a video model does what it reads, also after "not"
PLAINLY = {"still":"The frame stays exactly the same from the first second to the last, only the people and things in it move.",
    "in":"From the first second to the last the camera only goes forward, closer and closer, and everything in the picture grows.",
    "out":"From the first second to the last the camera only goes backward, farther and farther, and everything in the picture shrinks.",
    "left":"From the first second to the last the camera only turns to the left, at one even speed.","right":"From the first second to the last the camera only turns to the right, at one even speed.",
    "up":"From the first second to the last the view only goes upward, at one even speed.","down":"From the first second to the last the view only goes downward, at one even speed.",
    "round":"From the first second to the last the camera circles around the subject at one distance."}
_GO = r"(?:go|goes|going|mov\w+|push\w*|zoom\w*|doll\w+|rush\w*|creep\w*|slid\w+)"
WORDS = {"still":r"\b(?:does not|doesn't|never|without) mov\w+|\bstatic\b|\b(?:camera|frame|view|shot) (?:stays|stands|is still|is fixed|remains)\b|\blocked\b","round":r"\borbit\w*|\bcircl\w+|\baround\b",
    "in":rf"\bcloser\b|\bforwards?\b|\btowards? the subject\b|\bapproach\w*|\b{_GO} (?:\w+ )?in\b","out":rf"\bback(?:wards?)?\b|\baway from\b|\bwider\b|\b{_GO} (?:\w+ )?out\b",
    "left":r"\bleft\b","right":r"\bright\b","up":r"(?<!close[ -])\bup(?:wards?)?\b|\bris(?:es|ing|e)\b|\bclimb\w*","down":r"\bdown(?:wards?)?\b|\bsink\w*|\blower\w*|\bdescend\w*"}

def meant(move, words=None):
    """Which ways the storyboard lets the camera go, the first one said first; None when it leaves that open. words: the user's own for this scene, which go before the name of the move."""
    if words is None: return MEANT[move]
    if re.search(r"\bfollow\w*|\btrack\w*",words,re.I): return None
    at={d:m.start() for d,w in WORDS.items() if (m:=re.search(w,words,re.I))}; ways=sorted(at,key=at.get)
    return ways+["left","right"]*("round" in ways) or None

def _pictures(clip):
    w,h=P.ff_size(clip); k=SIDE/max(w,h); w,h=(round(x*k/2)*2 for x in (w,h))
    raw=subprocess.run([FFMPEG,"-v","error","-i",str(clip),"-vf",f"fps={RATE},scale={w}:{h}:flags=area,format=gray","-f","rawvideo","-"],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,h,w)

def _step(a, b):
    """How the picture changes from a to b: (closer, right, up) of the camera; zeros when nothing can be followed."""
    h,w=a.shape; ys,xs=(np.linspace(0,n,5).astype(int) for n in (h,w)); at=[]  # as many from every part of the picture: somebody in a bright coat would else have most of the points
    for y,y2 in zip(ys,ys[1:]):
        for x,x2 in zip(xs,xs[1:]):
            if (p:=cv2.goodFeaturesToTrack(a[y:y2,x:x2],14,.05,5)) is not None: at.append(p+np.float32([x,y]))
    if sum(map(len,at))<12: return 0,0,0
    at=np.concatenate(at)
    to,ok,_=cv2.calcOpticalFlowPyrLK(a,b,at,None,winSize=(21,21),maxLevel=4); back,ok2,_=cv2.calcOpticalFlowPyrLK(b,a,to,None,winSize=(21,21),maxLevel=4)
    good=(ok.ravel()==1)&(ok2.ravel()==1)&(np.linalg.norm(back-at,axis=2).ravel()<1)
    if good.sum()<12: return 0,0,0
    at,to=at[good].reshape(-1,2),to[good].reshape(-1,2); part=(at*4/[w,h]).astype(int)@[1,4]; left=np.ones(len(at),bool); best,m=.5,None
    share=np.bincount(part,minlength=16); share=RIM[part]/share[part]; share/=share.sum()  # every part of the picture counts the same, however much there is to follow in it
    for _ in range(3):  # what most parts do together is the camera; a person who comes closer can have more points, but not more of the picture
        if left.sum()<8: break
        way,_=cv2.estimateAffinePartial2D(at[left],to[left],ransacReprojThreshold=1.5)
        if way is None: break
        fits=np.linalg.norm(at@way[:,:2].T+way[:,2]-to,axis=1)<1.5; left&=~fits
        if share[fits].sum()>best: best,m=share[fits].sum(),way
    if m is None: return 0,0,0  # everything moves its own way: nobody can tell what the camera does
    mid=np.array([w/2,h/2]); x,y=m[:,:2]@mid+m[:,2]-mid
    return float(np.log(np.hypot(m[0,0],m[1,0]))),-x/w,y/h

def _strokes(line, least):
    """The parts of a way in which it goes in one direction: [(from, to, how far)]. Coming back a little does not end one."""
    out=[]; start=far=0
    for i in range(1,len(line)):
        if (line[far]-line[start])*(line[i]-line[far])>=0 and abs(line[i]-line[start])>=abs(line[far]-line[start]): far=i
        elif abs(line[i]-line[far])>=least:
            if abs(line[far]-line[start])>=least: out.append((start,far,line[far]-line[start]))
            start,far=far,i
    if abs(line[far]-line[start])>=least: out.append((start,far,line[far]-line[start]))
    return out

def path(clip):
    """What the camera does in this clip, one part after the other: [(in, out, left, right, up or down, how far)], see LEAST; [] when it stands."""
    pics=_pictures(clip); lines=np.cumsum([(0,0,0),*(_step(a,b) for a,b in zip(pics,pics[1:]))],axis=0).T
    parts=[(a+b,WAYS[k][int(far<0)],round(abs(float(far)),3)) for k,line in zip("zxy",lines) for a,b,far in _strokes(line,LEAST[k])]
    return [(d,far) for _,d,far in sorted(parts)]

def strays(way, ways):
    """Where the camera went another way than it was meant to: {does, says}, or None. way: from path(). ways: from meant()."""
    if ways is None: return None
    done=any(d in ways for d,_ in way); odd=[]
    for d,far in way:
        k=AXIS[d]; against=OTHER[d] in ways or ways==["still"]
        if d in ways or done and k!="z" and not against: continue  # it went as asked: then a drift to the side belongs to that
        if far>=(CLEAR*LEAST[k] if against else EXTRA[k]): odd.append((against,far/LEAST[k],d))
    return {"does":max(odd)[2],"says":ways[0]} if odd else None

def named(way):
    """The same way as the storyboard says it: (the move, words for the camera when one move does not tell it all)."""
    way=[x for x in way if x[1]>=CLEAR*LEAST[AXIS[x[0]]]] or way; ways=[d for i,(d,_) in enumerate(way) if not i or way[i-1][0]!=d]
    return NAMED[ways[0]],"The camera "+", then it ".join(DOES[d] for d in ways)+"." if len(ways)>1 else ""
