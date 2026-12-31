"""Slate Studio — a whole film as a copy beside it, or as one .slate file: a zip with the manifest (film.json) and the film's files.
Every file of a film begins with the film's id, and so does its name in the manifest: with another id in both, nothing has to be made again.
A .slate file may come from a stranger, so nothing in it is believed: see checked()."""
import datetime, json, re, shutil, uuid, zipfile
import captions, film, improve, layout, library, made, moved, pace, planner, projects, review, typefaces
from config import *

KNOWN = 3  # raise it when an older Slate Studio could not work with the file. 2: a film with fonts of the user's own; 3: with a photo or video that was turned or mirrored; without them the file says 1
ENDS = "mp4|webm|wav|flac|mp3|png|jpe?g|webp"  # nothing that a browser would run
LEFT = ("laid_by","removed","removed_sounds","removed_cast","error","failed","began","export","exports","had","root","echo")  # what only undo and the last job need, what the film is a version of, and what it was translated from
# What people and the writer wrote. The page escapes these; nothing else can hold a sign that means something in a page or in a path.
WORDS = {"title","style","synopsis","cta","name","own","look","text","visual","narration","how","action","acted","blocking","ending","sound","music_mood","changed","depicts","issues","title_text","card_text","card_qr",
         "lyrics","musicstyle","musicbrief","brief","caption","course","music","fmt","imgmodel","vidmodel","lora","auto_model","built","key","endkey","tags","of","said","words","translated","english","skies","line","about","what","looks","noted","clash","by","manner","made"}
BY = ("credits","credited")  # what made it, see made.py: beside the film in the file, because an older Slate Studio refuses what it does not know in the film itself
SAFE = re.compile(r"(?![A-Za-z]:)[^<>\"'`&/\\]*")
class Problem(ValueError):
    """What went wrong, in words for the user."""

def gb(n): return f"{n/1e9:.1f} GB"
def room(size, what="film", where=None):
    free=shutil.disk_usage(where or OUTDIR).free
    if size>free-1e9: raise Problem(f"Not enough disk space: the {what} needs {gb(size)}, and {gb(free)} are free. 1 GB should stay free.")

def strings(x):
    if isinstance(x,str): yield x
    elif isinstance(x,(dict,list)):
        for y in x.values() if isinstance(x,dict) else x: yield from strings(y)
def own(fid): return rf"(?a:{fid}(_[\w-]+)?(\.({ENDS})|_source))"  # _source: a video of the user's, as it was uploaded
def files(ctx):
    """Every file the film uses, with the large versions of its clips, which the manifest does not name."""
    names={x for x in strings(ctx) if re.fullmatch(own(ctx["fid"]),x)}
    names|={f"{n[:-4]}_{size}.mp4" for n in names if n.endswith(".mp4") for size in ("large",*film.LARGE.values())}
    return [f for n in sorted(names) if (f:=OUTDIR/n).is_file()]
def renamed(x, old, new):
    if isinstance(x,str): return x.replace(old,new)
    if isinstance(x,list): return [renamed(y,old,new) for y in x]
    return {k.replace(old,new):renamed(v,old,new) for k,v in x.items()} if isinstance(x,dict) else x  # the keys too: "shape" of a scene is kept per file
def clear(fid):
    for f in OUTDIR.glob(f"{fid}*"): film.discard(f.name)

