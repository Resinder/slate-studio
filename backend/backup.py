"""Slate Studio — backup: what is kept for every film (the library, brands, presets, fonts, how names are said, workflows) as one .slatebackup file: a zip with
kept.json and the pictures and voices. Keys, folders and models belong to one computer and stay out; a film has a file of its own (filmfile.py).
Bringing one back only adds: what is here already stays as it is. The file may come from a stranger, so every field is read anew."""
import json, os, re, shutil, tempfile, time, zipfile
from contextlib import ExitStack
from pathlib import Path
import brands, config, film, filmfile, flow, library, poster, presets, rig, series, spoken, typefaces
from filmfile import Problem

KNOWN = 2  # raise it when an older Slate Studio could not work with the file. 2: with fonts of the user's own, which a brand may name; without them the file says 1
WITH_FILES = {"library":library, "brands":brands, "fonts":typefaces}; NOTES = {"library":"entry.json","brands":"brand.json","fonts":"font.json"}

def kept():
    """All of it, or a ValueError in words when a list cannot be read: a backup without it would look whole."""
    return {**{k:m.entries() for k,m in WITH_FILES.items()},"presets":presets.read(),"names":spoken.names(),"flows":[flow.get(f["id"]) for f in flow.entries()],"series":series.whole()}
def only(some):
    """What pack needs for these entries of the library alone. Which film they came from means nothing on another computer."""
    return {**{k:[] for k in (*WITH_FILES,"presets","names","flows","series")},"library":[{**e,"from":None} for e in some]}
def files(e): return [n for n in dict.fromkeys((e.get("image"),e.get("logo"),*(l["file"] for l in e.get("logos") or []),*((e.get(k) or {}).get("wav") for k in ("sample","voice") if not isinstance(e.get(k),str)),*library.extras(e),*(f["id"]+end for f in e.get("faces") or [] for end in (".ttf",".otf")))) if n]

def themes(all): return list(dict.fromkeys(n for s in all for n in series.media(s)))  # and the clips of their openings and end credits
def pack(d):
    """The file, piece by piece. d: what kept() says."""
    out=filmfile.Out()
    with zipfile.ZipFile(out,"w") as z:
        z.writestr("kept.json",json.dumps({"backup":KNOWN if d["fonts"] else 1,**d},ensure_ascii=False),zipfile.ZIP_DEFLATED)
        for k,m in WITH_FILES.items():
            for e in d[k]:
                for n in files(e):
                    try: src=(m.folder(e["id"])/n).open("rb")
                    except FileNotFoundError: continue  # changed or deleted since
                    with src, z.open(zipfile.ZipInfo(f"{k}/{e['id']}/{n}"),"w",force_zip64=True) as dst:
                        while data:=src.read(1<<20): dst.write(data); yield out.take()
        for t in themes(d["series"]):
            try: src=(series.folder()/t).open("rb")
            except FileNotFoundError: continue
            with src, z.open(zipfile.ZipInfo(f"series/{t}"),"w",force_zip64=True) as dst:
                while data:=src.read(1<<20): dst.write(data); yield out.take()
    yield out.take()

# ---------------- reading what may be damaged or made up ----------------
def words(x, most):
    if not isinstance(x,str): raise ValueError(x)
    return x[:most]
def number(x, low, high): return max(low,min(high,float(x)))
def base(e):
    if not re.fullmatch("[0-9a-f]{12}",e["id"]): raise ValueError(e["id"])
    return {"id":e["id"],"name":" ".join(words(e["name"],60).split()) or "Untitled","at":number(e["at"],0,time.time())}
def sound(s, there): return {"wav":s["wav"],"name":words(s.get("name") or "",200),"sec":number(s.get("sec") or 0,0,1e5),**({"air":True} if s.get("air") is True else {}),**({"said":words(s["said"],500)} if s.get("said") else {})} if s and there(s["wav"]) else None

