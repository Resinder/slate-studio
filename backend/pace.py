"""Time inside a scene: a few points say how fast it runs there and whether it stands still for a moment; between two points the speed changes evenly. The clip itself stays, a new one is made beside it.
Where it runs slowly, the pictures in between are drawn by the model that also brings Wan's clips to their frame rate; without it the pictures are shown longer."""
import functools, math, re, subprocess, uuid
import numpy as np
import pipeline as P, stretch

SLOWEST, FASTEST = .1, 4
HOLD = 5          # seconds a moment can stand still
MOST = 12         # points
LONGEST = 300     # seconds, before and after
TIMES = 8         # as many pictures the model draws out of one, at most
ROOM = 3e9        # bytes of pictures that ComfyUI holds at once, 12 for a dot
STEP = 1/200      # seconds in which the speed counts as even
EDGE = .03        # seconds in which the sound goes and comes back around a held moment

def checked(points, sec):
    """The points [[second of the clip, speed, seconds it stands still]] in their order and in their bounds; [] when time runs as always. ValueError when they are something else."""
    if not isinstance(points,list) or len(points)>MOST: raise ValueError(f"A scene can have {MOST} points.")
    out={}
    for p in points:
        if not (isinstance(p,list) and len(p)==3 and all(type(x) in (int,float) and math.isfinite(x) for x in p)): raise ValueError("unknown point")
        at,speed,hold=p; at=round(max(0,min(sec,at)),3); out[at]=[at,round(max(SLOWEST,min(FASTEST,speed)),2),round(max(0,min(HOLD,hold)),2)]
    out=[out[k] for k in sorted(out)]
    if all(p[1]==1 and not p[2] for p in out): return []
    if sec>LONGEST or lasts(out,sec)>LONGEST: raise ValueError(f"A scene in which time changes can last {LONGEST//60} minutes at most. Split it first.")
    return out
def speeds(points, u): return np.interp(u,[p[0] for p in points],[p[1] for p in points])
@functools.lru_cache(64)
def _clock(points, sec):
    u=np.unique(np.concatenate([np.arange(0,sec,STEP),[sec],[p[0] for p in points if p[0]<=sec]])); t=np.concatenate([[0],np.cumsum(np.diff(u)/speeds(points,(u[1:]+u[:-1])/2))])
    for at,_,hold in reversed(points):
        if hold and at<=sec: k=int(np.searchsorted(u,at)); u=np.insert(u,k+1,at); t=np.concatenate([t[:k+1],t[k:]+hold])
    return u,t
def clock(points, sec): return _clock(tuple(map(tuple,points)),sec)
def lasts(points, sec): return float(clock(points,sec)[1][-1])
def there(points, sec, x): u,t=clock(points,sec); return float(np.interp(x,u,t))  # second of the clip -> of the scene
def back(points, sec, x): u,t=clock(points,sec); return float(np.interp(x,t,u))   # and the other way

