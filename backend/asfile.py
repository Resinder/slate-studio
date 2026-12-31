"""Slate Studio — asfile: the finished film as another file: small enough to send, its sound alone, a few seconds as a GIF, or as loud as television asks for.
Nothing is rendered again, all of them come from the finished file. export.py keeps them like its versions."""
import functools, math, shutil
import improve
import pipeline as P
from config import OUTDIR

SMALL = {"mb16":16,"mb25":25,"mb100":100}  # WhatsApp takes 16 MB, most mail servers 25
TV = {"tv23":-23,"tv24":-24}  # LUFS: EBU R128, ATSC A/85
KINDS = {**{k:f"Up to {n} MB" for k,n in SMALL.items()},"mp3":"MP3","wav":"WAV","gif":"GIF","tv23":"Television, -23 LUFS","tv24":"Television, -24 LUFS"}
SOUND = ("mp3","wav")
GIF_SEC, GIF_SIDE, GIF_RATE = 6, 480, 12.5  # a GIF counts in hundredths of a second: 8 for each picture
CLEAR = .045  # bits for each point of each picture, from which H.264 in two passes looks clean

@functools.lru_cache(64)
def facts(name):
    """(seconds, width, height, has sound, bytes) of a finished film: every one has a name of its own."""
    f=OUTDIR/name; return P.ff_dur(f),*P.ff_size(f),P.probe(f)[1],f.stat().st_size
def small(sec, w, h, fps, most, sound=True):
    """How a film stays under `most` megabytes: {w, h, video and audio in kbit/s, poor: it looks bad}, as large as it stays clean. None: it is too long for that."""
    room=most*8000*.97/sec; audio=max(32,min(128,round(room*.15))) if sound else 0; video=int(min(room-audio,20000))  # .97: the container takes a part
    if video<40: return None
    for side in (min(w,h),*(s for s in (1080,720,540,480,360,240) if s<min(w,h))):
        by=side/min(w,h); x,y=(max(2,round(n*by/2)*2) for n in (w,h)); clean=video*1000/(x*y*fps)>=CLEAR
        if clean: break
    return {"w":x,"h":y,"video":video,"audio":audio,"poor":not clean or side<360<=min(w,h)}
def plan(ctx, to):
    """The same for this film. as_is: it is small enough already."""
    sec,w,h,sound,size=facts(ctx["file"]); most=SMALL[to]
    return {"w":w,"h":h,"poor":False,"as_is":True} if size<=most*1e6-20000 else small(sec,w,h,ctx["settings"]["fps"],most,sound)
def about(ctx):
    """What the window has to know before one is ordered."""
    sec,_,_,sound,_=facts(ctx["file"]); return {"sec":round(sec,2),"sound":sound,"small":{k:p and {n:p.get(n,False) for n in ("w","h","poor","as_is")} for k in SMALL for p in [plan(ctx,k)]}}
def refused(ctx, to, part=None):
    """Why this film cannot be such a file, or ""."""
    if to in (*SOUND,*TV) and not facts(ctx["file"])[3]: return "This film has no sound."
    if to in SMALL and not plan(ctx,to): return f"This film is too long for {SMALL[to]} MB."
    if to=="gif" and not (part and len(part)==2 and all(map(math.isfinite,part)) and 0<=part[0] and .5<=part[1]<=GIF_SEC): return f"Choose up to {GIF_SEC} seconds of the film."
    return ""

def make(j, ctx, tmp, to, part=None):
    if why:=refused(ctx,to,part): raise RuntimeError(why)
    src=OUTDIR/ctx["file"]; j["step"]="Writing the file"
    if to in SMALL: return smaller(j,src,tmp,plan(ctx,to),SMALL[to]*1e6-20000)  # what origin.put adds has room
    if to in SOUND: out=tmp/f"sound.{to}"; P.ff("-i",src,"-vn",*(("-c:a","libmp3lame","-b:a","192k") if to=="mp3" else ("-c:a","pcm_s16le")),"-ar","48000",out); return out
    if to=="gif": return moving(src,tmp,*part)
    lufs=improve.loudness(src); gain=TV[to]-lufs if lufs>-70 else 0; out=tmp/"tv.mp4"
    P.ff("-i",src,"-c:v","copy","-af",f"volume={gain:.2f}dB,alimiter=limit=0.7:level=0,aresample=48000","-c:a","aac","-b:a","256k","-movflags","+faststart",out); return out  # 0.7: -3 dB, both rules want peaks below -2
def smaller(j, src, tmp, p, most):
    out=tmp/"small.mp4"
    if p.get("as_is"): shutil.copy(src,out); return out
    rate=p["video"]
    for _ in range(4):
        for n in (1,2):
            P.check_stop(); j["step"]=f"Making it smaller, pass {n} of 2"
            P.ff("-i",src,"-vf",f"scale={p['w']}:{p['h']}:flags=lanczos,setsar=1","-c:v","libx264","-pix_fmt","yuv420p","-preset","medium","-b:v",f"{rate}k","-maxrate",f"{2*rate}k","-bufsize",f"{4*rate}k","-pass",n,"-passlogfile",tmp/"pass",
                *(("-an","-f","null","-") if n==1 else (*(("-c:a","aac","-b:a",f"{p['audio']}k") if p["audio"] else ("-an",)),"-movflags","+faststart",out)))
        if (size:=out.stat().st_size)<=most: return out
        rate=int(rate*.95*most/size)  # a short film can miss its rate
    raise RuntimeError("The film did not get small enough.")
def moving(src, tmp, at, sec):
    dur,w,h,*_=facts(src.name); sec=min(sec,dur); at=max(0,min(at,dur-sec)); by=min(1,GIF_SIDE/max(w,h)); out=tmp/"part.gif"
    P.ff("-ss",f"{at:.3f}","-t",f"{sec:.3f}","-i",src,"-an","-filter_complex",f"[0:v]fps={GIF_RATE},scale={round(w*by)}:{round(h*by)}:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle","-loop","0",out); return out
