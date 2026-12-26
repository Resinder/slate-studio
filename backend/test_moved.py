"""Self-check for the camera's way through a clip: made clips with every movement are told right, takes that are fine give no alarm, and the storyboard decides what is fine. No model is needed."""
import functools, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.OUTDIR.mkdir()
import cv2, subprocess, numpy as np
import moved

# --- how it is written into the storyboard
assert moved.named([("out",.4)])==("dolly out","") and moved.named([("right",.5)])==("pan right","") and moved.named([("up",.3)])==("tilt up","")
m,t=moved.named([("out",.4),("in",.4)]); assert m=="dolly out" and t=="The camera pulls back, then it moves closer." and moved.meant(m,words=t)==["out","in"]
for d in moved.DOES:
    if d!="in": assert moved.meant("static",words=moved.named([(d,.4),("in",.4)])[1])[0]==d   # what is written is also read
assert all(moved.PLAINLY[d] for d in (*moved.DOES,"still"))

cv2.setNumThreads(1); W,H,FPS,SEC=256,144,24,2
def world(seed=1, things=700):
    """A place to film: soft hills of light, and many things with edges on it."""
    r=np.random.default_rng(seed); im=cv2.resize(r.integers(60,190,(12,20,3),np.uint8),(1600,1000),interpolation=cv2.INTER_CUBIC)
    for _ in range(things):
        x,y=int(r.integers(1600)),int(r.integers(1000)); a,b=(int(v) for v in r.integers(6,30,2)); c=tuple(int(v) for v in r.integers(0,255,3))
        cv2.rectangle(im,(x,y),(x+a,y+b),c,-1) if r.random()<.5 else cv2.circle(im,(x,y),a//2,c,-1)
    return cv2.GaussianBlur(im,(0,0),1)
PLACE=world()
def someone(im, x, y, tall):
    """A person in front of the camera: head and coat, with a pattern that moves with them."""
    x,y,t=int(x*W),int(y*H),tall*H; cv2.ellipse(im,(x,int(y+t*.6)),(int(t*.2),int(t*.42)),0,0,360,(60,50,120),-1); cv2.circle(im,(x,int(y+t*.12)),int(t*.12),(150,180,220),-1)
    for k in range(4): cv2.line(im,(int(x-t*.12),int(y+t*(.4+.12*k))),(int(x+t*.12),int(y+t*(.42+.12*k))),(200,200,90),2)
def film(name, way, who=None, noise=3, sec=SEC, light=0, at=PLACE):
    """way(p) -> (zoom, x, y): how large the place is and where the middle of the picture is, in picture widths; p goes from 0 to 1."""
    f=TMP/f"{name}.mp4"; n=int(sec*FPS); grain=np.random.default_rng(3).normal(0,noise,(H,W,3)).astype(np.int16)
    p=subprocess.Popen([config.FFMPEG,"-y","-v","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-pix_fmt","yuv420p","-preset","ultrafast","-crf","23",str(f)],stdin=subprocess.PIPE)
    for i in range(n):
        q=i/(n-1); z,x,y=way(q); m=np.float32([[z,0,W/2-z*(800+x*W)],[0,z,H/2-z*(500+y*W)]]); im=cv2.warpAffine(at,m,(W,H),flags=cv2.INTER_AREA if z<1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        if who: someone(im,*who(q))
        if light: im=cv2.convertScaleAbs(im,alpha=1+light*np.sin(q*9))
        p.stdin.write(cv2.add(im,np.roll(grain,(i*37,i*91),(0,1)),dtype=cv2.CV_8U).tobytes())
    p.stdin.close(); assert p.wait()==0; return f
path=functools.cache(moved.path); way=lambda clip: [d for d,_ in path(clip)]
ease=lambda p: p*p*(3-2*p)

# --- every movement is told right: what the camera does, not where the picture goes
MADE={"in":lambda p:(1+.5*p,0,0), "out":lambda p:(1.5-.5*p,0,0), "left":lambda p:(1,-.6*p,0), "right":lambda p:(1,.6*p,0), "up":lambda p:(1,0,-.35*p), "down":lambda p:(1,0,.35*p)}
clips={d:film(d,w) for d,w in MADE.items()}
for d,f in clips.items(): assert way(f)==[d], (d,moved.path(f))
still=film("still",lambda p:(1,0,0)); assert moved.path(still)==[]
amount=dict(moved.path(clips["right"]))["right"]; assert .5<amount<.7, amount            # in picture widths
zoom=dict(moved.path(clips["in"]))["in"]; assert .3<zoom<.5, zoom                           # log of 1.5 is 0.41
fast=film("whip",lambda p:(1,1.3*min(1,max(0,(p-.3)/.25)),0)); assert way(fast)==["right"], moved.path(fast)
# a way of several parts comes in its order
there=film("there",lambda p:(1.5-.5*min(1,p*2.2) if p<.55 else 1+.5*(p-.55)/.45,0,0),sec=3); assert way(there)==["out","in"], moved.path(there)
swung=film("swung",lambda p:(1.5-.5*p,.6*p,0)); assert set(way(swung))=={"out","right"}, moved.path(swung)   # scene 1 of the film that began this

# --- the storyboard decides
wrong=lambda clip,move,**k: (w:=moved.strays(path(clip),moved.meant(move,**k))) and (w["does"],w["says"])
assert wrong(clips["out"],"dolly in")==("out","in") and wrong(swung,"dolly in")[0]=="out" and wrong(clips["left"],"pan right")==("left","right") and wrong(clips["up"],"tilt down")==("up","down")
assert wrong(clips["out"],"static")==("out","still") and wrong(clips["right"],"handheld")==("right","still")
for d,moves in {"in":("dolly in","slow zoom","crash zoom"),"out":("dolly out","zoom out","aerial","leading"),"left":("pan left","truck left","orbit","tracking"),"right":("pan right","truck right","whip pan","orbit"),"up":("tilt up","crane up"),"down":("tilt down","crane down")}.items():
    for m in moves: assert not wrong(clips[d],m), (d,m)
assert not any(wrong(still,m) for m in config.MOTION_EN)                                     # a camera that does less than asked is no fault of this kind
assert set(moved.MEANT)==set(config.MOTION_EN)                                               # a new move has to say here which ways it goes
both=film("both",lambda p:(1.7-.7*p,.4*p,0)); assert wrong(both,"pan right")==("out","right"), moved.path(both)   # nobody asked for that much of it
# the user's own words for the camera go before the name of the move
assert not wrong(there,"dolly in",words="The camera pulls back, shows the lamp and goes in again.") and wrong(there,"dolly in")==("out","in")
assert wrong(clips["out"],"static",words="The camera pushes in on the letter")==("out","in") and not wrong(clips["left"],"static",words="Something nobody can guess")
assert not wrong(clips["right"],"static",words="Kamera sağa döner")                          # another language: nobody can tell, so no alarm
assert moved.meant("static",words="The camera does not move.")==["still"] and moved.meant("static",words="")==None

# --- ten takes that are fine: people walk and wave, light flickers, the hand shakes, the model breathes a little
walk=lambda p:(.1+.8*p,.15,.8); near=lambda p:(.5+.03*np.sin(p*12),.05,1.1); step=lambda p:(.5,.3-.1*p,.5+.3*p)
FINE=[("static",lambda p:(1,0,0),walk,{}),("static",lambda p:(1+.03*p,0,0),near,{}),("static",lambda p:(1,.02*np.sin(9*p),.015*np.sin(7*p)),step,{"light":.12}),("handheld",lambda p:(1.05,.025*np.sin(6*p),.02*np.sin(9*p)),near,{}),
    ("dolly in",lambda p:(1+.3*ease(p),.05*p,0),near,{}),("slow zoom",lambda p:(1+.12*p,0,0),walk,{"light":.1}),("dolly out",lambda p:(1.4-.4*ease(p),0,.03*p),step,{}),("pan right",lambda p:(1+.04*p,.7*ease(p),.02*p),walk,{}),
    ("tilt up",lambda p:(1,.03*p,-.3*p),near,{"noise":7}),("pan left",lambda p:(1,-.5*p,0),step,{"noise":6})]
for i,(move,w,who,more) in enumerate(FINE): f=film(f"fine{i}",w,who,**more); assert not wrong(f,move), (i,move,moved.path(f))
sparse=film("sparse",FINE[2][1],step,light=.12,at=world(2,90)); assert not wrong(sparse,"static"), moved.path(sparse)   # hardly anything to follow behind somebody who comes closer
# what the video models made of every move, chosen by people: the examples that the page shows
for f in sorted((config.FRONTEND/"examples"/"cameras").glob("*.mp4")): assert not wrong(f,f.stem.replace("-"," ")), (f.stem,moved.path(f))
# and nothing to hold on to is no alarm either
flat=TMP/"flat.mp4"; subprocess.run([config.FFMPEG,"-y","-v","error","-f","lavfi","-i",f"color=gray:s={W}x{H}:r=24:d=2","-pix_fmt","yuv420p",str(flat)],check=True); assert moved.path(flat)==[]
t0=time.time(); moved.path(clips["in"]); print(f"test_moved ok, {time.time()-t0:.1f} s for a clip of {SEC} s")
