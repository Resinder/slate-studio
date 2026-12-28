"""Slate Studio — bars: where the bars of a piece of music lie, and how it ends: by itself, on a bar line with a tail, or never, as a loop.
Only numpy: what is made here keeps one tempo, and the composer was told which. shortcut: a recording that speeds up or slows down has no even bars; take Beat This (MIT) for those when somebody complains."""
import subprocess
import numpy as np
from config import FFMPEG

RATE, HOP = 44100, 441  # hundredths of a second
WAYS = ("end","loop","part")  # what a piece of its own can be: one that comes to its end, one to play round and round, or part of a longer one
TAIL = 2.5  # seconds in which a piece dies away that did not come to an end by itself
QUARTERS = {"2":2,"3":3,"4":4,"6":3}

def read(f): return np.frombuffer(subprocess.run([FFMPEG,"-v","error","-i",str(f),"-ac","2","-ar",str(RATE),"-f","f32le","-"],capture_output=True,check=True).stdout,np.float32).reshape(-1,2)
def write(a, out): subprocess.run([FFMPEG,"-y","-v","error","-f","f32le","-ac","2","-ar",str(RATE),"-i","-",str(out)],input=np.clip(a,-1,1).astype(np.float32).tobytes(),capture_output=True,check=True); return out
def long(bpm, beat="4"): return 60/bpm*QUARTERS[str(beat)]  # one bar, in seconds

def fitted(bpm, beat, seconds):
    """The tempo next to bpm in which whole bars fill the seconds, best groups of four."""
    def off(b): n=seconds/long(b,beat); return abs(n-max(1,round(n)))*long(b,beat)+(.3 if round(n)%4 else 0)+.1*abs(b-bpm)
    return min(range(max(40,bpm-5),min(220,bpm+5)+1),key=off)

def loud(a, n=5):
    """How loud every n hundredths are, in dB."""
    m=a.mean(1); m=m[:len(m)//(HOP*n)*HOP*n].reshape(-1,HOP*n); return 20*np.log10(np.sqrt((m**2).mean(1))+1e-6)
def trimmed(a):
    """(without the silence at its end, whether it came to its end by itself): it was silent before its time was up, or had died away, to less than its own gaps between two beats."""
    db=loud(a)
    if not len(db): return a,False
    body=np.percentile(db,75); on=np.flatnonzero(db>max(-55,body-40))
    if not len(on): return a,False
    last=on[-1]+1; gaps=np.convolve(db[:-40],np.ones(5)/5,"valid") if len(db)>60 else db; return a[:(last+6)*5*HOP],bool(len(db)-last>=6 or db[-5:].mean()<min(body-20,np.percentile(gaps,5)-3))

def grid(a, bpm=0, beat="4"):
    """The bar lines, in samples. bpm: what the composer was told; 0 when nobody knows.
    Tried on 16 pieces of the three music models (T5472): both halves of 14 gave the same beats, of 13 the same first beat. A slow piano without a pulse has none to find."""
    m=a.mean(1); n=len(m)//HOP-4
    if n<200: return np.zeros(0,int)
    win=np.hanning(4*HOP).astype(np.float32); at=np.arange(n)*HOP; spec=np.concatenate([np.log1p(100*np.abs(np.fft.rfft(m[at[i:i+500,None]+np.arange(4*HOP)]*win))[:,:400]) for i in range(0,n,500)])
    up=np.maximum(0,np.diff(spec,axis=0,prepend=spec[:1])); hit,low=up.mean(1),up[:,1:7].mean(1); hit=np.maximum(0,hit-np.convolve(hit,np.ones(50)/50,"same"))  # low: under 150 Hz, where the first beat of a bar mostly is
    def comb(b, step=.01):
        """How much the hits fall on beats of b a minute, and the best place of the first one."""
        gap=6000/b; first=np.arange(0,gap,1); k=np.arange(int(n/gap)-1); i=np.rint(first[:,None]+k*gap).astype(int); s=hit[np.clip(i,0,n-1)].mean(1); return s.max(),first[s.argmax()]
    tried=np.arange(bpm*.97,bpm*1.03,.05) if bpm else np.arange(65,150,.1); scores=[comb(b) for b in tried]; b=int(np.argmax([s for s,_ in scores])); gap=6000/tried[b]; first=scores[b][1]
    per=QUARTERS[str(beat)]; k=np.arange(int((n-first)/gap)); i=np.rint(first+k*gap).astype(int); near=np.max([low[np.clip(i+x,0,n-1)] for x in (-2,-1,0,1,2)],0)
    down=int(np.argmax([near[p::per].mean() if len(near[p::per]) else 0 for p in range(per)])); return (np.rint(first+k[down::per]*gap)*HOP).astype(int)+2*HOP  # the middle of the window that heard it

def faded(a, at, tail=TAIL):
    """Up to the bar line, whose first beat still sounds and dies away."""
    end=min(len(a),at+int(tail*RATE)); out=a[:end].copy(); n=end-at
    if n>0: out[at:]*=(np.cos(np.linspace(0,np.pi/2,n))**2)[:,None].astype(np.float32)
    return out
def part(a, seconds, bpm=0, beat="4", tail=TAIL):
    """The first seconds of a longer piece, to the last bar line in them."""
    want=int(seconds*RATE); bars=[x for x in grid(a,bpm,beat) if want*.5<x<=min(want,len(a)-RATE)]; return faded(a,bars[-1] if bars else max(0,min(want,len(a))-int(tail*RATE)),tail)
def loop(a, seconds, bpm=0, beat="4"):
    """Whole bars, about the seconds, out of the middle: from where the piece sounds most like what follows the end. What follows the end goes over into the beginning, so nobody hears where it starts again."""
    a,_=trimmed(a); bars=grid(a,bpm,beat); lap=RATE//4
    if len(bars)<3: return faded(a,max(0,min(int(seconds*RATE),len(a))-RATE))
    bar=int(np.median(np.diff(bars))); n=min(max(1,round(seconds*RATE/bar)),(len(a)-lap-bars[0])//bar)
    def like(s, e):
        x,y=(np.log1p(100*np.abs(np.fft.rfft(a[i:i+bar].mean(1)[:bar//4096*4096].reshape(-1,4096)*np.hanning(4096),axis=1))[:,:400]) for i in (s,e)); return -np.abs(x-y).mean()
    if n<1: return faded(a,bars[-1])
    can=[(s,s+n*bar) for s in bars if s+n*bar+lap<=len(a)]; s,e=max(can,key=lambda p: like(*p) if p[1]+bar<=len(a) else -9e9)
    out=a[s:e].copy(); t=np.linspace(0,np.pi/2,lap)[:,None].astype(np.float32); out[:lap]=out[:lap]*np.sin(t)+a[e:e+lap]*np.cos(t); return out
