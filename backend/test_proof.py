"""Self-check for proof.py: is a recording what was written, and by whom it should be said? Needs only ffmpeg. Run: python test_proof.py"""
import os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import config, scratch; config.OUTDIR=scratch.folder()  # before pipeline copies it: never the user's films
import captions, film, pipeline as P, planner, proof
OUT=config.OUTDIR; RATE=48000; RNG=np.random.default_rng(1)

def voice(hz, *parts, end=.12, loud=.3):
    """Somebody speaks: seconds of syllables (above 0) and of rests (below 0). end: seconds of quiet after the last word."""
    out=[]
    for sec in (*parts,-end):
        t=np.arange(round(abs(sec)*RATE))/RATE; soft=RNG.normal(0,.0005,len(t))
        if sec>0: at=2*np.pi*np.cumsum(hz*(1+.08*np.sin(2*np.pi*.8*t)))/RATE; soft+=loud*sum(np.sin(k*at)/k for k in range(1,9))/2*np.clip(1.6*abs(np.sin(np.pi*t/.2)),0,1)
        out.append(soft)
    return np.concatenate(out).astype(np.float32)
kinds=lambda faults: [x["what"] for x in faults]
def heard(text, sec=2., at=0.): ws=text.split(); d=sec/max(1,len(ws)); return [[w,at+i*d,at+(i+1)*d] for i,w in enumerate(ws)]

def test_sound():
    good=voice(120,1.2,-.5,1.4); assert proof.sound(good)==[]
    assert kinds(proof.sound(np.zeros(2*RATE,np.float32)))==["silent"] and kinds(proof.sound(voice(120,2,loud=.0005)))==["silent"] and kinds(proof.sound(np.zeros(0,np.float32)))==["silent"]
    assert kinds(proof.sound(voice(120,1.2,-.5,1.3,end=0)))==["cut"]
    assert kinds(proof.sound(voice(120,1.2,-2.6,1.4)))==["rest"]
    hum=good+.2*np.sin(2*np.pi*50*np.arange(len(good))/RATE).astype(np.float32); hiss=good+RNG.normal(0,.12,len(good)).astype(np.float32)
    assert "noise" in kinds(proof.sound(hum)) and "noise" in kinds(proof.sound(hiss))
    assert proof.sound(voice(120,1.2,-2.6,1.4),acts=True)==[]  # who sobs takes time

def test_person():
    assert proof.person(120,120)==proof.person(142,119)==proof.person(0,120)==proof.person(120,0)==[]
    assert kinds(proof.person(186,119))==kinds(proof.person(182,106))==kinds(proof.person(120,210))==["voice"]  # two takes that were heard to be somebody else (T5130)
    assert proof.person(170,119,acts=True)==[] and kinds(proof.person(260,119,acts=True))==["voice"]
    assert kinds(proof.unfit(250,"male, elderly"))==["fit"] and proof.unfit(142,"male, elderly")==proof.unfit(203,"female")==proof.unfit(170,"female, elderly")==proof.unfit(250,"male, child")==proof.unfit(230,"male, teenager")==[]
    assert kinds(proof.unfit(110,"female"))==kinds(proof.unfit(120,"male, child"))==["fit"] and proof.unfit(300,"a robot, clear and even")==proof.unfit(300,"")==proof.unfit(0,"male")==[]