def beside(x, old, has):
    """What film.beside keeps, out of a file: only what is known, in its bounds. has: the names of the files that are there."""
    checked(x); out={}; words=lambda s,most: str(s or "")[:most]; at=lambda n: None if n is None else round(float(n),3)
    if p:=x.get("post"): out["post"]={k:words(p.get(k),n) for k,n in (("title",100),("words",2000),("tags",300))}
    if re.fullmatch(rf"{old}_cover[0-9a-f]{{8}}\.jpg",c:=x.get("cover") or "") and c in has: out["cover"]=c
    r=x.get("review") or {}; a=r.get("answer")
    out["review"]={"notes":[{"id":words(n["id"],8),"at":at(n["at"]),"text":words(n["text"],review.TEXT_MAX),"scene":words(n["scene"],40),"into":at(n["into"] or 0),"by":words(n["by"],60),"done":n["done"] is True} for n in r.get("notes",[])[:review.NOTES_MAX]],
        "answer":a and {"ok":a["ok"] is True,"by":words(a["by"],60),"on":datetime.date.fromisoformat(a["on"]).isoformat(),"film":words(a["film"],80),"no":a["no"] and int(a["no"])},
        "sent":[{"no":int(s["no"]),"film":words(s["film"],80),"sec":at(s["sec"]),"spans":[[words(k,40),at(b),at(e)] for k,b,e in s["spans"]]} for s in r.get("sent",[])[-review.SENT_MAX:]]}
    return out

def copy(ctx, name="", new=""):
    """A second film with files of its own. name: what makes it a version of this film ("German", "15 seconds"); without one it is a copy that goes its own way. new: its id. Returns its id."""
    old=ctx["fid"]; was=ctx.get("root") or {}; root={"root":{"film":was.get("film") or old,"as":", ".join(filter(None,(was.get("as"),name)))}} if name else {}; new=new or uuid.uuid4().hex[:12]; ctx={k:v for k,v in ctx.items() if k not in LEFT}
    more={} if name else {k:v for k,v in film.beside(old).items() if k not in ("review","sheet")}; all_=files({**ctx,"beside":more}); room(sum(f.stat().st_size for f in all_))  # a version needs other words, and what somebody said about the first film is not about the copy
    try:
        for f in all_: shutil.copy(f,OUTDIR/f.name.replace(old,new,1))
        film.save({**renamed(ctx,old,new),**root,"title":f"{ctx['title'][:100]} {f'({name})' if name else 'copy'}"})
        if more: film.beside(new,**renamed(more,old,new))
    except BaseException: clear(new); raise
    projects.follow(old,new); return new

class Out:
    """Where the zip is written: what is in it goes to the browser at once, so a film of many GB needs no second place on the disk."""
    def __init__(self): self.got=[]
    def write(self, data): self.got.append(bytes(data)); return len(data)
    def flush(self): pass
    def take(self): got,self.got=self.got,[]; return b"".join(got)
def pour(z, out, f, name):
    """A file into the zip z, piece by piece."""
    with f.open("rb") as src, z.open(zipfile.ZipInfo(name),"w",force_zip64=True) as dst:
        while data:=src.read(1<<20): dst.write(data); yield out.take()
def fonts(ctx):
    """{font: its name} of the user's own fonts that this film writes with, also of one that is not here."""
    st,known=ctx["settings"],ctx.get("fonts") or {}; return {n:typefaces.called(n) or known.get(n,"") for n in dict.fromkeys((st["lettering"],st["textfont"],st["captions_font"] if st["captions"] else "")) if typefaces.OWN.fullmatch(n)}
def pack(ctx):
    """The .slate file, piece by piece. A font goes along when its maker allows it, else only its name does."""
    by={k:ctx[k] for k in BY if k in ctx}; own_=fonts(ctx); along={n:f for n in own_ if (f:=typefaces.file(n)) and (typefaces.of(n)[1] or {}).get("may")}; ctx={k:v for k,v in ctx.items() if k not in (*LEFT,*BY,"fonts")}; more=film.beside(ctx["fid"]); out=Out()
    with zipfile.ZipFile(out,"w") as z:
        z.writestr("film.json",json.dumps({"slate":3 if any(x.get("turn") or x.get("mirror") for s in ctx["scenes"] for x in (*s["takes"],*s.get("placed",{}).values())) else 2 if own_ else 1,"film":ctx,"beside":more,**by,**({"fonts":own_} if own_ else {})},ensure_ascii=False).encode("utf-8","replace"))
        for f in files({**ctx,"beside":more}): yield from pour(z,out,f,f.name)
        for n,f in along.items(): yield from pour(z,out,f,f"fonts/{n}{f.suffix}")
    yield out.take()

