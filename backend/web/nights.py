"""Slate Studio — HTTP: the films for the night (tonight.py), and the thread that orders them one after another through /film/{fid}/render, as a click would."""
import contextlib, threading, time, traceback
import awake, film, night, place, projects, tonight
import models as M
import series as serial
from fastapi import APIRouter, Body, HTTPException
from web.films import film_render
from web.jobs import JOBS, cancel, running

router=APIRouter()
QUIET = 600  # seconds without mouse and keyboard until the computer counts as free
BACK = 30    # used within these seconds while a film is made: somebody is back
held = set() # films that were stopped here and not by the user

def others(): return any(j["status"]=="running" and not j["beside"] and id!=tonight.making() for id,j in list(JOBS.items()))
def waits(s):
    """Why the next film does not begin now, "" when it can: time, used, work (something else is being made)."""
    if time.time()<s["from"]: return "time"
    if others() or M.leaving: return "work"
    quiet=awake.unused() if s["back"] else None; return "used" if quiet is not None and quiet<QUIET else ""
def wanted(s):
    """Does somebody want the computer back while a film is made? Who orders something is there too: not every system tells of mouse and keyboard."""
    quiet=awake.unused() if s["back"] else None; return s["back"] and (others() or quiet is not None and quiet<BACK)

def failed(fid, why): tonight.change(fid,"failed",why); night.failed(fid,why)
def ended(fid):
    """The film that was being made is not any more."""
    j=JOBS.get(fid) or {}; stopped=j.get("status")=="cancelled"
    if j.get("status")=="error": tonight.change(fid,"failed",j["error"])
    elif stopped or not j: tonight.change(fid,"waiting",tries=0)
    else: tonight.change(fid,"")
    if stopped and fid not in held:  # by the user
        with tonight.lock: s=tonight.load(); s["on"]=False; tonight.save(s)
    held.discard(fid)
def step():
    s=tonight.load()
    if fid:=tonight.making():
        if not running(fid): ended(fid)
        elif (not s["on"] or wanted(s)) and fid not in held: held.add(fid); cancel(fid)
        return
    if not s["on"] or place.gone(): return  # without their disk all films seem to be deleted
    x=next((x for x in s["films"] if x["state"]=="waiting"),None)
    if not x:
        with tonight.lock: s=tonight.load(); s["on"]=any(x["state"]=="waiting" for x in s["films"]); tonight.save(s)
        return
    if waits(s) or running(x["fid"]): return
    fid=x["fid"]
    try:
        ctx=film.load(fid)
        if not ctx or film.view(ctx,brief=True)["status"]=="done": return tonight.change(fid,"")  # deleted, or made by hand meanwhile
        held.discard(fid); tonight.change(fid,"making",tries=x["tries"]+1); film_render(fid,"film","","",[],None)
    except HTTPException as e:
        if e.status_code==409: tonight.change(fid,"waiting",tries=x["tries"])  # somebody was quicker
        else: failed(fid,str(e.detail))
    except Exception as e: traceback.print_exc(); failed(fid,str(e)[:300] or repr(e))
def resume():
    """After a start: what was being made is waiting again."""
    for x in tonight.load()["films"]:
        if x["state"]!="making": continue
        if x["tries"]<tonight.TRIES: tonight.change(x["fid"],"waiting")
        else: failed(x["fid"],f"Slate Studio or the computer stopped {x['tries']} times while this film was made.")
def work(every=3):
    resume()
    while True:
        on=tonight.load()["on"]  # the computer must not fall asleep before the time has come
        with awake.awake("Films for the night") if on else contextlib.nullcontext():
            while tonight.load()["on"]==on:
                try: step()
                except Exception: traceback.print_exc()  # a disk that is full now has room later
                time.sleep(every)
def start(): threading.Thread(target=work,daemon=True).start()

cards={}  # {film: (when it was changed, its card)}: the times of a hundred films take seconds to calculate
def card(fid):
    ctx=film.load(fid)
    if not ctx: return None
    at=film.mtime(film.manifest(fid))
    if fid not in cards or cards[fid][0]!=at: c=film.card(ctx); cards[fid]=(at,{**{k:c[k] for k in ("title","thumb","mode")},"sec":round(film.estimate(ctx))})
    return cards[fid][1]
def show():
    s=tonight.load(); films=[]
    with M.once():
        for x in s["films"]:
            try: c=card(x["fid"])
            except Exception as e: print("not in the list for the night:",x["fid"],repr(e)[:200]); continue
            if c: j=running(x["fid"]); films.append({**c,"fid":x["fid"],"state":x["state"],"why":x["why"],"step":j["step"] if j and x["state"]=="making" else ""})
    on=s["on"]; return {"on":on,"from":s["from"],"back":s["back"],"knows":awake.unused() is not None,"waits":waits(s) if on and not tonight.making() else "","films":films,"sec":sum(x["sec"] for x in films if x["state"]!="failed")}

def in_turn(ids):
    """As they were chosen, but the episodes of a series stand together and in their order."""
    of=projects.all_(); every=serial.all_(); at={ctx["fid"]:(name,n) for name in {of.get(i) for i in ids} if name in every for n,ctx in enumerate(serial.episodes(name))}; first={}
    for n,i in enumerate(ids): first.setdefault(at[i][0] if i in at else i,n)
    return sorted(ids,key=lambda i: (first[at[i][0]],at[i][1]) if i in at else (first[i],0))

@router.get("/tonight")
def tonight_get(): return show()
@router.post("/tonight")
def tonight_post(add:list[str]=Body([]), remove:list[str]=Body([]), order:list[str]=Body([]), on:bool|None=Body(None), from_:float|None=Body(None,alias="from"), back:bool|None=Body(None)):
    """add: films at the end of the list; a finished one is left out, one that failed waits again. order: how those that are named stand. on: begin, or stop now."""
    fresh=[]
    for i in in_turn(list(dict.fromkeys(add))):
        try: ctx=film.load(i)
        except ValueError: ctx=None
        if ctx and film.view(ctx,brief=True)["status"]!="done": fresh.append(i)
    if add and not fresh: raise HTTPException(400,"There is nothing left to make here.")
    for i in remove:
        if tonight.making()==i and running(i): held.add(i); cancel(i)
    with tonight.lock:
        s=tonight.load(); films=[x for x in s["films"] if x["fid"] not in remove and not (x["fid"] in fresh and x["state"]=="failed")]; have={x["fid"] for x in films}
        films+=[{"fid":i,"state":"waiting","tries":0,"why":""} for i in fresh if i not in have]
        films.sort(key=lambda x: order.index(x["fid"]) if x["fid"] in order else len(order))
        if on and not any(x["state"]!="failed" for x in films): raise HTTPException(400,"There is no film to make.")
        s.update(films=films,**{k:v for k,v in (("on",on),("from",from_),("back",back)) if v is not None}); s["on"]=s["on"] and bool(films); tonight.save(s)
    return show()
