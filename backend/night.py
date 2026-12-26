"""Slate Studio — night: what the long work on films brought while nobody watched, for the report on the first page: what was made, what was made again and why, and what needs a look.
Every render of a film leaves one note in DATA/night.json until the report is closed. What needs a look is not in it: it is asked of the film as it is now, so what was mended meanwhile is not told."""
import contextlib, json, threading, time
import config, film, tonight
import pipeline as P

LONG = 20*60  # seconds of work that nobody was told about: from here on it is a report
KEPT = 200    # notes; the oldest go
MOST = 6      # scenes that are named for each film; the others are counted
WHAT = ("film","approved","sheet","rest")  # the work that takes long
lock = threading.RLock()

def path(): return config.DATA/"night.json"
def all_():
    with lock: return config.read_own(path(),[])
def save(notes): config.DATA.mkdir(parents=True,exist_ok=True); config.put(path(),json.dumps(notes[-KEPT:],ensure_ascii=False).encode("utf-8","replace"))

def state(fid):
    ctx=film.load(fid); return {s["id"]:(len(s["takes"]),s["image"]) for s in ctx["scenes"]} if ctx else {}
def weak(q): return {"match":q["match"],"why":q["issues"]}
def brought(fid, was):
    """What there is now and was not before: {scenes: how many have a new clip, pictures: how many have only a new picture, again: [{id, match, why, now}], a clip or picture that was too weak and what took its place}."""
    ctx=film.load(fid); out={"scenes":0,"pictures":0,"again":[]}
    for s in ctx["scenes"] if ctx else []:
        n,image=was.get(s["id"],(0,None)); new=s["takes"][n:]; v=s.get("vet") or {}; t=s["takes"][s["take"]] if s["take"] is not None else None
        fresh=v.get("image")!=image and v.get("image") in (s["image"],*(x["image"] for x in new))
        if new: out["scenes"]+=1
        elif s["image"] and s["image"]!=image: out["pictures"]+=1
        if len(new)>1 and new[0]["qc"]: out["again"].append({"id":s["id"],"what":"clip",**weak(new[0]["qc"]),"now":((t or {}).get("qc") or {}).get("match")})
        elif fresh and v.get("first"): out["again"].append({"id":s["id"],"what":"picture","match":v["first"]["match"],"why":v["first"]["issues"],"now":v["match"]})
    return out

@contextlib.contextmanager
def kept(j, fid):
    """Goes around the work on a film. A report that cannot be written is no reason to lose the work."""
    if j.get("what") not in WHAT: yield; return
    was=state(fid); began=time.time(); end="failed"
    try: yield; end="done"
    except P.Cancelled:
        if j["cancel"]: end="stopped"
        raise
    finally:
        try:
            note={"fid":fid,"what":j["what"],"end":end,"at":time.time(),"sec":round(time.time()-began),"listed":tonight.making()==fid,**brought(fid,was)}
            with lock: save([*all_(),note])
        except Exception as e: print("no note for the report:",repr(e)[:200])

def failed(fid, why):
    """A film for the night that could not even begin."""
    with lock: save([*all_(),{"fid":fid,"what":"film","end":"failed","at":time.time(),"sec":0,"listed":True,"why":why,"scenes":0,"pictures":0,"again":[]}])

def look(v):
    """The scenes of a film (film.view) that somebody should see: [{id, n, why}], why a kind and its words."""
    good=v["settings"]["qc_threshold"]; other={}
    for x in (v["same"] or {"things":[]})["things"]:
        for q in x["scenes"]:
            if q["state"]=="other": other.setdefault(q["id"],x["name"])
    out=[]
    for n,s in enumerate(v["scenes"],1):
        t=s["takes"][s["take"]] if s["take"] is not None else None; q=t and t["qc"]
        why=("jump","") if s["broken"] else ("weak",q["issues"],q["match"]) if q and q["match"]<good else ("other",other[s["id"]]) if s["id"] in other else ("stranger",", ".join(s["strangers"])) if s["strangers"] else None
        if why: out.append({"id":s["id"],"n":n,"kind":why[0],"why":why[1],"match":why[2] if len(why)>2 else None})
    return out

def report():
    """{films: [...], sec, upto}, the film worked on last first; no films when there is nothing worth a report. What was made from the list for the night (tonight.py) always is."""
    notes=all_(); of={}
    for x in notes: of.setdefault(x["fid"],[]).append(x)
    if sum(x["sec"] for x in notes)<LONG and not any(x.get("listed") for x in notes): return {"films":[],"sec":0,"upto":0}
    films=[]
    for fid,mine in of.items():
        try: ctx=film.load(fid); v=ctx and film.view(ctx,brief=True); see=look(v) if v else []
        except Exception as e: print("not in the report:",fid,repr(e)[:200]); continue
        if not v: continue  # deleted since
        no={s["id"]:n for n,s in enumerate(v["scenes"],1)}; again=[{**a,"n":no[a["id"]]} for x in mine for a in x["again"] if a["id"] in no]
        films.append({"fid":fid,"title":v["title"],"thumb":next((p for s in v["scenes"] if (p:=(s["takes"][s["take"]]["thumb"] if s["take"] is not None else s["image"]))),None),"file":v["file"],"status":v["status"],"mode":v["mode"],"error":mine[-1].get("why") or v["error"],
            "end":mine[-1]["end"],"at":mine[-1]["at"],"sec":sum(x["sec"] for x in mine),"scenes":sum(x["scenes"] for x in mine),"pictures":sum(x["pictures"] for x in mine),
            "again":again[:MOST],"agains":len(again),"look":see[:MOST],"looks":len(see)})
    return {"films":sorted(films,key=lambda f:-f["at"]),"sec":sum(f["sec"] for f in films),"upto":max((x["at"] for x in notes),default=0)}
def close(upto):
    """The report was read. What ended after it was made comes with the next one."""
    with lock: save([x for x in all_() if x["at"]>upto])