def test_words():
    say=lambda text,got,lang="en",known=(): proof.words(text,heard(got),lang,known)
    text="The old man lights the lamp every evening."; assert say(text,text)==say(text,"the old man lights the lamp every evening")==[]
    assert say(text,"The old man lights the train every evening")==[{"what":"words","text":"lamp","said":"train"}]
    assert say(text,"The old man lights the lamp")==[{"what":"cut","text":"every evening"}]  # the end is missing
    assert kinds(say(text,"Thank you for watching my channel"))==["other"] and kinds(say(text,""))==["other"]
    assert kinds(say(text,"The old man lights the lamp every evening every evening"))==["more"]
    # what whisper writes in another way is no fault
    assert say("She paid 12 dollars for the colour.","She paid twelve dollars for the color.")==say("It is a lighthouse.","It is a light house")==[]
    assert proof.words("12 gemi 1987’de battı.",heard("On iki gemi bin dokuz yüz seksen yedide battı"),"tr",())==proof.words("On iki gemi battı.",heard("12 gemi battı"),"tr",())==[]
    assert proof.words("Işık İstanbul'da söndü.",heard("ışık İstanbul’da söndü"),"tr",())==[]
    assert say("Then Xanthippe left the harbour.","Then Santa left the harbour",known=("Xanthippe",))==[] and say("Hm.","Mhm")==[]  # a name, and what is too short to tell
    assert proof.words("他每天晚上点灯。",heard("他 每 天 晚 上 點 燈"),"zh",())==[]
    # sound without words: a rattle after the line
    a=voice(120,2,-.3,1.8); assert kinds(proof.noise(a,heard(text,2)))==["noise"] and proof.noise(voice(120,2),heard(text,2))==[] and proof.noise(a,[])==[]

def test_worse():
    f=lambda *what: [{"what":w,"text":"x"} for w in what]
    assert proof.worth([])<proof.worth(f("words"))<proof.worth(f("words","words"))<proof.worth(f("other"))<proof.worth(f("silent"))

def test_no_false_alarm():
    """Ten good recordings, high and low, short and long, slow and quick."""
    lines=["Every evening somebody walks down to the pier.","Nobody knows her name.","Wait!","He came back, thirty years later, with the same coat.","What did you hear?","Her akşam, lambalar yanmadan önce, biri rıhtıma iner.","Kimse onun adını bilmez.","Peki bu sessizlik neydi?","So we left.","The sea was calm; the boat was not."]
    for n,line in enumerate(lines):
        hz=(85,110,140,170,200,220,240,95,125,300)[n]; sec=max(.5,len(line)/14); a=voice(hz,sec*.55,-.2-.1*n,sec*.45); got=heard(line,len(a)/RATE-.12)
        assert not (x:=proof.sound(a)+proof.person(P.height(a),hz)+proof.words(line,got,"tr" if n in (5,6,7) else "en",())+proof.noise(a,got)),(line,x)

# ---- in a film, with an engine that errs ----
LAMP="geq=lum='if(lt(hypot(X-20-10*T,Y-40),8),235,16)':cb=128:cr=128"; GRAIN="drawbox=t=fill:c=black,noise=alls=6:allf=t"  # a small bright thing in the night, 1.4 % of the picture; nothing at all, with film grain
def test_picture():
    """What a clip shows, or no longer shows, in small clips that ffmpeg draws."""
    from pathlib import Path
    import tempfile
    d=Path(tempfile.mkdtemp()); clip=lambda name,vf: P.ff("-f","lavfi","-i","testsrc2=s=160x90:r=25:d=5","-vf",vf,"-pix_fmt","yuv420p",d/name) and None or d/name
    kinds=lambda f: [(x["what"],round(x["at"]),round(x["to"])) for x in proof.picture(f,5)]
    fine=clip("fine.mp4","null"); assert kinds(fine)==[]
    black=clip("black.mp4","drawbox=t=fill:c=black:enable='between(t,2,3)'"); assert ("black",2,3) in kinds(black),kinds(black)
    ice=clip("ice.mp4","trim=0:2,tpad=stop_mode=clone:stop_duration=3"); assert kinds(ice)==[("frozen",2,5)],kinds(ice)  # to the end
    assert kinds(clip("blink.mp4","drawbox=t=fill:c=black:enable='between(t,2,2.1)'"))==[]
    assert kinds(clip("night.mp4","colorlevels=romax=.25:gomax=.25:bomax=.25"))==[]  # dark is not black
    assert kinds(clip("lamp.mp4",LAMP))==[]; assert ("black",0,5) in kinds(clip("grain.mp4",GRAIN))