def _read(src, w, h, fps):
    """The pictures of a clip, one after the other."""
    p=subprocess.Popen([P.FFMPEG,"-v","error","-i",str(src),"-map","0:v:0","-vf",f"fps={fps}","-f","rawvideo","-pix_fmt","yuv420p","-"],stdout=subprocess.PIPE,stdin=subprocess.DEVNULL)
    try:
        while len(pic:=p.stdout.read(w*h*3//2))==w*h*3//2: yield pic
    finally: p.kill(); p.stdout.close(); p.wait()
def between(src, a, b, times, fps):
    """The pictures a to b of a clip with times as many steps between them, as a clip."""
    name=f"film_pace_{uuid.uuid4().hex[:6]}.mp4"; g={"v":P.N("LoadVideo",file=name),"c":P.N("GetVideoComponents",video=["v",0])}; images=P.smooth(g,["c",0],times)
    P.ff("-i",src,"-an","-vf",f"fps={fps},trim=start_frame={a}:end_frame={b+1},setpts=PTS-STARTPTS","-r",fps,"-c:v","libx264","-pix_fmt","yuv420p","-crf","8",P.COMFY_IN/name)
    return P.comfy_run({**g,"cv":P.N("CreateVideo",images=images,fps=float(fps)),"save":P.N("SaveVideo",video=["cv",0],filename_prefix="film_clip",format="auto",codec="auto")},1800)

def plan(points, n, fps, least, w, h, smooth):
    """Which picture is seen when: [((a, b, times) of the pieces to draw, or None for the clip itself, number of the picture in it)], for a clip of n pictures."""
    sec=n/fps; u,t=clock(points,sec); total=max(1,round(max(t[-1],least)*fps)); at=np.interp(np.arange(total)/fps,t,u); f=np.minimum(at*fps,n-1); f[-1]=n-1; v=speeds(points,at)  # the last one: the next scene may go on from it
    out=[(None,int(x+.5+1e-6)) for x in f]; slow=v<.95; i=0
    while smooth and i<total:
        if not slow[i]: i+=1; continue
        e=i
        while e<total and slow[e]: e+=1
        times=int(min(TIMES,max(2,math.ceil(1/v[i:e].min())))); long=max(1,int(ROOM/(12*w*h*times))-1); lo=int(f[i]); hi=math.ceil(f[e-1]-1e-6)
        for k in range(i,e):
            a=lo+int((f[k]-lo)//long)*long; b=min(hi,a+long)
            if b>a: out[k]=((a,b,times),round((f[k]-a)*times))
        i=e
    return out
def film(src, out, points, fps, least=0, tell=lambda part: None):
    """The clip with time running as the points say, at least so many seconds long: it stands still at its end until then."""
    w,h=P.ff_size(src); n=P.frames(src,fps); all_=plan(points,n,fps,least,w,h,P.smooths()); pieces=list(dict.fromkeys(k for k,_ in all_ if k)); at={}; raw=[]
    said=re.search(r"Video:.*?yuv\w+\(\w+, (?!progressive|unknown)([\w-]+)(?:/([\w-]+)/([\w-]+))?[,)]",P.ff("-i",src,"-t","0","-f","null","-")); hue=[f"{k}={v}" for k,v in zip(("colorspace","color_primaries","color_trc"),(said[1],said[2] or said[1],said[3] or said[1])) if v!="unknown"] if said else []  # raw pictures do not say which colours they are in
    p=None
    try:
        for i,k in enumerate(pieces,1): P.check_stop(); tell(f"{i} of {len(pieces)}" if len(pieces)>1 else ""); raw.append(between(src,*k,fps)); at[k]=[_read(raw[-1],w,h,fps),-1,None]
        at[None]=[_read(src,w,h,fps),-1,None]
        p=subprocess.Popen([P.FFMPEG,"-v","error","-y","-f","rawvideo","-pix_fmt","yuv420p","-s",f"{w}x{h}","-r",str(fps),"-i","-","-an",*(["-vf","setparams="+":".join(hue)] if hue else []),*map(str,P.finish.encode(False,18)),"-r",str(fps),str(out)],stdin=subprocess.PIPE)
        for k,j in all_:
            P.check_stop(); x=at[k]
            while x[1]<j:
                if (pic:=next(x[0],None)) is None: break  # one picture fewer than counted: the last one stays
                x[1]+=1; x[2]=pic
            if x[2] is None: raise RuntimeError("The pictures of this scene cannot be read.")
            p.stdin.write(x[2])
        p.stdin.close()
        if p.wait(): raise RuntimeError("ffmpeg could not write the scene.")
    except BaseException:
        if p: p.kill(); p.wait()
        P.rid(out); raise
    finally:
        for x in at.values(): x[0].close()
    return out

def sound(src, out, points, sec):
    """A sound that runs along with the clip of sec seconds: deeper where it is slow, as on a tape, and silent while a moment stands still. What it has after the clip runs as always."""
    x=stretch._read(src); rate=stretch.RATE; u,t=clock(points,sec); u,t=(np.append(k,k[-1]+max(0,len(x)/rate-sec)) for k in (u,t)); total=int(t[-1]*rate); y=np.zeros((total,2),np.float32); whole=np.concatenate([np.zeros((1,2)),np.cumsum(x,0,dtype=np.float64)]); on=np.arange(len(x)+1)
    for a in range(0,total,1<<20):  # piece by piece: a long sound does not fill the memory
        b=min(total,a+(1<<20)); at=np.interp(np.arange(a,b+1)/rate,t,u)*rate; step=np.diff(at)
        for c in range(2):
            one=np.interp(at[:-1],on[:-1],x[:,c],right=0)
            y[a:b,c]=np.where(step>1.01,(np.interp(at[1:],on,whole[:,c])-np.interp(at[:-1],on,whole[:,c]))/np.maximum(step,1e-9),one)  # faster: the mean of what is passed over, or high tones come back as others
        for p in points:
            if p[2] and p[0]<=sec: s=t[np.searchsorted(u,p[0])]; y[a:b]*=np.interp(np.arange(a,b)/rate,[s-EDGE,s,s+p[2],s+p[2]+EDGE],[1,0,0,1])[:,None].astype(np.float32)
    stretch._write(y,out); return out