def an_entry(e, there):
    e={**film.new_member(),**e}  # an older one knows less
    if e["kind"] not in library.KINDS: raise ValueError(e["kind"])
    lists={k:[{**library.one(k,x,e["kind"]),key:x[key] if there(x.get(key)) else None} for x in e.get(k) or []][:most] for k,(key,most) in library.LISTS.items()}
    lists={k:[x for x in v if k=="looks" or x[library.LISTS[k][0]]] for k,v in lists.items()}; f=e.get("from")  # a look without its picture still has its words
    return {**film.new_member(),**lists,"sight":library.sight(e.get("sight")),"sorted":library.in_fields(e.get("sorted"),e["kind"]),"asks":library.asks(e.get("asks") or {}),"young":library.young(e.get("young")),"facts":library.facts(e.get("facts") or {},e["kind"]),"said":words(e.get("said") or "",1000) or None,"tags":library.tags(e.get("tags") or []),"liked":e.get("liked") is True,"double":x if re.fullmatch("[0-9a-f]{12}",x:=str(e.get("double") or "")) else "",
            "from":{"fid":f["fid"],"title":words(f["title"],200),"cid":f["cid"] if re.fullmatch("[0-9a-f]{6}",f.get("cid") or "") else ""} if f and re.fullmatch("[0-9a-f]{12}",f["fid"]) else None,**base(e),"kind":e["kind"],"look":words(e["look"],1000),"about":words(e.get("about") or "",2000),"image":e["image"] if there(e["image"]) else None,"own":bool(e["own"]),
            "sample":sound(e["sample"],there),"speed":number(e["speed"],.5,1.5),"face":None if e.get("face") is None else bool(e["face"])}
def a_brand(b, there):
    b=brands.whole(b); look=poster.bound({k:b[k] for k in brands.LOOK}|({"sizes":b["sizes"]} if b["sizes"] else {})); signs=[{"file":l["file"],"shape":number(l["shape"],.01,100),"dark":l["dark"] is True} for l in b["logos"][:4] if there(l["file"])]
    return brands.led({**{k:look[k] for k in brands.LOOK},"sizes":look["sizes"] if b["sizes"] else [],"extra":[c for c in b["extra"][:brands.EXTRA] if re.fullmatch("#[0-9a-fA-F]{6}",c)],**{k:words(b[k],n) for k,n in brands.FIELDS.items()},**base(b),"logos":signs,"gone":[],"voice":sound(b["voice"],there)})
def a_font(e, there):
    """Only what says which files to take; typefaces.brought reads the rest from those."""
    faces=[{"id":f["id"]} for f in e["faces"] if re.fullmatch("[0-9a-f]{8}",f["id"]) and any(there(f["id"]+end) for end in (".ttf",".otf"))]
    return {**base(e),"family":base(e)["name"],"faces":faces[:typefaces.FACES]}
def a_preset(p):
    st={k:type(film.DEFAULTS[k])(v) for k,v in p["settings"].items() if k in film.DEFAULTS and k not in presets.MINE}; filmfile.checked(st)
    return {**base(p),"style":words(p.get("style") or "",4000),"voice":v if re.fullmatch("lib:[0-9a-f]{12}",v:=p.get("voice") or "") else "","settings":st}
def a_series(s, there): return {**series.clean(s,there),"name":" ".join(words(s["name"],60).split()) or "Untitled"}
def a_flow(f): return {**base(f),"makes":sorted({*f["makes"]}&{*flow.MAKES.values()}),"graph":flow.read(json.dumps(f["graph"],ensure_ascii=False).encode()),**({"use":u} if (u:=rig.clean(f.get("use"))) else {})}

def read(z):
    """What is in the zip, with nothing but what belongs there."""
    top=z.getinfo("kept.json")
    if top.file_size>300e6: raise ValueError("kept.json")
    d=json.loads(z.read(top),parse_constant=filmfile.no_number)
    if isinstance(d.get("backup"),int) and d["backup"]>KNOWN: raise Problem("This backup was saved by a newer Slate Studio. Update yours, then bring it back again.")
    has={i.filename for i in z.infolist() if i.file_size}; new={}
    for k,clean in (("library",an_entry),("brands",a_brand),("fonts",a_font)):
        new[k]=[clean(e,lambda n,at=f"{k}/{e['id']}/": isinstance(n,str) and bool(re.fullmatch(rf"(more/)?[0-9a-f]{{8}}\.({filmfile.ENDS}|ttf|otf)",n)) and at+n in has) for e in d.get(k) or []]
    new.update(presets=[a_preset(p) for p in d["presets"]],flows=[a_flow(f) for f in d["flows"]]); new={k:list({e["id"]:e for e in v}.values()) for k,v in new.items()}
    new["fonts"]=[e for e in new["fonts"] if e["faces"]]  # its files were gone when the backup was made: the rest still comes back
    new["names"]=[{k:words(n[k],120) for k in ("write","say","lang")} for n in d["names"]]
    new["series"]=list({s["name"]:s for s in (a_series(s,lambda n: f"series/{n}" in has) for s in d.get("series") or [])}.values())  # an older backup has none
    json.dumps(new,ensure_ascii=False,allow_nan=False).encode(); return new  # what could not be written or sent later