def test_whole():
    """The finished film: as long as planned, both ends together, not black where a scene is, not too loud."""
    from pathlib import Path
    import tempfile
    d=Path(tempfile.mkdtemp())
    def made(name, sec=6, tone=6, loud=.3, vf="null"): P.ff("-f","lavfi","-i",f"testsrc2=s=160x90:r=25:d={sec}","-f","lavfi","-i",f"aevalsrc='{loud}*sin(2000*t)':d={tone}:s=48000","-vf",vf,"-pix_fmt","yuv420p","-c:a","aac",d/name); return d/name
    kinds=lambda f,plan=6,free=(): [x["what"] for x in proof.whole(f,plan,free)]
    assert kinds(made("fine.mp4"))==[]
    assert kinds(made("short.mp4",4,4))==["length"]
    assert kinds(made("ends.mp4",6,4))==["ends"]
    assert kinds(made("loud.mp4",loud=1.6))==["clip"]
    gap=made("gap.mp4",vf="drawbox=t=fill:c=black:enable='between(t,2,3)'"); assert kinds(gap)==["black"] and kinds(gap,free=[(1.8,3.2)])==[]
    assert kinds(made("lamp.mp4",vf=LAMP))==[] and kinds(made("grain.mp4",vf=GRAIN))==["black"]
    mute=d/"mute.mp4"; P.ff("-i",d/"fine.mp4","-an","-c","copy",mute); assert kinds(mute)==[]
def test_takes():
    """A take that is black or stands still is made again and the best one stays, with and without a model that looks at pictures."""
    was=film.new_take,film.look,film.happenings,film.reviewer.letters,film.reviewer.unload; made=[]; film.happenings=film.reviewer.letters=lambda *a: ""; film.reviewer.unload=lambda: None
    vf={"good":"null","black":"drawbox=t=fill:c=black:enable='between(t,1,2)'","ice":"trim=0:1,tpad=stop_mode=clone:stop_duration=3"}
    for k,v in vf.items(): P.ff("-f","lavfi","-i","testsrc2=s=160x90:r=25:d=4","-vf",v,"-pix_fmt","yuv420p",OUT/f"{k}.mp4")
    def run(first, *then, score=None, **settings):
        ctx=film.create("x","film","",{"lang":"en","music":False,"sfx":False,"manner":"","voice":"",**settings},planner.normalize_plan({"scenes":[{"visual":"sea"}]})); s=ctx["scenes"][0]; then=list(then); made.clear()
        def new(*a, **k): kind=then.pop(0) if made else first; made.append(kind); s["takes"].append({"clip":f"{kind}.mp4","thumb":"x.jpg","image":"x.png","follows":None,"size":list(film.frame_size(ctx)),"sec":4,"qc":None,"fps":25}); s["take"]=len(s["takes"])-1; s["stale"]=False
        film.new_take=new; film.look=lambda *a,**k: score and {"match":score,"depicts":"x","issues":"none"}; new(); film.check({},ctx,0,fix=True); return ctx,s,film.take(ctx,s)
    try:
        for score in (None,90):
            ctx,s,t=run("good",score=score); assert len(made)==1 and t["flaws"]==[]
            for bad in ("black","ice"):
                ctx,s,t=run(bad,"good",score=score); assert made==[bad,"good"] and t["clip"]=="good.mp4" and t["again"]==1,(score,made,t)
                ctx,s,t=run(bad,bad,score=score); assert len(made)==2 and t["flaws"] and t["qc"]["match"]<ctx["settings"]["qc_threshold"] and "1" in t["qc"]["issues"],t["qc"]
                film.check({},ctx,0,fix=True); assert len(made)==2       # not again with every update of the film
        ctx,s,t=run("ice",autofix=False); assert len(made)==1 and t["flaws"]
        ctx,s,t=run("ice",qc_check=False); assert len(made)==1 and t["qc"] is None
    finally: film.new_take,film.look,film.happenings,film.reviewer.letters,film.reviewer.unload=was
