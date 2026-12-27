"""Slate Studio — what made each result: its models, their licences and add-ons, noted at the moment they work, because settings and models change later.
pipeline.py calls graph() and note() for all that it makes. Who wants to know opens noting() around the work and keeps got(...) with the result.
An entry is {job, name, file, by, licence, ads, url, credit, addons, seed}; or {job, own} for the user's own file, or {job, lost} for what was made before this was kept.
Nothing else goes into it: no words that were asked for, and no folders."""
import contextlib, filecmp, re, threading
from pathlib import Path
import models, planner
from config import *

JOBS = ("writer","pictures","video","voice","music","effects","object")
WORK = {"picture":"pictures","references":"pictures","cutout":"pictures","speech":"voice","steady":"voice","acting":"voice","natural":"voice","dub":"voice","music":"music","music_xl":"music","music_flash":"music","effects":"effects","solid":"object"}  # the others: what their file is
KINDS = {"png":"pictures","jpg":"pictures","jpeg":"pictures","webp":"pictures","mp4":"video","webm":"video","glb":"object","wav":"effects","flac":"effects","mp3":"effects"}
ENDS = (".safetensors",".gguf",".ckpt",".pth",".pt",".onnx",".bin")
BESIDE = ("text_encoders","vae","clip_vision","frame_interpolation","latent_upscale_models")  # they come with a model, and are not named beside it
WRITERS = (("gemma4","Google","Apache 2.0","https://huggingface.co/google/gemma-4-12B-it"),)  # name begins with, by, licence, where it is
own=lambda job: {"job":job,"own":True}
lost=lambda job: {"job":job,"lost":True}

_mine=threading.local()
@contextlib.contextmanager
def noting():
    """The list that fills with what this thread makes meanwhile. One inside another: both get it."""
    if not hasattr(_mine,"lists"): _mine.lists=[]
    _mine.lists.append(new:=[])
    try: yield new
    finally: _mine.lists.pop()
def here():
    """What the job of this thread has noted since it began, see jobs.start_job."""
    lists=getattr(_mine,"lists",None); return lists[0] if lists else []
def add(entry, out=""):
    for l in getattr(_mine,"lists",()): l.append((entry,Path(out).stem if out else ""))

def named(sid, job=""):
    """One of Slate's own models as an entry."""
    s=next(s for s in MODEL_SETS if s["id"]==sid); main=next(p for _,p,folder,_ in s["files"] if folder not in (*BESIDE,"loras"))
    return {"job":job or WORK.get(sid,"video"),"name":s["name"],"file":Path(main).name,"by":s["about"].split("/")[0],"licence":s.get("licence",""),"ads":s.get("ads"),"url":s.get("url") or "https://huggingface.co/"+s["about"],"credit":s.get("credit",""),"addons":[]}
def theirs(name, folders=models.MAIN):
    """A model or an add-on that the user chose, by its name in its folder."""
    i=models.known(name,folders); return {"name":i.get("name") or models.stem(base(name)),"file":base(name),"by":i.get("by") or "","licence":i.get("licence") or "","ads":i.get("ads"),"url":i.get("url") or ""}
def base(name): return re.split(r"[\\/]",name)[-1]
def writer():
    """The model that writes, as it is set now."""
    n=planner.LLM_MODEL; _,by,licence,url=next((w for w in WRITERS if base(n).startswith(w[0])),("","","","")); return {"job":"writer","name":base(n),"file":base(n),"by":by,"licence":licence,"ads":True if licence else None,"url":url,"credit":"","addons":[]}

def note(sid, seed=None, out="", job=""): add({**named(sid,job),"seed":seed},out)
def graph(g, out):
    """A graph that ComfyUI has run, and the file it made: every model in it with its add-ons."""
    g={k:n for k,n in g.items() if isinstance(n,dict)}  # the work is done by now: a node that cannot be read must not cost it
    files=[(k,v) for n in g.values() for k,v in (n.get("inputs") or {}).items() if isinstance(v,str) and v.lower().endswith(ENDS)]; seed=next((v for n in g.values() for k in ("noise_seed","seed") if type(v:=(n.get("inputs") or {}).get(k)) is int),None)
    ours={}  # file name -> the sets it belongs to; several share their parts
    for s in MODEL_SETS:
        for _,p,folder,_ in s["files"]: ours.setdefault(Path(p).name,[]).append((s["id"],folder))
    here_=[base(v) for _,v in files]; many=lambda sid: sum(any(i==sid for i,_ in ours.get(f,())) for f in here_)
    job=KINDS.get(Path(out).suffix[1:].lower(),"video"); got={}; addons=[]
    for k,v in files:
        of=ours.get(base(v))
        if of:
            if all(folder not in (*BESIDE,"loras") for _,folder in of): sid=max((i for i,_ in of),key=many); got[sid]=named(sid,WORK.get(sid,job))
        elif k.startswith("lora"): addons.append({x:y for x,y in theirs(v,("loras",)).items() if x!="file"}|{"file":base(v)})
        elif k in ("ckpt_name","unet_name") or any((MODELS/m/v).is_file() for m in models.MAIN):
            i=models.known(v); got[v]={"job":"music" if models.kind("checkpoints/"+v.replace("\\","/"),i)=="music" else job,**theirs(v),"credit":"","addons":[]}
    for e in got.values(): add({**e,"addons":addons,"seed":seed},out)

