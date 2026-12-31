"""Slate Studio — proof: is a recording what was written, and is it the person who should say it? Code and whisper tell, no language model is asked.
A fault is {what, ...}, the first that a listener would name first: silent; other (said: something else is said); fit (the voice of another sex or age);
voice (somebody else, by: semitones); cut (the end is missing, text: the words); words (text is written, said is heard); more (said: words nobody wrote); noise; rest.
The limits were set on 39 recordings of the voice trials (most Turkish, several engines): their ends lay 31 dB and more under the voice, their quiet moments 37, their longest rest was 1.5 s.
The words were tried with whisper on 105 good recordings (87 Turkish, 18 English): 0 false alarms with -mc 0 (dub.listen, apart), 10 without; 392 other words, 105 missing ends, 105 other lines, 65 additions: all found. Six lines take 7 s."""
import difflib, re
import numpy as np
import captions, dub, pipeline as P, spoken, titles

QUIET = -45  # dB: a voice that is nowhere louder is not heard; Slate records it at about -15
CUT   = 12   # dB under the voice: whose last moment is louder than that was cut off
FLOOR = 15   # dB under the voice: where it is never quieter, something hums or hisses all the time
REST  = 2    # seconds
OFF   = 4    # semitones from the voice that is copied: one good voice moves up to 3.7 from line to line, takes that were heard to be somebody else lay at 4.7 and 9.4
MOOD  = 9    # the same for a line that is acted: a mood lifts a voice, but not from a man's to a woman's
RATTLE = 1.2 # seconds of sound without a word
BLACK = .4   # seconds without a picture
DARK = "pix_th=0.06:pic_th=0.998"  # black for blackdetect: its own 98 % of the pixels called a night sky with a small shining octopus black, one of 91 real takes; this calls none so, and still finds black with film grain
ICE  = 2     # seconds in which not one pixel moves
LATE = .3    # seconds a film may differ from its plan
ENDS = 1.1   # seconds the sound may end before the picture: music that is reused may be one second short, see film.mix()
COVER = 0    # dB that a voice has to be over everything else, between 300 and 4000 Hz, where words are understood
CLEAR = 6    # dB that each of the others is brought under a voice it covered
MOST  = 12   # dB: lower than that and people would miss the music or the effect; then it is said
WORD  = .4   # seconds of a line that have to be covered, about a word
OFF_LIPS = .3 # seconds between lips and voice. People notice a voice that is .13 late or .05 early (ITU-R BT.1359); this is what the measurement is sure of
SURE  = .5   # how alike the movement of a mouth and its voice have to be, before anything is said about them
ALONE = .15  # and by how much less they are alike at any other moment
STYLE = .35  # from here on two pictures have another look, see style(). Tried on pictures of a real film: other details .1 to .3, drawn over by nine filters mostly .5 to 7; not yet on a real add-on
WEIGHT = {"silent":100,"other":50,"fit":9,"voice":8,"cut":7,"words":5,"more":5,"noise":4,"rest":2}