def checked(x, key="", take=False):
    """Refuse a manifest that Slate Studio did not write. take: inside a take, where "sound" is a file and not a description."""
    if key in WORDS and not (take and key=="sound"): return
    if isinstance(x,dict):
        for k,v in x.items():
            if not re.fullmatch(rf"(?a:[\w-]{{1,80}}\.({ENDS}))" if key in ("shape","placed") else r"\w{1,40}",k): raise ValueError(k)
            checked(v,k,take or key=="takes")
    elif isinstance(x,list):
        for y in x: checked(y,key,take or key=="takes")
    elif isinstance(x,str) and not SAFE.fullmatch(x): raise ValueError(key)
def no_number(x): raise ValueError(x)
def mended(t, fid):
    """What improve.py and pace.py left in a take, out of a file: only what it writes there. Its names become paths, and how it lies in the frame goes to ffmpeg."""
    as_said=lambda x: {k:x[k] for k in film.LAID if k in x}==planner.lying(x)
    if not as_said(t): raise ValueError("lying")
    q=t.get("qc") or {}
    if any(d not in moved.DOES or type(far) not in (int,float) for d,far in q.get("way") or []) or type(q.get("picture",0)) not in (int,float,type(None)): raise ValueError("way")
    named=lambda n: isinstance(n,str) and re.fullmatch(own(fid),n)
    if {"pace","plain","effects"}&{*t}:
        p=t["plain"]; number=lambda v: type(v) in (int,float) and 0<=v<1e5; pair=lambda v: isinstance(v,list) and len(v)==2
        if not ({"clip","thumb","sec"}<={*p}<={"clip","thumb","sec","length","sound","ends"} and named(p["clip"]) and named(p["thumb"]) and (p.get("sound") is None or named(p["sound"])) and number(p["sec"]) and number(p.get("length",0))  # it is laid over the take
                and ("ends" not in p or pair(p["ends"]) and all(pair(e) and all(map(number,e)) for e in p["ends"])) and type(t["sync"]) is bool and t["pace"] and t["pace"]==pace.checked(t["pace"],p["sec"])
                and all({*x}=={"of","wav","sec"} and named(x["of"]) and named(x["wav"]) and number(x["sec"]) and x["sec"] for x in t.get("effects",[]))): raise ValueError("pace")
    if "better" not in t: return
    b=t["better"]; of=b["of"]
    if not (named(of["source"]) and (of["sound"] is None or named(of["sound"])) and {*b["kinds"]}<={*improve.SOUND,*improve.PICTURE} and type(b["strength"]) in (int,float) and 0<=b["strength"]<=1
            and {*b.get("fit",())}<={"","fill","whole"} and {*of}=={"source","sound"} and {*b}<={"of","kinds","strength","fit","aim"} and as_said(b)): raise ValueError("better")
