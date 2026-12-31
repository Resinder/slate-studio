"""Slate Studio — sung: are the words of a song really sung? The music model skips words or swallows them, another time than the last. So a song is composed up to TAKES times,
whisper listens to each take, and the one in which most of the words are heard stays."""
import difflib, re, uuid
import dub, enhance, models, pipeline as P, spoken, titles
from config import *

TAKES = 4
GOOD = {"tr":.7}; ELSE = .8  # so much is enough, no more takes. shortcut: from reading, not measured; set them when the trial on a card (T5625) has shown what an ear calls sung

def lyrics_only(text): return re.sub(r"\[[^\]]*\]"," ",text)  # [Verse] is for the model
def bare(text, lang): return [b for w in titles.words(spoken.turkish(text) if lang=="tr" else text) if (b:=enhance.plain(w).replace("'",""))]
def share(text, heard, lang):
    """How much of the words was heard, in their order, 0 to 1 by their letters; None when there are none. Words that nobody wrote do no harm: whisper makes some up over music."""
    want,have=bare(lyrics_only(text),lang),bare(heard,lang); known={}
    if not want: return None
    def same(a, b):
        if (a,b) not in known: known[a,b]=a==b or difflib.SequenceMatcher(None,a,b,False).ratio()>=.7  # sung words are written down a little otherwise
        return known[a,b]
    row=[0]*(len(have)+1)  # the most letters in common so far. Not difflib over the whole song: with a chorus that comes back it pairs the wrong ones
    for w in want:
        new=[0]
        for n,h in enumerate(have): new.append(max(new[n],row[n+1],row[n]+len(w) if same(w,h) else 0))
        row=new
    return row[-1]/sum(map(len,want))

def words(f, lang, alone):
    """What whisper hears in a song. alone: in the voice without the music. Not captions.heard_in: that leaves out what does not look like speech, and singing may not."""
    a,b,wav=(OUTDIR/f"sung_{uuid.uuid4().hex[:6]}{x}" for x in (".all.f32",".voice.f32","_16.wav")); raw=("-f","f32le","-ar","44100","-ac","2")
    try:
        if alone: P.ff("-i",f,*raw,a); dub.separate(a,b,lambda part: None)
        P.ff(*([*raw,"-i",b] if alone else ["-i",f]),"-ac","1","-ar","16000","-c:a","pcm_s16le",wav)
        return " ".join(w for w,_,_ in dub.listen(wav,lang,lambda part: None,apart=True)[1])
    finally:
        for x in (a,b,wav): x.unlink(missing_ok=True)

def compose(j, tags, seconds, *song, lyrics="", language="en", **more):
    """P.g_music, and for a song the best of several takes: (file, how much of its words is heard, or None when nobody listened)."""
    make=lambda: P.g_music(tags,seconds,*song,**({"lyrics":lyrics,"language":language} if lyrics.strip() else {}),**more)
    if not dub.hears() or share(lyrics,"",language) is None: return make(),None
    was=j["step"]; best=None; splits=models.has("dub")
    try:
        for n in range(TAKES):
            if n: j["step"]=f"{was}, take {n+1}"
            try: f=make()
            except Exception as e:
                if not best: raise
                print("no further take of the song:",repr(e)[:300]); return best
            j["step"]="Listening to the words of the song"; good=GOOD.get(language,ELSE)
            try: got=share(lyrics,words(f,language,False),language)
            except Exception as e: print("the song was not checked:",repr(e)[:300]); return best or (f,None)
            if got<good and splits:
                try: got=max(got,share(lyrics,words(f,language,True),language))
                except Exception as e: print("the voice alone was not checked:",repr(e)[:300]); splits=False
            if not best or got>best[1]: best=(f,got)
            if got>=good: break
        return best
    finally: j["step"]=was
