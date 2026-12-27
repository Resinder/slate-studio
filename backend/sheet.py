"""Slate Studio — sheet: every picture and line of a film on one page before it is animated. Drawing takes seconds and animating takes minutes, so what is wrong is said here:
a scene is fine, drawn again, or changed with words, and only what is fine is animated.
What was said stands beside the film (film.beside), so it can also be said while a job runs. It counts for the picture and the words that were on show (key): when they change, it is gone."""
import hashlib, json, time
import film, models, reviewer
import pipeline as P
from config import *

SAYS = ("fine","redo","change")
LINE,LOOK = 11,7  # seconds to record a line and to check a picture, as in film.estimate

def first(ctx, i): return not (i and ctx["scenes"][i]["continues"])  # it has a picture of its own to start from
def drawn(s): return bool(s["image"] and (OUTDIR/s["image"]).is_file())
def key(ctx, s):
    return hashlib.sha1(json.dumps([s["image"],s["continues"],film.told(ctx,s),[[x["speaker"],x["narration"],x.get("how")] for x in film.turns(s)]],ensure_ascii=False,default=str).encode("utf-8","replace")).hexdigest()[:12]
def said(ctx):
    """{scene: {what, text}}, as far as it is still about what the scene shows."""
    all_=film.beside(ctx["fid"]).get("sheet") or {}
    return {s["id"]:{"what":m["what"],"text":m["text"]} for s in ctx["scenes"] if (m:=all_.get(s["id"])) and m["key"]==key(ctx,s)}
def say(ctx, ids, what, text=""):
    """what: one of SAYS, or "" to take it back."""
    with film.lock:
        now=said(ctx); every={s["id"]:s for s in ctx["scenes"]}
        for i in ids:
            now.pop(i,None)
            if what: now[i]={"what":what,"text":text}
        film.beside(ctx["fid"],sheet={i:{**m,"key":key(ctx,every[i])} for i,m in now.items()})

def fine(ctx): return [i for i,m in said(ctx).items() if m["what"]=="fine"]
def missing(ctx): return [s for s in ctx["scenes"] if film.to_render(ctx,s)]
def undecided(ctx): m=said(ctx); return sum(s["id"] not in m for s in missing(ctx))  # how many scenes still wait for a word of the user
def ready(ctx):
    """The scenes that are animated now: fine, and with a scene to go on from when they go on from one."""
    open_={s["id"] for s in missing(ctx)}; ok=open_&set(fine(ctx)); got={}
    for i,s in enumerate(ctx["scenes"]):
        if s["id"] in ok and (first(ctx,i) or (b:=ctx["scenes"][i-1])["id"] in got or b["id"] not in open_ and film.take(ctx,b)): got[s["id"]]=s
    return list(got.values())
def redone(ctx):
    """The scenes whose picture is made again, with the words that change it, or ""."""
    m=said(ctx); return [(s,m[s["id"]]["text"]) for i,s in enumerate(ctx["scenes"]) if first(ctx,i) and m.get(s["id"],{}).get("what") in ("redo","change")]
def looked(s): return (s.get("vet") or {}).get("image")==s["image"]
def unlooked(ctx, s): return ctx["settings"]["qc_check"] and bool(s["visual"]) and not s["photo"] and not looked(s)
def undrawn(ctx): return [s for i,s in enumerate(ctx["scenes"]) if first(ctx,i) and s["visual"] and film.to_render(ctx,s) and not drawn(s)]
def unspoken(ctx): return [s for s in ctx["scenes"] if ctx["settings"]["narrate"] and film.turns(s) and not film.recording(s) and not film.current(ctx,s)]

def seconds(ctx, scenes):
    """How long it takes to animate only these. The film is not put together then, so nothing is asked of music, effects and detail."""
    if len(scenes)==len(missing(ctx)): return film.estimate(ctx)
    some=[{**s,"image":s["image"] or "goes on"} for s in scenes]; return film.estimate({**ctx,"scenes":some,"settings":{**ctx["settings"],"sfx":False,"music":False,"detail":False}}) if some else 0
def show(ctx):
    """said: see there. ready: the scenes that would be animated now, in `animate` seconds. make: how many pictures and lines are still to be made, in `making` seconds."""
    go=ready(ctx); again=redone(ctx); new=undrawn(ctx); lines=unspoken(ctx); st=ctx["settings"]; pics=len({s["id"] for s in new+[s for s,_ in again]})
    look=sum(unlooked(ctx,s) for i,s in enumerate(ctx["scenes"]) if first(ctx,i) and film.to_render(ctx,s) and drawn(s))
    still=film.sizes.seconds(8 if film.with_klein(ctx) else 13)
    return {"fid":ctx["fid"],"said":said(ctx),"ready":[s["id"] for s in go],"animate":round(seconds(ctx,go)),"make":{"new":len(new),"again":len(again),"lines":len(lines),"look":look},"making":round(pics*still+LINE*len(lines)+LOOK*(look+pics*bool(st["qc_check"])))}

def make(j, ctx):
    """Whatever the page still lacks: the lines, the pictures, those that are made again, and what the checker says about each."""
    j["eta"]=time.time()+show(ctx)["making"]; again=redone(ctx); film.workflows_ready(j,ctx,"stills",None)
    film.narrations(j,ctx,ctx["scenes"]); film.stills(j,ctx,undrawn(ctx),vet=True)
    film.to_english(j,ctx,[x for s,text in again if not text for x in film.drawn_words(ctx,s,models.has("references"))]); film.skies(j,ctx,[s for s,text in again if not text])
    for s,text in again:  # the old picture stays until there is a new one, also when this is stopped
        P.check_stop(); j["scene"]=s["id"]
        if text: film.retouch(j,ctx,s,text)
        else: s["image"]=film.draw(j,ctx,s); s["own"]=False; film.image_changed(s)
        film.save(ctx)
    look=[s for i,s in enumerate(ctx["scenes"]) if first(ctx,i) and film.to_render(ctx,s) and drawn(s) and unlooked(ctx,s)]
    for s in look:
        if q:=film.look(j,ctx,s,s["image"],"Checking the pictures",more=s is not look[-1],still=True): s["vet"]={"image":s["image"],**q}; film.save(ctx)

def animate(j, ctx, ids):
    """The scenes that were fine when the button was pressed (ids), without those that were taken back while the job waited. When these are all that the film lacks, it is finished as well."""
    go=[s for s in ready(ctx) if s["id"] in ids]; j["fine"]=fine(ctx); j["eta"]=time.time()+seconds(ctx,go)
    if len(go)==len(missing(ctx)): return film.render(j,ctx)
    for s in go: film.workflows_ready(j,ctx,"animate",s["id"])
    film.narrations(j,ctx,go); every=ctx["scenes"]
    for n,s in enumerate(go):
        i=every.index(s); j["rest"]=go[n:]; film.new_take(j,ctx,i)
        if i+1<len(every) and every[i+1]["continues"]: film.check(j,ctx,i,fix=True)  # settle it before the next one starts from it
    todo=[s for s in go if film.unchecked(ctx,s)]
    for s in todo: film.check(j,ctx,every.index(s),fix=True,more=s is not todo[-1])