def got(notes, kept="", *more):
    """The notes as entries, each model once. kept: the file that was kept of several tries: the seed is that one's, else the last. more: entries from before."""
    out={}; name=Path(kept).stem if kept else ""
    for e,made in [*((e,"") for e in more),*notes]:
        k=(e["job"],e.get("name"),e.get("file"),bool(e.get("own")),bool(e.get("lost"))); was=out.get(k)
        if not was: out[k]=[{**e,"addons":list(e.get("addons") or ())} if e.get("name") else dict(e),made]; continue
        was[0].setdefault("addons",[]).extend(a for a in e.get("addons") or () if a not in was[0]["addons"])
        if e.get("seed") is not None and not (was[1] and name.startswith(was[1])): was[0]["seed"]=e["seed"]; was[1]=made
    return [e for e,_ in out.values()]

def recognised(f):
    """The entries of an uploaded file that is one of Slate's own results, taken into a film or sent back; None: it is the user's own."""
    size=Path(f).stat().st_size
    for x in OUTDIR.iterdir():
        if re.fullmatch(r"[0-9a-f]{12}\.\w+",x.name) and x.suffix!=".json" and x.stat().st_size==size and x!=Path(f) and filecmp.cmp(f,x,shallow=False): return of(x.stem) or [lost(KINDS.get(x.suffix[1:].lower(),"pictures"))]
CAME = {}  # the name of an uploaded picture that was made upright -> its entries: its bytes are others now. shortcut: a few hundred bytes for each upload, until the next start
def given(f, job):
    """What to keep for a file of the user's."""
    return CAME.get(Path(f).name) or recognised(f) or [own(job)]
def of(id):
    """The entries of a result, or None when it was made before they were kept."""
    try: return read_note(OUTDIR/f"{id}.json").get("credits")
    except (OSError,ValueError): return None

LIMITED = re.compile(r"free below|non.?commercial|research only",re.I)
def warns(e):
    """What stands in the way of paid work: no (not allowed), limit (under a condition), unknown, or nothing."""
    if e.get("own") or e.get("lost"): return ""
    all_=[e,*e.get("addons",())]
    if any(x.get("ads") is False for x in all_): return "no"
    if any(LIMITED.search(x.get("licence") or "") for x in all_): return "limit"
    return "unknown" if any(x.get("ads") is None and not x.get("licence") for x in all_) else ""
def rows(uses):
    """[(entry, number of the scene or 0)] as a list for people: each model once per job, with its scenes."""
    out={}
    for e,n in uses:
        k=(e["job"],e.get("name"),e.get("file"),e.get("licence"),bool(e.get("own")),bool(e.get("lost")),tuple(a["file"] for a in e.get("addons") or ()))
        r=out.setdefault(k,{**{x:y for x,y in e.items() if x!="seed"},"scenes":[]})
        if n and n not in r["scenes"]: r["scenes"].append(n)
    return sorted(out.values(),key=lambda r:JOBS.index(r["job"]))
def told(entries): return [{**e,"warn":warns(e)} for e in entries]

def checked(x):
    """Entries out of a file that may come from a stranger: only what is known, in its bounds."""
    def words(v, n=200): return v[:n] if isinstance(v,str) else ""
    def one(e, whole=True):
        out={k:words(e.get(k)) for k in ("name","by","licence","credit")}|{"file":base(words(e.get("file"))),"ads":e["ads"] if type(e.get("ads")) is bool else None,"url":u if (u:=words(e.get("url"),500)).startswith("https://") else ""}
        if not whole: return out
        if e.get("job") not in JOBS: raise ValueError("job")
        if e.get("own") is True or e.get("lost") is True: out={k:True for k in ("own","lost") if e.get(k) is True}
        else: out|={"addons":[one(a,False) for a in (e.get("addons") or [])[:20]],"seed":e["seed"] if type(e.get("seed")) is int else None}
        return {"job":e["job"],**out,**({"scenes":[n for n in e["scenes"] if type(n) is int][:1000]} if isinstance(e.get("scenes"),list) else {})}
    return [one(e) for e in x[:200]]
