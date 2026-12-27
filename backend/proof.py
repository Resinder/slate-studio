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
