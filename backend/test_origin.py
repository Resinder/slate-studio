"""Self-check for what files say about who made them: every format, the picture and the sound stay the same, nothing of the user's is in it. Run: python test_origin.py"""
import re, struct, subprocess, zlib
import xml.etree.ElementTree as ET
from scratch import folder
import cv2, numpy as np
import film, origin, titles, pipeline as P
from config import LANG_NAMES

T=folder(); PRIVATE=b"Secret Street"; BY=["Wan 2.2","A & <B>"]

def test_who():
    assert [origin.source(x) for x in (set(),{"own"},{"ai"},{"ai","own"})]==["","",origin.MADE,origin.MIXED]
    (T/"x.bin").write_bytes(b"photo"); assert origin.who(T/"x.bin")=={"own"}==origin.who(T/"none.png")
    for term,who in (("trainedAlgorithmicMedia",{"ai"}),("compositeWithTrainedAlgorithmicMedia",{"ai","own"}),("compositeSynthetic",{"ai","own"}),("digitalCapture",{"own"})):  # of another program
        (T/"x.bin").write_bytes(b"."*700000+origin.TERM.encode()+term.encode()+b"<"); assert origin.who(T/"x.bin")==who,term

def test_pictures():
    im=np.random.default_rng(1).integers(0,255,(63,97,3),np.uint8); clear=np.dstack([im,im[...,0]])
    for end,pic in ((".png",im),(".png",clear),(".jpg",im),(".webp",im),(".webp",clear)):
        f=T/f"p{end}"; cv2.imwrite(str(f),pic); was=cv2.imread(str(f),cv2.IMREAD_UNCHANGED)
        if end==".png": d=b"Comment\0"+PRIVATE; raw=f.read_bytes(); f.write_bytes(raw[:33]+struct.pack(">I",len(d))+b"tEXt"+d+struct.pack(">I",zlib.crc32(b"tEXt"+d))+raw[33:])
        if end==".jpg": raw=f.read_bytes(); f.write_bytes(raw[:2]+b"\xff\xfe"+(len(PRIVATE)+2).to_bytes(2,"big")+PRIVATE+raw[2:])
        for src,who in ((origin.MIXED,{"ai","own"}),(origin.MADE,{"ai"})):  # twice: the second mark takes the place of the first
            origin.put(f,src,BY); data=f.read_bytes(); assert origin.who(f)==who and data.count(b"<x:xmpmeta")==1 and PRIVATE not in data and origin.by(f)==BY, (end,who)
            assert (cv2.imread(str(f),cv2.IMREAD_UNCHANGED)==was).all(), end
    svg=origin.drawing("<svg><path/></svg>",origin.MADE); ET.fromstring(svg); assert origin.MADE in svg and origin.drawing("<svg></svg>","")=="<svg></svg>"

def test_streams():
    told=("-metadata",f"title={PRIVATE.decode()}","-metadata","location=+41.0082+028.9784/");
    hashes=lambda f: re.findall(r"SHA256=\w+",subprocess.run([P.FFMPEG,"-v","error","-i",str(f),"-c","copy","-f","streamhash","-"],capture_output=True,text=True).stdout)
    P.ff("-f","lavfi","-i","testsrc2=s=160x96:r=24:d=1","-f","lavfi","-i","sine=d=1","-pix_fmt","yuv420p","-c:a","aac",*told,T/"a.mp4")
    for end in ("wav","mp3","flac"): P.ff("-i",T/"a.mp4","-vn",*told,T/f"a.{end}")
    P.ff("-i",T/"a.mp4",*told,T/"a.webm")
    for end in ("mp4","wav","mp3","flac","webm"):
        f=T/f"a.{end}"; was=hashes(f); sec=P.told_dur(f); assert was and PRIVATE in f.read_bytes()
        origin.put(f,origin.MADE,BY); origin.put(f,origin.MIXED,BY); data=f.read_bytes()
        assert hashes(f)==was and abs(P.told_dur(f)-sec)<.05, end
        assert origin.who(f)=={"ai","own"} and PRIVATE not in data and b"41.0082" not in data and origin.MADE.encode() not in data, end
        P.ff("-i",f,"-c","copy",T/f"copy.{end}"); assert origin.who(T/f"copy.{end}")=={"ai","own"}, f"{end}: lost in a copy with ffmpeg"
    origin.put(T/"a.mp4",""); assert origin.who(T/"a.mp4")=={"own"} and not any(x.stem.endswith("_origin") for x in T.iterdir())

def test_film():
    film.OUTDIR=T; pic=np.zeros((8,8,3),np.uint8); cv2.imwrite(str(T/"mine.png"),pic); cv2.imwrite(str(T/"other.png"),pic); origin.put(T/"other.png",origin.MADE); [(T/n).write_bytes(b"x") for n in ("c.mp4","own_source","v.wav")]
    st={**film.DEFAULTS,"fmt":"Custom","cw":320,"ch":192,"narrate":False,"music":False}; size=film.frame_size({"settings":st})
    def of(take, own=False, narr=None, **more):
        s={**film.new_scene("aaaaaa"),"own":own,"takes":[{"clip":"c.mp4","image":None,"size":size,"sec":2,**take}],"take":0,"narr":narr}
        return film.marked({"fid":"0"*12,"settings":{**st,**more},"scenes":[s],"cast":[],"style":"","models":BY})[0]
    assert of({"image":"mine.png"})==origin.MADE and of({"image":"mine.png"},own=True)==origin.MIXED and of({"image":"other.png","mine":True})==origin.MADE
    assert of({"image":"mine.png","mine":True,"photo":"mine.png"})=="" and of({"image":"x.png","photo":"x.png","mine":False})==origin.MADE and of({"image":"mine.png","mine":True,"photo":"mine.png","said":["a"],"small":False})==origin.MIXED
    assert of({"source":"own_source"})=="" and of({"source":"c.mp4","changed":"x","of":["own"]})==origin.MIXED and of({"source":"c.mp4","changed":"x","of":["ai"]})==origin.MADE
    assert of({"source":"own_source"},music=True)==origin.MIXED and of({"source":"own_source"},narrate=True,narr={"wav":"v.wav","sec":1,"own":"me.wav"})=="" and of({"source":"own_source"},narrate=True,narr={"wav":"v.wav","sec":1})==origin.MIXED

def test_label():
    st={**film.DEFAULTS,"lang":"tr"}; said=lambda dur,logo=False,**k: [x for x in titles.script(1080,1920,dur,{**st,**k},"tr",[],logo).splitlines() if x.startswith("Dialogue") and ",Label," in x]
    assert titles.key(st,None) is None and not said(20) and titles.key({**st,"ai_label":"ends"},None)
    assert len(said(20,ai_label="corner"))==1 and len(said(5,ai_label="ends"))==1; a,b=said(20,ai_label="ends"); assert "0:00:00.00,0:00:04.00" in a and "0:00:16.00" in b and "Yapay zekâ" in a
    assert "0:00:14.00" in said(20,ai_label="ends",card=True,card_sec=6)[1]  # the whole end card has it
    side=lambda **k: next(x for x in titles.script(1920,1080,9,{**st,"ai_label":"corner",**k},"tr",[],True).splitlines() if x.startswith("Style: Label")).split(",")[18]; assert (side(),side(logo_at="top right"))==("9","7")
    assert {*titles.LABEL}=={*LANG_NAMES}

for name,f in list(globals().items()):
    if name.startswith("test_"): f(); print("ok:",name)