def unpack(src):
    """A .slate file as a new film, or a Problem. Returns the film."""
    new=uuid.uuid4().hex[:12]
    try:
        with zipfile.ZipFile(src) as z:
            top=z.getinfo("film.json")
            if top.file_size>50e6: raise ValueError("film.json")
            d=json.loads(z.read(top),parse_constant=no_number)
            if isinstance(d.get("slate"),int) and d["slate"]>KNOWN: raise Problem("This film was saved by a newer Slate Studio. Update yours, then open it again.")
            ctx=d["film"]; old=ctx["fid"]; film.manifest(old); LETTERS=rf"fonts/{typefaces.OWN.pattern}\.(ttf|otf)"; all_=[i for i in z.infolist() if i is not top and not re.fullmatch(LETTERS,i.filename)]
            if ctx["mode"] not in ("film","ad","edit"): raise ValueError(ctx["mode"])
            for i in all_:
                if not re.fullmatch(own(old),i.filename): raise ValueError(i.filename)
            room(sum(i.file_size for i in all_)); checked(ctx); more=beside(d.get("beside") or {},old,{i.filename for i in all_})  # a file from before has none
            named={n:str(t or "")[:120] for n,t in list((d.get("fonts") or {}).items())[:2] if typefaces.OWN.fullmatch(n)}; came={}
            for i in z.infolist():
                if re.fullmatch(LETTERS,i.filename) and (n:=i.filename[6:-4]) in named and i.file_size<=typefaces.LARGEST: came[n]=z.read(i)
            for i in all_:
                with z.open(i) as a, (OUTDIR/i.filename.replace(old,new,1)).open("wb") as b: shutil.copyfileobj(a,b,1<<20)
        ctx=film.complete({k:v for k,v in renamed(ctx,old,new).items() if k not in LEFT})
        for s in ctx["scenes"]:
            for t in s["takes"]: mended(t,new)
            if not all(type(x) in (int,float) and 0<x<1e3 for x in (s.get("shape") or {}).values()): raise ValueError("shape")  # width/height of the photos of the user's own
            if x:=s["sketch"]:
                if not re.fullmatch(own(new),x["image"]): raise ValueError("sketch")
                s["sketch"]={"image":x["image"],**layout.checked(x,{c["id"] for c in ctx["cast"]})}
            if s["part"] not in film.PARTS or not (isinstance(s["came"],list) and all(isinstance(x,str) and re.fullmatch("[0-9a-f]{0,12}",x) for x in s["came"])): s.update(part="",came=[])
        for c in ctx["cast"]:  # their files are named by whoever wrote this one
            c.pop("kept",None)
            try: c.get("saved") and library.get(c["saved"])
            except KeyError: del c["saved"]; c.pop("base",None)  # another computer's library: here they are new
            if "looks" in c: c["looks"]=[{"id":l["id"],"file":l["file"],**{k:str(l.get(k) or "")[:n] for k,n in (("name",60),("look",1000),("how",120),("of",40))}} for l in c["looks"][:40] if re.fullmatch("[0-9a-f]{6}",l["id"]) and re.fullmatch(own(new),l["file"])]
        for s in ctx["scenes"]:  # the voices from a scene on, see onward.py
            if "voiced" in s: s["voiced"]={k:{"wav":v["wav"],"name":str(v.get("name") or "")[:120],"sec":float(v["sec"]),"speed":max(.5,min(1.5,float(v["speed"]))),**({"said":str(v["said"])[:500]} if v.get("said") else {})} for k,v in s["voiced"].items() if re.fullmatch(own(new),v["wav"])}
        if "speed" in (n:=ctx.get("narrator") or {}): n["speed"]=max(.5,min(1.5,float(n["speed"])))
        ctx.update(credits={k:made.checked(v) for k,v in (d.get("credits") or {}).items() if re.fullmatch(r"\w{1,60}",k)},credited=made.checked(d.get("credited") or []))
        film.edit(ctx,{k:ctx[k] for k in ("title","style","levels","synopsis","settings","cast","scenes","sounds","threads") if k in ctx})  # the same bounds as for what the page sends
        if "heard" in ctx: ctx["heard"]=captions.checked(ctx["heard"])
        ctx.pop("fonts",None); away={}
        for n,name in named.items():
            if typefaces.file(n): continue
            try: ctx=renamed(ctx,n,typefaces.keep(came[n])[0])
            except (KeyError,typefaces.Problem): away[n]=name  # it did not come along: the film says which one it was
        if away: ctx["fonts"]=away
        film.save(ctx); film.beside(new,**renamed(more,old,new)); film.card(ctx)  # what cannot be shown must not get into the list of films
    except Problem: clear(new); raise
    except Exception as e: clear(new); print("film file:",repr(e)[:300]); raise Problem("This is not a film file of Slate Studio, or it is damaged.")
    return ctx
