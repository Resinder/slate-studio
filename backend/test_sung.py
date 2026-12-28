"""Self-check for sung.py: how much of the words is sung, and which of several takes stays, without whisper and without a card. Run: python test_sung.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; config.OUTDIR=scratch.folder()  # before pipeline copies it: never the user's films
import pipeline as P, sung
OUT=config.OUTDIR
VERSE="[Verse]\nThe harbour wakes, the lamps go down\nA letter waits across the town\n"; CHORUS="[Chorus]\nCome home, come home, the tide is low\nI kept a light for you to know\n"
plain=lambda t: " ".join(l for l in t.splitlines() if not l.startswith("["))

def test_share():
    song=VERSE+CHORUS; assert sung.share(song,plain(song),"en")==1 and sung.share(song,"","en")==0
    assert .4<sung.share(song,plain(VERSE),"en")<.6  # the chorus is missing
    assert sung.share(VERSE+CHORUS+VERSE,plain(CHORUS)+" "+plain(VERSE),"en")<.75  # sung once is not sung twice, and the order counts
    assert sung.share(song,"thank you for watching please subscribe to my channel","en")<.2  # what whisper makes up over music
    assert sung.share(song,plain(song).replace("harbour","harbor").replace("lamps","lamp"),"en")==1  # another spelling
    assert sung.share(song,"oh yeah "+plain(song).replace("the","na na the"),"en")==1  # more words do no harm
    assert sung.share("[Nakarat]\nDön bana, İstanbul ışıl ışıl\n12 gece","dön bana istanbul ışıl ışıl on iki gece","tr")==1
    assert sung.share("[Intro]\n[Verse - soft]\n","la la","en") is None  # nothing to sing

class Job:
    """compose() with takes in which so much is sung; log: what was asked of whom."""
    def __init__(self, *takes, voice=(), ears=True, splits=True, fails={}):
        self.log=[]; self.j={"step":"Composing music"}; self.steps=[]
        def make(tags, seconds, *a, **k):
            n=sum(x[0]=="make" for x in self.log); self.log.append(("make",(tags,seconds,*a),k))
            if n in fails: raise fails[n]
            f=OUT/f"take{n}.flac"; f.write_bytes(b"x"); return f
        def hear(f, lang, alone):
            self.log.append(("alone" if alone else "mix",f.name,lang)); self.steps.append(self.j["step"]); x=(voice if alone else takes)[int(f.stem[4:])]
            if isinstance(x,BaseException): raise x
            return " ".join("abcde fghij klmno pqrst uvwxy".split()[:x])
        P.g_music=make; sung.words=hear; sung.dub.hears=lambda: ears; sung.models.has=lambda s: splits
    def __call__(self, lyrics="[Verse]\nabcde fghij klmno pqrst uvwxy", **k):
        f,got=sung.compose(self.j,"folk",30,ends=True,lyrics=lyrics,language="en",**k); return f.name,got
    def of(self, what): return [x[1] for x in self.log if x[0]==what]

def test_compose():
    x=Job(1,2,5,5,voice=(2,2)); assert x()==("take2.flac",1.0) and len(x.of("make"))==3 and x.of("alone")==["take0.flac","take1.flac"]  # good enough: no more takes, and the voice alone is not asked for
    assert x.log[0]==("make",("folk",30),{"ends":True,"lyrics":"[Verse]\nabcde fghij klmno pqrst uvwxy","language":"en"}) and x.j["step"]=="Composing music" and all("Listening" in s for s in x.steps)
    x=Job(1,3,2,2,5,voice=(0,)*4); assert x()==("take1.flac",.6) and len(x.of("make"))==4  # the best of four
    x=Job(1,2,1,1,voice=(3,2,0,0)); assert x()==("take0.flac",.6)  # the better of the two counts: over loud music only the voice alone is understood
    x=Job(1,2,2,1,splits=False); assert x()==("take1.flac",.4) and not x.of("alone")  # a whisper server, and nothing here that takes voices out
    x=Job(0,0,0,0,voice=(0,)*4); assert x()==("take0.flac",0)
    x=Job(1,5,voice=(RuntimeError("no memory"),)); assert x()==("take1.flac",1.0)  # the mix was heard all the same
    x=Job(RuntimeError("no whisper")); assert x()==("take0.flac",None) and len(x.of("make"))==1  # a song that nobody checked is better than none
    x=Job(1,2,splits=False,fails={2:RuntimeError("the card is full")}); assert x()==("take1.flac",.4) and len(x.of("make"))==3 and x.j["step"]=="Composing music"  # the takes before it are not lost
    for takes,fails,e in (((P.Cancelled(),),{},P.Cancelled),((1,),{1:P.Cancelled()},P.Cancelled),((),{0:RuntimeError("the card is full")},RuntimeError)):
        try: Job(*takes,splits=False,fails=fails)(); assert False
        except e: pass

def test_as_ever():
    """Without words, or without ears, it is one piece as before."""
    for ears,lyrics in ((True,""),(True,"[Intro]\n[Outro]"),(False,"la la la")): x=Job(5,ears=ears); assert x(lyrics=lyrics)==("take0.flac",None) and len(x.log)==1

def test_words():
    """The sound goes to whisper whole: mono at 16000 Hz, in the language of the song, and no word comes back from a gap."""
    import wave
    f=OUT/"song.flac"; P.ff("-f","lavfi","-i","sine=d=2:r=44100","-ac","2",f); seen=[]
    def listen(wav, lang, tell, before="", apart=False):
        with wave.open(str(wav)) as w: seen.append((w.getnchannels(),w.getframerate(),round(w.getnframes()/w.getframerate(),1),lang,before,apart))
        return lang,[("Dön",0,.5),("bana",.5,1)]
    def separate(a, b, tell): seen.append("separate"); b.write_bytes(a.read_bytes())
    sung.dub.listen=listen; sung.dub.separate=separate; here={x.name for x in OUT.iterdir()}
    assert WORDS(f,"tr",False)==WORDS(f,"tr",True)=="Dön bana" and seen==[(1,16000,2.0,"tr","",True),"separate",(1,16000,2.0,"tr","",True)],seen
    assert {x.name for x in OUT.iterdir()}==here
WORDS=getattr(sung,"words",None)

if __name__=="__main__":
    for n,f in list(globals().items()):
        if n.startswith("test_"): f()
    print("ok: sung")