def lost(m, id):
    """Is it not here, or damaged?"""
    try: m.get(id); return False
    except KeyError: return True
def unpack(src):
    """Bring back what is not here yet -> {what: [how many came, how many were here]}. A ValueError says in words what is wrong; then nothing has changed."""
    config.DATA.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="restore_",dir=config.DATA,ignore_cleanup_errors=True) as tmp:
        tmp=Path(tmp)
        try:
            with zipfile.ZipFile(src) as z:
                new=read(z)
                for m in WITH_FILES.values(): m.entries()  # sweeps what was deleted while it was open
                stage=[(k,m,e) for k,m in WITH_FILES.items() for e in new[k] if lost(m,e["id"])]; inside={i.filename for i in z.infolist()}
                filmfile.room(sum(z.getinfo(f"{k}/{e['id']}/{n}").file_size for k,_,e in stage for n in files(e) if f"{k}/{e['id']}/{n}" in inside)+sum(z.getinfo(f"series/{t}").file_size for t in themes(new["series"])),"backup",config.DATA)
                for k,_,e in stage:
                    at=tmp/k/e["id"]; at.mkdir(parents=True)
                    for n in files(e):
                        if k=="fonts" and (f"{k}/{e['id']}/{n}" not in inside or z.getinfo(f"{k}/{e['id']}/{n}").file_size>typefaces.LARGEST): continue
                        (at/n).parent.mkdir(exist_ok=True)
                        with z.open(f"{k}/{e['id']}/{n}") as a, (at/n).open("wb") as b: shutil.copyfileobj(a,b,1<<20)
                    (at/NOTES[k]).write_text(json.dumps(typefaces.brought(e,at) if k=="fonts" else e),encoding="utf-8")
                (tmp/"series").mkdir()
                for t in themes(new["series"]):
                    with z.open(f"series/{t}") as a, (tmp/"series"/t).open("wb") as b: shutil.copyfileobj(a,b,1<<20)
        except Problem: raise
        except OSError as e: print("backup:",repr(e)[:300]); raise Problem(f"Slate Studio cannot write to {config.DATA}. Nothing was brought back.")
        except Exception as e: print("backup:",repr(e)[:300]); raise Problem("This is not a backup of Slate Studio, or it is damaged.")
        with ExitStack() as locks:
            for m in (series,presets,library,brands,typefaces,spoken,flow): locks.enter_context(m.lock)  # in this order everywhere
            came={}; said=spoken.names(); told={(n["write"],n["lang"]) for n in said}; came["names"]=[n for n in new["names"] if (n["write"],n["lang"]) not in told]
            if len(said)+len(came["names"])>spoken.MOST: raise Problem(f"The list of how names are said holds {spoken.MOST}. Take some out under Voice in a film, then bring the backup back again.")
            if came["names"]:
                try: spoken.keep(said+came["names"])
                except ValueError as e: print("backup:",e); raise Problem("This is not a backup of Slate Studio, or it is damaged.")
            for k,m in WITH_FILES.items():
                came[k]=[e for w,_,e in stage if w==k and lost(m,e["id"])]
                for e in came[k]: to=m.folder(e["id"]); to.parent.mkdir(exist_ok=True); to.exists() and os.replace(to,to.with_name(f"{to.name}.damaged-{time.time_ns()}")); os.replace(tmp/k/e["id"],to)
            mine=presets.read(); ids,called={p["id"] for p in mine},{p["name"].casefold() for p in mine}
            if fresh:=[p for p in new["presets"] if p["id"] not in ids and p["name"].casefold() not in called]: presets.write(mine+fresh)
            came["presets"]=fresh; came["flows"]=[f for f in new["flows"] if lost(flow,f["id"])]
            for f in came["flows"]: flow.write(f)
            here=series.all_(); came["series"]=[s for s in new["series"] if s["name"] not in here]; series.folder().mkdir(exist_ok=True)
            for t in themes(came["series"]): os.replace(tmp/"series"/t,series.folder()/t)
            for s in came["series"]: series.put(s["name"],**{k:v for k,v in s.items() if k!="name"})
    return {k:[len(came[k]),len(new[k])-len(came[k])] for k in new}