def _db(a): a=a[:len(a)//480*480].reshape(-1,480); return 10*np.log10((a**2).mean(1)+1e-9)  # hundredths of a second
def worth(faults):
    """How bad a recording is, to compare two: 0 is without a fault."""
    return sum(WEIGHT[x["what"]] for x in faults)

def sound(a, acts=False):
    """What is wrong with the sound alone (a as P.read_wav gives it). acts: somebody sobs or shouts, which takes time and is never quite quiet."""
    db=_db(a)
    if len(db)<10 or np.percentile(db,90)<QUIET: return [{"what":"silent"}]
    loud=np.percentile(db,90); out=[]
    if db[-3:].max()>loud-CUT: out.append({"what":"cut","text":""})
    if not acts:
        if len(db)>=100 and np.percentile(db,5)>loud-FLOOR: out.append({"what":"noise"})
        if any(e-s>REST for s,e in P.quiet(a)): out.append({"what":"rest"})
    return out

def person(now, own, acts=False):
    """now, own: how high this recording and the voice it copies are (P.height); 0 when nobody can tell."""
    by=12*np.log2(now/own) if now and own else 0; return [{"what":"voice","by":round(float(by),1)}] if abs(by)>(MOOD if acts else OFF) else []
def unfit(now, who):
    """Can somebody who is described like this ("male, elderly", see film.first_voice) speak this high? Only what is far off counts: there are deep women."""
    has=lambda w: re.search(rf"\b{w}\b",who); young=has("child"); male=has("male") and not young and not has("teenager")
    return [{"what":"fit"}] if now and (male and now>190 or young and now<170 or has("female") and now<135) else []

def _same(a, b): return difflib.SequenceMatcher(None,a,b,False).ratio()>=.6
def words(text, heard, lang, known=()):
    """What is said otherwise than it is written. heard: [[word, from, to]]. known: names, which whisper writes as it likes; where it writes the same sound in another way there is no fault either."""
    bare=lambda t: [b for w in titles.words(t) if (b:=captions.bare(w))]; got=" ".join(w for w,_,_ in heard)
    if lang=="tr": text,got=spoken.turkish(text),spoken.turkish(got)  # 12 and on iki are the same
    want,have=bare(text),bare(got); names={b for k in known for b in bare(k)}; letters=sum(map(len,want))
    if letters<6: return []  # too short for whisper to know it
    if lang in dub.LETTERS: return [] if difflib.SequenceMatcher(None,want,have,False).ratio()>=.4 else [{"what":"other","said":got[:120]}]  # it writes other signs for the same sound
    out=[]; lost=0
    for op,i,k,m,n in difflib.SequenceMatcher(None,want,have,False).get_opcodes():
        a,b="".join(want[i:k]),"".join(have[m:n])
        if op=="equal" or _same(a,b) or re.search(r"\d",a+b) or names&set(want[i:k]): continue  # numbers are written in words or not
        if not a:
            if n-m>1: out.append({"what":"more","said":" ".join(have[m:n])[:120]})
        elif len(a)>2: lost+=len(a); out.append({"what":"cut","text":" ".join(want[i:k])[:120]} if k==len(want) and not b else {"what":"words","text":" ".join(want[i:k])[:120],"said":" ".join(have[m:n])[:120]})
    return [{"what":"other","said":got[:120]}] if lost>letters/2 else out
def noise(a, heard):
    """Sound that goes on where whisper heard no word."""
    db=_db(a)
    if not heard or len(db)<10: return []
    on=db>np.percentile(db,90)-24
    for _,b,e in heard: on[max(0,round((max(b,e-RATTLE)-.3)*100)):round((e+.3)*100)]=False
    return [{"what":"noise"}] if on.sum()>RATTLE*100 else []

def _parts(said, kind, sec):
    """[(from, to)] of what blackdetect or freezedetect wrote; what lasts to the end has no end in some ffmpegs."""
    at=[float(x) for x in re.findall(kind+r"_start: ?([\d.]+)",said)]; to=[float(x) for x in re.findall(kind+r"_end: ?([\d.]+)",said)]
    return list(zip(at,to+[sec]*(len(at)-len(to))))
def picture(clip, sec):
    """Parts of a clip that are black or stand still: [{what: black|frozen, at, to}]."""
    said=P.ff("-i",clip,"-an","-vf",f"freezedetect=n=0.001:d={ICE},scale=160:-2,blackdetect=d={BLACK}:{DARK}","-f","null","-")
    black=_parts(said,"black",sec); ice=[(a,b) for a,b in _parts(said,"freeze",sec) if not any(c<b and a<d for c,d in black)]  # black stands still too
    return [{"what":k,"at":round(a,2),"to":round(b,2)} for k,x in (("black",black),("frozen",ice)) for a,b in x]
def whole(film, plan, free=()):
    """What is wrong with the finished film. plan: the seconds it should have. free: [(from, to)] that may be black: fades, transitions, scenes of the user's own."""
    sec=P.ff_dur(film); sounds="Audio:" in P.ff("-i",film,"-t","0","-f","null","-")
    said=P.ff("-i",film,"-vf",f"scale=160:-2,blackdetect=d={BLACK}:{DARK}",*(["-af","aformat=sample_rates=48000,astats=measure_perchannel=none"] if sounds else []),"-f","null","-")
    out=[{"what":"length","sec":round(sec,1),"plan":round(plan,1)}] if abs(sec-plan)>LATE else []
    out+=[{"what":"black","at":round(a,2),"to":round(b,2)} for a,b in _parts(said,"black",sec) if not any(c<=a+.1 and b<=d+.1 for c,d in free)]
    if sounds:
        if sec-int(re.findall(r"Number of samples: (\d+)",said)[-1])/48000>ENDS: out.append({"what":"ends"})
        if float(re.findall(r"Peak level dB: (\S+)",said)[-1])>=0: out.append({"what":"clip"})
    return out

def _power(a, rate=16000):
    """The strength of a sound every hundredth of a second, evened out over about a syllable."""
    n=rate//100; a=a[:len(a)//n*n].reshape(-1,n); return np.convolve((a**2).mean(1),np.ones(30)/30,"same")+1e-10 if len(a)>=30 else np.zeros(0)
def covered(heard, lines, mend=True):
    """Which lines cannot be understood because something else is as loud. heard: {voice, music, sfx: the sound as it is in the mix, see P.master_mix}. lines: [(scene, number of the line, from, to)] in seconds of the film.
    -> {looked, lowered: how many, covered: [{scene, n, by: music|sfx}] that stay so}, {music|sfx: [(from, to, dB)] to turn it down}. mend: turn down what covers a line."""
    p={k:_power(a) for k,a in heard.items()}; voice=p.pop("voice"); low={k:[] for k in p}; out={"looked":0,"lowered":0,"covered":[]}
    for scene,n,a,b in lines:
        at=slice(max(0,round(a*100)),max(0,round(b*100))); v=voice[at]; q={k:x[at] for k,x in p.items()}
        if len(v)<20 or any(len(x)!=len(v) for x in q.values()) or (top:=np.percentile(v,90))<1e-6: continue  # too short, or a voice that is turned off
        out["looked"]+=1; on=v>top*10**-1.2; least=min(WORD*100,on.sum()/2); hidden=lambda rest: on&(v<rest*10**(COVER/10))
        hid=hidden(sum(q.values()))
        if hid.sum()<least: continue
        by=max(q,key=lambda k: q[k][hid].sum()); need={k:min(MOST,float(np.percentile(10*np.log10(x/v)[hid],90))+CLEAR) for k,x in q.items()} if mend else {}
        need={k:round(d,1) for k,d in need.items() if d>=1}
        for k,d in need.items(): low[k].append((a,b,d))
        if hidden(sum(x*10**(-need.get(k,0)/10) for k,x in q.items())).sum()<least: out["lowered"]+=1
        else: out["covered"].append({"scene":scene,"n":n,"by":by})
    return out,low

def lips(moves, rate, a, lead):
    """Seconds by which the lips are later than the voice (below 0: earlier), or None when they do not match clearly, and at one place only. moves: how much the mouth moves, rate times a second (faces.mouth). a: the voice, which begins lead seconds into the clip.
    A mouth moves where the voice changes, not where it is loud: compared with that, 53 real voices and pretend mouths gave no false alarm; compared with the loudness, up to one of three was wrong."""
    n=len(moves); step=48000//rate; a=a[:len(a)//step*step].reshape(-1,step); most=round(rate*.8); near=round(rate*.2)
    if n<rate or len(a)<rate: return None
    even=lambda x: np.convolve(np.pad(x,1,"edge"),np.ones(3)/3,"valid"); loud=np.sqrt((a**2).mean(1)); voice=np.zeros(n); at=round(lead*rate); part=loud[:max(0,n-at)]; voice[at:at+len(part)]=part
    v=even(np.abs(np.diff(np.minimum(voice/(np.percentile(loud,95)+1e-9),1.2)**.6,prepend=0))); m=even(np.minimum(moves,np.percentile(moves,95)))
    def like(k):
        x,y=(m[k:],v[:n-k]) if k>=0 else (m[:k],v[-k:]); return float(np.corrcoef(x,y)[0,1]) if x.std()>1e-9 and y.std()>1e-9 else 0.
    all_={k:like(k) for k in range(-most,most+1)}; best=max(all_,key=all_.get)
    return round(best/rate,2) if all_[best]>=SURE and all_[best]-max(x for k,x in all_.items() if abs(k-best)>near)>=ALONE else None

def look(im):
    """What makes the look of a picture (as OpenCV reads it), whatever it shows: its colours, its light, how much drawing there is in it from fine to coarse, and how hard its edges are."""
    import cv2
    k=512/max(im.shape[:2]); lab=cv2.cvtColor(cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA).astype(np.float32)/255,cv2.COLOR_BGR2LAB); g=x=lab[...,0]; ab=lab[...,1:]; fine=[]
    for _ in range(3): small=cv2.pyrDown(x); fine.append(np.log2(np.abs(x-cv2.pyrUp(small,dstsize=x.shape[::-1])).mean()+.05)); x=small
    d=np.diff(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32),axis=1)**2
    return np.r_[ab.mean((0,1)),ab.std((0,1))]/6,np.array([g.mean()/12,g.std()/8]),np.array(fine),np.array([.3*np.log2((d**2).mean()/(d.mean()**2+1e-6)+1e-6)])
def style(a, b):
    """How different two pictures look, by what differs most; from STYLE on it is seen."""
    return round(max(float(np.linalg.norm(x-y)) for x,y in zip(look(a),look(b))),2)