def test_examined():
    """The finished film's own faults, without what may be black: fades, the card and the user's own video."""
    vf="drawbox=t=fill:c=black:enable='between(t,2,3)'"; P.ff("-f","lavfi","-i","testsrc2=s=160x90:r=25:d=6","-vf",vf,"-pix_fmt","yuv420p",OUT/"six.mp4")
    ctx=film.create("x","film","",{"lang":"en"},planner.normalize_plan({"scenes":[{"visual":"sea"},{"visual":"sky"}]})); ctx["settings"]|={"fade":False,"card":False}
    takes=[{"clip":"a.mp4","qc":{"match":90,"picture":90},"flaws":[],"again":1},{"clip":"b.mp4","qc":None}]
    for s,t in zip(ctx["scenes"],takes): s["takes"]=[t]; s["take"]=0
    look=lambda secs=(3,3): (x:=film.examined(ctx,takes,secs,"six.mp4")) | {"faults":[{**f,"to":round(f["to"])} if "to" in f else f for f in x["faults"]]}
    x=look(); assert x=={"faults":[{"what":"black","at":2.0,"to":3.0}],"scenes":2,"pictures":1,"clips":1,"lines":0,"voices":0,"words":0,"again":1},x
    assert [f["what"] for f in look((3,5))["faults"]]==["length","black"]
    takes[0]["source"]="a.mp4"; assert look()["faults"]==[]
def test_covered():
    """In the real mix: music goes down under a voice by itself, a loud effect is turned down under the line it covers and nowhere else, and what cannot be cured is named."""
    from pathlib import Path
    import tempfile
    d=Path(tempfile.mkdtemp()); sec=8; P.ff("-f","lavfi","-i",f"color=s=64x64:r=10:d={sec}",d/"v.mp4"); a=np.zeros(sec*RATE,np.float32); one=voice(140,.8,-.2,.8); a[RATE:RATE+len(one)]=one; a[5*RATE:5*RATE+len(one)]=one; P.write_wav(d/"voice.wav",a)
    def hiss(level, *at):
        x=np.fft.rfft(RNG.normal(0,1,sec*RATE)); hz=np.fft.rfftfreq(sec*RATE,1/RATE); x[(hz<300)|(hz>4000)]=0; x=np.fft.irfft(x); x*=level/x.std()*np.repeat([n in at for n in range(sec)],RATE); P.write_wav(d/"fx.wav",x); return d/"fx.wav"
    lines=[("a",0,1,2.8),("b",1,5,6.8)]
    def mixed(fx, music=False, mend=True, level=1):
        got=[]; out=d/"m.mp4"
        def under(heard): got.append(proof.covered(heard,lines,mend)); return got[0][1]
        P.master_mix(d/"v.mp4",d/"voice.wav",fx if music else None,None if music else fx,out,(1,1,level),False,under); assert not list(d.glob("*.raw")); return *got[0],P.read_wav(out)
    good={"looked":2,"lowered":0,"covered":[]}
    x,low,_=mixed(hiss(.02,*range(sec))); assert x==good and not low["sfx"],x                       # a calm sea under it
    x,low,_=mixed(hiss(.3,0,3,4,7)); assert x==good and not low["sfx"],x                              # loud, but between the lines
    x,low,_=mixed(hiss(.1,*range(sec)),music=True); assert x==good and not low["music"],x             # music makes room by itself
    fx=hiss(.2,1,2,3); x,low,after=mixed(fx); assert x=={**good,"lowered":1} and len(low["sfx"])==1 and low["sfx"][0][:2]==(1,2.8),(x,low)
    P.master_mix(d/"v.mp4",d/"voice.wav",None,fx,d/"n.mp4"); plain=P.read_wav(d/"n.mp4"); db=lambda x,s: 20*np.log10(np.sqrt((x[int(s*RATE):int((s+.15)*RATE)]**2).mean())+1e-9)
    assert db(plain,1.82)-db(after,1.82)>4 and abs((db(plain,3.5)-db(plain,5.1))-(db(after,3.5)-db(after,5.1)))<1.5                 # in the rest between two words it is quieter, after the line as loud as before
    x,low,_=mixed(fx,mend=False); assert x=={**good,"covered":[{"scene":"a","n":0,"by":"sfx"}]} and not low["sfx"],x
    x,low,_=mixed(hiss(.3,5,6),level=2); assert x=={**good,"covered":[{"scene":"b","n":1,"by":"sfx"}]} and low["sfx"][0][2]==proof.MOST,(x,low)
    many=P.turned_down([(n*3,n*3+2,6) for n in range(150)]); P.write_wav(d/"long.wav",np.full(RATE,.1,np.float32)); P.ff("-i",d/"long.wav","-af",many,d/"out.wav")  # a long film
    assert P.turned_down([(1,2,5),(2.2,3,9)]).count("clip")==1
