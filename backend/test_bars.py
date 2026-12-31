"""Self-check for bars.py: with music made here, whose bars are known. Run: python test_bars.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bars
R=bars.RATE

def tune(bpm, beat, sec, first=.4, seed=1):
    """Kick on the first beat, hats on the others, a chord that changes each bar (four in turn), some noise; (sound, where its bars begin)."""
    k=np.random.default_rng(seed); per=bars.QUARTERS[beat]; a=k.normal(0,.004,int(sec*R)).astype(np.float32); gap=60/bpm; at=[]
    def put(t, x): i=int(t*R); x=x[:max(0,len(a)-i)]; a[i:i+len(x)]+=x
    for n in range(int((sec-first)/gap)):
        t=np.arange(int(.12*R))/R; put(first+n*gap,(.8*np.sin(2*np.pi*(60+60*np.exp(-t*40))*t) if n%per==0 else .25*k.normal(0,1,len(t)))*np.exp(-t*35))
        if n%per==0: t=np.arange(int(gap*per*R))/R; at.append(first+n*gap); put(at[-1],.12*sum(np.sin(2*np.pi*f*t) for f in np.array((220,277,330))*(1,1.12,.84,.94)[n//per%4])*np.exp(-t*.6))
    return np.stack([a,a],1),np.array(at)
def off(got, at): return max(np.abs(at-x/R).min() for x in got)

def test_grid():
    for bpm,beat in ((90,"4"),(75,"4"),(128,"4"),(100,"3"),(68,"4")):
        for told in (bpm,bpm+1,0):
            a,at=tune(bpm,beat,30); got=bars.grid(a,told,beat); assert len(got)>=len(at)-2 and off(got,at)<.05,(bpm,beat,told,off(got,at),len(got),len(at))
    assert not len(bars.grid(np.zeros((R,2),np.float32),90)) and len(bars.grid(np.zeros((9*R,2),np.float32),90))  # too short, and silence

def test_trimmed():
    a,_=tune(90,"4",20); assert not bars.trimmed(a)[1]  # it still plays when the time is up
    quiet=np.concatenate([a,np.zeros((4*R,2),np.float32)]); got,ended=bars.trimmed(quiet); assert ended and abs(len(got)/R-20)<.5
    assert bars.trimmed(bars.faded(a,17*R,3))[1]  # died away
    t=np.arange(20*R)/R; a=(.5*np.sin(2*np.pi*90*t)*np.exp(-9*(t%.8))).astype(np.float32); assert not bars.trimmed(np.stack([a,a],1))[1]  # only the gap before the next beat
    assert not bars.trimmed(np.zeros((5*R,2),np.float32))[1]

def test_part():
    a,at=tune(90,"4",40); got=bars.part(a,30,90); line=len(got)/R-bars.TAIL
    assert np.abs(at-line).min()<.05 and 30-bars.long(90)<=line<=30 and np.abs(got[-R//100:]).max()<.01 and np.array_equal(got[:20*R],a[:20*R]),line
    got=bars.part(np.zeros((8*R,2),np.float32),30,90); assert len(got)<=8*R  # shorter than wanted
    got=bars.part(a[:3*R],3,90); assert 0<len(got)<=3*R

def test_loop():
    for bpm,beat in ((90,"4"),(100,"3"),(128,"4")):
        a,at=tune(bpm,beat,50); got=bars.loop(a,30,bpm,beat); n=len(got)/R/bars.long(bpm,beat); assert abs(n-round(n))<.03 and abs(len(got)/R-30)<=bars.long(bpm,beat),(bpm,n)
        twice=np.concatenate([got,got]); again=bars.grid(twice,bpm,beat); assert np.abs(np.diff(again)/R-bars.long(bpm,beat)).max()<.03  # the beat goes on over the seam
        seam=np.abs(np.diff(twice[len(got)-50:len(got)+50,0])).max(); assert seam<np.abs(np.diff(got[:,0])).max(),seam  # and nothing clicks
    assert len(bars.loop(a[:10*R],30,128))<=10*R and len(bars.loop(a[:R],30,128))  # less than was asked for

def test_fitted():
    for bpm,beat,sec in ((98,"4",30),(75,"4",28),(100,"3",60),(140,"4",15)):
        b=bars.fitted(bpm,beat,sec); n=sec/bars.long(b,beat); assert abs(b-bpm)<=5 and abs(n-round(n))*bars.long(b,beat)<=abs((m:=sec/bars.long(bpm,beat))-round(m))*bars.long(bpm,beat)+.3,(bpm,b,n)
    assert bars.fitted(96,"4",30)==96  # twelve bars already

def test_files():
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as d: a,_=tune(90,"4",5); f=bars.write(a,pathlib.Path(d)/"a.flac"); assert np.abs(bars.read(f)-a).max()<.001

if __name__=="__main__":
    for n,f in list(globals().items()):
        if n.startswith("test_"): f()
    print("ok: bars")
