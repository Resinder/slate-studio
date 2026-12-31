"""Slate Studio — marks: what happened to somebody stays with them. A cut, sweat, a torn shirt begins in one scene, changes in later ones and is over in another.
A cast member has `marks`: [{id, stays, steps: [{scene, words, look}]}]. A step holds from its scene on until the next one; without words and look it is over. look: a look of theirs that is shown from there on.
stays: it goes on in the next episode. A scene keeps what holds in it (`marked`: {cast id: {words, look}}), so that film.dressed needs nothing else; `unmarked` names those for whom it plays at another time.
Ready ones are files: frontend/examples/marks/<name>.json. A new file is a new one; the user's own words need none."""
import json, re, uuid
from config import FRONTEND

MOST, STEPS, WORDS = 12, 40, 200
SHOWN = "Clearly to be seen now: "  # before the words for a model: beside the picture of somebody unhurt they are left out easily
READY = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((FRONTEND/"examples"/"marks").glob("*.json"))]
ID = re.compile("[0-9a-f]{6}")

def checked(x):
    """Marks from a page, a file or the writer: only what is known, in its bounds."""
    out=[]
    for m in x if isinstance(x,list) else []:
        steps={}
        for s in m.get("steps") or []:
            if ID.fullmatch(sid:=str(s.get("scene") or "")): steps[sid]={"scene":sid,"words":" ".join(str(s.get("words") or "").split()).strip(" .;")[:WORDS],"look":l if ID.fullmatch(l:=str(s.get("look") or "")) else ""}
        if any(s["words"] or s["look"] for s in steps.values()): out.append({"id":i if ID.fullmatch(i:=str(m.get("id") or "")) else uuid.uuid4().hex[:6],"stays":m.get("stays") is True,"steps":list(steps.values())[:STEPS]})
    return out[:MOST]

def in_order(m, at): return sorted((s for s in m["steps"] if s["scene"] in at),key=lambda s: at[s["scene"]])
def settle(ctx, before=()):
    """Work out what holds in every scene -> the scenes in which it is something else now. before: the ids of the scenes as they were: what began in one that is gone begins in the next that is still there."""
    ids=[s["id"] for s in ctx["scenes"]]; at={i:n for n,i in enumerate(ids)}; before=list(before); holds={}; new=[]
    after=lambda sid: next((i for i in before[before.index(sid):] if i in at),"") if sid in before else ""
    for c in ctx["cast"]:
        if not c.get("marks"): continue
        for m in c["marks"]:
            there={s["scene"] for s in m["steps"]}; moved={}
            for s in m["steps"]:
                if s["scene"] in at: moved[s["scene"]]=s
                elif (to:=after(s["scene"])) and to not in there: moved[to]={**s,"scene":to}  # of two that are gone the later one counts
            m["steps"]=in_order({"steps":[*moved.values()]},at)
        c["marks"]=[m for m in c["marks"] if m["steps"]]
        for m in c["marks"]:
            for s,end in zip(m["steps"],[*(at[x["scene"]] for x in m["steps"][1:]),len(ids)]):
                for n in range(at[s["scene"]],end): holds.setdefault((n,c["id"]),[]).append((at[s["scene"]],s))
    for n,s in enumerate(ctx["scenes"]):
        now={}
        for i in s["cast"]:
            here=[x for _,x in holds.get((n,i),()) if x["words"] or x["look"]]; look=[x["look"] for _,x in sorted(holds.get((n,i),()),key=lambda x:x[0]) if x["look"]]
            if here and i not in (s.get("unmarked") or ()): now[i]={"words":"; ".join(x["words"] for x in here if x["words"]),"look":look[-1] if look else ""}  # of two looks the later one
        if now!=(s.get("marked") or {}): s["marked"]=now; new.append(s)
    return new
def of(s, cid): return (s.get("marked") or {}).get(cid) or {"words":"","look":""}

def left(films, eid):
    """What somebody of the library still has at the end of these episodes and takes into the next one: [{words, look}]."""
    for ctx in reversed(films):
        c=next((c for c in ctx["cast"] if c.get("saved")==eid),None)
        if not c or not any(c["id"] in s["cast"] for s in ctx["scenes"]): continue
        at={s["id"]:n for n,s in enumerate(ctx["scenes"])}; last=[x[-1] for m in c.get("marks") or [] if m["stays"] and (x:=in_order(m,at))]
        return [{"words":s["words"],"look":s["look"]} for s in last if s["words"] or s["look"]]
    return []
def begin(ctx, c, had):
    """They come into this film with it, from its first scene on."""
    c["marks"]=checked([{"stays":True,"steps":[{"scene":ctx["scenes"][0]["id"],**x}]} for x in had])+(c.get("marks") or [])