def mouth_of(a, late, n, rate=25):
    """How a mouth moves that says a: where the voice changes, with a tremble."""
    step=RATE//rate; e=np.sqrt((a[:len(a)//step*step].reshape(-1,step)**2).mean(1)); o=np.zeros(n); at=round((.3+late)*rate); e=e[:n-at]; o[at:at+len(e)]=(e/e.max())**.6; return np.abs(np.diff(o,prepend=0))+abs(RNG.normal(0,.02,n))
def test_lips():
    talk=voice(130,.7,-.3,1.1,-.5,.4,-.2,.9); n=round((len(talk)/RATE+.8)*25)
    for late in (0,.08,.48,-.2): x=proof.lips(mouth_of(talk,late,n),25,talk,.3); assert x is not None and abs(x-late)<=.08,(late,x)
    assert proof.lips(np.abs(RNG.normal(0,1,n)),25,talk,.3) is None and proof.lips(np.zeros(n),25,talk,.3) is None      # somebody who chews, and nobody who moves
    assert proof.lips(mouth_of(talk,0,n)[:20],25,talk,.3) is None
def test_mouth():
    """A drawn face, and a finder that knows where it is: only the mouth counts, not the head."""
    import cv2
    from pathlib import Path
    import tempfile
    d=Path(tempfile.mkdtemp()); at=lambda n: 160+10*np.sin(n/9); faces=film.faces; n=75; row=lambda n,w=120.: [at(n)-60,50,w,150,at(n)-25,100,at(n)+25,100,at(n),125,at(n)-20,155,at(n)+20,155,.9]
    def clip(open_):
        for i in range(n):
            im=np.full((240,320,3),90,np.uint8); x=int(at(i)); cv2.ellipse(im,(x,125),(60,80),0,0,360,(170,190,220),-1); [cv2.circle(im,(x+k,100),7,(40,30,30),-1) for k in (-25,25)]; cv2.ellipse(im,(x,155),(20,2+int(14*open_(i))),0,0,360,(30,20,90),-1); cv2.imwrite(str(d/f"{i:03}.png"),im)
        P.ff("-framerate","25","-i",d/"%03d.png","-c:v","libx264","-crf","12","-pix_fmt","yuv420p",d/"c.mp4"); return d/"c.mp4"
    class Net:
        def __init__(self, *more): self.n=0; self.more=more
        def setInputSize(self, size): self.size=size
        def detect(self, im): i=min(self.n*5,n-1); self.n+=1; return 1,np.array([[*(v/2 for v in r[:14]),.9] for r in (row(i),*self.more)],np.float32)
    was=faces.nets
    try:
        talks=clip(lambda i: abs(np.sin(i/3)) if 25<=i<50 else 0); faces.nets=lambda net=Net(): (net,None); m=faces.mouth(talks); assert len(m)==n and m[27:48].mean()>4*max(m[2:23].mean(),m[53:].mean()),(m[27:48].mean(),m[2:23].mean())
        faces.nets=lambda net=Net(row(0)): (net,None); assert faces.mouth(talks) is None                 # two people: nobody knows who speaks
    finally: faces.nets=was
def test_checks_in_film():
    """What the film keeps of these checks, and what the page is told."""
    ctx=film.create("x","film","",{"lang":"en","fade":False,"card":False},planner.normalize_plan({"scenes":[{"visual":"sea","narration":"One."},{"visual":"sky","narration":"Two."}]}))
    ctx["scenes"][0]["narr"]={"wav":"a.wav","sec":2,"parts":[{"at":0,"sec":.8,"wav":"b.wav"},{"at":1.2,"sec":.8,"wav":"c.wav"}]}; ctx["scenes"][1]["narr"]={"wav":"d.wav","sec":3}; a,b=(s["id"] for s in ctx["scenes"])
    got=film.lines_at(ctx,[4,3],[(OUT/"a.wav",2),(OUT/"d.wav",3)],[(.5,.3),(.3,0)]); assert [(x[0],x[1],round(x[2],2),round(x[3],2)) for x in got]==[(a,0,.5,1),(a,1,1.4,2.2),(b,0,4.3,7)],got  # without what a trim took away, and not longer than its scene
    ctx["checked"]={"covered":[{"scene":a,"n":1,"by":"music"}],"late":[{"scene":b,"sec":.5}]}; assert film.misheard(ctx,ctx["scenes"][0])==[{"n":1,"what":"covered","by":"music"}] and film.misheard(ctx,ctx["scenes"][1])==[{"n":0,"what":"lips","sec":.5}]
def test_addon():
    """An add-on that changes nothing is said, after two tries, and once: again only when its strength or its words are others. One that shows is never tried again."""
    import cv2
    was=P.picture,P.trigger; drawn=[]; word=[""]; P.trigger=lambda l: word[0]; y,x=np.mgrid[:270,:480]
    def photo(seed): r=np.random.default_rng(seed); im=np.dstack([90+60*np.sin(x/70+seed+c)+40*np.cos(y/50+c) for c in range(3)]); return np.clip(im+cv2.resize(r.normal(0,25,(60,100,3)),(480,270)),0,255).astype(np.uint8)
    kind=[""]
    def picture(words, model, w, h, lora="", weight=.8, src=None, change=1., seed=None):
        drawn.append((lora,seed)); im=photo(seed)
        if lora: im={"pixels":lambda: cv2.resize(cv2.resize(im,(48,27)),(480,270),interpolation=0)//64*64,"grey":lambda: cv2.cvtColor(cv2.cvtColor(im,6),8),"":lambda: np.clip(im*1.02+1,0,255).astype(np.uint8)}[kind[0]]()
        f=OUT/f"drawn{len(drawn)}.png"; cv2.imwrite(str(f),im); return f
    P.picture=picture; home=film.models.DATA; film.models.DATA=OUT; ctx=film.create("x","film","",{"lang":"en","lora":"none","imgmodel":"m"},planner.normalize_plan({"scenes":[{"visual":"sea"}]})); s=ctx["scenes"][0]
    def tried(lora, how="", **settings): kind[0]=how; ctx["settings"]|={"lora":lora,**settings}; drawn.clear(); film.try_addon({},ctx,s,"m"); return len(drawn),film.addon_plain(ctx)
    try:
        assert film.addon_plain(ctx) is None
        assert tried("none")==(4,True) and {n for _,n in drawn}=={7,8} and tried("none")==(0,True) and film.view(ctx)["addon_plain"]
        assert film.addon_plain({**ctx,"settings":{**ctx["settings"],"lora_weight":1.2}}) is None and tried("none","pixels",lora_weight=1.2)==(2,False) and tried("none")==(0,False)
        assert tried("grey","grey")==(2,False)
        assert tried("worded")==(4,True); word[0]=", pixel art"; assert tried("worded","pixels")==(2,False)
        assert tried("off",qc_check=False)==(0,None)
        def broken(*a,**k): raise RuntimeError("out of memory")
        P.picture=broken; assert tried("bad",qc_check=True)[1] is None
    finally: P.picture,P.trigger=was; film.models.DATA=home
def test_film():
    takes=[]; said=[]; ears=[]; n=iter(range(999)); real=P.g_voice,P.g_lines,P.release,captions.heard_in,captions.dub.hears; P.release=lambda e: None; P.g_lines=lambda *a,**k: None
    def speak(text, like=None, plain=None, **more):
        said.append((text,like and Path(like).name)); f=OUT/f"voice_{next(n)}.wav"; a,words=takes.pop(0) if takes else (GOOD,text); f.with_suffix(".txt").write_text(words,encoding="utf-8"); P.write_wav(f,a); WORDS[len(a)]=words
        if plain: P.write_wav(plain,a)
        return f
    WORDS={}; GOOD=voice(120,1.5); have=[True]
    def listen(sound, tag, lang, tell, apart):  # whisper: it knows what was said by how long each recording is
        ears.append(1); out=[]; at=0
        for sec,parts in NOW:
            for b,long_,words in parts: out+=[[x,at+b+p,at+b+q] for x,p,q in heard(words,long_-.15)]
            at+=sec+captions.APART
        return lang,out
    NOW=[]; one=captions.listen
    def listened(j, ctx, recs): NOW[:]=[(P.ff_dur(OUT/r["wav"]),[(p.get("at",0),p["sec"],WORDS[len(P.read_wav(OUT/p["wav"]))]) for p in r.get("parts") or [r]]) for r in recs]; return one(j,ctx,recs)
    P.g_voice=speak; captions.heard_in=listen; captions.dub.hears=lambda: have[0]; captions.listen=listened
    long=iter(np.arange(1.5,9,.01))  # no two are as long, so that the pretend whisper can tell them apart
    take=lambda words,hz=120,**k: (voice(hz,next(long),**k),words)
    A,B="The old man lights the lamp every evening.","Nobody has ever seen his face up close."
    def new(*words, cast=(), **settings):
        ctx=film.create("x","film","",{"lang":"en","music":False,"manner":"","voice":"","sfx":False,**settings},planner.normalize_plan({"cast":[{"name":"Tom","kind":"person","look":c} for c in cast],"scenes":[{"visual":"sea","narration":w,**({"speaker":"Tom"} if cast else {})} for w in words]})); return ctx
    def run(ctx, *t): takes[:]=t; said.clear(); ears.clear(); film.narrations({},ctx,ctx["scenes"]); return ctx["scenes"]
    line=lambda ctx,i=0: film.view(ctx)["scenes"][i]["line"]
    try:
        man="a bearded man, 70 years old"
        ctx=new(A,B,cast=[man]); s=run(ctx,take(A),take(B)); assert len(said)==2 and len(ears)==1 and line(ctx)["weak"]==line(ctx,1)["weak"]==[] and s[0]["narr"]["proof"]["looked"]==["sound","voice","words"] and "words" in s[0]["narr"],(said,s[0]["narr"])
        run(ctx); assert not said and not ears  # looked at once
        # a wrong word: only that line is said again, and the right one is in the film
        ctx=new(A,B,cast=[man]); s=run(ctx,take(A.replace("lamp","train")),take(B),take(A)); assert [x[0] for x in said]==[A,B,A] and not line(ctx)["weak"] and s[0]["narr"]["proof"]["again"]==1,(said,s[0]["narr"]["proof"])
        # never right: the best take stays, and it is named
        ctx=new(A,cast=[man]); s=run(ctx,take(A.replace("lamp","train")),take("Thank you for watching my show")); assert len(said)==2 and line(ctx)["weak"]==[{"n":0,"what":"words","text":"lamp","said":"train"}],line(ctx)
        # heard the same in both takes: whisper does not know the word, so nobody is alarmed, and it is not called right either
        ctx=new(A,cast=[man]); run(ctx,take(A.replace("lamp","train")),take(A.replace("lamp","train"))); assert line(ctx)["weak"]==[] and line(ctx)["unsure"]==[{"n":0,"what":"words","text":"lamp","said":"train"}],line(ctx)
        # another person's voice, a silent line, an end that is cut off: heard at once, before the next line copies them
        ctx=new(A,B,cast=[man]); run(ctx,take(A,250),take(A),take(B,215),take(B)); assert [x[0] for x in said]==[A,A,B,B] and said[1][1] is None and said[3][1] and not line(ctx)["weak"] and not line(ctx,1)["weak"],said
        ctx=new(A,cast=[man]); run(ctx,take(A,loud=.0003),take(A)); assert len(said)==2 and not line(ctx)["weak"]
        ctx=new(A,cast=[man]); run(ctx,take(A,end=0),take(A,end=0)); assert len(said)==2 and [x["what"] for x in line(ctx)["weak"]]==["cut"]
        # a try that fails does not cost the take that is there
        ctx=new(A,cast=[man]); was=film._retry; count=iter((0,1)); film._retry=lambda f: f() if not next(count) else (_ for _ in ()).throw(RuntimeError("away"))
        try: run(ctx,take(A,end=0)); assert [x["what"] for x in line(ctx)["weak"]]==["cut"]
        finally: film._retry=was
        # as often as the settings say; not at all when weak scenes stay as they are; nothing is looked at when the check is off
        ctx=new(A,cast=[man],qc_retries=3); run(ctx,*[take(A,end=0)]*4); assert len(said)==4
        ctx=new(A,cast=[man],autofix=False); run(ctx,take(A.replace("lamp","train"))); assert len(said)==1 and line(ctx)["weak"]
        ctx=new(A,cast=[man],qc_check=False); s=run(ctx,take(A.replace("lamp","train"),end=0)); assert len(said)==1 and "proof" not in s[0]["narr"] and not ears and line(ctx)["weak"]==[]
        # without whisper the words are not called right; when it comes later, they are looked at
        have[0]=False; ctx=new(A,cast=[man]); s=run(ctx,take(A.replace("lamp","train"))); assert not ears and s[0]["narr"]["proof"]["looked"]==["sound","voice"]; have[0]=True
        # stopped after whisper answered and before anything was compared: it is not asked again
        ctx=new(A,cast=[man]); s=run(ctx,take(A)); s[0]["narr"]["proof"]["looked"].remove("words"); ears.clear(); film.narrations({},ctx,s); assert not ears and "words" in s[0]["narr"]["proof"]["looked"]
        # a try that whisper finds worse is no version of the line, and pushes none of the user's out, whichever of the two wins
        bad=A.replace("lamp","train"); worse="Thank you for watching my show"
        for first,second,wins in ((bad,A,1),(bad,worse,0)):
            ctx=new(A,cast=[man]); s=run(ctx,take(A)); say=lambda *t: (takes.__setitem__(slice(None),t),film.narrations({},ctx,s,again=[0]))
            for _ in range(film.VERSIONS-1): say(take(A))
            had=[x["wav"] for x in film.voices(s[0])]; assert len(had)==film.VERSIONS; files=set(OUT.glob("*.wav")); say(take(first),take(second))
            now=[x["wav"] for x in film.voices(s[0])]; assert now[:-1]==had[1:] and now[-1]==s[0]["narr"]["wav"] and all((OUT/w).is_file() for w in now),(had,now)
            left={f.name for f in set(OUT.glob("*.wav"))-files}; assert left<={x.get(k) for x in film.voices(s[0]) for k in ("wav","plain")} and not film.SPARE,left  # no file of the loser
            assert bool(line(ctx)["weak"])!=wins,line(ctx)
        # several lines in one scene: the one that is wrong is said again, alone
        ctx=new(A,cast=[man]); ctx["scenes"][0]["replies"]=[{"speaker":"","narration":B,"how":""}]; ctx["settings"]["voice"]="x"; s=run(ctx,take(A),take(B.replace("face","house")),take(B)); assert [x[0] for x in said]==[A,B,B] and not line(ctx)["weak"],(said,line(ctx))
        # a film of today opens and is updated as it is
        ctx=new(A,cast=[man]); s=run(ctx,take(A,end=0),take(A,end=0)); del s[0]["narr"]["proof"]; s[0]["voices"][-1].pop("proof",None); said.clear(); film.narrations({},ctx,ctx["scenes"]); assert not said and line(ctx)["weak"]==[]
    finally: P.g_voice,P.g_lines,P.release,captions.heard_in,captions.dub.hears=real; captions.listen=one

if __name__=="__main__":
    for t in (test_sound,test_person,test_words,test_worse,test_no_false_alarm,test_picture,test_whole,test_takes,test_examined,test_film): t()
    print("ok: proof")
