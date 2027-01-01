"""Slate Studio — film projects. One JSON manifest per film on disk is the only source of truth: the UI edits it,
a render brings the film up to date with it, and nothing is lost when the server stops.
Every render of a scene is kept as a "take"; the scene's `take` index says which one is in the film."""
import copy, hashlib, json, math, os, random, re, shutil, threading, time, uuid
from collections import Counter
from pathlib import Path
import cv2
import numpy as np
import captions, faces, finish, grade, layout, levels, made, marks, mend, models, moments, motion, moved, origin, pace, planner, proof, props, reviewer, rig, stage, stretch, sung, times, titles
import stills as sizes  # stills() here gives scenes their first picture
import pipeline as P
from config import *

DEFAULTS = {"fmt":"YouTube 16:9 (832×480)","cw":832,"ch":480,"imgmodel":"auto","vidmodel":"auto","lora":"","lora_weight":0.8,"upscale":"None","detail":False,"lang":"en",
    "fps":24,"consistent":True,"dialogue":False,"narrate":True,"voice":"","manner":"","told_by":"","reader":"","speed":1.0,"voice_effect":"","sfx":False,
    "music":True,"musicstyle":"","musicbrief":"","remix":0.0,"tempo":0,"key":"","beat":"4","lyrics":"","lyrics_lang":"en",
    "vol_voice":100,"vol_music":100,"vol_sfx":100,"fade":False,"match":True,"match_by":70,"match_tone":True,"finish":finish.BEST,
    "qc_check":True,"autofix":True,"qc_threshold":QC_REGEN_THRESHOLD,"qc_retries":1, **titles.DEFAULTS}
EDIT = {"narrate":False,"music":False,"qc_check":False,"match":False,"finish":"none","upscale":"1080p","fps":30}  # a film cut from the user's own files: nothing asks for a model
LARGE = {"1080p":1080,"4K":2160}  # lines on the short side
# until times.py has measured this computer: what an RTX 5070 Ti takes
RATE = 3.2   # seconds per megapixel-frame
FIRST = {"scail-2":35,"lips":12,"ltx-2":12}  # seconds for one second, of the models that draw at a size of their own
LOADS = {"scail-2":25,"lips":15}  # and to begin with; what was measured has this in it
KEEP = 0.5   # a trimmed take keeps at least this many seconds
lock = threading.RLock()  # hold it around load -> change -> save

# ---------------- manifest ----------------
def manifest(fid):
    if not re.fullmatch("[0-9a-f]{12}", fid): raise ValueError("bad film id")
    return OUTDIR/f"{fid}.job.json"

def save(ctx):
    with lock: put(manifest(ctx["fid"]),json.dumps(ctx,ensure_ascii=False).encode("utf-8","replace"))  # see Answer in web/common.py

def beside(fid, **new):
    """What goes with a film where it is put online: post {title, words, tags} and cover, a file name; and review, what review.py keeps. new: what to change. It has a file of its own, because a running job saves the manifest as it was when it began."""
    p=manifest(fid).with_name(f"{fid}_post.json")
    with lock:
        got=read_own(p,{})
        if new and manifest(fid).is_file(): got.update(new); put(p,json.dumps(got).encode())
    return {"review":{"notes":[],"answer":None,"sent":[]},**got}

def load(fid):
    """The film's manifest, or None if there is no such film."""
    with lock:
        p=manifest(fid)
        if not p.is_file(): return None
        ctx=read_note(p,"fid","scenes")
        if "settings" not in ctx: ctx=migrate(ctx); save(ctx)
        return complete(ctx)

def begin(ctx, what, scene, again):
    """Note in the film which job works on it now, so that it is known after a crash. scene: the one scene (or cast member) it is about. again: [the last part of the address, the body] of the request that goes on with it.
    The job saves the film as it has it, so the note belongs in the job's own ctx."""
    ctx["began"]={"what":what,"scene":scene,"again":again,"takes":sum(len(s["takes"]) for s in ctx["scenes"])}; save(ctx)
def ended(fid):
    """The job came to an end that the user was told about: done, stopped or failed."""
    with lock:
        ctx=load(fid)
        if ctx and ctx.pop("began",None): save(ctx)

def complete(ctx):
    """Give a film from before some feature what it does not have yet, so that it stays as it was made."""
    for k,v in {**DEFAULTS,"fps":32,"match":False,"match_tone":False,"finish":"none"}.items(): ctx["settings"].setdefault(k,v)
    t,s=ctx.get("title",""),ctx.get("synopsis","")  # before 2026-12-24 a title from the synopsis was cut after 60 letters, also inside a word
    if len(t)==60 and (s:=" ".join(s.split())).startswith(t) and s[60:61].strip(): ctx["title"]=called(s)
    x=ctx.pop("export",None); ctx.setdefault("exports",[x] if x else [])  # before 2026-12-24 a film kept one
    ctx.setdefault("cast",[]); ctx.setdefault("tunes",[ctx["score"]] if ctx.get("score") else [])
    ctx.setdefault("levels",copy.deepcopy(levels.START))
    for c in ctx["cast"]+ctx.get("removed_cast",[]): c.setdefault("manner",""); c.setdefault("double","")
    for s in ctx["scenes"]+ctx.get("removed",[]):
        for k,v in new_scene().items(): s.setdefault(k,v)
        if s["motion"] not in MOTION_EN: s["motion"]="static"
    return ctx

def all_films():
    for p in sorted(OUTDIR.glob("*.job.json"), key=mtime, reverse=True):
        try: yield load(p.name[:12])
        except Exception as e: print("unreadable film:", p.name, repr(e)[:200])

def new_scene(sid=None, **fields):
    return {"id":sid or uuid.uuid4().hex[:6], **planner.normalize_scene({}), **fields,
            "takes":[], "take":None, "stale":False, "image":None, "own":False, "end":None, "end_own":False, "follow":None, "sketch":None, "part":"", "came":[], "recall":False, "imgmodel":"", "vidmodel":""}  # part, came: see ends.py; recall: the user marked it for "previously" of a later episode; the last two: "" is what the film says

THREADS_MAX = 40
def threads(x):
    """What the story has begun and has to finish: [{id, text, from, to, own}]. from: the scene that opens it, "" for an episode before this film; to: the scene that closes it, "" while it is open; own: in the user's words.
    A scene that was taken out stays named, so that undo finds it."""
    ids=set(); out=[]; hexa=lambda v: v if isinstance(v,str) and re.fullmatch("[0-9a-f]{6}",v) else ""
    for t in x if isinstance(x,list) else []:
        text=" ".join(str(t.get("text") or "").split())[:200]; tid=hexa(t.get("id")) or uuid.uuid4().hex[:6]
        if text and tid not in ids: ids.add(tid); out.append({"id":tid,"text":text,"from":hexa(t.get("from")),"to":hexa(t.get("to")),"own":t.get("own") is True})
    return out[:THREADS_MAX]
def still_open(ctx, t): return all(s["id"]!=t["to"] for s in ctx["scenes"])

PARTS = ("recap","opening","credits","next")  # what a scene of an episode can be beside its story, see ends.py
SOUNDS_MAX = 60
def lay_sounds(ctx, want):
    """The pieces of sound the user lays anywhere under the film, matched by id like the scenes; a new one may be "like" one there is (split, copied). Their files are never named by the UI."""
    old={x["id"]:x for x in ctx.get("removed_sounds",[])+ctx.get("sounds",[])}; out=[]; used=set()
    for x in want[:SOUNDS_MAX]:
        sid=str(x.get("id","")); s=old.get(sid) or old.get(x.get("like"))
        if not s or sid in used or not re.fullmatch("[0-9a-f]{6}",sid): continue
        def num(k,lo,hi):
            v=float(x.get(k,s.get(k)))
            if v!=v: raise ValueError("not a number")
            return round(max(lo,min(hi,v)),3)
        used.add(sid); a=num("from",0,max(0,s["sec"]-.1))
        out.append({**s,"id":sid,"at":num("at",0,36000),"from":a,"len":num("len",min(.1,s["sec"]),s["sec"]-a),"vol":int(num("vol",0,200)),"talk":bool(x.get("talk",s["talk"])),"fade":bool(x.get("fade",s["fade"]))})
        for k in ("fade_in","fade_out"):  # seconds; fade is how older films say both
            out[-1].pop(k,None)
            if x.get(k,s.get(k)) is not None: out[-1][k]=num(k,0,30)
    ctx["sounds"]=out; ctx["removed_sounds"]=[x for i,x in old.items() if i not in used]

def ramps(x):
    """Seconds in which a sound of the user's comes and goes."""
    old=min(1,x["len"]/2) if x["fade"] else 0; a,b=(old if x.get(k) is None else x[k] for k in ("fade_in","fade_out")); k=min(1,x["len"]/max(a+b,.001)); return round(a*k,3),round(b*k,3)

CAST_MAX = 40
def new_member(cid=None, **fields):
    """Someone or something the film shows more than once. sample: the voice to copy when no saved voice is chosen. manner: how their voice sounds, for the first line when there is nothing to copy.
    double: of whom they are a shadow or a ghost: the same body and voice, drawn as look says."""
    return {"id":cid or uuid.uuid4().hex[:6], "kind":"person", "name":"", "look":"", "manner":"", "double":"", **fields, "image":None, "own":False, "voice":"", "sample":None, "speed":1.0}

def twin(s, sid, ctx=None):
    """A copy of a scene with its takes. A new recording replaces the old file, so the copy has sound files of its own. ctx: the film that knows what made them."""
    s={**copy.deepcopy(s),"id":sid}; s.pop("before",None); s.pop("noises",None); s.pop("voices",None)  # its earlier versions stay with the first one
    for sound,k in [(n,k) for n in recorded(s) for k in ("wav","plain")]+[(s.get("sfx"),"wav")]:
        if sound and (f:=OUTDIR/(sound.get(k) or "?")).is_file():
            sound[k]=shutil.copy(f,f.with_name(f"{f.name[:12]}_{sid}_{uuid.uuid4().hex[:6]}_{k}{f.suffix}")).name
            if ctx and credit(ctx,f.name): keep_credit(ctx,sound[k],credit(ctx,f.name))
    return s

# what made each file of the film: ctx["credits"] = {its name without the film's id and its ending: the entries, see made.py}, and "writer" for the words
def credit_key(ctx, name): return Path(name).stem.removeprefix(ctx["fid"]+"_")
def credit(ctx, name):
    """The entries for a file of the film; None: it was made before they were kept."""
    return ctx.get("credits",{}).get(credit_key(ctx,name))
def keep_credit(ctx, name, entries): ctx.setdefault("credits",{})[credit_key(ctx,name)]=entries
def drawn_by(ctx, s, name):
    """What made the picture that a scene has."""
    return credit(ctx,name) or [made.own("pictures") if s["own"] and name==s["image"] else made.lost("pictures")]
def taken_by(ctx, s, t):
    """What made what this take shows."""
    if t.get("photo"): return drawn_by(ctx,s,t["photo"])
    if original(t): return credit(ctx,(t.get("better") or {}).get("of",t)["source"]) or [(made.lost if t.get("changed") else made.own)("video")]
    return credit(ctx,t["clip"]) or [made.lost("video"),*(drawn_by(ctx,s,t["image"]) if t.get("image") else [])]
def uses(ctx):
    """[(entry, number of the scene or 0)] of all that is seen and heard in the film as it is now, and the writer."""
    st=ctx["settings"]; out=[]; put=lambda entries,n=0: out.extend((e,n) for e in entries); put(credit(ctx,"writer") or [made.lost("writer")]); have=recordings(ctx) if st["sfx"] else [None]*len(ctx["scenes"])
    for n,(s,x) in enumerate(zip(ctx["scenes"],have),1):
        if t:=take(ctx,s):
            put(taken_by(ctx,s,t),n)
            if (f:=large(ctx,t)).is_file() and redraws(ctx,t): put(credit(ctx,f.name) or [made.lost("video")],n)
        if st["narrate"] and (r:=recording(s)): put(credit(ctx,r["wav"]) or [made.own("voice")],n)
        elif st["narrate"] and turns(s):
            for r in lines_of(s.get("narr")): put(credit(ctx,r["wav"]) or [made.lost("voice")],n)
        if x and (speech(t,s) or not clip_sound(t,s)): put(credit(ctx,x[0]["wav"]) or [made.lost("effects")],n)
        if st["sfx"] and (a:=air(ctx,s)): put(credit(ctx,a["wav"]) or [made.lost("effects")],n)
    if st["music"] and (m:=ctx.get("score")): put(credit(ctx,m["wav"]) or ([made.own("music")] if ctx.get("song") else [])+([] if ctx.get("song") and not st["remix"] else [made.lost("music")]))
    for x in ctx.get("sounds",[]): put(credit(ctx,x["wav"]) or [made.own("voice" if x["talk"] else "effects")])
    return out
def made_with(ctx):
    """What made the film, for people: of the finished file, as it was when that was mixed; else of what there is by now."""
    return ctx["credited"] if ctx.get("credited") and (OUTDIR/(ctx.get("file") or "?")).is_file() else made.rows(uses(ctx))

def create(synopsis, mode, cta, settings, plan):
    ctx={"fid":uuid.uuid4().hex[:12],"title":plan.get("title") or called(synopsis) or "Untitled","synopsis":synopsis,"mode":mode,"cta":cta,
         "style":plan.get("style",""),"settings":dict(DEFAULTS),"levels":copy.deepcopy(levels.START),"cast":[new_member(**c) for c in plan.get("cast",[])],"tunes":[],"scenes":[new_scene(**s) for s in plan["scenes"]]}
    card={"card":True,"card_text":cta} if mode=="ad" and cta.strip() else {}  # an ad ends on what to do
    return edit(ctx, {"settings":{**(EDIT if mode=="edit" else {**card,"finish":finish.picked(plan.get("finish"),ctx["style"])}),"manner":plan.get("manner",""),**settings}})

# how the moves were written in the prompts of films from before film projects, to read them back
OLD_MOTION = {
    "dolly in":"the camera slowly dollies in toward the subject", "dolly out":"the camera slowly pulls back revealing the wider scene",
    "slow zoom":"slow subtle cinematic zoom in", "zoom out":"slow zoom out from the subject", "crash zoom":"sudden fast crash zoom onto the subject",
    "pan left":"the camera pans to the left", "pan right":"the camera pans to the right", "whip pan":"very fast whip pan with motion blur",
    "tilt up":"the camera tilts upward", "tilt down":"the camera tilts downward",
    "truck left":"the camera slides sideways to the left, parallax in the background", "truck right":"the camera slides sideways to the right, parallax in the background",
    "crane up":"the camera cranes upward in a rising reveal", "crane down":"the camera cranes down toward the ground",
    "orbit":"the camera smoothly orbits around the subject", "bullet time":"dramatic bullet-time rotation around the frozen subject",
    "tracking":"tracking shot, the camera follows the moving subject", "leading":"the camera moves backward in front of the subject as it comes toward us",
    "fpv":"fast first-person drone flight through the scene", "aerial":"aerial drone shot gliding high above the place",
    "handheld":"handheld camera, subtle natural shake", "rack focus":"rack focus, the sharpness shifts from the foreground to the background"}
def migrate(old):
    """Manifests from before film projects: keep the film, and bring back takes that only existed as files."""
    fid=old["fid"]; styles=[]; scenes=[]
    fmt=next((k for k,v in FORMATS.items() if v==(old["w"],old["h"])),"Custom")
    for i,s in enumerate(old["scenes"]):
        head,_,tail=s["prompt"].partition(s["visual"]); styles.append(head.strip(" ,"))
        sc=new_scene(visual=s["visual"], seconds=int(s.get("planned_sec") or 5), narration=s.get("narration",""), continues=i>0,
                     motion=next((k for k,v in OLD_MOTION.items() if v==tail.strip(" ,")),"static"))
        files=sorted(OUTDIR.glob(f"{fid}_scene{i}.mp4"))+sorted(OUTDIR.glob(f"{fid}_scene{i}[a-z]*.mp4"), key=lambda p:p.stat().st_mtime)
        for f in files:
            try: sec=P.ff_dur(f); th=P.frame_at(f, sec/2, f.with_suffix(".jpg"))
            except RuntimeError as e: print("migrate:", e); continue
            if s.get("clip") and f.name==Path(s["clip"]).name:
                sc["take"]=len(sc["takes"]); q=(old.get("qc") or [])[i:i+1]
            else: q=[]
            sc["takes"].append({"clip":f.name,"thumb":th.name,"image":None,"follows":None,"size":[old["w"],old["h"]],"sec":sec,
                "qc":{k:q[0].get(k) for k in ("match","depicts","issues")} if q and q[0].get("match") is not None else None})
        wav=s.get("narr_wav")
        if wav and (OUTDIR/Path(wav).name).is_file():
            sc["narr"]={"key":[s["narration"],old.get("lang","en"),""],"wav":Path(wav).name,"sec":P.ff_dur(OUTDIR/Path(wav).name)}
        scenes.append(sc)
    for a,b in zip(scenes,scenes[1:]):  # the old renderer always chained; do not report those seams as broken
        if a["take"] is not None and b["take"] is not None: b["takes"][b["take"]]["follows"]=a["takes"][a["take"]]["clip"]
    keep={k:old[k] for k in ("music","sfx","upscale","narrate","lang","qc_check","autofix","qc_threshold","qc_retries") if k in old}
    ctx={"fid":fid,"title":called(old["synopsis"]),"synopsis":old["synopsis"],"mode":"film","cta":"","style":styles[0] if styles else "",
         "settings":{**DEFAULTS,"fmt":fmt,"cw":old["w"],"ch":old["h"],"imgmodel":old.get("mdl","auto"),"musicstyle":old.get("music_prompt",""),**keep,"fps":32,"match":False,"match_tone":False,"finish":"none"},"cast":[],"scenes":scenes}
    f=OUTDIR/f"{fid}.mp4"
    if f.is_file():
        ctx["file"]=f.name  # a scene redone after the last mix never reached the film: then it is out of date
        newest=max(((OUTDIR/s["takes"][s["take"]]["clip"]).stat().st_mtime for s in scenes if s["take"] is not None), default=0)
        ctx["built"]=signature(ctx) if newest<=f.stat().st_mtime else None
    return ctx

DRAWN = ("visual","shot","angle","lens","light","blocking","cast","wears","stage","stage_end","aim","sketch")  # what a scene's picture is made from
STILL = re.compile("style|turn|shot|angle|visual|where|look_.*|light|lens")  # the parts of the words that a picture is drawn from, see prompt()
MOVED = ("motion","seconds","ending","photo","fit","moments")                     # what its movement is made from, besides the picture
def outdate(s, picture=True):
    """What the scene shows was changed: its take is out of date, and so is its picture unless it is the user's own."""
    s["stale"]=s["stale"] or bool(s["takes"]) and not own_take(s)
    if picture and not s["own"]: s["image"]=None
    s.pop("before",None)
def told(ctx, s): return [levels.style(ctx,s),frame_size(ctx),*(s[k] for k in DRAWN+MOVED),motion.action(s),(s.get("follow") or {}).get("clip"),s["end_own"] and s["end"]]+[[s["imgmodel"],s["vidmodel"]]]*bool(s["imgmodel"] or s["vidmodel"])+[s.get("reworded")]*bool(s.get("reworded"))+[levels.going(s)]*bool(levels.going(s))+[s.get("marked")]*bool(s.get("marked"))+[placing(s)]*bool(s["photo"] and placing(s))
def opened(s): return (s["turn"]["style"],s["turn"]["from"],s["turn"]["first"]) if s["turn"] and s["turn"]["from"] else None  # what the turn into another style does to its first picture
def lay_by(ctx, what, name, value):
    """The user takes something of their own out of the film. The file stays, and undo asks for it by this name (a song: its title, else its file)."""
    ctx.setdefault("laid_by",{})[f"{what}:{name}"]=value
def put_back(ctx, what, name):
    """What was taken out under this name, or None when there is no such thing or its file is gone."""
    x=ctx.get("laid_by",{}).get(f"{what}:{name}") if isinstance(name,str) else None; f=x.get("clip") or x.get("image") or x.get("wav") if isinstance(x,dict) else x
    return x if f and (OUTDIR/f).is_file() else None
def taken_back(s, was, words, new):
    """Remembers what a scene had before its words, the look or the format changed, and gives it back when they return (undo): the take fits again. Anything else that happened to the scene ends that."""
    had=lambda x,*more: {k:x[k] for k in ("stale","image","end",*more)}; now=lambda x: had(x,"take","own")
    if words==new or s["take"]!=was["take"] or s["own"]!=was["own"]: return
    b=was.get("before"); b=b if b and b["now"]==now(was) else {"words":words,"had":had(was)}
    if b["words"]==new: s.update(b["had"]); s.pop("before",None)
    else: s["before"]={**b,"now":now(s)}

def edit(ctx, e):
    """Apply an edit from the UI. Scenes and cast come as full lists, matched by id: that covers edit, add, remove and reorder. A new scene may be "like" one there is: a copy of it.
    Nothing is written or deleted here, so an edit can still be refused. Other versions of what is said (`spoken`) need a file: see chosen_voices()."""
    st=ctx["settings"]; size=frame_size(ctx); styles={s["id"]:levels.style(ctx,s) for s in ctx.get("removed",[])+ctx["scenes"]}; before={s["id"]:(dict(s),told(ctx,s)) for s in ctx.get("removed",[])+ctx["scenes"]}; order=[s["id"] for s in ctx["scenes"]]
    for k in ("title","style","synopsis"):
        if k in e: ctx[k]=str(e[k]).strip()[:60000 if k=="synopsis" else 4000] or ("Untitled" if k=="title" else "")  # a finished script (screenplay.LETTERS_MAX) and what the library says about its people
    if "levels" in e: ctx["levels"]=levels.checked(e["levels"])
    if "error" in e and not e["error"]: ctx["error"]=None; ctx.pop("began",None)  # read, and closed
    for k,v in (e.get("settings") or {}).items():
        if k in DEFAULTS: st[k]=type(DEFAULTS[k])(v)
    if st["fps"] not in FPS or st["key"] not in ("",*KEYS) or st["beat"] not in ("2","3","4","6"): raise ValueError("unknown choice")
    if st["voice_effect"] not in VOICE_EFFECTS: st["voice_effect"]=""
    if st["finish"] not in finish.LOOKS: st["finish"]="none"
    if st["reader"]!="steady": st["reader"]=""  # who reads the narrator: VoxCPM2, or ZONOS3-Mini for who picks it
    st["manner"]=" ".join(st["manner"].split())[:120]
    titles.bound(st)
    for k,lo,hi in (("vol_voice",0,200),("vol_music",0,200),("vol_sfx",0,200),("speed",0.5,1.5),("match_by",0,100)): st[k]=max(lo,min(hi,st[k]))
    st["tempo"]=st["tempo"] and max(40,min(220,st["tempo"])); st["lyrics"]=st["lyrics"][:4000]; st["musicbrief"]=st["musicbrief"].strip()[:1000]
    if "tune" in e: ctx["score"]={**next(t for t in ctx["tunes"] if t["wav"]==e["tune"]),"tags":music_key(ctx)}
    fresh=set()  # cast members that look different now
    if "cast" in e:
        old={c["id"]:c for c in ctx.get("removed_cast",[])+ctx["cast"]}; cast=[]
        for x in e["cast"][:CAST_MAX]:
            cid=str(x.get("id","")); cid=cid if re.fullmatch("[0-9a-f]{6}",cid) and all(c["id"]!=cid for c in cast) else uuid.uuid4().hex[:6]
            c=old.pop(cid,None) or new_member(cid); was=(c["kind"],c["look"],c["own"],c["double"])
            c.update(kind=x["kind"] if x.get("kind") in planner.KINDS else "person", name=str(x.get("name") or "").strip()[:60], look=str(x.get("look") or "").strip()[:1000],
                     manner=" ".join(str(x.get("manner",c.get("manner")) or "").split())[:120], voice=str(x.get("voice") or ""), double=str(x.get("double",c["double"]) or ""), speed=max(0.5,min(1.5,float(x.get("speed") or 1))))
            if x.get("own") is False and c["own"]: lay_by(ctx,"cast",c["image"],c["image"]); c["own"]=False
            elif not c["own"] and (p:=put_back(ctx,"cast",x.get("own"))): c.update(own=True,image=p)
            if x.get("sample") is False and c["sample"]: lay_by(ctx,"sample",c["sample"]["wav"],c["sample"]); c["sample"]=None
            elif not c["sample"] and (p:=put_back(ctx,"sample",x.get("sample"))): c["sample"]=p
            if was!=(c["kind"],c["look"],c["own"],c["double"]):
                fresh.add(cid)
                if not c["own"]: c["image"]=None
            if "marks" in x: c["marks"]=marks.checked(x["marks"])
            cast.append(c)
        people={c["id"]:c for c in cast if c["kind"]=="person"}; doubles={i for i,c in people.items() if c["double"] in people}
        for c in cast:
            if c["id"] not in doubles or c["double"]==c["id"] or c["double"] in doubles: c["double"]=""  # of nobody here, or a double of a double
            elif c["double"] in fresh and not c["own"]: c["image"]=None; fresh.add(c["id"])
        ctx["cast"]=cast; ctx["removed_cast"]=list(old.values())
    if "sounds" in e: lay_sounds(ctx,e["sounds"])
    if "threads" in e: ctx["threads"]=threads(e["threads"])
    known={c["id"] for c in ctx["cast"]}
    st["remix"]=max(0.0,min(0.9,st.get("remix",0.0))); st["lora_weight"]=max(0.1,min(1.5,st.get("lora_weight",0.8)))
    for k,name in (("song","name"),("logo","image")):
        if e.get(k) is False and ctx.get(k): p=ctx.pop(k); lay_by(ctx,k,p[name],p)
        elif not ctx.get(k) and (p:=put_back(ctx,k,e.get(k))): ctx[k]=p
    if e.get("narrator") is False: narrate(ctx,None)
    elif (n:=next((n for n in ctx.get("narrators",[]) if n["wav"]==e.get("narrator")),None)): narrate(ctx,n)
    st["qc_threshold"]=max(0,min(100,st["qc_threshold"])); st["qc_retries"]=max(1,min(QC_MAX_RETRIES,st["qc_retries"]))
    if "scenes" in e:
        old={s["id"]:s for s in ctx.get("removed",[])+ctx["scenes"]}; every=dict(old); used=set(); scenes=[]
        for x in e["scenes"]:
            sid=str(x.get("id","")); sid=sid if re.fullmatch("[0-9a-f]{6}",sid) and sid not in used else uuid.uuid4().hex[:6]
            used.add(sid); s=old.pop(sid,None) or (twin(every[x["like"]],sid,ctx) if x.get("like") in every else new_scene(sid))
            if sid not in styles and x.get("like") in styles: styles[sid]=styles[x["like"]]
            was={"wears":{},"reworded":{},"off":[],"unmarked":[],"tension":0,"tension_own":False,"style":"","turn":{},"placed":{},"crops":{},**s}; s.update(planner.normalize_scene({**x,**{k:x.get(k,was[k]) for k in ("wears","reworded","off","unmarked","tension","tension_own","level","style","turn","placed","crops")}})); s["cast"]=[c for c in s["cast"] if c in known]
            for p in s["stage"]+s["stage_end"]:  # who stands on the stage is in the scene
                if p["who"] in known and p["who"] not in s["cast"]: s["cast"].append(p["who"])
            s["wears"]=fitting(ctx,s)
            if any(was[k]!=s[k] for k in DRAWN) or begins(was)!=begins(s): outdate(s)
            motion.changed(was,s,x.get("fits") is True)
            anew=[k for k in {*was["reworded"],*s["reworded"]} if (was["reworded"].get(k) or {}).get("text")!=(s["reworded"].get(k) or {}).get("text")]
            if anew: outdate(s,picture=any(STILL.fullmatch(k) for k in anew))
            if "ending" in anew and not s["end_own"]: s["end"]=None
            if any(was[k]!=s[k] for k in MOVED) or motion.action(was)!=motion.action(s) or s["photo"] and placing(was)!=placing(s): outdate(s,picture=False)
            for k in ("imgmodel","vidmodel"):
                if k in x: s[k]=str(x[k] or "")[:300]
            if was["imgmodel"]!=s["imgmodel"] and not s["own"] and not (scenes and s["continues"]): outdate(s)  # the first one goes on from nothing, whatever it says
            if was["vidmodel"]!=s["vidmodel"] and not s["photo"]: outdate(s,picture=False)
            if x.get("follow") is False and s.get("follow"): lay_by(ctx,"follow",s["follow"]["clip"],s["follow"]); s["follow"]=None; outdate(s,picture=False)
            elif not s.get("follow") and (p:=put_back(ctx,"follow",x.get("follow"))): s["follow"]=p; outdate(s,picture=False)
            if x.get("sketch") is False and s["sketch"]: lay_by(ctx,"sketch",s["sketch"]["image"],s["sketch"]); s["sketch"]=None; outdate(s)
            elif not s["sketch"] and (p:=put_back(ctx,"sketch",x.get("sketch"))): s["sketch"]=p; outdate(s)
            if x.get("end_own") is False and s["end_own"]: lay_by(ctx,"end",s["end"],s["end"]); s.update(end_own=False,end=None); outdate(s,picture=False)
            elif not s["end_own"] and (p:=put_back(ctx,"end",x.get("end_own"))): s.update(end_own=True,end=p); outdate(s,picture=False)
            if levels.going(was)!=levels.going(s): outdate(s,picture=opened(was)!=opened(s))
            if any(was[k]!=s[k] for k in ("ending","stage_end","turn")) and not s["end_own"]: s["end"]=None
            if was["motion"]!=s["motion"] and not ends_told(s): s["end"]=None  # it was drawn for the other move
            t=x.get("take")
            if t!=s["take"] and isinstance(t,int) and 0<=t<len(s["takes"]):
                s["take"]=t; s["stale"]=False
                now=s["takes"][t]
                if not s["own"] or now.get("source"): s["image"]=now["image"]
                elif now.get("photo"): s["image"]=now["photo"]
                if now.get("photo"): s["placed"]={**s["placed"],now["photo"]:planner.lying(now)}
                if s["own"] and original(now): s["photo"]=bool(now.get("photo"))  # one file of the user's in the place of another: the page says it too
                end_with_take(s)
            if x.get("keep"):
                s["stale"]=False
                if s["take"] is not None: s["takes"][s["take"]]["kept"]=wanted(ctx,s)
            if x.get("filmed") and (q:=(take(ctx,s) or {}).get("qc") or {}).get("way"):  # the camera's way in this take is what the user wants: the storyboard says it from now on
                s["motion"],own_words=moved.named(q["way"]); s["reworded"]={k:v for k,v in s["reworded"].items() if k!="camera"}|({"camera":{"text":own_words,"of":MOTION_EN[s["motion"]]}} if own_words else {})
                q["match"]=q["picture"]; s["stale"]=False; take(ctx,s)["kept"]=wanted(ctx,s)
                if q["picture"] is None: take(ctx,s)["qc"]=None  # only the camera was measured, nobody looked at the picture: that is still to be done
            if x.get("fine") and s["take"] is not None: s["takes"][s["take"]]["fine"]=True  # it may look different here, see same()
            if x.get("own") is False and s["own"]: lay_by(ctx,"picture",s["image"],s["image"]); s["own"]=False; s["image"]=None
            elif not s["own"] and (p:=put_back(ctx,"picture",x.get("own"))): s.update(own=True,image=p)
            if x.get("recording") is False and recording(s): n=s.pop("narr"); lay_by(ctx,"recording",n["wav"],n)
            elif not recording(s) and (p:=put_back(ctx,"recording",x.get("recording"))): s["narr"]=p
            for k in ("mute","speech","recall"):
                if k in x: s[k]=bool(x[k])
            if "closer" in x: s["closer"]=max(0,min(50,int(x["closer"] or 0)))
            for t,ends in zip(s["takes"],x.get("trims") or []): trim(t,ends)
            scenes.append(s)
        ctx["scenes"]=scenes; ctx["removed"]=list(old.values())  # kept, so undo brings a scene back with its takes
    for s in marks.settle(ctx,order): outdate(s)
    chosen={s["id"]:x["noise"] for s,x in zip(ctx["scenes"],e.get("scenes") or []) if isinstance(x.get("noise"),str)}
    for s in ctx["scenes"]:
        here=[c for c in s["cast"] if c in known]
        if not levels.of(ctx,s): s["level"]=""
        if styles.get(s["id"])!=levels.style(ctx,s) or here!=s["cast"] or fresh&set(here): s["cast"]=here; outdate(s)
        for x in (s,*s["replies"]):
            if x["speaker"] not in known: x["speaker"]=""
        for p in s["stage"]+s["stage_end"]:
            if p["who"] not in known: p["who"]=""
        if size!=frame_size(ctx) and not s["own"]: s["image"]=None
        if wav:=chosen.get(s["id"]): choose_noise(s,wav)
        if s["id"] in before and not fresh&set(here): taken_back(s,*before[s["id"]],told(ctx,s))
    return ctx

UNDONE = ("style","levels","settings","cast","removed_cast","scenes","removed","sounds","removed_sounds","song","logo","narrator","narrators","brand","score","laid_by","heard","threads")
def snapshot(ctx): return json.dumps({k:ctx[k] for k in UNDONE if k in ctx})
def mark(ctx):
    """Different as soon as something is different that an edit can change. An edit says with it which film it started from."""
    return hashlib.sha1(json.dumps([ctx.get(k) for k in ("title","synopsis",*UNDONE)],ensure_ascii=False,sort_keys=True).encode("utf-8","replace")).hexdigest()[:12]
def go_back(ctx, was):
    """The film as it was at this snapshot, for changes that the server makes (a file, a brand, a new take). What was made since then and does not stand against it stays: nobody renders twice because of undo."""
    x=json.loads(was); now={s["id"]:s for s in ctx.get("removed",[])+ctx["scenes"]}; people={c["id"]:c for c in ctx["cast"]}
    for s in x["scenes"]+x.get("removed",[]):
        if not (n:=now.get(s["id"])): continue
        have={t["clip"] for t in s["takes"]}; more=[t for t in n["takes"] if t["clip"] not in have and not t.get("source")]; s["takes"]+=more
        if s["take"] is None and s["own"]==n["own"] and not own_take(n):
            s.update(image=s["image"] or n["image"],end=s["end"] or n["end"])
            if n["take"] is not None: s.update(take=[t["clip"] for t in s["takes"]].index(n["takes"][n["take"]]["clip"]),stale=n["stale"])
        if n.get("voices"): s["voices"]=n["voices"]
        for k in ("narr","sfx"):  # a new recording replaces the old file
            if n.get(k) and not (n[k].get("own") or (s.get(k) or {}).get("own")) and not (k=="sfx" and any(x["wav"]==(s.get(k) or {}).get("wav") for x in noises(n))) and not (k=="narr" and still_there(ctx,s,n)): s[k]=n[k]  # a version that is still kept can come back
        if n.get("noises"): s["noises"]=n["noises"]
    for c in x["cast"]:
        n=people.get(c["id"])
        if n and not c["image"] and not n["own"] and n["look"]==c["look"]: c["image"]=n["image"]
        if n and (k:=n.get("kept")) and n.get("base")==k["pic"] and c.get("saved") in (None,n["saved"]): c.update(saved=n["saved"],base=n["base"],kept=k)  # the library still has what the film put there (keeper.py)
    x["score"]=x.get("score") or ctx.get("score")
    for k in UNDONE: ctx.pop(k,None)
    ctx.update(x); complete(ctx)  # it may be from before an update

def narrate(ctx, voice):
    """The narrator speaks like this sample, or with None like nobody in particular. Earlier ones are remembered, so undo finds them."""
    ctx["narrators"]=list({n["wav"]:n for n in (*ctx.get("narrators",[]),ctx.get("narrator"),voice) if n}.values()); ctx["narrator"]=voice

# ---------------- what is current, what is missing ----------------
def frame_size(ctx): st=ctx["settings"]; return list(P.resolve_fmt(st["fmt"],st["cw"],st["ch"]))
def take(ctx, s):
    """The take that is in the film, or None when the scene still has to be rendered (in this format)."""
    t=s["takes"][s["take"]] if s["take"] is not None else None
    return t if t and t["size"]==frame_size(ctx) and (OUTDIR/t["clip"]).is_file() else None
def clip_of(ctx, s):
    """What a scene shows and how long it lasts: its take, and a video of the user's own also in the format it had before. That one is fitted when the film is finished (see render); until then it is as long, cut and heard as ever."""
    return take(ctx,s) or (t if own_take(s) and (OUTDIR/(t:=s["takes"][s["take"]])["clip"]).is_file() else None)
def trim(t, ends):
    """Leave out seconds at the start and at the end of a take, in whole frames; None: show all of it. The clip itself stays as it is."""
    a,b=map(float,ends or (0,0)); fps=t.get("fps",32); t.pop("trim",None)
    if a!=a or b!=b: raise ValueError("not a number")
    most=max(0,int((t["sec"]-KEEP)*fps)); a=min(most,round(max(0,min(a,t["sec"]))*fps)); b=min(most-a,round(max(0,min(b,t["sec"]))*fps))
    if a or b: t["trim"]=[round(a/fps,4),round(b/fps,4)]
def ends(t): return t.get("trim") or [0,0]
def even_time(t):
    """A take in which time changes, as it was before (see repace), with what is trimmed off in its own seconds; any other take, or None, as it is. What joins one scene to the next goes by this one: the pictures at its ends are the same."""
    if not t or not t.get("pace"): return t
    p=t["plain"]; out={k:v for k,v in t.items() if k not in ("pace","plain","sync","effects","trim","length")}|{k:v for k,v in p.items() if k!="ends"}; a,b=now=ends(t)
    if now==p.get("ends",[None])[0]: a,b=p["ends"][1]  # nothing was trimmed since: to the frame what it was
    else: a,b=a and pace.back(t["pace"],p["sec"],a),b and p["sec"]-pace.back(t["pace"],p["sec"],t["sec"]-b)
    trim(out,(a,b)); return out
called=planner.called
def length(t): return t["sec"]-sum(ends(t))
def shown_whole(ctx, want, shape):
    """Whether a photo or video of the user's own is seen whole, before a blurred copy of itself. want: fill, whole or "": whole in the Edit room, when more than a third would be cut away. shape: width / height."""
    w,h=frame_size(ctx); return want=="whole" if want else bool(ctx["mode"]=="edit" and shape and max(shape*h/w,w/h/shape)>1.5)
def whole(ctx, s):
    if own_take(s): t=s["takes"][s["take"]]; return shown_whole(ctx,t.get("fit"),lies(t.get("shape"),t))
    return shown_whole(ctx,s["fit"],lies((s.get("shape") or {}).get(s["image"]),placing(s)))
LAID = ("turn","mirror","aim")  # how a photo or video of the user's own lies in the frame, see planner.lying. A take of it has them too
def placing(s):
    """How the photo of a scene lies in the frame."""
    return s.get("placed",{}).get(s["image"],{})
def lies(shape, t): return 1/shape if shape and t.get("turn",0)%2 else shape
def as_laid(t): return {"at":t.get("aim",(.5,.5)),"turn":t.get("turn",0),"mirror":t.get("mirror",False)}
def by_user(t):
    """How the user wants a video of their own in the frame. "upright" (improve.py) fills it with the faces in view for as long as it is switched on, and keeps this meanwhile."""
    b=t.get("better") or {}; kept="fit" in b; aim=(b if kept else t).get("aim")
    return {"fit":b["fit"][0] if kept else t.get("fit",""),**{k:t[k] for k in ("turn","mirror") if k in t},**({"aim":aim} if aim else {})}
def made_of(t):
    """What the clip of a video of the user's own depends on: two takes with the same can stand for each other."""
    return [t.get("source"),t.get("better"),t.get("speed",1),t.get("fit",""),t["size"],t.get("fps",32),t.get("pace"),t.get("sync"),*(t.get(k) for k in LAID)]
def written(ctx):
    """The words on each scene's picture, as titles.py takes them."""
    return [[s["text"],s["text_at"],s["text_size"]] for s in ctx["scenes"]]
def lettered(ctx):
    """The settings as titles.py takes them: the opening title waits until "previously" is over."""
    at=0; long=spans(ctx)
    for s in ctx["scenes"]:
        if s.get("part")!="recap": break
        at=long[s["id"]][1]
    return {**ctx["settings"],"title_from":at}
def own_take(s):
    """The scene shows the user's own video: a description or look does not change it, and it is never redone by itself."""
    return s["take"] is not None and bool(s["takes"][s["take"]].get("source"))
def recording(s):
    """The user's own narration recording of this scene, or None."""
    n=s.get("narr"); return n if n and n.get("own") and (OUTDIR/n["wav"]).is_file() else None
def turns(s):
    """What is said in a scene, in its order: each line as a scene that has only this one. Several when people answer each other."""
    return [x for x in ({**s,**r,"replies":[]} for r in ({},*(s.get("replies") or []))) if x["narration"]]
def recorded(s):
    """The scene's recording and, when several lines are in it, the recording of each."""
    n=s.get("narr"); return [n,*n.get("parts",[])] if n else []
def uttered(s):
    """[(second in the scene's recording, seconds, words)] of what is said, for the captions."""
    n=s["narr"]; return [(p["at"],p["sec"],p["key"][0]) for p in n.get("parts",[])] or [(0,n["sec"]," ".join(x["narration"] for x in turns(s)))]
def clip_sound(t, s): return t.get("sound") if t and not s.get("mute") else None
def speech(t, s):
    """The sound of the user's video when somebody speaks in it: it is mixed like narration, so the music goes down."""
    return clip_sound(t,s) if s.get("speech") else None
def seen_from(ctx, s, t):
    """Who made the pictures of a take: a set of "ai" (a model) and "own" (the user). An upload that says by its own mark that AI made it counts as that."""
    if t.get("changed"): return {"ai",*t.get("of",("own",))}  # see alter(); before 2026-12-27 it did not say of whose
    if t.get("source"): return origin.who(OUTDIR/t["source"])|({"ai"} if redraws(ctx,t) else set())
    own=origin.who(OUTDIR/t["image"]) if t.get("image") and t.get("mine",s["own"]) else set()
    return own if own and t.get("photo") and (t.get("small") or not t.get("said")) else own|{"ai"}
def origins(ctx):
    """The same for everything that is in the film: {id of a scene, "voice", "music", "effects": the set}. What the user only wrote, chose or set is not counted, and neither is the logo."""
    st=ctx["settings"]; out={}; put=lambda k,who: out.setdefault(k,set()).update(who)
    for s in ctx["scenes"]:
        if not (t:=take(ctx,s)): continue
        put(s["id"],seen_from(ctx,s,t))
        if clip_sound(t,s): put("voice" if speech(t,s) else "effects",set(t.get("of",("own",))) if t.get("changed") else origin.who(OUTDIR/t["source"]) if t.get("source") else {"ai"})
        if st["narrate"] and s.get("narr"): put("voice",origin.who(OUTDIR/s["narr"]["wav"]) if recording(s) else {"ai"})
        if x:=air(ctx,s): put("effects",origin.who(OUTDIR/x["wav"]))
    if st["music"]: song=ctx.get("song"); put("music",(origin.who(OUTDIR/song["wav"]) if song else set())|({"ai"} if not song or st.get("remix") else set()))
    if st["sfx"] and any(recordings(ctx)): put("effects",{"ai"})
    for x in ctx.get("sounds",[]): put("voice" if x["talk"] else "effects",origin.who(OUTDIR/x["wav"]))
    return out
PEOPLE=re.compile(r"\b(?:man|woman|men|women|person|people|boys?|girls?|child|children|crowd|faces?|adam|kadın|çocuk|insan)",re.I)
def holds(ctx):
    """What the places where films are put online ask about: "people" who look real and were made by a model, a "voice" copied from a recording. From the storyboard, so it is only a hint."""
    st=ctx["settings"]
    shown=any(finish.suits(levels.style(ctx,s))!="none" and (people(ctx,s) or PEOPLE.search(s["visual"])) and not s["photo"] and not (own_take(s) and not s["takes"][s["take"]].get("changed")) for s in ctx["scenes"])
    said=[s for s in ctx["scenes"] if st["narrate"] and s["narration"] and not recording(s)]
    copied=any(bool(voiced(s,says(ctx,s))) or (c:=says(ctx,s)) and (c["voice"].startswith("lib:") or (c["sample"] or {}).get("wav") and not c["sample"].get("air")) or not c and (st["voice"].startswith("lib:") or ctx.get("narrator")) for s in said)
    return ["people"]*bool(shown)+["voice"]*bool(copied)
def marked(ctx, *parts):
    """What a file made of the film, or of these parts of it, says about itself, as origin.put takes it."""
    all_=origins(ctx); return origin.source(set().union(*(all_.get(k,()) for k in parts or all_))), ctx.get("models",[])
def heard(s): return s["sound"] or s["visual"]
AIR = .5  # how loud the sound of a place is beside the effects
def air(ctx, s):
    """The sound of the place that this scene shows, or None. A video that brings its own sound has that of its place in it."""
    if clip_sound(clip_of(ctx,s),s): return None
    return next((x for i in s["cast"] for c in ctx["cast"] if c["id"]==i and c["kind"]=="place" and (x:=c["sample"] or {}).get("air") and (OUTDIR/x["wav"]).is_file()),None)
def sounds(ctx, s):
    """Does the scene need sound effects? Not when the user's video brings its own sound, or when nobody says what is heard. Where the place has a sound, none are guessed from the picture."""
    return bool(s["sound"] if air(ctx,s) else heard(s)) and not clip_sound(clip_of(ctx,s),s)
def effect(ctx, s):
    """The sound effects made for this scene, if they still fit: made from the same words, and long enough."""
    x=s.get("sfx") or {}; x={**x,**{k:y[k] for y in (clip_of(ctx,s) or {}).get("effects",[]) if y["of"]==x.get("wav") for k in ("wav","sec")}}  # in a scene where time changes, the version that was made for it
    return x if x.get("of")==heard(s) and x["sec"]>=(clip_of(ctx,s) or {"sec":s["seconds"]})["sec"] and (OUTDIR/x["wav"]).is_file() else None
VERSIONS = 8  # of one sound that are kept, with the one in the film
def noises(s):
    """Every version of the scene's sound effects, the oldest first; one of them is in the film (s["sfx"])."""
    return s.get("noises") or ([s["sfx"]] if s.get("sfx") else [])
def choose_noise(s, wav):
    """Another version of the scene's effects goes into the film. A name that is not one of them, or was made from other words, changes nothing."""
    s["sfx"]=next((x for x in noises(s) if x["wav"]==wav and x.get("of")==heard(s) and (OUTDIR/wav).is_file()),s.get("sfx"))
def long_enough(ctx, have):
    """{number of a scene: the versions of its effects that last as long as they are heard}. have: recordings()"""
    need={}; long=[b-a for a,b in spans(ctx).values()]
    for i,x in enumerate(have):
        if x: need[x[2]]=max(need.get(x[2],0),x[1]+long[i],(clip_of(ctx,ctx["scenes"][x[2]]) or {"sec":0})["sec"])
    fits=lambda s,sec: [{"wav":x["wav"],"sec":x["sec"]} for x in noises(s) if x.get("of")==heard(s) and x["sec"]>=sec and (OUTDIR/x["wav"]).is_file()]
    return {n:fits(ctx["scenes"][n],sec) for n,sec in need.items()}
JUMP = .02    # seconds: how long one recording crosses over to a later place of itself
SOFT = .04    # seconds: how a sound comes and goes at a cut, so that it does not click
CROSS = .8    # seconds in which the effects of a scene that goes on take the place of those before it
LONGEST = 60  # seconds: no more scenes share one recording
def goes_on(ctx, i):
    """The place is the same as in the scene before, so its sound goes on: the shot continues, or both are parts of one clip that was split."""
    s=ctx["scenes"][i]; t=clip_of(ctx,s); p=clip_of(ctx,ctx["scenes"][i-1]) if i else None
    return bool(i and (s["continues"] and not own_take(s) or p and t and p["clip"]==t["clip"] and abs(p["sec"]-ends(p)[1]-ends(t)[0])<SOFT))
def shares_sound(ctx, i):
    """Scene i goes on, and the same is heard in it as in the one before: one recording is enough for both."""
    a,s=ctx["scenes"][i-1],ctx["scenes"][i]; return goes_on(ctx,i) and heard(a)==heard(s) and sounds(ctx,a) and sounds(ctx,s)
def recordings(ctx):
    """The sound effects of each scene: (the recording, the second of it at which the scene begins, the number of the scene it was made for), or None when it has to be made."""
    out=[]; long=[b-a for a,b in spans(ctx).values()]
    for i,s in enumerate(ctx["scenes"]):
        x,at,n=out[-1] if i and out[-1] and shares_sound(ctx,i) else (None,0,0)
        if x and x["sec"]>=(at:=at+long[i-1])+long[i]: out.append((x,at,n))
        else: x=sounds(ctx,s) and effect(ctx,s); out.append((x,ends(clip_of(ctx,s) or {})[0],i) if x else None)
    return out
def logo(ctx): return (ctx.get("logo") or {}).get("image")
STORYTELLER = "warm, experienced storyteller, natural and unhurried"
def tone(ctx): return [ctx["settings"]["manner"] or STORYTELLER,ctx["settings"]["lang"]]
def teller(ctx):
    """The voice that was made for this film, as long as its tone and language are the same, or None. Only heard when nobody chose a narrator."""
    return next((t for t in ctx.get("tellers",[]) if t["made"]==tone(ctx) and (OUTDIR/t["wav"]).is_file()),None)
def voice_key(ctx):  # "": a film from before, whose narrator goes on like its first recording; "new": the voice is still to be made
    return ctx["settings"]["voice"] or (ctx.get("narrator") or teller(ctx) or {}).get("wav") or ("new" if ctx["settings"]["manner"] else "")
def fitting(ctx, s):
    """Which look who wears in this scene, {cast id: look id}: only of those who are in it and have that look. Who is not named looks as usual."""
    return {c["id"]:l for c in ctx["cast"] if (l:=(s.get("wears") or {}).get(c["id"])) and c["id"] in s["cast"] and any(x["id"]==l for x in c.get("looks") or [])}
def look_in(s, c): return (s.get("wears") or {}).get(c["id"]) or marks.of(s,c["id"])["look"]  # what the scene itself says goes before what happened earlier, see marks.py
def worn(s, c): return next((l for l in c.get("looks") or [] if l["id"]==look_in(s,c) and (OUTDIR/l["file"]).is_file()),None)
def dressed(s, c):
    """The cast member as this scene shows it: with the picture and the words of the look it wears there. Do not change what comes back: it may be a copy."""
    l=worn(s,c); had=marks.of(s,c["id"])["words"]; return {**c,**({"look":l["look"],"image":l["file"]} if l else {}),**({"marked":had} if had else {})} if l or had else c
def looking(c, say=lambda text: text): return ". ".join(x for x in (say(c["look"].rstrip(" .")),marks.SHOWN+say(c["marked"]) if c.get("marked") else "") if x)  # a dressed() member in words, with what happened to them
def acted(ctx, s):
    """How the line is said: as somebody speaks who looks like this (ill: weak and slow), and what the scene says about it."""
    c=speaker(ctx,s); l=worn(s,c) if c else None; return ", ".join(x for x in ((l or {}).get("how"),s.get("how")) if x)
def members(ctx, s): return [dressed(s,c) for i in s["cast"] for c in ctx["cast"] if c["id"]==i]
def speaker(ctx, s): return next((c for c in ctx["cast"] if c["id"]==s["speaker"]),None)
def inside(ctx, s):
    """Of each line in the scene, whether somebody in the film's world says it: that is heard in the scene's level. Who only tells the film stands outside of it, also a cast member (told_by)."""
    return [bool(speaker(ctx,x)) for x in turns(s) or [s]]
def says(ctx, s):
    """Whose voice says the line: the cast member who speaks, or who tells the film; for a double without a voice of its own the one it belongs to. None: a narrator who is nobody in it."""
    c=speaker(ctx,s) or next((c for c in ctx["cast"] if c["id"]==ctx["settings"]["told_by"]),None); return c if not c or c["voice"] or c["sample"] else owner(ctx,c) or c
def owner(ctx, c):
    """Whose double this cast member is, or None."""
    return next((o for o in ctx["cast"] if o["id"]==c["double"]),None) if c["double"] else None
def voiced(s, c):
    """The voice that somebody, or with None the narrator, has from an earlier scene on until this one (onward.py), or None: the usual one."""
    return (s.get("voiced") or {}).get(c["id"] if c else "narrator")
def led(s):
    """The user's video whose people show the people of this scene how to move, or None."""
    f=s.get("follow"); return f if f and not s["photo"] and (OUTDIR/f["clip"]).is_file() and models.has("follow") else None
def danced(s):
    """Do the people move from moment to moment as they were set on the stage? Then its mannequins lead them. A video of the user goes first."""
    return moments.staged(s) and not led(s) and models.has("follow")
def steered(s): return led(s) or danced(s)
def mouth(ctx, s):
    """What the scene's character is seen saying, or None when nobody's lips have to move.
    shortcut: they stand still when several people talk; LTX-2 has to show first that it keeps them apart (#114)."""
    if any(r["narration"] for r in s["replies"]) or not (speaker(ctx,s) and s["lips"] and not s["photo"] and not steered(s) and ctx["settings"]["narrate"] and models.has("lips")): return None
    n=recording(s); return n["wav"] if n else narr_key(ctx,s) if s["narration"] else None
def wanted(ctx, s): return {"fps":ctx["settings"]["fps"],"said":mouth(ctx,s)}
def outdated(ctx, s):
    """The take in the film was made for another frame rate, or the lips say something else. The user may keep it all the same."""
    t=take(ctx,s)
    if not t or t.get("source"): return False
    want=wanted(ctx,s); made={"fps":t.get("fps",32),"said":t.get("said")}
    if not models.has("lips"): made["said"]=want["said"]  # it could not be made again
    return want not in (made,t.get("kept"))
def drawer(ctx, s): return s["imgmodel"] or ctx["settings"]["imgmodel"]
def mover(ctx, s): return s["vidmodel"] or ctx["settings"]["vidmodel"]
def addon(ctx, s):
    """The film's style add-on, or "" where the scene's picture model, or the workflow that draws, does not go with it. One that fits nothing in the whole film is said when it draws."""
    lora=ctx["settings"].get("lora",""); m=drawer(ctx,s)
    if not lora or m.startswith(rig.MARK): return lora if rig.takes(m,lora) else ""
    fits=P.draw.usable(lora) if s["imgmodel"] else []; return "" if s["imgmodel"] and (not fits or m!="auto" and m not in fits) else lora
def with_klein(ctx, s=None):
    """Draw with the cast's pictures as references? One model draws the whole film, so that its scenes belong together, except for a scene (s) that has a model of its own."""
    st=ctx["settings"]; return bool(ctx["cast"] and st["consistent"] and (drawer(ctx,s) if s else st["imgmodel"])=="auto" and not st.get("lora") and models.has("references"))
def prev_clip(ctx, i):
    t=even_time(take(ctx, ctx["scenes"][i-1])) if i else None
    return t and t["clip"]
def cut_before(ctx, i):
    """Seconds left out at the end of the previous scene: what continues it goes on from the last frame that is shown."""
    return ends(even_time(take(ctx, ctx["scenes"][i-1])) or {})[1] if i else 0
def last_picture(ctx, i, tag):
    """The last frame that is shown of the scene before i, in ComfyUI's input folder."""
    t=even_time(take(ctx,ctx["scenes"][i-1])); b=cut_before(ctx,i)
    return P.last_frame_to_input(OUTDIR/t["clip"], tag, round((t["sec"]-b)*t.get("fps",32))-1 if b else None)
def same_edge(t, k):
    """The names under which the first ("start") or last ("end") picture of a take is known: its clip, and the one that was corrected in between, see mended()."""
    return {t["clip"],*(t.get("edges") or {}).get(k,[])} if t else set()
def jumps(ctx, i):
    """The scene goes on from the one before it, but its take does not start where that one ends now. They meet when it was made from there, or when the other was made to end here."""
    s=ctx["scenes"][i]; t=even_time(take(ctx,s))
    before=even_time(take(ctx,ctx["scenes"][i-1])) if i else None; leads=(before or {}).get("leads")
    if t and i and not cut_before(ctx,i) and leads and leads[0] in same_edge(t,"start") and leads[1]==ends(t)[0]: return False
    return bool(s["continues"] and t and not t.get("source") and i and (t["follows"] not in (same_edge(before,"end") or {None}) or t.get("follows_cut",0)!=cut_before(ctx,i) or ends(t)[0]))
def arrives(ctx, i):
    """Where a new take of scene i has to end, when the next scene goes on from it and stays as it is: [its clip, the seconds left out at its start]. Else None."""
    n=ctx["scenes"][i+1] if i+1<len(ctx["scenes"]) else None; t=n and n["continues"] and even_time(take(ctx,n))
    return [t["clip"],ends(t)[0]] if t and not to_render(ctx,n) else None
def ending(s): return [s["ending"],s["stage_end"],s["end"]]
def ends_told(s): return bool(s["end_own"] or s["ending"] or s["stage_end"] or levels.turns(s))  # the user said how the scene ends
def end_with_take(s):
    """Another take is in the film now: a last picture that was only drawn for the camera's move is the one of that take."""
    if not ends_told(s): s["end"]=(s["takes"][s["take"]].get("ending") or [None])[-1]
def lands(ctx, s):
    """Where the camera has to be at the end of the scene, for a move that needs a last picture to arrive (config.ENDS), or "". Where LTX-2 is the only one here, it goes up without one."""
    return "" if s["motion"] in P.animate.RISES and quick(ctx,s) else may_land(ctx,s)
def may_land(ctx, s):
    """The same, whoever films it. Only with Automatic, and when the user did not decide the end or the camera in another way. The next scene may go on from here: it begins with this clip's last frame, and when it stays as it is, arrives() goes before this."""
    if mover(ctx,s) not in ("","auto") or s["photo"] or s["end_own"] or s["stage_end"] or "camera" in s.get("reworded",{}) or s["motion"] not in ENDS or not models.has("references"): return ""
    return "" if own_take(s) or steered(s) or mouth(ctx,s) else ENDS[s["motion"]]
def ends_anew(s):
    """The user said how the scene ends after the take in the film was made: that goes before the next scene."""
    t=s["takes"][s["take"]] if s["take"] is not None else None
    if s["end_own"]: return not t or t.get("ending")!=ending(s)
    return bool(t and ends_told(s) and (t["ending"]!=ending(s) if "ending" in t else not s["end"]))
def meets(ctx, i):
    """A new take of scene i ends where the next one starts."""
    s=ctx["scenes"][i]; return bool(arrives(ctx,i) and rig.arrives(mover(ctx,s)) and not (s["photo"] or own_take(s) or ends_anew(s) or mouth(ctx,s) or steered(s)))
def seen(ctx, s, end=False):
    """The cast in the picture. With a stage: who the camera sees on it, and the places and things nobody put on it."""
    if not (s["stage_end"] if end else stage.start(s)): return members(ctx,s)
    bodies,cam=stage.setting(s,*frame_size(ctx),end); there={b.who["who"] for b in bodies if stage.visible(b,cam)}; placed={p["who"] for p in stage.start(s)+s["stage_end"]}
    return [c for c in members(ctx,s) if c["id"] in there or c["kind"]!="person" and c["id"] not in placed]
def wording(s, part, text, log=None, said=None):
    """One part of what the models are told about a scene: text, or what the user wants to say instead ("" leaves it out). said: the text in English, when that is what is sent. log: where the page reads the parts from."""
    text=text or ""; said=said or text; mine=s.get("reworded",{}).get(part) if text else None  # what is not said cannot be said differently
    if log is not None: log.append({"part":part,"text":mine["text"] if mine else said,"slate":text,"mine":bool(mine),"moved":bool(mine) and mine["of"]!=text})
    return mine["text"].rstrip(" .,") if mine else said

# Words that hardly any other language has. A text without them is asked about, and one that is English already comes back as it is.
IN_ENGLISH = re.compile(r"\b(?:the|and|with|his|their|are|from|into|(?:in|on|of|at|by|to|has) an?)\b",re.I)
def kept(ctx, text, who=""):
    """The names that stay in the English of a text. who: whose look it is. There only others count, and only with a capital: its own name stands before it anyway, and may be a plain word as well."""
    all_=names(ctx); here=planner.names_in(all_.values(),text); return [n for n in here if n!=all_.get(who) and n[0].isupper()] if who else here
def english_key(ctx, text, who=""): return f"{names(ctx).get(who,'')}: {text}" if who else text
def english(ctx, text, who=""):
    """What a picture is drawn from instead of the user's words, or None when they are not in English yet: the picture models leave out much of what is said in another language.
    The film keeps it beside the words (`english`), so nothing is out of date by it. Names stay: the pictures of the cast are presented by them. who: whose look it is, see kept()."""
    text=text.strip(" .,"); bare=text; here=kept(ctx,text,who)
    for name in here: bare=bare.replace(name,"")
    if not re.search(r"[^\W\d_]",bare) or IN_ENGLISH.search(bare): return text
    new=ctx.get("english",{}).get(english_key(ctx,text,who)); return new if new and all(n in new for n in here) else None
def drawn_words(ctx, s, end=False):
    """The user's words that the picture of this scene is drawn from, each with whose look it is ("" when it is none), without those they said differently for the models. end: also those of its last picture."""
    parts=[("style",levels.style(ctx,s)),("visual",s["visual"]),("where","" if stage.start(s) or s["stage_end"] else s["blocking"]),*(("look_"+c["id"],x,c["id"]) for c in seen(ctx,s) for x in (c["look"],c.get("marked"))),("ending",s["ending"] if end and not s["end_own"] else ""),
        *([("other",s["turn"]["style"])] if levels.step(s) or end and levels.turns(s) else [])]
    return [(x,who[0] if who else "") for k,x,*who in parts if x and k not in s.get("reworded",{})]
def to_english(j, ctx, texts):
    """Have the writer put these words into English, all at once: it and ComfyUI do not fit into the memory together. What it did not answer is not asked again in this job, and is drawn from as it is.
    texts: as drawn_words gives them. The words of the scenes go with all names, a look only with those that stay in it: from a longer list the writer takes names for plain words."""
    tried=j.setdefault("tried",[]); new=[x for x in dict.fromkeys((t.strip(" .,"),who) for t,who in texts) if english(ctx,*x) is None and english_key(ctx,*x) not in tried]
    if not new: return
    P.check_stop(); j["step"]="Putting the words into English"; tried+=[english_key(ctx,*x) for x in new]; P.release("voice"); P.release("comfy"); asks={}
    for t,who in sorted(new,key=lambda x: bool(x[1])): asks.setdefault(tuple(kept(ctx,t,who) if who else names(ctx).values()),[]).append((t,who))
    try:
        for stay,all_ in asks.items():
            for n in range(0,len(all_),20):
                P.check_stop(); some=all_[n:n+20]; got=planner.seen_in_english(list(dict.fromkeys(t for t,_ in some)),list(stay),more=True)
                ctx.setdefault("english",{}).update({english_key(ctx,t,who):got[t] for t,who in some if t in got}); save(ctx)
                if not any(english(ctx,*x) for x in new): return  # no writer, or none that can do it
    finally: planner.unload()  # it stays loaded between the questions; also when one fails or the job is stopped
def sky_asked(ctx, s):
    """What planner.skies is asked about this scene, or None when no place of the cast is in it."""
    put=lambda text, who="": english(ctx,text,who) or text; there={c["id"]:put(c["look"].rstrip(" ."),c["id"]) for c in seen(ctx,s) if c["kind"]=="place"}
    return (wording(s,"visual",s["visual"].rstrip(" .,"),said=put(s["visual"].rstrip(" .,"))),wording(s,"light",LIGHTS.get(s["light"])),there) if there and s["visual"].strip() else None
def sky_key(asked): return hashlib.sha1(json.dumps(asked,ensure_ascii=False).encode()).hexdigest()[:16]
def sky(ctx, s):
    """The time of day and the weather this scene asks for, see planner.skies; {} while nobody has said it. The film keeps the answers beside its scenes (`skies`), like its English words."""
    return ctx.get("skies",{}).get(sky_key(asked),{}) if ctx.get("skies") and (asked:=sky_asked(ctx,s)) else {}
def skies(j, ctx, scenes):
    """Ask for it before these scenes are drawn, all at once like to_english, and after that: it reads the English words."""
    new={sky_key(x):x for s in scenes if (x:=sky_asked(ctx,s)) and not sky(ctx,s)}
    if not new: return
    P.check_stop(); j["step"]="Reading the time of day and the weather"; P.release("voice"); P.release("comfy")
    got={k:x for k,x in zip(new,planner.skies(list(new.values()))) if x}
    if got: ctx.setdefault("skies",{}).update(got); save(ctx)
def nameless(ctx, text, here=(), first=1):
    """The words for a picture without the names of places and things: the model writes a name such as "Mahalle kahvesi" on the wall. here: the cast whose pictures follow from image number `first` on."""
    at={c["id"]:n for n,c in enumerate(here,first)}
    for c in sorted((c for c in ctx["cast"] if c["name"] and c["kind"]!="person"),key=lambda c:-len(c["name"])):
        text=re.sub(rf"(?:\b[Tt]he )?(?<!\w){re.escape(c['name'])}(?!\w)",f"the {c['kind']}"+(f" from image {at[c['id']]}" if c["id"] in at else ""),text)
    return text
def names(ctx): return {c["id"]:c["name"] for c in ctx["cast"] if c["name"]}
def where(ctx, s):
    """Where everyone is: what the stage shows, or else the user's words. Never both, they could disagree."""
    return stage.words(*stage.setting(s,*frame_size(ctx)),names(ctx)) if stage.start(s) else "" if s["stage_end"] else s["blocking"].rstrip(" .,")
def describe(ctx, s, still=False, log=None, say=lambda text, who="": text):
    """What is to be seen in the scene, with the looks of the cast. say: puts the user's words into those that are sent."""
    here=seen(ctx,s); here=here+[c for c in seen(ctx,s,end=True) if c not in here] if s["stage_end"] and not still else here; plain=sky(ctx,s).get("plain",{})
    visual=s["visual"].rstrip(" .,"); at=where(ctx,s); looks=[(c,look) for c in here if (look:=looking(c)) and (c["id"] not in s.get("unseen",()) or "look_"+c["id"] in s.get("reworded",{}))]
    return ". ".join(x for x in [wording(s,"visual",visual,log,say(visual)),wording(s,"where",at,log,say(at))]+[wording(s,"look_"+c["id"],f"{c['name']}: {look}",log,f"{say(c['name'])}: {looking({**c,'look':plain.get(c['id']) or c['look']},lambda text: say(text,c['id']))}") for c,look in looks] if x)
def begins(s):
    """The first picture's shot and angle in words, as the camera's move needs them. A stage has its own camera."""
    return (SHOTS.get(s["shot"],""),ANGLES.get(s["angle"],"")) if stage.start(s) or s["stage_end"] else motion.begins(s["motion"],s["shot"],s["angle"])
def needs(s):
    """What the action touches and the last first picture did not show: the next one is asked for it."""
    n=s.get("needs") or {}; return n["words"] if n and n.get("of")==motion.action(s) else ""
def heading(s):
    """Which ways the storyboard lets the camera go, see moved.meant(); None when it leaves that open, or a video of the user or the stage decides it."""
    mine=s.get("reworded",{}).get("camera"); return None if steered(s) or s["photo"] or s["stage_end"] else moved.meant(s["motion"],mine["text"] if mine else None)
def strays(ctx, s):
    """Where the camera of the take in the film goes another way than the storyboard says: {does, says}, or None."""
    return moved.strays(((take(ctx,s) or {}).get("qc") or {}).get("way") or [],heading(s))
def picture_words(ctx, s, here=(), first=1, log=None):
    """prompt() for the picture model, see nameless(). What the user wrote with the pen goes out as it is."""
    return prompt(ctx,s,still=True,log=log,bare=lambda text: nameless(ctx,text,here,first))
def prompt(ctx, s, still=False, before=False, log=None, plainly=False, bare=lambda text: text, goes=False):
    """The scene in words: for its picture (still), its video, or the part of its video before what happens in the end. log: gets its parts, in this order, see wording().
    goes: with still, what the people do from moment to moment, see danced().
    A picture is drawn from English words, as far as there are any, see english(). shortcut: a video gets the user's own; put them into English too when that is measured to move better."""
    put=(lambda text, who="": bare(english(ctx,text,who) or text)) if still else lambda text, who="": text
    ends_=lambda: ". ".join(x for x in (wording(s,"moves",moments.words(s,names(ctx)),log),wording(s,"ending",s["ending"].rstrip(" .,"),log)) if x); say=lambda part,text: wording(s,part,text,log); angle="" if stage.start(s)+s["stage_end"] and s["angle"] in stage.ROUND else s["angle"]
    shot="" if len(stage.start(s))>1 and s["shot"]=="over the shoulder" else s["shot"]  # its words would add one more person
    camera="" if still else say("camera",MOTION_EN[s["motion"]]); camera+="."*bool(camera and camera[-1] not in ".!?"); camera+=" "+moved.PLAINLY[heading(s)[0]] if plainly and camera and heading(s) else ""; act="" if still else motion.action(s) and say("action",motion.action(s))
    turn="" if still else turning(ctx,s,log); act=f"{act}. {turn}" if act and turn else act
    if act and not quick(ctx,s): return motion.words(camera,act,"" if before else ends_())
    seen_as=begins(s) if still and not (stage.start(s) or s["stage_end"]) else (SHOTS.get(shot),ANGLES.get(angle))
    style=levels.style(ctx,s).rstrip(" .,"); whole=", ".join(x for x in [wording(s,"style",style,log,put(style)), say("shot",seen_as[0]), say("angle",seen_as[1]), describe(ctx,s,still or before,log,put), still and needs(s) and "In the picture as well, clearly to be seen: "+put(needs(s)), say("light",LIGHTS.get(s["light"])), say("lens",LENSES.get(s["lens"]))] if x); end=wording(s,"moves",moments.words(s,names(ctx)),log) if goes else "" if still or before else ends_()
    if goes: return whole+f". {end}"*bool(end)
    if not act: whole=", ".join(x for x in (whole,end and f"in the end: {end}",turn) if x)
    return motion.words(camera,act,end,whole) if act else camera+" "*bool(camera)+whole
def turning(ctx, s, log=None):
    """What the video model is told about a turn into another style while it films; "" where nothing turns, or where that is done with two films (melts)."""
    if not (levels.turns(s) and models.has("references")) or steers(ctx,s): return ""
    return wording(s,"turning",f"Meanwhile the whole picture turns slowly and evenly from one style into another: from {levels.begun(ctx,s).rstrip(' .,')} into {s['turn']['style'].rstrip(' .,')}",log)
def steers(ctx, s):
    """Its movement comes from a voice, a video, the moments on the stage or a photo, so its clip arrives at no last picture."""
    return bool(s["photo"] or steered(s) or mouth(ctx,s))
REDRAWN = "Redraw image 1. The same people with the same faces, hair and clothes, in the same poses, at the same places in the frame, with the same framing. Nothing is added and nothing is left out. "
def other_style(ctx, s, log=None):
    """The words that draw a picture of the scene wholly in the other style. How much of it is seen comes from the picture, see restyled(): told a share in words, the model draws all of it (measured, T5183)."""
    say="Draw all of it in this style: {}".format; to=s["turn"]["style"].rstrip(" .,"); return wording(s,"turn",say(to),log,say((english(ctx,s["turn"]["style"]) or to).rstrip(" .,")))
AGAIN = r"mirror(?:s|ed)?|reflect\w*|posters?|portraits?|photos?|photographs?|paintings?|statues?|screens?"  # words with which somebody is rightly seen a second time
TWICE = re.compile(r"\b(?:"+AGAIN+r"|shadows|twins?|clones?|doubles?|copies|himself|herself|themselves)\b",re.I)
# Somebody besides the cast, or a second picture of them. shortcut: a list of words; one that is missing costs up to two more drawings, one too many only leaves a double unseen.
MORE_PEOPLE = re.compile(r"\b(?:(?:wo)?m[ae]n|boys?|girls?|child(?:ren)?|kids?|bab(?:y|ies)|people|persons?|crowd(?:s|ed)?|audience|spectators?|onlookers?|passers?-?by|strangers?|guests?|visitors?|customers?|friends?|famil(?:y|ies)|couples?|"
    r"mother|father|parents?|brothers?|sisters?|sons?|daughters?|wife|husband|twins?|neighbou?rs?|opponents?|rivals?|enem(?:y|ies)|partners?|team(?:s|mates?)?|trainers?|coach(?:es)?|referees?|players?|fighters?|boxers?|dancers?|soldiers?|guards?|police(?:m[ae]n)?|officers?|"
    r"doctors?|nurses?|patients?|teachers?|students?|pupils?|workers?|colleagues?|waiters?|drivers?|passengers?|figures?|faces|group|others|another|each other|someone|somebody|everyone|everybody|they|them|"
    +AGAIN+r")\b",re.I)
def once(ctx, s):
    """The people of the cast who may be only once in the scene's picture, as (name, look). Nobody when its words speak of mirrors, twins or the like, or are not in English and cannot be read for that."""
    words=[wording(s,k,t,said=english(ctx,t)) for k,t in (("visual",s["visual"]),("where",where(ctx,s))) if t]
    if any(english(ctx,w) is None or TWICE.search(w) for w in words): return []
    return [(c["name"],(english(ctx,c["look"],c["id"]) or c["look"]).rstrip(" .")) for c in seen(ctx,s) if c["kind"]=="person" and c["name"] and c["look"]]
def alone(ctx, s, here):
    """Only this one person is meant to be in the picture. Words that are not in English cannot be read for that, so they say no."""
    who=[c for c in here if c["kind"]=="person"]
    if len(who)!=1 or any(english(ctx,*x) is None for x in drawn_words(ctx,s) if x not in ((levels.begun(ctx,s),""),((s.get("turn") or {}).get("style"),""),(who[0]["look"],who[0]["id"]))): return False
    log=[]; prompt(ctx,s,still=True,log=log); return not any(MORE_PEOPLE.search(x["text"]) for x in log if x["part"] not in ("style","look_"+who[0]["id"]))
def people(ctx, s): return [c for c in members(ctx,s) if c["kind"]=="person"]
def glides(s):
    """Can the camera make this move while somebody speaks? One that begins closer would jump when the scene goes on from the last picture."""
    return s["motion"] in TALK_MOVES and not (s["continues"] and TALK_MOVES[s["motion"]][0][0]>1)
def tail(ctx, s): return "" if motion.action(s) and wording(s,"action",motion.action(s)) and not quick(ctx,s) else motion.TAIL
def rests(s):
    """Does a clip in which somebody speaks end as it began? Not when the user says how it ends, or says in other words what happens in it."""
    return not (s["ending"].strip(" .,") or s["stage_end"] or "spoken" in s.get("reworded",{}))
def spoken(ctx, s, log=None):
    """The words for a clip in which somebody speaks: only the people. More words, about the face or the light, made LTX-2 cut to a close-up of its own. Somebody alone goes without a name: a "Lighthouse Keeper" made the camera look for a lighthouse.
    The line itself is in the sound only: quoted here it came out as a false subtitle in 4 of 12 clips, without it in 1 of 18, and "there is no writing" painted some into 12 of 12 (T5576). painted() finds the rest."""
    who=dressed(s,speaker(ctx,s)); how=acted(ctx,s); all_=people(ctx,s); look=looking(who); names=[c["name"]+(f": {x}" if (x:=looking(c)) else "") for c in all_]
    return wording(s,"spoken",(f"{len(all_)} people stay together in the picture. {'. '.join(names)}. {who['name']} speaks" if len(all_)>1 else f"{look}. This person speaks" if look else "The person speaks")+(f" ({how})" if how else "")+(
        ", the lips clearly forming every word")+(f". In the end: {s['ending'].rstrip(' .,')}" if s["ending"].strip(" .,") else ""),log)
def music_prompt(ctx):
    return ctx["settings"]["musicstyle"] or ", ".join(dict.fromkeys(s["music_mood"] for s in ctx["scenes"] if s["music_mood"])) or ctx["synopsis"] or "cinematic"
def music_key(ctx):
    """What the film's music is made from."""
    song=ctx.get("song"); change=ctx["settings"].get("remix",0)
    more={} if song and not change else {**music_options(ctx),**({"brief":own} if (own:=ctx["settings"]["musicbrief"]) else {})}
    return (f"{song['wav']}|{change}|{music_prompt(ctx) if change else ''}" if song else music_prompt(ctx))+(json.dumps(more) if more else "")
def music_options(ctx):
    """What the user set about the music, as g_music takes it."""
    st=ctx["settings"]; more={k:st[k] for k in ("tempo","key","beat","lyrics") if st[k]!=DEFAULTS[k]}
    return {**more,"language":st["lyrics_lang"]} if st["lyrics"].strip() else more
def music_brief(ctx, dur):
    """What the composer is told, see tune.py. Another version of the same music keeps the words of the first, if the writer or the user wrote them."""
    st=ctx["settings"]; of=[music_key(ctx),bool(st["narrate"] and any(turns(s) for s in ctx["scenes"]) or any(x["talk"] for x in ctx.get("sounds",[])))]
    if (had:=(ctx.get("score") or {}).get("told")) and had["of"]==of and had["by"]!="rule": return had
    return {**P.music_brief(words=st["musicstyle"],parts=[] if st["musicstyle"] else [(s["music_mood"],round((take(ctx,s) or {"sec":s["seconds"]})["sec"],1)) for s in ctx["scenes"]],story=ctx["synopsis"],seconds=round(dur),spoken=of[1],fixed=st["musicbrief"],**{k:st[k] for k in ("tempo","key","lyrics")},beat=st["beat"] if st["beat"]!=DEFAULTS["beat"] else ""),"of":of}
def mixes(ctx):
    """How each scene begins: (transition, its seconds), or ("",0) for a cut and for a scene that goes on with the shot before."""
    return [(s["enter"],s["enter_sec"]) if i and s["enter"] and not s["continues"] else ("",0) for i,s in enumerate(ctx["scenes"])]
def had(ctx):
    """The versions of the film before its last change, without their files, so that they can be made again. See export.py."""
    now=[{k:x[k] for k in ("to","look","part") if k in x} for x in ctx.get("exports",[])]; return [x for x in ctx.get("had",[]) if x["to"] not in [y["to"] for y in now]]+now
def crops(ctx, to, look):
    """Where the user put the picture in a version of this kind: {scene that begins a shot: [across, down]}."""
    p=PLATFORMS.get(to); return {s["id"]:s["crops"][p["shape"]] for i,s in enumerate(ctx["scenes"]) if not (i and s["continues"]) and p["shape"] in s.get("crops",{})} if p and look=="fill" else {}
def shifted(ctx):
    """The versions of this film in which the picture has been put somewhere else since."""
    return [x for x in ctx.get("exports",[]) if x["film"]==ctx.get("file") and x.get("at",{})!=crops(ctx,x["to"],x["look"])]
def signature(ctx):
    """Everything the finished file depends on; differs from ctx['built'] -> the file is out of date."""
    st=ctx["settings"]; nar=st["narrate"]
    def said(s): n=recording(s); k=narr_key(ctx,s); x=turns(s); return n["wav"] if n else k if x and (x[0]["speaker"] or len(k)>3) else x[0]["narration"] if x else ""
    def scene(s): t=take(ctx,s) or {}; return [t.get("clip"), said(s) if nar else ""]+(["mute"] if t.get("sound") and s.get("mute") else ["speech"] if speech(t,s) else [])+([t["trim"]] if t.get("trim") else [])+(["better",t.get("sound")] if t.get("better") else [])
    # only what differs from how films used to be, so that an older film is still up to date
    more={k:st[k] for k,old in (("fps",32),("fade",False),("vol_voice",100),("vol_music",100),("vol_sfx",100)) if st[k]!=old}
    if any(come:=["" if s["continues"] else s["enter"] for s in ctx["scenes"]]): more["enter"]=come
    if any(near:=[s.get("closer",0) for s in ctx["scenes"]]): more["closer"]=near
    if any(sec not in (0,P.BLEND) for _,sec in mixes(ctx)): more["enter_sec"]=[sec for _,sec in mixes(ctx)]
    if st["music"] and len(ctx.get("tunes",[]))>1: more["tune"]=ctx["score"]["wav"]
    if text:=titles.key(st,logo(ctx),written(ctx)): more["text"]=text
    if nar and any(again:=[(n:=s.get("narr") or {}).get("again") and ([p["wav"] for p in n.get("parts",[]) if p.get("again")] or n["wav"]) for s in ctx["scenes"]]): more["again"]=again  # the same words, another recording
    if any(s["vol"]!=100 for s in ctx["scenes"]): more["vol"]=[s["vol"] for s in ctx["scenes"]]
    if ctx.get("sounds"): more["sounds"]=[[x[k] for k in ("wav","at","from","len","vol","talk","fade")]+([list(ramps(x))] if ramps(x)!=ramps({**x,"fade_in":None,"fade_out":None}) else []) for x in ctx["sounds"]]
    if written_:=captions.mark(ctx): more["captions"]=written_
    if finer(ctx): more["detail"]=True
    if st["match"] and len(ctx["scenes"])>1: more["match"]=[st["match_by"],*alike(ctx)]+["tone"]*st["match_tone"]
    if st["finish"]!="none": more["finish"]=st["finish"]
    if level:=levels.key(ctx): more["levels"]=level
    if nar and any(within:=[inside(ctx,s) if levels.sound(ctx,s) else [] for s in ctx["scenes"]]): more["inside"]=within  # the voice can be the same
    if st["sfx"] and any(s["sound"] or (s.get("sfx") or {}).get("of") for s in ctx["scenes"]): more["heard"]=[[heard(s),(s.get("sfx") or {}).get("wav")] if sounds(ctx,s) else None for s in ctx["scenes"]]
    if any(around:=[(air(ctx,s) or {}).get("wav") for s in ctx["scenes"]]): more["air"]=around
    # the only thing here that asks for a new mix of an older film: the sound of its scenes that go on was cut off
    if any(on:=[bool(i and s["continues"] and goes_on(ctx,i) and (st["sfx"] or clip_sound(take(ctx,ctx["scenes"][i-1]),ctx["scenes"][i-1]))) for i,s in enumerate(ctx["scenes"])]): more["goes_on"]=on
    return [[scene(s) for s in ctx["scenes"]],
            [st["lang"],voice_key(ctx)] if nar else None, music_key(ctx) if st["music"] else None, st["sfx"], st["upscale"]]+([more] if more else [])
def alike(ctx):
    """What matching the colours goes by besides the pictures: the light each scene names, and the scenes that go on from the one before."""
    def goes_on(i, s):
        t=take(ctx,s); p=take(ctx,ctx["scenes"][i-1]) if i else None; film=lambda x: x.get("source") or x["clip"]
        return bool(i and t and (s["continues"] and not t.get("source") and not jumps(ctx,i) or p and film(p)==film(t)))  # or two parts of one clip that was split
    return [s["light"] for s in ctx["scenes"]], [goes_on(i,s) for i,s in enumerate(ctx["scenes"])]
def finer(ctx):
    """Whether the clips are drawn again, larger. One that is large already is only scaled."""
    st=ctx["settings"]; return st["detail"] and st["upscale"] in LARGE and min(frame_size(ctx))<P.LARGE
def original(t):
    """The user's file or the picture that a take was made from; a take that was changed has none."""
    f=t.get("photo") or t.get("source"); return f if f!=even_time(t)["clip"] else None
def lines(ctx):
    """How many lines the clips are made with for the finished film; 0: they are joined as they are, and the film is enlarged as a whole."""
    n=LARGE.get(ctx["settings"]["upscale"],0)
    return 0 if n<=min(frame_size(ctx)) else P.LARGE if finer(ctx) else n if any((t:=take(ctx,s)) and original(t) for s in ctx["scenes"]) else 0
def redraws(ctx, t): return finer(ctx) and not (original(t) and t.get("lines",0)>=.9*P.LARGE)  # an original that is large enough has the real detail
def large(ctx, t): return OUTDIR/f'{Path(t["clip"]).stem}_{"large" if redraws(ctx,t) else lines(ctx)}.mp4'  # made once, so a changed film draws only what is new
def films(ctx, s):
    """The model that animates the scene. With a last picture Wan rises too, and keeps the place, which LTX-2 loses.
    shortcut: when the checker refuses that picture twice, Wan films without it and hardly climbs; give the scene to LTX-2 then, once that is seen to happen often."""
    return mover(ctx,s) if models.has("video") and may_land(ctx,s) else P.animate.films(mover(ctx,s),s["motion"],s["shot"] in WIDE or not s["shot"] and not s["own"] and not s["continues"])
def melts(s):
    """It turns into another style while a video leads its people: then it is filmed twice, once in each, and one goes over into the other."""
    return bool(led(s) and levels.turns(s) and models.has("references"))
def quick(ctx, s):
    """Is it LTX-2 that animates this scene? Also when nobody chose and it is the only one, see animate.pick."""
    m=films(ctx,s); return m==P.animate.QUICK or m in ("","auto") and not models.has("video") and P.animate.usable()[:1]==[P.animate.QUICK]
def filmed(ctx, s):
    """[the model that animates the scene, why], in words for the page, or None when nothing does."""
    m=mover(ctx,s)
    if s["photo"] or own_take(s): return None
    if steered(s): return ["SCAIL-2","it follows your video" if led(s) else "it follows the moments you set on the stage"]
    if mouth(ctx,s): return ["LTX-2","it moves the lips with the voice"]
    led_there=bool(lands(ctx,s)); sinks=". The camera hardly goes down with the models here"*(s["motion"]=="crane down" and not led_there)+". A last picture shows the camera where to arrive"*led_there  # tried on a card, see docs/needs-analysis.md
    if m==P.animate.QUICK: return ["LTX-2","you chose it"+sinks]
    if m.startswith(rig.MARK): return [rig.title(m),"you chose this workflow"+(""if rig.arrives(m) or not (s["ending"] or s["end_own"] or s["stage_end"]) else ". It cannot be told the last picture, so only words say how the scene ends")]
    if m not in ("","auto"): return [P.animate.titles().get(m,m),"you chose it"]
    if not (models.has("video") or P.animate.usable()): return None
    if films(ctx,s)==P.animate.QUICK and (models.has("video") or len(P.animate.usable())>1): return ["LTX-2","it can take the camera up into the air, which Wan hardly does"]
    climbs=s["motion"] in P.animate.RISES and models.has("quick") and not led_there
    return [P.animate.auto(),"it keeps people and places steady"+". The camera can climb from a wide shot"*climbs+sinks if not quick(ctx,s) else "it is the only video model here"+sinks]
def animator(ctx, s):
    """What times.py calls the model of a scene in which no lips move and that follows no video."""
    if quick(ctx,s): return "ltx-2"
    m=films(ctx,s); return m if m not in ("","auto") else "wan" if models.has("video") else (P.animate.usable() or ["wan"])[0]
def timed(ctx, s): return "scail-2" if steered(s) else "lips" if mouth(ctx,s) else mover(ctx,s) if rig.tried(mover(ctx,s)) else animator(ctx,s)
def cost(ctx, s):
    """Seconds to animate a scene."""
    if s["photo"]: return 2
    m=timed(ctx,s); w,h=frame_size(ctx)
    if rig.tried(m): return s["seconds"]*rig.pace(m)
    units=s["seconds"]*(2 if melts(s) else 1)*(1 if m in FIRST else base_rate(ctx["settings"]["fps"])*w*h/1e6); per=times.per(m,w*h)
    return units*per if per else LOADS.get(m,0)+units*FIRST.get(m,RATE)
def guessed(ctx, scenes):
    """Is the time of one of these scenes that of another graphics card, because its model was never measured on this one?"""
    w,h=frame_size(ctx); return any(not s["photo"] and not rig.tried(m:=timed(ctx,s)) and times.per(m,w*h) is None for s in scenes)
def change_time(ctx): w,h=frame_size(ctx); return base_rate(ctx["settings"]["fps"])*min(w*h,P.CHANGE_AREA)/1e6*P.CHANGE_RATE  # seconds for one second of video
def to_render(ctx, s): return s["stale"] or not take(ctx,s) and not own_take(s) or outdated(ctx,s)
def voice_of(ctx, s):
    """Who says the scene's line: (sample to copy, what stands for this voice, engine options). "voice" of a film or a cast member
    is a voice of an engine from before: it has no sample, so it goes on like its first recording in the film."""
    st=ctx["settings"]; c=says(ctx,s); other=voiced(s,c); own=other or c or not st["voice"] and ctx.get("narrator") or {}; more={k:v for k,v in (("speed",round(st["speed"]*own.get("speed",1),2)),("effect_preset",st["voice_effect"]),("how",acted(ctx,s))) if v not in (1,"",None)}
    if other: return other, other["wav"], more
    if not c: return None if st["voice"] else ctx.get("narrator") or teller(ctx), voice_key(ctx), more
    x=None if (c["sample"] or {}).get("air") else c["sample"]  # the sound of a place is no voice
    return None if c["voice"] else x, c["voice"] or (x or {}).get("wav") or ":".join(["cast",c["id"],*filter(None,[c.get("manner")])]), more  # a voice described in other words is another voice
def narr_key(ctx, s):
    said=turns(s); lang=ctx["settings"]["lang"]
    if len(said)>1: return ["",lang,"",{"turns":[narr_key(ctx,x) for x in said]}]
    s=said[0] if said else s; _,voice,more=voice_of(ctx,s); aloud=P.as_said(s["narration"],lang)
    if aloud!=s["narration"]: more={**more,"said":aloud}  # a line is spoken again when a name in it sounds different now
    if ctx["settings"]["reader"] and not says(ctx,s): more={**more,"reader":ctx["settings"]["reader"]}
    return [s["narration"],lang,voice]+([more] if more else [])
def first_voice(look):
    """A fitting voice for a character nobody chose one for."""
    has=lambda words: re.search(rf"\b({words})\b",look,re.I)
    sex="female" if has(r"\w*woman|girl|lady|female|mother|grandmother|queen|princess|actress|she|her") else "male" if has(r"(?!human|german|roman|norman|ottoman|talisman)\w*man|boy|gentleman|male|father|grandfather|king|prince|actor|he|his|beard|bearded|moustache|mustache") else ""
    years=has(r"(\d{1,3})[ -]years?[ -]old"); n=int(years[2]) if years else 40
    age="child" if n<13 or has("child|boy|girl|kid|toddler") else "teenager" if n<20 or has("teenager|teenage|teen") else "elderly" if n>=60 or has(r"old (?:\w*man|\w*woman|lady|gentleman)|elderly|grandmother|grandfather|wrinkled|(?:his|her|their)(?: early| mid| late)?[ -][6-9]0s|(?<!the )[6-9]0s(?=[,.;)]|$)") else ""
    robot=has("robot|android|machine"); beast=robot or has("animal|creature|monster|dragon|bear|wolf|lion|horse|dog|cat|fox|rabbit|mouse|bird|owl")
    if beast and not sex and not age: return ", ".join(filter(None,("a robot, clear and even" if robot else "","small and bright" if has("small|little|tiny") else "large and deep" if has("big|large|huge|giant") else "")))
    return ", ".join(x for x in (sex,age) if x)
def estimate(ctx):
    """Seconds until the film is finished. Animating is calculated; the short steps are typical times on an RTX 5070 Ti.
    shortcut: a weak scene that has to be redone comes on top, because nobody knows that before."""
    st=ctx["settings"]; sec=0; have=recordings(ctx); mute=[i for i,s in enumerate(ctx["scenes"]) if sounds(ctx,s) and not have[i] and not (i and not have[i-1] and shares_sound(ctx,i))]; still=sizes.seconds(8 if with_klein(ctx) else 13)
    if with_klein(ctx): sec+=still*len({c["id"] for s in ctx["scenes"] if to_render(ctx,s) and not s["image"] for c in members(ctx,s) if not c["image"]})
    for i,s in enumerate(ctx["scenes"]):
        t=take(ctx,s); new=to_render(ctx,s)
        if new: sec+=cost(ctx,s)
        if finer(ctx) and (new or not t or redraws(ctx,t) and not large(ctx,t).is_file()): w,h=P.larger(*frame_size(ctx)); sec+=(t["sec"] if t and not new else s["seconds"])*st["fps"]*w*h/1e6*(times.per("detail",w*h) or P.DETAIL_RATE)
        if new and not s["image"] and not (i and s["continues"]): sec+=still+(8+2*bool(motion.action(s)))*(st["qc_check"] and st["autofix"])
        if new and lands(ctx,s): sec+=still+20*(st["qc_check"] and st["autofix"])  # the last picture: three looks at it and the first one
        if st["narrate"] and not recording(s): had=[n["key"] for n in recorded(s)]; sec+=11*sum(narr_key(ctx,x) not in had for x in turns(s))
        if st["qc_check"] and (new and s["visual"] and not s["photo"] or unchecked(ctx,s)): sec+=17+6*bool(handled(ctx,s))  # the picture 7, the camera 1, what happens 9: measured with gemma4:12b on an RTX 5070 Ti
        if st["sfx"] and i in mute: sec+=2+8*(i==mute[0])  # the first one loads the model
    if (n:=sum(to_render(ctx,s) for s in ctx["scenes"])) and st["qc_check"] and ctx["mode"]!="edit" and len(ctx["scenes"])>1: sec+=10+2*n
    if st["music"] and (ctx.get("score") or {}).get("tags")!=music_key(ctx): sec+=15
    if st["narrate"] and st["qc_check"] and any(not recording(s) and turns(s) and not current(ctx,s) for s in ctx["scenes"]) and captions.dub.hears(): sec+=10  # shortcut: whisper starts once for all lines; assumed, not measured
    return sec

def strangers(ctx, s):
    """Who in the scene's picture does not look like their own picture. Known only of pictures drawn from the cast."""
    l=s.get("likeness") or {}; return [c["name"] for c in ctx["cast"] if s["image"] and l.get("image")==s["image"] and l["who"].get(c["id"],1)<faces.STRANGER]
# ---------------- do people, things and places look the same in every scene? ----------------
def same_key(ctx): return [[t["clip"],describe(ctx,s)] for s in ctx["scenes"] if (t:=take(ctx,s))]+[[c["name"],c["kind"],c["look"]] for c in ctx["cast"]]
def compares(ctx):
    """Is there something new to compare after a render?"""
    return ctx["settings"]["qc_check"] and ctx["mode"]!="edit" and sum(bool(take(ctx,s)) for s in ctx["scenes"])>1 and (ctx.get("same") or {}).get("key")!=same_key(ctx)
def same(j, ctx, asked=False):
    """Compare who and what is seen in several scenes; view() shows the answer, and nothing is redone by itself. asked: by the user, who hears it when nobody answers; after a render the old answer simply stays."""
    if not (asked or compares(ctx)): return
    P.check_stop(); j["scene"]=None; j["step"]="Checking who and what looks the same"; P.release("comfy")
    here=[(s,t) for s in ctx["scenes"] if (t:=take(ctx,s))]; every={t["thumb"] for s in ctx["scenes"]+ctx.get("removed",[]) for t in s["takes"]}
    seen={n["of"]:n["things"] for n in ctx.get("notes",[]) if n["of"] in every}; got=None
    try:
        for s,t in here:
            if t["thumb"] in seen: continue
            P.check_stop(); things=reviewer.notes(str(OUTDIR/t["thumb"]),more=True)
            if things is None: break
            seen[t["thumb"]]=things; ctx["notes"]=[{"of":k,"things":v} for k,v in seen.items()]; save(ctx)
        else:
            P.check_stop(); got=reviewer.compare([(describe(ctx,s),seen[t["thumb"]],str(OUTDIR/t["thumb"])) for s,t in here],[(c["name"],c["kind"],c["look"]) for c in ctx["cast"] if c["name"] and c["look"]],more=True)
    finally: reviewer.unload()
    if got is None:
        if asked: raise RuntimeError("The scene checker (Ollama) did not answer. Check that it is running.")
        return
    ids={(c["name"],c["kind"]):c["id"] for c in reversed(ctx["cast"])}
    ctx["same"]={"key":same_key(ctx),"things":[{**x,"id":ids.get((x["name"],x["kind"]),""),"scenes":[{**{k:q[k] for k in ("state","noted","clash")},"id":here[q["scene"]][0]["id"],"clip":here[q["scene"]][1]["clip"]} for q in x["scenes"]]} for x in got]}; save(ctx)
def compared(ctx):
    """The answer of same(), as far as it is still about the takes in the film, or None. fresh: nothing has changed since."""
    if not (got:=ctx.get("same")): return None
    now={s["id"]:t for s in ctx["scenes"] if (t:=take(ctx,s)) and levels.style(ctx,s)==ctx["style"] and not levels.going(s)}; things=[]  # what a level draws in another style is meant to look different
    other={c["id"]:{s["id"] for s in ctx["scenes"] if worn(s,c) or marks.of(s,c["id"])["words"]} for c in ctx["cast"]}  # there they are meant to look different
    for x in got["things"]:
        there=[{**{k:q[k] for k in ("id","noted","clash")},"state":"fine" if q["state"]=="other" and now[q["id"]].get("fine") else q["state"]} for q in x["scenes"] if (now.get(q["id"]) or {}).get("clip")==q["clip"] and q["id"] not in other.get(x["id"],())]
        if len(there)>1: things.append({**{k:x[k] for k in ("name","kind","look")},"id":x["id"] if any(c["id"]==x["id"] for c in ctx["cast"]) else "","scenes":there})
    return {"fresh":got["key"]==same_key(ctx),"things":things}
def one_look(j, ctx, name, sid):
    """Give what looks different in some scenes one look, that of the scene sid: it joins the cast with a picture made from that scene, and the scenes where it differs are drawn again from it. A member of the cast keeps its look."""
    x=next(x for x in compared(ctx)["things"] if x["name"]==name); c=next((c for c in ctx["cast"] if c["id"]==x["id"]),None)
    if not c:
        if len(ctx["cast"])>=CAST_MAX: raise RuntimeError(f"A film can have a cast of {CAST_MAX}.")
        P.check_stop(); j["step"]=f"Drawing {name}"; right=next(q for q in x["scenes"] if q["id"]==sid); s=next(s for s in ctx["scenes"] if s["id"]==sid)
        c=new_member(kind=x["kind"],name=name,look=right["noted"].split(": ",1)[-1]); pose,w,h=POSES[c["kind"]]
        c["image"]=keep_picture(ctx,c["id"],drawn(lambda w,h: P.klein(f"{name} from image 1, exactly as in image 1: the same "+("face, hair and clothes" if c["kind"]=="person" else "colours, shape and material")+". "+pose.format(c["look"].rstrip(" .")),[OUTDIR/take(ctx,s)["thumb"]],w,h),w,h)); ctx["cast"].append(c)
        for y in ctx["same"]["things"]:
            if y["name"]==name: y["id"]=c["id"]
    ctx["settings"]["consistent"]=True; there={q["id"]:q["state"] for q in x["scenes"]}
    for s in ctx["scenes"]:
        if s["id"] in there and c["id"] not in s["cast"]: s["cast"].append(c["id"])
        if there.get(s["id"])=="other": outdate(s)

def misheard(ctx, s):
    """What the check of the finished film found at the lines of a scene."""
    c=ctx.get("checked") or {}; return [{"n":x["n"],"what":"covered","by":x["by"]} for x in c.get("covered",[]) if x["scene"]==s["id"]]+[{"n":0,"what":"lips","sec":x["sec"]} for x in c.get("late",[]) if x["scene"]==s["id"]]
def doubts(ctx, s):
    """What the check of the recordings (see proof.py) could not cure, by the number of the line. unsure: whisper hears it so in every take, so it may be right."""
    now=lines_of(s["narr"]) if current(ctx,s) else []; return {k:[{"n":i,**x} for i,p in enumerate(now) for x in (p.get("proof") or {}).get(k,[])] for k in ("weak","unsure")}
def view(ctx, job=None, brief=False):
    """What the UI shows. The status is derived, never stored, so it cannot be wrong after a crash. brief: without the times, which take longest to find out."""
    scenes=[]; have=recordings(ctx); kept_=long_enough(ctx,have) if not brief else {}; auto=None
    if not brief:
        with models.once(): auto,autos=automatic(ctx)
    for i,s in enumerate(ctx["scenes"]):
        t=clip_of(ctx,s); n=s.get("narr"); x=have[i]; refit=bool(t) and not take(ctx,s) and not s["stale"]
        scenes.append({**{k:v for k,v in s.items() if k not in ("narr","sfx","noises","voices","endkey","likeness","before")}, "recording":(recording(s) or {}).get("own"),
            "line":n and {"wav":n["wav"],"sec":n["sec"],"fresh":bool(recording(s)) or n["key"]==narr_key(ctx,s),"parts":[{"at":p["at"],"sec":p["sec"],"wav":p["wav"]} for p in n.get("parts",[])],"versions":[] if brief else line_versions(ctx,s),**doubts(ctx,s)}, "on":goes_on(ctx,i), "effect":{"wav":x[0]["wav"],"at":x[1],"sec":x[0]["sec"],"fresh":True,"from":ctx["scenes"][x[2]]["id"],"versions":kept_.get(x[2],[])} if x else {"wav":s["sfx"]["wav"],"fresh":False} if (s.get("sfx") or {}).get("of") else None, "air":(x:=air(ctx,s)) and {k:x[k] for k in ("wav","sec","name")}, "talks":bool(mouth(ctx,s)) and not own_take(s), "still":not glides(s) and s["motion"] not in ("static","handheld"), "strangers":strangers(ctx,s), "strays":strays(ctx,s), "lands":bool(lands(ctx,s)),
            "state":"new" if not t else "stale" if s["stale"] or refit or outdated(ctx,s) else "ok", "refit":refit,
            "broken":jumps(ctx,i), "meets":meets(ctx,i), "lost":lost(ctx,i), "whole":whole(ctx,s), "written":bool(captions.entry(ctx,s)), "films":None if brief else filmed(ctx,s),"auto":None if brief else autos[i]})
    states=[s["state"] for s in scenes]; f=ctx.get("file"); f=f if f and (OUTDIR/f).is_file() else None
    kept=beside(ctx["fid"])
    built=bool(f and set(states)<={"ok"} and ctx.get("built")==signature(ctx))  # the file has every change in it, also while a job makes something from it
    for s,x in zip(ctx["scenes"],scenes) if built else ():
        if x["line"]: x["line"]["weak"]=x["line"]["weak"]+misheard(ctx,s)
    status=("running" if job else "done" if built else "changed" if f else "partial" if set(states)-{"new"} else "draft")
    return {**{k:ctx.get(k) for k in ("fid","title","synopsis","mode","cta","style","levels","settings","error","failed","brand")},"sounds":ctx.get("sounds",[]),"threads":ctx.get("threads",[]),**{k:(ctx.get(k) or {}).get("name") for k in ("song","narrator")},"fonts":ctx.get("fonts") or {},"narrator_file":(ctx.get("narrator") or {}).get("wav"),"narrator_saved":(ctx.get("narrator") or {}).get("saved"),"teller":None if ctx["settings"]["voice"] or ctx.get("narrator") else (teller(ctx) or {}).get("wav"),"logo":ctx.get("logo"),"music":(m if (m:=ctx.get("score")) and m["tags"]==music_key(ctx) else None) or ctx.get("song"),"subtitles":list(subtitles(ctx)) if f else [],"holds":holds(ctx),**{k:kept.get(k) for k in ("post","cover","review")},"file":f,"checked":ctx.get("checked") if built else None,"addon_plain":bool(ctx["settings"]["qc_check"] and addon_plain(ctx)),"built":built,"exports":[x for x in ctx.get("exports",[]) if x["film"]==f],"had":ctx.get("had",[]),"moved":[x["to"] for x in shifted(ctx)] if f else [],"status":status,"interrupted":None if job else interrupted(ctx,status,states),
            "cast":[{**c,"fits":first_voice(c["look"])} for c in ctx["cast"]],"tunes":[{"wav":t["wav"],"sec":t["sec"],"used":t["wav"]==(ctx.get("score") or {}).get("wav"),"told":{k:v for k,v in (t.get("told") or {}).items() if k!="of"} or None,"sung":t.get("sung")} for t in ctx["tunes"]],"references":with_klein(ctx),"auto":auto,"same":compared(ctx),
            "size":frame_size(ctx),**({} if brief else {"change_time":round(change_time(ctx)),"estimate":round(estimate(ctx)),"guessed":guessed(ctx,[s for s in ctx["scenes"] if to_render(ctx,s) or job and job.get("what") in ("take","animate","rest") and s["id"]==job.get("scene")]),"rev":mark(ctx)}),"scenes":scenes,
            "job":job and {"what":job.get("what"),"part":job.get("part"),"step":job["step"],"scene":job.get("scene"),"eta":left(ctx,job)}}
def interrupted(ctx, status, states):
    """What a crash or a power cut broke off, see begin(): {what, scene: where it goes on, again}, or None when nothing of it is missing. Nothing goes on by itself."""
    if not (b:=ctx.get("began")): return None
    what,sid,again=b["what"],b["scene"],b["again"]; ids=[s["id"] for s in ctx["scenes"]]
    if sid and sid not in ids+[c["id"] for c in ctx["cast"]]: return None  # deleted since then
    if what in ("take","animate","rest","change","mend"):  # each of its scenes gets one take; those that have it are not made again
        i=ids.index(sid); end=i+1
        while what=="rest" and end<len(ids) and ctx["scenes"][end]["continues"]: end+=1
        i+=max(0,sum(len(s["takes"]) for s in ctx["scenes"])-b["takes"])
        if i<end: sid=ids[i]; again=[again[0],{**again[1],"scene":sid}]
        elif not ctx.get("file"): return None
        else: what,sid,again="film",None,["render",{"what":"film","scene":"","text":"","who":[]}]  # only the film is still to be put together
    if what=="export": return {"what":what,"scene":None,"again":again} if status=="done" else None  # changed since then: it has to be updated first
    if what=="film":
        if status=="done": return None
        sid=next((s["id"] for s,state in zip(ctx["scenes"],states) if state!="ok"),None)
    return {"what":what,"scene":sid,"again":again}
def left(ctx, job):
    """Seconds until the job is done. A film is saved after every step, so what is missing and the time of the last save tell it."""
    if job.get("what")!="film": return max(0,round(job.get("eta",0)-time.time()))
    return max(0,round(estimate(ctx)-(time.time()-manifest(ctx["fid"]).stat().st_mtime)))

def card(ctx, job=None):
    v=view(ctx,job,brief=True); pics=[(s["takes"][s["take"]]["thumb"] if s["take"] is not None else s["image"]) for s in v["scenes"]]
    return {"fid":v["fid"],"title":v["title"],"status":v["status"],"mode":v["mode"],"file":v["file"],"size":v["size"],"brand":(v["brand"] or {}).get("id",""),"about":(v["synopsis"] or "")[:300],
            "thumb":next(filter(None,pics),None),"scenes":len(pics),"done":sum(s["state"]=="ok" for s in v["scenes"]),
            "seconds":round(sum(length(s["takes"][s["take"]]) if s["take"] is not None else s["seconds"] for s in v["scenes"])),
            "mtime":mtime(manifest(v["fid"]))}

# ---------------- the user's own pictures, videos, music and voice ----------------
def prepare(ctx, use, raw, name, ids=()):
    """Turn an uploaded file into what the film needs; slow, so it runs before attach() and without the lock.
    use: picture (or video; for a scene), end (picture a scene arrives at), sketch (how a scene's picture is composed, see layout.py), cast (picture of a cast member), recording (a scene's
    narration), follow (a video that shows a scene's people how to move), music, logo, voice (a sample of the narrator, or of a cast member), sound (a piece anywhere under the film). ids: the scenes or sounds of the user's own in whose place it goes, see in_place."""
    kind=P.probe(raw)[0]; by=made.given(raw,{"music":"music","sound":"effects","voice":"voice","recording":"voice"}.get(use) or ("video" if kind=="video" else "pictures"))  # before the file is moved
    return {**prepared(ctx,use,raw,name,ids),"credits":by}
def prepared(ctx, use, raw, name, ids=()):
    fid=ctx["fid"]; tag=f"{fid}_{uuid.uuid4().hex[:6]}"; name=(name or "your file")[:120]; kind,sound=P.probe(raw); src=origin.source(origin.who(raw))  # the file is written anew, and what it says about itself goes with it
    if use=="follow":
        if kind!="video": raise ValueError("There is no video in this file.")
        clip=OUTDIR/f"{tag}_follow.mp4"; P.ff("-i",raw,"-t","30","-an","-vf",P.even(raw)+"scale='trunc(min(1280,iw)/2)*2':-2,setsar=1,"+(P.sdr(raw) or "null"),"-c:v","libx264","-pix_fmt","yuv420p","-preset","fast","-crf","18",clip)  # no scene is longer
        sec=P.ff_dur(clip); return {"clip":clip.name,"name":name,"sec":sec,"thumb":P.frame_at(clip,sec/2,OUTDIR/f"{tag}_follow.jpg").name}
    if use not in ("picture","end","cast","logo","sketch"):
        if not sound: raise ValueError("There is no sound in this file.")
        wav=(P.own_voice if use=="voice" else P.own_sound)(raw, OUTDIR/f"{tag}_{use}.wav"); src and origin.put(wav,src)
        new={"wav":wav.name,"name":name,"sec":P.ff_dur(wav)}; speeds={x["id"]:x.get("speed",1) for x in ctx.get("sounds",[]) if x["id"] in ids}
        paced={k:stretch.fit({**new,"from":0,"len":new["sec"]},new["sec"],k,lambda: OUTDIR/f"{tag}_{uuid.uuid4().hex[:6]}_sound.wav")[0] for k in {*speeds.values()} if k!=1}
        return {**new,**({"places":{i:{**new,**{a:b for a,b in paced.get(k,{}).items() if a in ("wav","sec","base","speed")}} for i,k in speeds.items()}} if speeds else {})}
    size=P.ff_size(raw) if kind in ("image","video") else (1,1)
    if kind=="image": pic=P.own_photo(raw, OUTDIR/f"{tag}.png",clear=use=="logo"); src and origin.put(pic,src); return {"image":pic.name,"shape":size[0]/size[1],**({"name":name} if use=="logo" else {})}
    if kind!="video" or use!="picture": raise ValueError("There is no picture in this file." if kind!="video" else "Choose a picture here, not a video.")
    snd=P.own_sound(raw, OUTDIR/f"{tag}_sound.wav") if sound else None
    t={"source":f"{tag}_source","sound":snd and snd.name,"follows":None,"qc":None,"lines":min(size),"shape":size[0]/size[1]}
    made={}; places={}
    for s in [s for s in ctx["scenes"] if s["id"] in ids and swaps(s)] or [None]:  # pieces of one clip share the new one
        like=heritage(s,P.ff_dur(raw),t["shape"]) if s else {}; key=json.dumps(like,sort_keys=True)
        if key not in made:
            x={**t,**like}; fit(ctx,x,raw); x["length"]=x["sec"]; x["image"]=P.frame_at(OUTDIR/x["clip"],0,OUTDIR/f"{tag}{len(made) or ''}.png").name
            if x["sound"] and like.keys()&{"speed","pace"}: resound(ctx,x,x["sound"])
            made[key]=x
        if s: places[s["id"]]=made[key]
    os.replace(raw, OUTDIR/t["source"])  # kept: another film format is cut from the original again
    t=next(iter(made.values())); return {"image":t["image"],"take":t,**({"places":places} if places else {})}

def swaps(s):
    """The scene shows a photo or video of the user's own as it is, so that another file can take its place."""
    return own_take(s) or bool(s["own"] and s["photo"])
def heritage(s, sec, shape):
    """What a new photo or video takes over from the one in whose place it goes: speed, how it lies in the frame when it has the same shape (width/height; another one was filmed otherwise), and how time runs in it, when its seconds are enough for that."""
    t=s["takes"][s["take"]] if own_take(s) else {}; was=t.get("shape") if t else (s.get("shape") or {}).get(s["image"]); how=by_user(t) if t else {"fit":s["fit"],**placing(s)}
    same={k:v for k,v in how.items() if k=="fit" or was and abs(math.log(shape/was))<.03}
    if not t: return same
    if "speed" in t: same["speed"]=t["speed"]
    sec/=t.get("speed",1)
    if t.get("pace") and sec>t["plain"]["sec"]-.05: same|={**{k:t[k] for k in ("pace","sync","effects") if k in t},"plain":{},"sec":sec}
    return same
def begins_at(a, long, sec):
    """Where a new file of sec seconds begins in the place of a piece that began at second a and lasted long: at the same second; so that its end is seen, when it is too short for that; at its start when all of it is shorter."""
    return a if a+long<=sec+.05 else max(0,sec-long)
def in_place(s, new):
    """Another photo or video of the user's own where a scene shows one: as long as before when there is enough of it, and all that lies on the scene stays. The video before stays as a take."""
    t=copy.deepcopy(new.get("places",{}).get(s["id"]) or new.get("take")); old=s["takes"][s["take"]] if own_take(s) else None
    a,long=(ends(old if t and t.get("pace") else even_time(old))[0],length(old)) if old else (0,s["seconds"]); like=None if t else heritage(s,0,new["shape"]); s.update(image=new["image"],continues=False)
    if t:
        a=begins_at(a,long,t["sec"]); trim(t,(a,max(0,t["sec"]-a-long))); s["takes"].append(t); s.update(image=t["image"],take=len(s["takes"])-1,stale=False,photo=False); return
    s["shape"]={**(s.get("shape") or {}),new["image"]:new["shape"]}; s["placed"]={**s.get("placed",{}),new["image"]:planner.lying(like)}
    if old: s.update(photo=True,seconds=round(max(.5,min(60,long)),2),fit=like["fit"],take=None,stale=False)
    else: s["stale"]=bool(s["takes"])
def sound_in_place(x, new):
    """Another sound where one of the user's lies: at the same second, as loud, and as long as before when there is enough of it."""
    new=new.get("places",{}).get(x["id"],new); a=begins_at(x["from"],x["len"],new["sec"])
    for k in ("base","speed"): x.pop(k,None)
    x.update({**{k:v for k,v in new.items() if k!="places"},"from":round(a,3),"len":round(min(x["len"],new["sec"]-a),3)})

def in_source(t, at):
    """The second of the user's own video that is seen at this second of its take."""
    return (pace.back(t["pace"],even_time(t)["sec"],at) if t.get("pace") else at)*t.get("speed",1)
def uncut(ctx, sid, at):
    """All of the user's own video, as it came, at this second of the scene's take: a JPEG of at most 1280 dots."""
    s=next((s for s in ctx["scenes"] if s["id"]==sid),None)
    if not s or not own_take(s): raise KeyError(sid)
    t=s["takes"][s["take"]]; src=OUTDIR/t["source"]; out=OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_uncut.jpg"
    try: return P.frame_at(src,max(0,min(in_source(t,at),P.ff_dur(src)-.1)),out,"scale='min(1280,iw)':'min(1280,ih)':force_original_aspect_ratio=decrease,").read_bytes()
    finally: out.unlink(missing_ok=True)
def glimpse(ctx, sid, at):
    """What a scene's take shows at this second of it, in the look of the film and without words: a JPEG of at most 1280 dots."""
    s=next((s for s in ctx["scenes"] if s["id"]==sid),None); t=s and take(ctx,s)
    if not t: raise KeyError(sid)
    clip=OUTDIR/t["clip"]; out=OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_seen.jpg"; look=finish.graph(levels.look(ctx,s),*P.ff_size(clip),"","")
    try: return P.frame_at(clip,max(0,min(at,t["sec"]-.1)),out,(look and look+",")+"scale='min(1280,iw)':'min(1280,ih)':force_original_aspect_ratio=decrease,").read_bytes()
    finally: out.unlink(missing_ok=True)
def still(ctx, sid, at, out):
    """The picture that a scene's take shows at this second, as the file out. Returns what the photo of it takes over from the scene; attach() sets it. A video of the user's own gives it at its own size."""
    s=next((s for s in ctx["scenes"] if s["id"]==sid),None)
    if not s: raise KeyError(sid)
    if not (t:=clip_of(ctx,s)): raise ValueError("Render this scene first.")
    fps=t.get("fps",32); at=(int(max(0,min(at,t["sec"]-1/fps))*fps+.01)-.5)/fps  # ffmpeg takes the first picture after it
    for src,sec in ([(t["source"],in_source(t,at))] if original(t) else [])+[(t["clip"],at)]:
        P.ff("-ss",f"{max(0,sec):.5f}","-i",OUTDIR/src,"-map","0:v:0","-vf",P.even(OUTDIR/src)+(P.sdr(OUTDIR/src) or "null"),"-frames:v","1",out)
        if out.is_file(): break  # the user's video can be shorter than its clip, which holds the last picture
    if who:=origin.source(seen_from(ctx,s,t)): origin.put(out,who)
    return {"of":sid,"fit":t.get("fit",""),**(planner.lying(t) if src!=t["clip"] else {})}

def fit(ctx, t, src, sec=0):
    """(Re)make the clip of an uploaded video in the film's format, at its speed and with time running in it as its points say, at least sec long."""
    w,h=frame_size(ctx); t["blur"]=shown_whole(ctx,t.get("fit"),lies(t.get("shape"),t)); name=f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_own"
    fps=ctx["settings"]["fps"]; clip=plain=P.own_clip(src, w, h, OUTDIR/f"{name}.mp4", 0 if t.get("pace") else sec, fps, t.get("speed",1), t["blur"], **as_laid(t)); d=P.ff_dur(clip); old=(even_time(t) or {}).get("clip")
    if t.get("pace"): t["plain"]={**{k:v for k,v in t["plain"].items() if k!="ends"},"clip":clip.name,"thumb":P.frame_at(clip,d/2,OUTDIR/f"{name}.jpg").name,"sec":d,"length":d}; name+="_paced"; clip=pace.film(clip,OUTDIR/f"{name}.mp4",t["pace"],fps,sec); d=P.ff_dur(clip)
    t.update(clip=clip.name, thumb=P.frame_at(clip, d/2, OUTDIR/f"{name}.jpg").name, size=[w,h], sec=d, fps=fps); trim(t,t.get("trim"))
    if old: renamed(ctx,old,plain.name)
def resound(ctx, t, sound):
    """The sound of the user's video (its file, as it came) at the speed of this take, and along with its picture where time changes in it."""
    new=lambda: OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_sound.wav"; k=t.get("speed",1); t["sound0"]=sound; t["sound"]=sound if k==1 else P.paced(OUTDIR/sound,k,new()).name
    if t.get("pace"):
        t["plain"]={**t["plain"],"sound":t["sound"]}
        if t.get("sync"): t["sound"]=pace.sound(OUTDIR/t["sound"],new(),t["pace"],t["plain"]["sec"]).name
def renamed(ctx, old, new):
    """The same picture under a new name: what continues it still does."""
    for s in ctx["scenes"]:
        for x in s["takes"]:
            if x["follows"]==old: x["follows"]=new
            if x.get("leads",[0])[0]==old: x["leads"][0]=new

def recut(j, ctx, s, what, value):
    """Another take of the user's video: faster or slower (speed), seen whole or filling the frame (fit), or lying in it as value says (place: {"fit"} and what planner.lying knows). One that was made before is used again. What is trimmed off stays off."""
    t=s["takes"][s["take"]]
    if what=="speed": t=even_time(t); new={**t,what:value}
    else:  # now the user says how it lies, and no longer "upright"
        b=t.get("better"); new={k:v for k,v in t.items() if k not in ("better",*LAID)}|(by_user(t)|{"fit":value} if what=="fit" else value)
        if b and "fit" in b: b={k:v for k,v in b.items() if k not in ("fit","aim")}|{"kinds":[k for k in b["kinds"] if k!="upright"]}
        if b and b["kinds"]: new["better"]=b
    k=t.get("speed",1)/new.get("speed",1); n=next((n for n,x in enumerate(s["takes"]) if made_of(x)==made_of(new) and x["size"]==frame_size(ctx) and (OUTDIR/x["clip"]).is_file()),None)
    if n is None:
        P.check_stop(); j["step"]="Fitting your video"
        if what=="speed":
            for x in ("lead","said","small"): new.pop(x,None)
            if t.get("sound"): resound(ctx,new,t.get("sound0") or t["sound"])
        new.pop("trim",None); fit(ctx,new,OUTDIR/new["source"]); new["length"]=new["sec"]; n=len(s["takes"]); s["takes"].append(new)
    trim(s["takes"][n],[x*k for x in ends(t)]); s["take"]=n; s["stale"]=False

def may_pace(ctx, s, points):
    """The points for repace(), in their bounds. ValueError, in words for the user, when time cannot run differently in this scene."""
    t=even_time(clip_of(ctx,s))
    if not t: raise ValueError("Render this scene first.")
    points=pace.checked(points,t["sec"])
    if points and t.get("lead"): raise ValueError("The lips follow the voice in this scene, so time runs evenly in it.")
    if points and not t.get("source") and (say:=saying(ctx,s))>(sec:=pace.lasts(points,t["sec"])): raise ValueError(f"The voice in this scene needs {say:.1f} seconds, and the scene would last only {sec:.1f}.")
    return points
def repace(j, ctx, s, points, sync=True):
    """Another take in which time runs as the points say (pace.py), also of a video that a model made; without points the take as it was. It keeps that one beside it (`plain`), and every change starts from there.
    sync: the sound of the clip and the scene's effects slow down with the picture. Voice, music and the sound of the place never do."""
    points=may_pace(ctx,s,points); old=even_time(clip_of(ctx,s)); a,b=ends(old); j["scene"]=s["id"]
    n=next((n for n,x in enumerate(s["takes"]) if (OUTDIR/x["clip"]).is_file() and (x.get("pace") or [])==points and even_time(x)["clip"]==old["clip"] and (not points or x["sync"]==sync)),None)
    if n is None:
        P.check_stop(); j["step"]="Changing the time"; new=old
        if points:
            name=f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}_paced"; wav=lambda: OUTDIR/f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}_paced.wav"; x=s.get("sfx") or {}
            clip=pace.film(OUTDIR/old["clip"],OUTDIR/f"{name}.mp4",points,old.get("fps",32),tell=lambda part: j.__setitem__("step","Drawing the pictures in between"+(f", {part}" if part else ""))); sec=P.ff_dur(clip)
            new={**{k:v for k,v in old.items() if k!="trim"},"pace":points,"sync":sync,"plain":{k:old[k] for k in ("clip","thumb","sec","length","sound") if k in old},"clip":clip.name,"thumb":P.frame_at(clip,sec/2,OUTDIR/f"{name}.jpg").name,"sec":sec}
            if "length" in old: new["length"]=sec
            if old.get("sound"):
                new["sound0"]=old.get("sound0") or old["sound"]
                if sync: new["sound"]=pace.sound(OUTDIR/old["sound"],wav(),points,old["sec"]).name
            if x.get("wav") and (OUTDIR/x["wav"]).is_file():  # the same effects, not others
                y=pace.sound(OUTDIR/x["wav"],wav(),points,old["sec"]) if sync else None
                if not sync and x["sec"]<sec: y=wav(); stretch.longer(OUTDIR/x["wav"],y,sec)
                if y: new["effects"]=[{"of":x["wav"],"wav":y.name,"sec":P.ff_dur(y)}]
            by=credit(ctx,old["clip"]); by and keep_credit(ctx,clip.name,by)
        n=len(s["takes"]); s["takes"].append(new)
    t=s["takes"][n]; s["take"]=n
    if points: trim(t,(a and pace.there(points,old["sec"],a),b and t["sec"]-pace.there(points,old["sec"],old["sec"]-b))); t["plain"]["ends"]=[ends(t),[a,b]]
    else: trim(t,(a,b))

def attach(ctx, use, sid, new, at=-1, also=()):
    """Put a prepared upload in the film. A picture or video without a scene goes to the first empty scene, or a new one; with at: to a new one at this place. For a scene that shows the user's own already it takes the place
    of that one, as a sound does with sid; also: more of them, such as the other pieces of the same clip."""
    by=new.pop("credits",None)
    if "still" in new: s=next((s for s in ctx["scenes"] if s["id"]==new["still"]["of"]),None); by=s and s["takes"] and taken_by(ctx,s,s["takes"][s["take"]])
    for f in (new.get("image"),new.get("wav"),(new.get("take") or {}).get("source")) if by else (): keep_credit(ctx,f,by) if f else None
    if use=="music": ctx["song"]=new; ctx["settings"]["music"]=True; return
    if use=="sound" and sid:
        if not any(x["id"]==sid for x in ctx.get("sounds",[])): raise KeyError(sid)
        for x in ctx["sounds"]:
            if x["id"]==sid or x["id"] in also: sound_in_place(x,new)
        return
    if use=="sound":
        if len(ctx.setdefault("sounds",[]))>=SOUNDS_MAX: raise ValueError(f"A film can have {SOUNDS_MAX} sounds of your own.")
        ctx["sounds"].append({"id":uuid.uuid4().hex[:6],**new,"at":round(max(0,min(36000,at)),3),"from":0,"len":new["sec"],"vol":100,"talk":False,"fade":False}); return
    if use=="voice" and not sid: narrate(ctx,new); ctx["settings"]["voice"]=""; return
    if use=="logo":
        ctx["logo"]=new
        if not ctx["settings"]["card"]: ctx["settings"]["logo_at"]=ctx["settings"]["logo_at"] or "top right"  # it should be seen somewhere
        return
    if use in ("voice","cast"):
        c=member(ctx,sid)
        if use=="voice": c.update(sample=new,voice="")
        else: c.update(image=new["image"],own=True); redrawn(ctx,c)
        return
    empty=[s for s in ctx["scenes"] if not (s["visual"] or s["image"] or s["takes"])]; at=int(at) if 0<=at<len(ctx["scenes"]) else len(ctx["scenes"])
    s=next((s for s in ctx["scenes"] if s["id"]==sid),None) if sid else empty[0] if empty and "still" not in new and (at==len(ctx["scenes"]) or len(ctx["scenes"])==1) else None
    if not s:
        if sid or use!="picture": raise KeyError(sid)
        s=new_scene(); ctx["scenes"].insert(at,s)
    if use=="recording": s["narr"]={"own":new["name"],"key":None,"wav":new["wav"],"sec":new["sec"]}; ctx["settings"]["narrate"]=True; return
    if use=="follow": s.update(follow=new,photo=False,seconds=max(2,min(30,round(new["sec"])))); outdate(s,picture=False); return
    if use=="end": s.update(end=new["image"],end_own=True); outdate(s,picture=False); return
    if use=="sketch":
        s["sketch"]={"image":new["image"],**layout.checked(new.get("said"),{c["id"] for c in ctx["cast"] if c["kind"]=="person"})}; s["cast"]+=[w for w in s["sketch"]["who"] if w and w not in s["cast"]]; outdate(s); return
    if sid and swaps(s):
        for x in ctx["scenes"]:
            if x is s or x["id"] in also and swaps(x): in_place(x,new)
        return
    s["image"]=new["image"]; s["own"]=True; image_changed(s)
    if "shape" in new: s["shape"]={new["image"]:new["shape"]}
    if not sid and "take" not in new: s["photo"]=ctx["mode"]=="edit"
    if x:=new.get("still"):
        s.update(photo=True,seconds=2,fit=x["fit"],placed={new["image"]:planner.lying(x)})
        for y in ctx["scenes"][at+1:at+2]:  # it goes on from the still picture now
            y["continues"]=False
            if y["id"]==x["of"]: s["enter"],s["enter_sec"],y["enter"]=y["enter"],y["enter_sec"],""
    if "take" in new: s["takes"].append(new["take"]); s["take"]=len(s["takes"])-1; s["stale"]=False

# ---------------- the disk ----------------
DENSE = {"take":.04,"large":.05,"step":.2,"film":.05}  # bytes for a pixel of a frame, measured with x264 on a generated film: a take, one made larger, the joined film on its way (nearly without loss, with film grain), the finished film
def need(ctx, again=()):
    """About how many bytes a render writes, all that is there at the same time. again: ids of scenes that are made once more although they fit."""
    st=ctx["settings"]; w,h=frame_size(ctx); W,H=P.larger(w,h,n) if (n:=lines(ctx)) else (w,h); short=LARGE.get(st["upscale"],0); area=max(w*h,short*short*max(w,h)/min(w,h)); size=long=0
    twice=2 if st["qc_check"] and st["autofix"] else 1  # a weak scene is made again
    for s in ctx["scenes"]:
        t=clip_of(ctx,s); new=to_render(ctx,s) or s["id"] in again; sec=s["seconds"] if new or not t else t["sec"]; long+=sec
        if new and not own_take(s): size+=sec*w*h*DENSE["take"]*twice
        if n and (new or not t or not large(ctx,t).is_file()): size+=sec*W*H*DENSE["large"]
    long+=titles.card_sec(st); size+=long*(2*W*H*DENSE["step"]+area*DENSE["film"])
    return round(size*st["fps"]+long*1e6)  # and a megabyte of sound for each second

ONLY_NAMED = ("heard","follows","leads","edges","built","notes","same","before","vet")  # here a file is only named, to compare it: it need not be there
def shows(x):
    """The names of all files that something in the manifest needs."""
    if isinstance(x,str): return {x}
    return set().union(*(shows(y) for y in ([v for k,v in x.items() if k not in ONLY_NAMED] if isinstance(x,dict) else x))) if isinstance(x,(dict,list)) else set()
def unused(ctx):
    """(the film without the takes that it does not show, the files that only those needed, how many takes that are). With them go removed scenes, which only undo knows, and larger versions of clips that the film as it is set now is not made from."""
    kept=copy.deepcopy(ctx); gone=kept.pop("removed",[]); lost=sum(len(s["takes"]) for s in gone)
    for s in kept["scenes"]:
        s["numbered"]=number(s); s.pop("before",None); n=s["take"]; drop=[t for i,t in enumerate(s["takes"]) if i!=n]; gone=gone+drop; lost+=len(drop)
        if n is not None: s.update(takes=[s["takes"][n]],take=0)
        else: s["takes"]=[]
    stay=shows(kept)|shows(beside(ctx["fid"])); made={large(kept,t).name for s in kept["scenes"] if lines(kept) and (t:=take(kept,s))}
    every={c for c in shows(gone)|stay if c.endswith(".mp4")}; big={f"{c[:-4]}_{size}.mp4" for c in every for size in ("large",*LARGE.values())}
    names={credit_key(ctx,f) for f in stay|made}|{"writer"}; kept["credits"]={k:v for k,v in kept.get("credits",{}).items() if k in names}
    return kept,[f for n in sorted((shows(gone)|big)-stay-made) if re.fullmatch(rf"{ctx['fid']}_[\w.-]+",n) and (f:=OUTDIR/n).is_file()],lost
def clear_out(ctx):
    """Delete for good what unused() finds. Returns (the film, the bytes that are free now); a file that is open in another program stays."""
    kept,files,_=unused(ctx); save(kept); size=0  # first the film that does not name them any more
    for f in files:
        n=f.stat().st_size; rid(f); size+=n*(not f.exists())
    return kept,size

# ---------------- rendering (j = the job the UI follows: step, scene, eta) ----------------
def _retry(fn, n=2):
    for a in range(n):
        try: return fn()
        except Exception as e:
            if a==n-1 or isinstance(e,(P.Wandered,P.engines.Fell)): raise
            print("retrying after:", repr(e)[:300]); time.sleep(2)

def first_said(ctx, key, just=()):
    """The film's first recording in the voice and language of this narr_key, or None. A normal one if there is one: a copy of a whisper whispers. just: recordings that are not in the film yet."""
    said=[{**x,"wav":x.get("plain") or x["wav"]} for x in [n for s in ctx["scenes"] for n in recorded(s)]+list(just) if not (x.get("own") or x.get("parts")) and x["key"][1:3]==key[1:3]]
    return min((x for x in said if (OUTDIR/x["wav"]).is_file()),key=lambda x: "how" in (x["key"][3:] or [{}])[0],default=None)

def words_in(ctx, s, like):
    """What is said in the recording that this line's voice is copied from, for g_voice; nothing when nobody knows, or when the user chose ZONOS3-Mini for the narrator."""
    words=like and (like.get("said") or "how" not in (like.get("key",[])[3:] or [{}])[0] and like.get("key",[""])[0])
    return {"words":words} if words and (says(ctx,s) or not steady(ctx)) else {}
def voice_file(ctx, s): return OUTDIR/f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}_voice.wav"
def lines_of(n):
    """A scene's recording as the recordings of its lines."""
    return [{k:v for k,v in p.items() if k!="at"} for p in n.get("parts") or [n]] if n and not n.get("own") else []
def voices(s):
    """Every version of every line in the scene, the oldest first; one of each is in the film (s["narr"])."""
    return s.get("voices") or lines_of(s.get("narr"))
def together(ctx, s, parts):
    """The recordings of a scene's lines as what is said in it: one after the other, in one file."""
    if len(parts)==1: return parts[0]
    at=0; laid=[]
    for p in parts: laid.append({**p,"at":round(at,3)}); at+=p["sec"]+ANSWER
    wav=voice_file(ctx,s); heard=[P.read_wav(OUTDIR/p["wav"]) for p in parts]; rests=[wav.with_suffix(f".{i}.wav") for i in range(len(parts)-1)]
    try:
        for f,a,b in zip(rests,heard,heard[1:]): P.write_wav(f,P.between(a,b,ANSWER))  # in digital silence the room of the recordings would stop
        P.build_track([x for p,r in zip(parts,[*rests,None]) for x in ((OUTDIR/p["wav"],p["sec"]),(r,ANSWER))], at-ANSWER, wav)
    finally: [P.rid(f) for f in rests]
    return {"key":narr_key(ctx,s),"wav":wav.name,"sec":P.ff_dur(wav),"parts":laid,**({"again":True} if any(p.get("again") for p in parts) else {})}
def room(ctx, s):
    """Seconds that may be said in the scene without another take."""
    t=clip_of(ctx,s); return max(s["narr"]["sec"],t["sec"]-(t.get("lead") or 0)) if t else float("inf")
def line_versions(ctx, s):
    """The versions of each line that can go into the film as it is, in the order in which they are said."""
    if recording(s) or not current(ctx,s): return []
    now=lines_of(s["narr"]); free=room(ctx,s)-s["narr"]["sec"]
    return [[{"wav":x["wav"],"sec":x["sec"]} for x in voices(s) if x["key"]==n["key"] and x["sec"]<=n["sec"]+free+.01 and (OUTDIR/x["wav"]).is_file()] for n in now]
def chosen_voices(ctx, e):
    """The scenes in which this edit, which edit() has applied, wants other versions of the lines: [(scene, their recordings)]. Nothing is changed yet, put_voice() does that."""
    return [(s,parts) for s,x in zip(ctx["scenes"],e.get("scenes") or []) if isinstance(x.get("spoken"),list) and (parts:=other_voices(ctx,s,x["spoken"]))]
def other_voices(ctx, s, wavs):
    """The recordings with these names, one for each line of the scene. None when they are in the film already, when a name is no version of its line, or when the lines are too long together."""
    can=line_versions(ctx,s); now=lines_of(s.get("narr"))
    if len(wavs)!=len(can) or wavs==[n["wav"] for n in now] or any(w not in [x["wav"] for x in c] for w,c in zip(wavs,can)): return
    parts=[next(x for x in voices(s) if x["wav"]==w) for w in wavs]
    return parts if sum(p["sec"] for p in parts)+ANSWER*(len(parts)-1)<=room(ctx,s)+.05 else None
def still_there(ctx, s, now):
    """Whether undo can bring back what was said at s: its lines are still among the versions."""
    kept={x["wav"] for x in voices(now)}; parts=lines_of(s.get("narr"))
    if not parts or not all(p["wav"] in kept and (OUTDIR/p["wav"]).is_file() for p in parts): return False
    if not (OUTDIR/s["narr"]["wav"]).is_file(): s["narr"]={**together(ctx,s,parts),"key":s["narr"]["key"]}
    return True
SPARE = set()  # recordings that wait for whisper to say whether the next try is better: they are no version yet and push none out, see listened()
def put_voice(ctx, s, n):
    """What is said in the scene has this recording now. The last versions of each line stay; the files of the others go."""
    had=voices(s); old=[] if (s.get("narr") or {}).get("own") else recorded(s); now=lines_of(n); every=had+[x for x in now if x["wav"] not in {o["wav"] for o in had}]
    keep={x["wav"] for x in now}|{x["wav"] for k in now for x in [x for x in every if x["key"]==k["key"] and x["wav"] not in SPARE][-VERSIONS:]}|SPARE
    s["narr"]=n; keep_voices(ctx,s,[x for x in every if x["wav"] in keep],old+had)
def keep_voices(ctx, s, these, had):
    """Only these versions of the scene's lines stay, and the files that they need: a line may speak like the first recording, which is its "plain" then."""
    s["voices"]=these; save(ctx); files=lambda these: {o[k] for o in these for k in ("wav","plain") if o.get(k)}
    for f in files(had)-files(recorded(s)+these): discard(f)
def current(ctx, s):
    n=s.get("narr"); return bool(n and n["key"]==narr_key(ctx,s) and (OUTDIR/n["wav"]).is_file())
def steady(ctx): return ctx["settings"]["reader"]=="steady"
def tell(j, ctx, s):
    """Make the voice of a narrator whom nobody chose, from a description of how this film is told. It says the first lines of the
    film, or a longer sentence where those are short: a voice copied from one word has no melody."""
    said=" ".join(x["narration"] for s in ctx["scenes"] for x in turns(s) if not x["speaker"]); words=said if len(said)<=240 else said[:240].rsplit(" ",1)[0]
    if len(words)<80: words=SAMPLE.get(ctx["settings"]["lang"],words)
    P.check_stop(); j["scene"]=s["id"]; j["step"]="Finding the narrator's voice"; wav=OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_teller.wav"
    os.replace(_retry(lambda: P.g_voice(words,instruct=tone(ctx)[0],steady=False,lang=ctx["settings"]["lang"])),wav)
    ctx.setdefault("tellers",[]).append({"wav":wav.name,"sec":P.ff_dur(wav),"made":tone(ctx),"said":words}); save(ctx)  # the earlier ones stay: undo asks for them
BREATH = 300  # letters that are spoken at once: with more the engine loses its way
def breaths(ctx, scenes):
    """The narrator's lines that are still to be said and can be said in one breath with those beside them: [(all of them, the ones to be said)]."""
    row=ctx["scenes"]; st=ctx["settings"]
    def plain(s): x=turns(s); return len(x)==1 and not x[0]["speaker"] and not x[0].get("how") and not recording(s)
    def fits(a, b): return sum(len(turns(s)[0]["narration"])+1 for s in row[a:b])<=BREATH
    new=[any(s is x for x in scenes) and plain(s) and not current(ctx,s) for s in row]; i=0
    if not st["narrate"] or st["voice_effect"]: return  # an effect fills the rests that the lines are cut at
    while i<len(row):
        j=i+1
        if new[i]:
            while j<len(row) and new[j] and fits(i,j+1): j+=1
            a=i-1 if i and plain(row[i-1]) and fits(i-1,j) else i; b=j+1 if j<len(row) and plain(row[j]) and not new[j] and fits(a,j+1) else j
            if b-a>1: yield row[a:b],row[i:j]
        i=j
def in_one_breath(j, ctx, all_, new):
    """Say these lines together and keep the new ones. Nothing happens when they cannot be told apart: then each is said alone."""
    key=narr_key(ctx,new[0]); sample,_,more=voice_of(ctx,new[0]); like=sample or first_said(ctx,key)
    if not like: return
    P.check_stop(); j["scene"]=new[0]["id"]; j["step"]="Recording narration"
    with made.noting() as by: files=_retry(lambda: P.g_lines([turns(s)[0]["narration"] for s in all_],OUTDIR/like["wav"],**more,**words_in(ctx,new[0],like),steady=steady(ctx) or bool(says(ctx,new[0])),lang=ctx["settings"]["lang"])) or ()
    for s,f in zip(all_,files):
        if not any(s is x for x in new): discard(f.name); continue
        found=tested(ctx,s,f,OUTDIR/like["wav"])
        if found and found["proof"]["weak"] and tries(ctx): discard(f.name); continue  # said alone then, see narration()
        wav=voice_file(ctx,s); os.replace(f,wav); keep_credit(ctx,wav.name,made.got(by)); put_voice(ctx,s,{"key":narr_key(ctx,s),"wav":wav.name,"sec":P.ff_dur(wav),**found})
def tries(ctx):
    """How often a weak line is said again by itself."""
    st=ctx["settings"]; return st["qc_retries"] if st["qc_check"] and st["autofix"] else 0
def tested(ctx, s, wav, like=None, plain=None):
    """What the sound of a new recording says about it, to be kept with it: {proof: {looked, weak: faults}}; {} when the film is not checked. The words are looked at later, see listened(). like: the recording whose voice it copies. plain: the same recording without its effect."""
    if not ctx["settings"]["qc_check"]: return {}
    how=acted(ctx,s); effect=ctx["settings"]["voice_effect"]; c=says(ctx,s); a=P.read_wav(plain if plain and not how else wav)  # beside an acted line lies the voice it copies
    weak=proof.sound(a,bool(how)) if not (how and effect) else []; now=0 if re.search("whisper|fısıl",how,re.I) else P.height(a)
    if not any(x["what"]=="silent" for x in weak): weak+=proof.person(now,P.height(P.read_wav(like)),bool(how)) if like else proof.unfit(now,first_voice(c.get("manner") or "") or first_voice(c["look"])) if c and not c["voice"] and not how else []
    return {"proof":{"looked":["sound","voice"],"weak":weak}}
def record(j, ctx, s, just, spent=0):
    """One line, spoken; a weak recording once more, as often as the film says, and the best one stays. just: the lines of the same scene that were recorded before it. spent: how often it was said by itself already."""
    best=None
    for n in range(spent,max(spent,tries(ctx))+1):
        try: new=spoken_once(j,ctx,s,just)
        except Exception:
            if not best: raise
            best["proof"]["again"]=n; break  # a try that fails does not cost the recording that is there
        if "proof" in new: new["proof"]["again"]=n
        if not best or proof.worth(new["proof"]["weak"])<proof.worth(best["proof"]["weak"]): best,new=new,best
        if new: [discard(new[k]) for k in ("wav","plain") if new.get(k)]; best["proof"]["again"]=n
        if "proof" not in best or not best["proof"]["weak"]: break
    return best
def spoken_once(j, ctx, s, just):
    P.check_stop(); j["step"]="Recording narration"; key=narr_key(ctx,s); sample,_,more=voice_of(ctx,s)
    # speak like the sample, or keep the voice of the film's first recording of this person
    like=(x:=sample or first_said(ctx,key,just)) and OUTDIR/x["wav"]; more={**more,**words_in(ctx,s,x)}
    if not (c:=says(ctx,s)): more={**more,"steady":steady(ctx)}
    elif not like and (new:=c.get("manner") or first_voice(c["look"])): more={**more,"instruct":new}
    wav=voice_file(ctx,s); plain={}
    if "effect_preset" in more or "how" in more: plain={"plain":wav.with_suffix(".plain.wav")}
    with made.noting() as by: os.replace(_retry(lambda: P.g_voice(s["narration"],like,**more,**plain,lang=ctx["settings"]["lang"])), wav)
    keep_credit(ctx,wav.name,made.got(by))
    return {"key":key,"wav":wav.name,"sec":P.ff_dur(wav),**{k:f.name for k,f in plain.items()},**tested(ctx,s,wav,like,plain.get("plain"))}

ANSWER = 0.35  # seconds between two lines of a scene
def shorter(made, most):
    """Recordings that together are longer than most seconds are said a little faster: the picture they belong to stays."""
    rest=ANSWER*(len(made)-1); sec=sum(n["sec"] for n in made)
    if sec+rest<=most: return
    for n in made: f=OUTDIR/n["wav"]; fast=f.with_name(f"{f.stem}_fast.wav"); P.ff("-i",f,"-af",f"atempo={sec/max(.5,most-rest)+.01:.4f}",fast); os.replace(fast,f); n["sec"]=P.ff_dur(f)
def narration(j, ctx, s, again=(), spent={}):
    """(wav, seconds) of what is said in a scene, each line made once per text, language and voice; (None, 0) if nothing is. again: the numbers of the lines to say once more, although they fit. spent: see record(), by the number of the line."""
    n=recording(s); said=turns(s)
    if not ctx["settings"]["narrate"] or not (n or said): return None,0
    if n: return OUTDIR/n["wav"], n["sec"]
    n=s.get("narr"); fits=current(ctx,s)
    if again or not fits:
        old=lines_of(n); made={}; just=[]
        for i,x in sorted(enumerate(said),key=lambda x: bool(acted(ctx,x[1]))):  # acted lines last, see narrations
            k=narr_key(ctx,x); made[i]=None if i in again else next((o for o in old if o["key"]==k and (OUTDIR/o["wav"]).is_file()),None)
            if made[i]: continue
            o=made[i]=record(j,ctx,x,just,spent.get(i,0)); just.append(o)
            if i not in again: continue
            o["again"]=True; a=None if voice_of(ctx,x)[0] else first_said(ctx,k)
            calm=lambda x: "how" not in (x["key"][3:] or [{}])[0]
            if a and (calm(a) or not calm(o)) and a["wav"] in {p[f] for p in recorded(s) for f in ("wav","plain") if p.get(f)}:  # who has no sample speaks like their first recording: it stays, or each time would be a copy of a copy
                if o.get("plain"): discard(o["plain"])
                o["plain"]=a["wav"]
                if words:=a.get("said") or calm(a) and a["key"][0]: o["said"]=words  # what is said in that file, which may be another line's; nobody knows it for an acted one
        parts=[made[i] for i in range(len(said))]; stay=[p for p in parts if p not in just]
        if fits: shorter(just,room(ctx,s)-sum(p["sec"]+ANSWER for p in stay))
        n=together(ctx,s,parts); put_voice(ctx,s,n)
    return OUTDIR/n["wav"], n["sec"]

def discard(name):
    rid(OUTDIR/name)  # still open in a player: removed with the film

def listened(j, ctx, scenes, mine=()):
    """Compare the words of the new recordings with what is written, all in one go because whisper takes long to start; a line that is said wrong is said again, and only the better one stays. mine: recordings that were there before this job; they stay among the versions."""
    def new(s): return current(ctx,s) and not recording(s) and any("words" not in p["proof"]["looked"] for p in lines_of(s["narr"]) if p.get("proof"))
    todo=[s for s in scenes if new(s)] if ctx["settings"]["qc_check"] and captions.dub.hears() else []; had={}
    known=[c["name"] for c in ctx["cast"]]+[k["write"] for k in P.spoken.names()]
    for n in range(1+tries(ctx)):
        if not todo: return
        P.check_stop(); j["scene"]=todo[0]["id"]; j["step"]="Listening to the narration"; P.release("voice")
        if (deaf:=[s["narr"] for s in todo if "words" not in s["narr"]]) and not captions.listen(j,ctx,deaf): return
        again=[]
        for s in todo:
            now=lines_of(s["narr"]); weak=[]; before=had.get(s["id"]); tried=list(now)
            for i,(p,x) in enumerate(zip(now,turns(s))):
                q=p.get("proof")
                if not q or "words" in q["looked"]: continue
                at=(s["narr"].get("parts") or [{"at":0}])[i]["at"]; heard=[[w,a-at,b-at] for w,a,b in s["narr"].get("words",[]) if at-.2<=(a+b)/2<=at+p["sec"]+.2]
                p["proof"]=q={**q,"looked":[*q["looked"],"words"],"unsure":[]}; how=acted(ctx,x)
                if not any(f["what"]=="silent" for f in q["weak"]):
                    said=min((proof.words(t,heard,ctx["settings"]["lang"],known) for t in dict.fromkeys((x["narration"],P.as_said(x["narration"],ctx["settings"]["lang"])))),key=proof.worth)
                    q["weak"]=q["weak"]+[f for f in said if f["what"]!="cut" or all(o["what"]!="cut" for o in q["weak"])]+([] if how or any(f["what"]=="noise" for f in q["weak"]) else proof.noise(P.read_wav(OUTDIR/p["wav"]),heard))
                if before:
                    old=before[i]; both=[f for f in q["weak"] if f["what"]=="words" and f in old["proof"]["weak"]]
                    q["weak"]=[f for f in q["weak"] if f not in both]; q["unsure"]=both  # the same word in both takes: it is whisper that does not know it, or the line needs another spelling
                    if proof.worth(q["weak"])>=proof.worth([f for f in old["proof"]["weak"] if f not in both]): now[i]={**old,"proof":{**old["proof"],"again":q["again"],"weak":[f for f in old["proof"]["weak"] if f not in both],"unsure":both}}
                if now[i]["proof"]["weak"] and now[i]["proof"].get("again",0)<tries(ctx): weak.append(i)
            if [p["wav"] for p in now]!=[p["wav"] for p in lines_of(s["narr"])]: put_voice(ctx,s,together(ctx,s,now))
            for p in recorded(s)+voices(s):  # the same recording is noted in several places
                if x:=next((x for x in now if x["wav"]==p["wav"]),None): p["proof"]=x["proof"]
            lost={x["wav"] for x in (before or [])+tried}-{x["wav"] for x in now}-set(mine)
            if lost: keep_voices(ctx,s,[x for x in voices(s) if x["wav"] not in lost],voices(s))
            t=take(ctx,s)
            if weak and (not t or to_render(ctx,s) or not t.get("said")): again.append((s,weak))  # lips that move already belong to this recording
        save(ctx); todo=[]
        for s,weak in again:
            j["scene"]=s["id"]; had[s["id"]]=lines_of(s["narr"]); SPARE.update(had[s["id"]][i]["wav"] for i in weak)
            try: narration(j,ctx,s,again=weak,spent={i:had[s["id"]][i]["proof"].get("again",0)+1 for i in weak})
            except Exception as e: print("said again:",repr(e)[:300]); continue  # the recording that is there stays
            todo.append(s)
def narrations(j, ctx, scenes, again=()):
    """narration() of several scenes; the voice engine leaves the memory once they are recorded."""
    old=[s.get("narr") for s in scenes]; st=ctx["settings"]; mine={x["wav"] for s in scenes for x in voices(s)}
    for s in scenes if st["narrate"] else []:  # who speaks for the first time, and whose look does not say what voice fits: the writer says it, once and before any line
        for x in turns(s) if not recording(s) and not current(ctx,s) else []:
            c=says(ctx,x)
            if not c or c.get("manner") or c["voice"] or voice_of(ctx,x)[0] or first_said(ctx,narr_key(ctx,x)) or re.search("male",first_voice(c["look"])): continue
            P.check_stop(); j["scene"]=s["id"]; j["step"]="Finding a voice that fits"; P.release("voice"); P.release("comfy")
            if new:=planner.voice_for(c["name"],c["look"],x["narration"]): c["manner"]=new; save(ctx)
    first=next((s for s in scenes if st["narrate"] and not recording(s) and not current(ctx,s) and any(not x["speaker"] for x in turns(s))),None)
    if first and not (says(ctx,{"speaker":""}) or st["voice"] or ctx.get("narrator") or teller(ctx) or first_said(ctx,narr_key(ctx,{**first,"speaker":"","replies":[]}))): tell(j,ctx,first)
    for all_,new in list(breaths(ctx,scenes)): in_one_breath(j,ctx,all_,new)
    for s in sorted(scenes,key=lambda s: any(acted(ctx,x) for x in turns(s))): j["scene"]=s["id"]; narration(j,ctx,s,again)  # the acted lines last: they may need the other voice engine, and copy the calm ones
    try: st["narrate"] and listened(j,ctx,scenes,mine)
    finally: SPARE.clear()
    if any(s.get("narr") is not o for s,o in zip(scenes,old)): P.release("voice")
    return [narration(j,ctx,s) for s in scenes]

def look(j, ctx, s, name, step, more=False, still=False):
    """The checker's verdict on a picture of this scene, or None. more: other pictures follow it. still: the scene's first picture, not one from its middle."""
    P.check_stop(); j["scene"]=s["id"]; j["step"]=step; P.release("comfy")
    goes="" if still else moments.words(s,names(ctx))
    when=still and sky(ctx,s).get("sky")
    who=once(ctx,s) if still else []; q=reviewer.verify_scene(str(OUTDIR/name), describe(ctx,s,still)+(f". Time of day and weather, which have to be seen in the picture, else the match is 40 at most: {when}" if when else "")+(f". During the scene: {goes}. The picture may show any moment before, during or after that" if goes else ""), " ".join(x["narration"] for x in turns(s)), bool(who) or more)
    if who and not q and not more: reviewer.unload()  # it stayed for a question that nobody asks now
    if who and q and (two:=reviewer.twice(str(OUTDIR/name),who,more)): faulty(ctx,q,f"In the picture more than once: {', '.join(two)}")
    return q

def faulty(ctx, q, words):
    """A fault that makes a picture weak, whatever its score. The words go first, because what the checker says is cut."""
    q["match"]=max(0,min(q["match"],ctx["settings"]["qc_threshold"]-1)); q["issues"]=". ".join(x for x in (words,q["issues"].rstrip(" .")) if x and x.lower()!="none")[:200]; return q["match"]

def vetted(s, q, again):
    """Keep what the checker says about the scene's picture. again: it took the place of a weaker one, and first says what was wrong with that."""
    was=s.get("vet") if again else None; s["vet"]=q and {"image":s["image"],**q,**({"first":was.get("first") or {k:was[k] for k in ("match","issues")}} if was else {})}

def wordless(s, *more):
    """Nobody asked for writing in this scene. more: other words that tell what is seen in it."""
    return not planner.LETTERED.search(" ".join([s["visual"],*(x["text"] for x in s.get("reworded",{}).values()),*more]))
def stills(j, ctx, scenes, vet=False):
    """Give each of these scenes a start image: the user's own, the one already made, or a new one.
    vet: check the new ones and redraw the weak, because drawing takes seconds and animating takes minutes.
    All are drawn before any is checked: loading the two models in turn takes longer than using them."""
    st=ctx["settings"]; new=[s for s in scenes if not (s["image"] and (OUTDIR/s["image"]).is_file())]; score={}
    to_english(j,ctx,[x for s in new for x in drawn_words(ctx,s,models.has("references"))]); skies(j,ctx,new)  # all words first, see there
    for s in new: s["image"]=draw(j,ctx,s); s["own"]=False; save(ctx)
    if not (vet and st["qc_check"] and st["autofix"]): return
    new=[s for s in new if s["visual"]]; pics=[s["image"] for s in new]
    for n in range(1+st["qc_retries"]):
        if n:
            try: pics=[draw(j,ctx,s) for s in new]
            except Exception as e: print("redraw:", repr(e)[:300]); return  # the first pictures are still there
        for s,name in zip(new,pics):
            act=motion.action(s); last=s is new[-1]; plain=wordless(s); q=look(j,ctx,s,name,"Checking the picture before animating it",more=bool(act) or plain or not last,still=True); m=q["match"] if q else -1 if n else 100
            if not q and last and (act or plain): reviewer.unload()  # it stayed for questions that nobody asks now, and an animation needs the whole card
            if q and act and (gone:=[x for x in reviewer.missing(str(OUTDIR/name),act,plain or not last) if not planner.LETTERED.search(x)]):  # the video model would move the camera to bring them in
                s["needs"]={"of":act,"words":", ".join(gone)}; m=faulty(ctx,q,f"Not in the picture: {', '.join(gone)}")
            if q and plain and (said:=reviewer.letters(str(OUTDIR/name),not last)):  # nobody asked for writing
                m=faulty(ctx,q,f"Letters that nobody asked for: {said}")
            drop=name
            if not n or m>score[s["id"]]: drop=s["image"]; s["image"]=name; score[s["id"]]=m; vetted(s,q,n); save(ctx)
            if drop!=s["image"]: discard(drop)  # the page may be showing it
        new=[s for s in new if score[s["id"]]<st["qc_threshold"]]

def member(ctx, cid):
    c=next((c for c in ctx["cast"] if c["id"]==cid),None)
    if not c: raise KeyError(cid)
    return c
def redrawn(ctx, c):
    """A cast member looks different now: the scenes that show it have to be drawn again."""
    for s in ctx["scenes"]:
        if c["id"] in s["cast"]: outdate(s)
    for d in ctx["cast"]:
        if d["double"]==c["id"] and not d["own"] and d["image"]: d["image"]=None; redrawn(ctx,d)

POSES = {"person":("{} seen from head to knees, standing, facing the camera, relaxed neutral expression, plain light grey background, even light",768,1024),
         "place":("{}, wide view of the whole place, empty, no people",1216,704), "object":("{}, the whole object in the middle, plain light grey background, even light",1024,1024)}
def drawn(draw, w, h): return _retry(lambda: sizes.large(draw,w,h))
def portrait(j, ctx, c):
    """The picture every scene that shows this cast member is drawn from."""
    if (o:=owner(ctx,c)) and not (o["image"] and (OUTDIR/o["image"]).is_file()): portrait(j,ctx,o)
    to_english(j,ctx,[(ctx["style"],""),(c["look"],c["id"])]); say=lambda text, who="": english(ctx,text,who) or text
    P.check_stop(); j["step"]=f"Drawing {c['name'] or 'the cast'}"; pose,w,h=POSES[c["kind"]]
    c["image"]=pictured(ctx,c["id"],lambda: drawn(lambda w,h: P.klein(", ".join(x for x in (say(ctx["style"].rstrip(" .,")),pose.format(("The person from image 1, with exactly the same body, build, hair outline and posture, but drawn as " if o else "")+(say(c["look"].rstrip(" ."),c["id"]) or c["name"]))) if x),[OUTDIR/o["image"]] if o else [],w,h),w,h)); save(ctx)
def keep_picture(ctx, owner, src):
    img=OUTDIR/f"{ctx['fid']}_{owner}_{uuid.uuid4().hex[:6]}{src.suffix}"; shutil.copy(src,img); return img.name
def pictured(ctx, owner, work, *more):
    """keep_picture() of what work() draws, with what drew it. more: entries of the picture it was drawn over."""
    with made.noting() as by: src=work()
    img=keep_picture(ctx,owner,src); keep_credit(ctx,img,made.got(by,src,*more)); return img

def figures(ctx, s, here, first, end=False):
    """The words that say who the mannequins of the stage are. here: see sketch()."""
    bodies,cam=stage.setting(s,*frame_size(ctx),end); said=[]
    for (colour,_),b in zip(stage.COLOURS,bodies):
        if not stage.visible(b,cam): continue
        n,c=next(((n,c) for n,c in enumerate(here,first) if c["id"]==b.who["who"]),(0,None)); what="block" if b.box else "figure"
        said.append(f"Replace the {colour} {what} in image 1 with "+((f"{c['name']}, " if c["kind"]=="person" else "")+f"the {c['kind']} from image {n}"+(", seen from behind: only the hair and the clothes, no face" if not b.box and stage.away(b,cam,bodies) else "") if c else "something that fits the scene" if b.box else "somebody else who fits the scene"+(", with another face, other hair and other clothes than "+" and ".join(c["name"] for c in here if c["kind"]=="person") if any(c["kind"]=="person" for c in here) else "")))
    return ". ".join(said)+". Keep exactly the pose, the place in the frame, the direction of the gaze, the camera angle and the framing of image 1. No mannequin, no grid, no bare grey floor. "

def sketch(ctx, s, here, first, end=False):
    """The stage as the picture model gets it: (a picture of the mannequins, the words that say who they are). here: the cast whose pictures follow from image number `first` on."""
    bodies,cam=stage.setting(s,*frame_size(ctx),end); f=OUTDIR/f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}_stage.png"; f.write_bytes(stage.encoded(bodies,cam,".png"))
    return f,figures(ctx,s,here,first,end)

def drawing(s):
    """The user's own drawing of how the scene's picture is composed (its file), or None."""
    f=s["sketch"] and OUTDIR/s["sketch"]["image"]; return f if f and f.is_file() and models.has("references") else None  # only that model can follow it
def as_drawn(ctx, s):
    """The scene as its picture is drawn: the people of the user's drawing stand on the stage, unless somebody is placed there already. For this picture alone, the scene itself stays as it is. See layout.told()."""
    f=None if stage.start(s) else drawing(s); got=f and layout.placed(faces.read(f),s["sketch"],s,*frame_size(ctx)); return {**s,**got,"stage_end":[],"continues":False} if got else s
def shown(ctx, s):
    """(does it follow the mannequins, the ids of those who stand among them, the cast whose pictures the scene is drawn from). None for the cast: only the words say how they look."""
    staged=bool(stage.start(s)) and models.has("references")  # only that model can follow the mannequins
    if not (staged or drawing(s) or with_klein(ctx,s)): return staged,(),None
    placed={p["who"] for p in s["stage"]} if staged else (); return staged,placed,sorted(seen(ctx,s),key=lambda c:(c["id"] not in placed,planner.KINDS.index(c["kind"])))[:4]  # more references than that blur into each other
def presented(here, placed, first): return "".join((f"{c['name']} is the {c['kind']}" if c["kind"]=="person" else f"The {c['kind']} is the one")+f" from image {n}. " for n,c in enumerate(here,first) if c["id"] not in placed)
def tells(ctx, i):
    """What the models are told about scene i, for the page: {picture, movement}, each {parts: see wording(), before, after: what Slate Studio itself adds} or {none: why nothing is told}.
    shortcut: without the pictures of faces that go along with a close shot, those are looked for when it is drawn."""
    import sides  # which needs this module itself
    s=ctx["scenes"][i]; out={}
    def put(k, words, before="", after=""): log=[]; words(log); out[k]={"parts":log,"before":before.strip(),"after":after.strip(" ,")}
    if own_take(s): return {k:{"none":"video"} for k in ("picture","movement")}
    if s["continues"] and i: out["picture"]={"none":"before"}
    elif s["own"]: out["picture"]={"none":"own"}
    else:
        s=as_drawn(ctx,s); staged,placed,here=shown(ctx,s); drawn_from=here is not None; f=drawing(s); n=1+staged+bool(f); side=sides.chosen(ctx,s,here,staged) if drawn_from else {}; s=sides.unseen(s,side)
        put("picture",lambda log: (picture_words(ctx,s,here or (),n,log),levels.step(s) and models.has("references") and other_style(ctx,s,log)),nameless(ctx,(figures(ctx,s,here,n) if staged else "")+(layout.told(staged) if f else ""),here or (),n)+presented(here,placed,n)+sides.told(side,here,n) if drawn_from else "","" if drawn_from else P.FINE)
        out["picture"]["later"]=any(english(ctx,*x) is None for x in drawn_words(ctx,s))  # the writer puts them into English before it is drawn
        s=ctx["scenes"][i]
    if s["photo"]: out["movement"]={"none":"photo"}
    elif mouth(ctx,s): put("movement",lambda log: spoken(ctx,s,log))
    elif steered(s): put("movement",lambda log: prompt(ctx,s,still=True,log=log,goes=danced(s)))
    else: put("movement",lambda log: prompt(ctx,s,log=log),"",tail(ctx,s))
    return out

def picks(ctx, s):
    """(the picture model for a scene that is drawn from words alone, "" while the writer still has to choose; the add-on; the models to choose from). draw() and the page both ask here."""
    mdl,lora=drawer(ctx,s),addon(ctx,s)
    if mdl!="auto": return mdl,lora,[]
    had=ctx.get("auto_model"); fits=P.image_models(lora) if lora or not had else [had]
    if had in fits: return had,lora,fits
    best=P.draw.best(fits); return best[0] if len(best)==1 else "",lora,fits
def by_words(ctx, s):
    """The part of will_draw() that is the same for every scene with this choice of a model."""
    try: mdl,lora,_=picks(ctx,s)
    except RuntimeError: here=P.draw.usable(); return {"name":"","why":"addon" if here else "","lacks":"" if here else models.titled("picture")}  # no model is here, or none that goes with the add-on
    st=ctx["settings"]; auto=drawer(ctx,s)=="auto"; name=rig.title(mdl) if mdl.startswith(rig.MARK) else P.draw.titles().get(mdl,mdl)
    return {"name":name,"why":"chosen" if not auto else "later" if not mdl else "addon" if lora else "look" if len(P.draw.best(P.draw.usable()))>1 else "words","lacks":models.titled("references") if auto and ctx["cast"] and st["consistent"] and not lora and not models.has("references") else ""}
def will_draw(ctx, s, by_words=by_words):
    """Which model draws the scene's first picture, for the page: {name, why, lacks: a model set that is not here}, or None when nothing is drawn. Why is a word that brushes.js has the sentence for."""
    if own_take(s) or s["own"] or s["continues"] and ctx["scenes"] and ctx["scenes"][0]["id"]!=s["id"]: return None
    staged,_,here=shown(ctx,s)
    if here is not None: return {"name":models.titled("references"),"why":"stage" if staged else "sketch" if drawing(s) else "cast","lacks":""}
    return by_words(ctx,s)
def will_animate(ctx, s):
    """The same for the model that animates it, see filmed()."""
    if s["photo"] or own_take(s): return None
    x=filmed(ctx,s); return {"name":x[0],"why":x[1],"lacks":""} if x else {"name":"","why":"","lacks":models.titled("video")}
def will_read(ctx):
    """And for the narrator whom nobody chose: the engine for each line."""
    lang=ctx["settings"]["lang"]; even=steady(ctx); lines=[(x["narration"],acted(ctx,x)) for s in ctx["scenes"] if not recording(s) for x in turns(s) if not says(ctx,x)] or [("","")]
    return [{"name":models.titled({"voice":"speech"}.get(me,me)),"why":"","lacks":"" if models.has("speech") else models.titled("speech")} for text,how in lines for me in [P.engine_for(P.aloud(text,lang),True,how,lang,not even,even)]]
def summed(found):
    """One answer for many scenes: that of most of them, and [name, how many] of the others."""
    n=Counter(x["name"] for x in found); top=next(x for x in found if x["name"]==n.most_common(1)[0][0]); return {**top,"lacks":next((x["lacks"] for x in found if x["lacks"]),""),"others":[[k,c] for k,c in n.most_common()[1:]]}
def automatic(ctx):
    """What Automatic takes: ({imgmodel, vidmodel, voice} for the film, {imgmodel, vidmodel} for each scene), also where a model is chosen now, so that the page can say what Automatic would be."""
    known={}
    def once(c, s):  # it looks through the folders of the models
        k=c["settings"]["imgmodel"],s["imgmodel"]
        if k not in known: known[k]=by_words(c,s)
        return dict(known[k])
    ways={"imgmodel":lambda c,s: will_draw(c,s,once),"vidmodel":will_animate}; film={"voice":summed(will_read(ctx))}; each=[{} for _ in ctx["scenes"]]
    for k,tell in ways.items():
        c={**ctx,"settings":{**ctx["settings"],k:"auto"}}; found=[]
        for s,out in zip(ctx["scenes"],each):
            x=out[k]=tell(c,s if not s[k] else {**s,k:"auto"})
            if x and not s[k]: found.append(x)
        film[k]=summed(found or [tell({**c,"scenes":[]},new_scene(""))])
    return film,each

def restyled(j, ctx, s, src, share, was=0):
    """The picture src (a file), which has the share `was` of the other style, with this share of it -> its file name. It is drawn once wholly in the other style, and that is laid into src as far as the share says,
    so that every step is as large as the one before; the people's mask (SAM 3.1) says who gets how much when the place or the people go ahead. One drawing: the faces were looked at in src, and the finder does not know drawn ones."""
    to_english(j,ctx,[(s["turn"]["style"],"")]); P.check_stop(); j["step"]="Drawing it in the other style"; place,people=levels.left(s["turn"],was,share); apart=place!=people and models.has("follow")
    if not apart: place=people=levels.left({"first":""},was,share)[0]
    mask=faces.read(P.people(src)) if apart else None
    def laid():
        new=drawn(lambda w,h: P.klein(REDRAWN+other_style(ctx,s)+".",[src],w,h),*frame_size(ctx))
        if place==people==1: return new
        b=faces.read(new).astype(np.float32); h,w=b.shape[:2]; a=cv2.resize(faces.read(src),(w,h),interpolation=cv2.INTER_AREA if faces.read(src).shape[1]>w else cv2.INTER_LANCZOS4)
        m=cv2.GaussianBlur(cv2.resize(mask,(w,h)).astype(np.float32)/255,(0,0),w/260) if apart else 0; k=place+(people-place)*m
        out=new.with_name(new.stem+"_part.png"); cv2.imencode(".png",np.rint(a+(b-a)*k).clip(0,255).astype(np.uint8))[1].tofile(out); return out
    return pictured(ctx,s["id"],laid,*(credit(ctx,Path(src).name) or []))
def draw(j, ctx, s):
    """Draw a new start image for the scene; returns its file name."""
    img=drawn_first(j,ctx,s)
    if not (levels.step(s) and models.has("references")): return img
    try: new=restyled(j,ctx,s,OUTDIR/img,s["turn"]["from"])
    finally: discard(img)
    if (l:=s.get("likeness")) and l["image"]==img: s["likeness"]={**l,"image":new}
    return new
def drawn_first(j, ctx, s):
    """The same, in the style the scene begins in."""
    import sides  # which needs this module itself
    P.check_stop(); j["scene"]=s["id"]; own_scene,s=s,as_drawn(ctx,s); staged,placed,here=shown(ctx,s)
    if here is not None:
        for c in here:
            if not (c["image"] and (OUTDIR/c["image"]).is_file()): portrait(j,ctx,c)
        turned={b.who["who"] for v in [stage.setting(s,*frame_size(ctx))] for b in v[0] if not b.box and stage.away(b,v[1],v[0])} if staged else ()
        side=sides.chosen(ctx,s,here,staged); s=sides.unseen(s,side); hidden=s.get("unseen",[])
        P.check_stop(); j["step"]="Drawing the first image"; refs=[side[c["id"]]["file"] if c["id"] in side else OUTDIR/c["image"] for c in here]; mine=drawing(s); n=1+staged+bool(mine); plan,who=sketch(ctx,s,here,n) if staged else (None,""); own=None
        if mine:
            im,how=layout.fitted(faces.read(mine),*frame_size(ctx)); own=OUTDIR/f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}_sketch.png"; own.write_bytes(cv2.imencode(".png",im)[1].tobytes()); who+=layout.told(staged)
        who+=presented(here,placed,n)+sides.told(side,here,n); refs=[f for f in (plan,own) if f]+refs
        people={c["id"]:OUTDIR/c["image"] for c in here if c["kind"]=="person" and c["id"] not in hidden} if faces.ready() else {}
        for c in here if s["shot"] not in ("extreme wide","wide","full") else []:  # there a close-up makes the person appear twice
            if len(refs)<5 and c["id"] in people and c["id"] not in turned and (up:=side.get(c["id"],{}).get("face") or faces.close_up(people[c["id"]])): refs.append(up); who+=f"Image {len(refs)} shows the face of {c['name']} up close. "
        like={}
        def likest(): pic,who_=faces.likest(lambda: drawn(lambda w,h: P.klein(nameless(ctx,who,here,n)+picture_words(ctx,s,here,n),refs,w,h),*frame_size(ctx)),people,alone(ctx,s,here)); like.update(who_); return pic
        try: img=pictured(ctx,s["id"],likest)
        finally: [rid(f) for f in (plan,own) if f]
        own_scene["likeness"]={"image":img,"who":like}; return img
    st=ctx["settings"]; mdl,lora,fits=picks(ctx,s); auto=drawer(ctx,s)=="auto"
    if not auto and (not lora or mdl.startswith(rig.MARK)):
        j["step"]="Drawing the first image"; return pictured(ctx,s["id"],lambda: COMFY_IN/_retry(lambda: P.first_frame(picture_words(ctx,s),mdl,*frame_size(ctx),f"{ctx['fid']}{s['id']}",lora,st.get("lora_weight",0.8))))
    if auto:
        if not mdl: j["step"]="Choosing an image model"; P.release("comfy"); mdl=planner.pick_model(ctx["style"] or ctx["synopsis"], fits)
        ctx["auto_model"]=mdl
    elif lora and mdl not in P.image_models(lora): raise RuntimeError(f"The style add-on “{lora}” does not work with the picture model “{mdl}”. Set the picture model to Auto, or choose another add-on.")
    j["step"]="Drawing the first image"
    img=pictured(ctx,s["id"],lambda: COMFY_IN/_retry(lambda: P.first_frame(picture_words(ctx,s), mdl, *frame_size(ctx), f"{ctx['fid']}{s['id']}", lora, st.get("lora_weight",0.8))))
    if lora: try_addon(j,ctx,s,mdl)
    return img

def one_by_one(ctx, s, start, there, here):
    """The last picture of a scene with several people, in layers: the place is emptied, everybody who moves is drawn alone in it, and those who stay come from the first picture.
    Drawn together they keep their old pose or swap faces and clothes."""
    stay,come,before,cam=there; w,h=frame_size(ctx); first=faces.read(start); H,W=first.shape[:2]; bodies,_=stage.setting(s,w,h,end=True); cast={c["id"]:c for c in here}; files=[]
    outline=lambda who,room: stage.outline(who,cam,W,H,room); known=names(ctx); told=stage.each(bodies,cam,known)
    def keep(im): f=OUTDIR/f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}_stage.png"; f.write_bytes(cv2.imencode(".png",im)[1].tobytes()); files.append(f); return f
    def layer(text, refs, like, but):
        """A new picture in the colours of the old one: the model shifts them all a little. but: 1 where something else is meant to be."""
        new=faces.read(drawn(lambda w,h: P.klein(text,refs,w,h),w,h)); new=cv2.resize(new,(W,H),interpolation=cv2.INTER_AREA if new.shape[1]>W else cv2.INTER_LANCZOS4); k=but<.5
        if k.mean()<.1: return new
        a,b=new[k].astype(np.float32),like[k].astype(np.float32); return np.rint(np.clip((new-a.mean(0))*np.clip(b.std(0)/np.maximum(a.std(0),1),.8,1.25)+b.mean(0),0,255)).astype(np.uint8)
    try:
        empty=layer("Remove all people from image 1. Show the empty place: the same camera, light and style, everything else exactly as it is. ",[start],first,outline([b for b in before if not b.box],.06)); place=keep(empty)
        gone=outline([b for b in before if not b.box and b.who["id"] not in {x.who["id"] for x in stay}],.06)[...,None]; layers=[(b,empty*gone+first*(1-gone)) for b in stay]
        for b in come:
            c=cast.get(b.who["who"]); was=next((x for x in before if x.who["id"]==b.who["id"]),None); refs=[keep(stage.picture([b],cam)),place]; own=None; best=None
            if c: refs.append(OUTDIR/c["image"]); own=refs[2] if c["kind"]=="person" and faces.ready() and not stage.away(b,cam,bodies) else None
            elif was and len((spot:=np.argwhere(outline([was],.04)>.5))): (y0,x0),(y1,x1)=spot.min(0),spot.max(0)+1; refs.append(keep(first[y0:y1,x0:x1]))
            text=(f"Put {known.get(b.who['who'],'the person')}"+(", the person from image 3," if len(refs)>2 else " who fits the scene")+" into image 2, in place of the blue figure of image 1: exactly the pose, size, place in the frame and direction of the gaze of the blue figure. "
                  +told[b.who["id"]]+". Everything else in image 2 stays exactly as it is: the place, light, camera and style. No other people, no mannequin, no grid. "); text=nameless(ctx,text)
            x,y,_=stage.project(cam,b.J["head"])
            for _ in range(3):
                P.check_stop(); new=layer(text,refs,empty,outline([b],.06)); like=faces.at(new,(x*W/w,y*H/h),W*.1,own) if own else 1
                if best is None or like>best[0]: best=(like,new)
                if like>=faces.LIKELY: break
            layers.append((b,best[1]))
        # every part of the frame comes from the picture of the person nearest to it, so the seams lie in the background between them; where two overlap, the one in front counts
        layers.sort(key=lambda l:stage.project(cam,l[0].J["head"])[2]); whose=np.argmin([cv2.distanceTransform((outline([b],0)<.5).astype(np.uint8),cv2.DIST_L2,5) for b,_ in layers],axis=0)
        share=[cv2.GaussianBlur((whose==n).astype(np.float32),(0,0),W*.008)[...,None] for n in range(len(layers))]; whole=sum(im*m for (_,im),m in zip(layers,share))/sum(share)
        return keep_picture(ctx,s["id"],keep(np.rint(whole).astype(np.uint8)))
    finally:
        for f in files: rid(f)

def arriving(ctx, s, start, goal, now=""):
    """Draw the last picture of a camera move from the scene's first one -> file. goal: from config.ENDS. now: what else has changed."""
    here=[c for c in seen(ctx,s) if c["image"] and (OUTDIR/c["image"]).is_file()][:3] if s["motion"] in ("crane down","zoom out") else []  # there more is seen of them than before; elsewhere they are tiny or gone, and a picture would bring them back
    words=nameless(ctx,f"The same scene a moment later: the same place, people, clothes, light and style as image 1. {presented(here,(),2)}",here,2)+goal+"."+now
    return drawn(lambda w,h: P.klein(words,[start]+[OUTDIR/c["image"] for c in here],w,h),*frame_size(ctx))
def landing(j, ctx, s, start, goal, new):
    """The last picture of a move that arrives (its file), or None when two did not fit: then the scene is filmed without one. new: the user asked for it and looks at it themselves.
    shortcut: drawn and checked between the clips, so the engines take turns once more for such a scene; draw them all before the first clip when films have many."""
    st=ctx["settings"]; mine="ending" in s.get("reworded",{}); done=wording(s,"ending",s["ending"].rstrip(" ."))
    key=[done if mine else s["ending"],s["image"] if not s["continues"] else None,frame_size(ctx),goal]
    if not new and not s["continues"] and s.get("endkey")==key and s["end"] and (OUTDIR/s["end"]).is_file(): return OUTDIR/s["end"]
    if done and not mine: to_english(j,ctx,[(s["ending"],"")]); done=nameless(ctx,english(ctx,done) or done)
    for _ in range(2):
        P.check_stop(); j["step"]="Drawing the last image"; pic=pictured(ctx,s["id"],lambda: arriving(ctx,s,start,goal,f" Now: {done}." if done else "")); odd=""
        if not new and st["qc_check"] and st["autofix"]: P.check_stop(); j["step"]="Checking the last picture"; P.release("comfy"); odd=reviewer.arrived(str(start),str(OUTDIR/pic),s["motion"])
        if not odd: s["end"]=pic; s["endkey"]=key; save(ctx); return OUTDIR/pic
        print("last picture:",odd); discard(pic)

def end_picture(j, ctx, s, start, new=False):
    """The picture the scene arrives at (its file), or None. When it turns into another style: what it would have arrived at, or its first picture, drawn once more in that style.
    shortcut: a scene that begins on the way, or goes on from one that does, is one step further from the first style; begin it anew when the colours suffer."""
    if s["end_own"]: return OUTDIR/s["end"]
    if not (levels.turns(s) and models.has("references")): return arrival(j,ctx,s,start,new)
    key=[levels.begun(ctx,s),s["turn"],s["image"] if not s["continues"] else None,frame_size(ctx),*((s.get("reworded") or {}).get(k) for k in ("ending","turn")),*(s[k] for k in ("ending","stage_end","stage","shot","angle","lens","motion")),*[s["aim"]]*(s["aim"]!=[0,0,1])]
    if not new and not s["continues"] and s.get("endkey")==key and s["end"] and (OUTDIR/s["end"]).is_file(): return OUTDIR/s["end"]
    s["endkey"]=None; plain=arrival(j,ctx,s,start,new)
    s["end"]=restyled(j,ctx,s,plain or start,s["turn"]["until"],s["turn"]["from"]); s["endkey"]=key; save(ctx)
    if plain: discard(plain.name)
    return OUTDIR/s["end"]
def arrival(j, ctx, s, start, new):
    """The same in the style the scene begins in. Drawn from the actual first picture, so that it is the same place and people."""
    if (goal:=lands(ctx,s)) and (pic:=landing(j,ctx,s,start,goal,new)): return pic
    there=s["stage_end"] if s["motion"]!="orbit" else []  # shortcut: the picture model cannot draw a place from its other side; there the words alone tell the end
    if not (s["ending"] or there) or not models.has("references"): return None
    done=wording(s,"ending",s["ending"].rstrip(" ."))  # with the words of the user, when they say it differently to the models
    key=[done if s.get("reworded") else s["ending"],s["image"] if not s["continues"] else None,frame_size(ctx)]+([s[k] for k in ("stage_end","stage","shot","angle","lens","motion")]+[s["aim"]]*(s["aim"]!=[0,0,1]) if there else [])
    if new or s["continues"] or s.get("endkey")!=key or not (s["end"] and (OUTDIR/s["end"]).is_file()):
        if "ending" not in s.get("reworded",{}): to_english(j,ctx,[(s["ending"],"")]); done=english(ctx,done) or done  # not in the key: the picture stays when only the English is new
        P.check_stop(); j["step"]="Drawing the last image"
        now=f"The same scene a moment later, same people, clothes, place, light and style as image {2 if there else 1}. "; refs=[start]; plan=None; here=()
        if there:
            placed={p["who"] for p in there}; here=[c for c in seen(ctx,s,end=True) if c["id"] in placed and c["image"] and (OUTDIR/c["image"]).is_file()]; steps=stage.alone(s,*frame_size(ctx))
            if steps:
                with made.noting() as by: s["end"]=one_by_one(ctx,s,start,steps,here)
                keep_credit(ctx,s["end"],made.got(by)); s["endkey"]=key; save(ctx); return OUTDIR/s["end"]
            plan,who=sketch(ctx,s,here,3,end=True)
            now=who+now+stage.words(*stage.setting(s,*frame_size(ctx),end=True),names(ctx))+". "; refs=[plan,start]+[OUTDIR/c["image"] for c in here]
        try: s["end"]=pictured(ctx,s["id"],lambda: drawn(lambda w,h: P.klein(nameless(ctx,now,here,3)+(f"Now: {done if 'ending' in s.get('reworded',{}) else nameless(ctx,done,here,3)}." if done else ""),refs,w,h),*frame_size(ctx)))
        finally: plan and rid(plan)
        s["endkey"]=key; save(ctx)
    return OUTDIR/s["end"]

def image_changed(s):
    """The scene has a new start image: it no longer continues the previous scene, and its take is out of date."""
    s["continues"]=False; s["stale"]=bool(s["takes"])

def retouch(j, ctx, x, text):
    """Change the picture of a scene or a cast member with words; the rest of it stays."""
    scene="takes" in x; j["step"]="Changing the picture"
    own=x["own"] and origin.who(OUTDIR/x["image"])|{"ai"}
    x["image"]=pictured(ctx,x["id"],lambda: drawn(lambda w,h: P.klein(f"{text.rstrip(' .')}. Keep everything else exactly as it is in image 1.",[OUTDIR/x["image"]],w,h),*(frame_size(ctx) if scene else POSES[x["kind"]][1:])),*(drawn_by(ctx,x,x["image"]) if scene else ()))
    if own: origin.put(OUTDIR/x["image"],origin.source(own))
    image_changed(x) if scene else redrawn(ctx,x)

def number(s):
    """The number in the file name of the scene's next take: never that of an earlier one, also when that one was deleted (see clear_out)."""
    return max(len(s["takes"]),s.get("numbered",0),*(int(m[1])+1 for t in s["takes"] if (m:=re.search(r"_t(\d+)\.mp4$",t["clip"]))))

def dance(ctx, s, step, start, image, sec, name, w, h, fps):
    """The clip of a scene whose people go from moment to moment -> (clip, what its take remembers). When only some moments are others than in the take before, only their part is made again.
    shortcut: not when the camera moves, which is done to the finished clip; keep the clip from before that when somebody needs it."""
    rate=base_rate(fps); base=[prompt(ctx,s,still=True),image,[w,h],fps,round(sec,2),s["motion"],moments.VERSION]; now={"moved":{k:copy.deepcopy(s[k]) for k in ("stage","stage_end","moments","seconds","shot","angle","lens","motion","speaker","aim")},"by":base}
    t=take(ctx,s); had=(t or {}).get("danced"); part=None
    if had and image and s["motion"]=="static" and had["by"]==base and (OUTDIR/t["clip"]).is_file(): part=moments.changed(had["moved"],s,rate,w,h)
    if part and part[1]>=moments.frames(s,rate): part=(part[0],moments.frames({"seconds":sec},rate))  # to the end of the clip, which a long narration makes longer than the scene: they stay where the change leaves them, not where the old clip has them
    step("drawing the mannequins"); W,H=P.follow_size(w,h); lead=masks=None; t0=time.time()
    try:
        lead,masks=moments.film(s,W//2,H//2,rate,OUTDIR/f"{name}_stage",sec,P.check_stop)
        step(f"{part[0]/rate:.1f} to {part[1]/rate:.1f} s again, the rest stays" if part else "the movement follows your moments")
        clip=_retry(lambda: P.follow(start,lead,prompt(ctx,s,still=True,goes=True),sec,w,h,OUTDIR/f"{name}.mp4",fps,masks,(OUTDIR/t["clip"],*part) if part else None))
    finally:
        for k in ("lead","masks"): (OUTDIR/f"{name}_stage_{k}.avi").unlink(missing_ok=True)
    if not part: times.learn("scail-2",w*h,(time.time()-t0)/sec)
    if glides(s): P.glide(clip,s["motion"])
    return clip,{"danced":now,**({"part":part,"mended":[m for m in t.get("mended") or [] if m["to"]*rate<=part[0] or m["from"]*rate>=part[1]]} if part else {})}  # what was corrected by hand elsewhere is still in the clip

def new_take(j, ctx, i, chain=True, meet=True):
    """Render scene i once more and put that take in the film. It starts from the previous scene's last frame
    when the scene continues it, else from the scene's own start image. It ends at the first picture of the next scene
    when that one continues it and is not made again; meet=False: it is, after this one.
    shortcut: clips with moving lips or a led movement end where they end; LTX-2 could take a last picture there too, the way pipeline.quick_i2v does it."""
    s=ctx["scenes"][i]; n=len(s["takes"]); w,h=frame_size(ctx); name=f"{ctx['fid']}_{s['id']}_t{number(s)}"; follows=image=leads=None; left_out=0
    j["scene"]=s["id"]; j["eta"]=time.time()+cost(ctx,s)+sum(cost(ctx,x) for x in j.get("rest",[]) if x is not s)
    plainly=bool(strays(ctx,s))  # the take before went another way
    [(wav,wsec)]=narrations(j,ctx,[s]); said=mouth(ctx,s); fps=ctx["settings"]["fps"]; rate=base_rate(fps)
    frames=max(int(s["seconds"]*rate)+1, int((wsec+0.5)*rate)+2)  # the picture must cover the narration
    if chain and s["continues"] and prev_clip(ctx,i):
        follows=prev_clip(ctx,i); left_out=cut_before(ctx,i); start=last_picture(ctx,i,name)
    else: stills(j,ctx,[s],vet=True); image=s["image"]; start=s["photo"] or P.to_input(OUTDIR/image, name)
    step=lambda part: j.__setitem__("step","Animating"+(f", {part}" if part else ""))
    clip=None; still={}; brought={}; by=[]; last=[]
    if s["photo"]:
        j["step"]="Preparing your photo"; P.check_stop(); src=OUTDIR/image if image else COMFY_IN/start; still={"photo":image,"move":s["motion"],"lines":min(P.ff_size(src)),"blur":whole(ctx,s),**placing(s)}
        clip=P.photo(src,OUTDIR/f"{name}.mp4",w,h,max(s["seconds"],wsec+0.5 if wsec else 0),fps,s["motion"],still["blur"],**as_laid(still))
    if said:
        step("the lips follow the voice"); line=spoken(ctx,s); t0=time.time()
        try:
            with made.noting() as by: clip=_retry(lambda: P.talk(start, wav, line, s["seconds"], w, h, OUTDIR/f"{name}.mp4", fps, rests(s)))
            times.learn("lips",w*h,(time.time()-t0)/P.ff_dur(clip))
            if glides(s): P.glide(clip,s["motion"])
        except P.Wandered: pass  # nobody sees lips that small: they speak in a clip like any other
    lead,small=P.LEAD if clip else 0,bool(said and not clip)
    if not clip and led(s):
        step("the movement follows your video"); sec=max(s["seconds"],wsec+0.5 if wsec else 0); t0=time.time()
        more={"seed":random.randint(1,2**31)} if melts(s) else {}; lead_by=lambda x,pic,out: _retry(lambda: P.follow(pic, OUTDIR/s["follow"]["clip"], prompt(ctx,x,still=True), sec, w, h, OUTDIR/out, fps, **more))
        with made.noting() as by: clip=lead_by(s,start,f"{name}.mp4")
        times.learn("scail-2",w*h,(time.time()-t0)/sec)
        if more:  # the same shot once more in the other style, with the same seed, so that the two lie on each other
            pic=restyled(j,ctx,s,COMFY_IN/start,s["turn"]["until"],s["turn"]["from"]); step("the same shot in the other style"); other=OUTDIR/f"{name}_o.mp4"; last=credit(ctx,pic) or []
            try: P.check_stop(); lead_by({**s,"turn":{**s["turn"],"from":100}} if s["turn"]["until"]>50 else s,P.to_input(OUTDIR/pic,f"{name}o"),other.name); step("one style goes over into the other"); P.melt(clip,other,s["turn"]["first"])
            finally: rid(other); discard(pic)
        if glides(s): P.glide(clip,s["motion"])
    if not clip and danced(s):
        with made.noting() as by: clip,brought=dance(ctx,s,step,start,image,max(s["seconds"],wsec+0.5 if wsec else 0),name,w,h,fps)
    if not clip:
        led_to=rig.arrives(mover(ctx,s)); goal=arrives(ctx,i) if led_to and meet and not ends_anew(s) else None; end=None if goal or not led_to else end_picture(j,ctx,s,COMFY_IN/start); last=credit(ctx,s["end"]) or [(made.own if s["end_own"] else made.lost)("pictures")] if end else []; end=end and P.to_input(end,name)
        if goal: leads=goal; end=P.last_frame_to_input(OUTDIR/goal[0],name,round(goal[1]*take(ctx,ctx["scenes"][i+1]).get("fps",32)))
        t0=time.time()
        with made.noting() as by: clip=_retry(lambda: P.render_one_scene(prompt(ctx,s,plainly=plainly), frames, start, w, h, name, step, fps, end, prompt(ctx,s,before=True,plainly=plainly), films(ctx,s), tail(ctx,s)))
        took=time.time()-t0
        if mover(ctx,s).startswith(rig.MARK): brought={"sound":f"{name}_sound.wav"} if (OUTDIR/f"{name}_sound.wav").is_file() else {}  # a workflow can make sound too
        else: m=animator(ctx,s); times.learn(m,w*h,took/(s["seconds"] if m in FIRST else frames*w*h/1e6))
    if s["motion"]=="handheld" and not still: P.handheld(clip,bool(follows),bool(leads))
    sec=P.ff_dur(clip); thumb=P.frame_at(clip, sec/2, OUTDIR/f"{name}.jpg")
    if not still: keep_credit(ctx,clip.name,made.got(by,"",*(drawn_by(ctx,s,image) if image else []),*last))
    if not (last or ends_told(s)): s["end"]=None  # drawn for a take before this one, which had to arrive there
    s["takes"].append({"clip":clip.name,"thumb":thumb.name,"image":image,"follows":follows,"size":[w,h],"sec":sec,"qc":None,"fps":fps,"said":said,"lead":lead,"small":small,"ending":ending(s),"mine":bool(image and s["own"]),**still,**brought,**({"follows_cut":left_out} if left_out else {}),**({"leads":leads} if leads else {})})
    s["take"]=n; s["stale"]=False; save(ctx)

TAKES_PLACE = {"person":"the main person","place":"the place around them","object":"the main object"}
def alter(j, ctx, s, text, who):
    """A new take: what the film shows of this one, changed as the text says. who: ids of the cast to put in it. Like the user's own video it is never redone by itself."""
    t=take(ctx,s); a,b=ends(t); fps=ctx["settings"]["fps"]; w,h=t["size"]; sec=length(t); name=f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}"
    j["scene"]=s["id"]; j["step"]="Changing the video"; j["eta"]=time.time()+60+sec*change_time(ctx); cast=[dressed(s,member(ctx,c)) for c in who]
    for n,c in enumerate(cast,1): text=re.sub(rf"\b{re.escape(c['name'])}\b",f"image {n}",text) if c["name"] else text  # a name must not be translated
    words=[P.in_english(text).rstrip(" .")] if text else []
    words+=[f"Replace {TAKES_PLACE[c['kind']]} with image {n}" for n,c in enumerate(cast,1) if f"image {n}" not in " ".join(words[:1]).lower()]
    words=". ".join(words+[f"Image {n} shows a {c['kind']}{': '+x if (x:=looking(c)) else ''}" for n,c in enumerate(cast,1)])
    P.check_stop(); cut=OUTDIR/f"{name}_cut.mp4"; part=["-ss",f"{a:.4f}","-i",OUTDIR/t["clip"],"-t",f"{sec:.4f}"]
    P.ff(*part,"-an","-vf",f"fps={fps}","-c:v","libx264","-pix_fmt","yuv420p","-crf","12",cut)
    was=taken_by(ctx,s,t)
    try:
        with made.noting() as by: clip=P.change(cut,words,OUTDIR/f"{name}.mp4",fps,[OUTDIR/c["image"] for c in cast],lambda part: j.__setitem__("step","Changing the video"+(f", {part}" if part else "")))
    finally: rid(cut)
    keep_credit(ctx,clip.name,made.got(by,"",*was)); new={k:t.get(k) for k in ("image","said","small")}|{"clip":clip.name,"source":clip.name,"of":sorted(seen_from(ctx,s,t)),"changed":text or words,"follows":None,"qc":None,"size":[w,h],"sec":P.ff_dur(clip),"fps":fps,"lead":round((t.get("lead") or 0)-a,3) if t.get("lead") else 0,"sound":None}
    new["length"]=new["sec"]; new["thumb"]=P.frame_at(clip,new["sec"]/2,OUTDIR/f"{name}.jpg").name
    if t.get("sound"): P.ff("-ss",f"{a:.4f}","-i",OUTDIR/t["sound"],"-t",f"{sec:.4f}",OUTDIR/f"{name}_sound.wav"); new["sound"]=f"{name}_sound.wav"
    s["takes"].append(new); s["take"]=len(s["takes"])-1; s["stale"]=False; save(ctx)

def mend_time(ctx):
    """[seconds to begin with, seconds for each second that is made again] of a correction by hand."""
    w,h=frame_size(ctx); return [LOADS["scail-2"]+10,round(times.per("scail-2",w*h) or FIRST["scail-2"],1)]
def mended(j, ctx, s, m):
    """A new take: the one in the film with one moment corrected by hand, see mend.py. Only those seconds are made again. In all else it is the take it was: its sound, what is left out of it, what it goes on from."""
    t=take(ctx,s); old=OUTDIR/t["clip"]; w,h=t["size"]; fps=t.get("fps",32); rate=base_rate(fps); name=f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}"; first,each=mend_time(ctx)
    all_=moments.frames({"seconds":t["sec"]},rate); a,b=mend.span(m,t["sec"],rate,all_); part=(b-a)/rate; ref=COMFY_IN/f"{name}.png"; was=taken_by(ctx,s,t)
    j["scene"]=s["id"]; j["step"]="Reading the movement"; j["eta"]=time.time()+first+each*part; P.check_stop(); W,H=P.follow_size(w,h)
    try:
        lead,masks,at=mend.film(t,old,m,rate,(W//2,H//2),all_,(max(0,a-P.FOLLOW_LAP),b+P.FOLLOW_JOIN+4),OUTDIR/f"{name}_stage",P.check_stop); P.frame_at(old,at,ref)
        j["step"]=f"Animating, {m['from']:.1f} to {m['to']:.1f} s again, the rest stays"
        with made.noting() as by: clip=_retry(lambda: P.follow(ref.name,lead,prompt(ctx,s,still=True,goes=danced(s)),t["sec"],w,h,OUTDIR/f"{name}.mp4",fps,masks,(old,a,b)))
    finally:
        for f in (OUTDIR/f"{name}_stage_lead.avi",OUTDIR/f"{name}_stage_masks.avi",ref): f.unlink(missing_ok=True)
    keep_credit(ctx,clip.name,made.got(by,"",*was)); new={k:copy.deepcopy(v) for k,v in t.items() if k not in ("flaws","better","again",*(("pace","plain","sync","danced") if t.get("pace") else ()))}; same=lambda k: sorted(same_edge(t,k)|same_edge(even_time(t),k))  # a slowed clip stays as slow as it is: from now on it is the clip itself
    new.update(clip=clip.name,sec=P.ff_dur(clip),qc=None,part=[a,b],mended=[*(t.get("mended") or []),m],edges={"start":same("start"),**({"end":same("end")} if b<all_ else {})})
    new["thumb"]=P.frame_at(clip,min(m["at"],new["sec"]-.05),OUTDIR/f"{name}.jpg").name
    if t.get("source"):  # the user's own video: from now on this is the clip that is kept, as in alter()
        for k in ("speed","sound0","fit","shape","blur",*LAID): new.pop(k,None)
        new.update(source=clip.name,of=sorted(seen_from(ctx,s,t)),changed=t.get("changed") or "Corrected by hand",length=new["sec"])
    s["takes"].append(new); s["take"]=len(s["takes"])-1; save(ctx)

def unchecked(ctx, s):
    """Also a take of which only the camera was measured, because no model answered (picture None): its picture was never looked at."""
    t=take(ctx,s); return ctx["settings"]["qc_check"] and t and (not t["qc"] or t["qc"].get("picture",0) is None) and not t.get("source") and not t.get("pace") and s["visual"] and not s["photo"]  # a held moment stands still because the user wants it

def handled(ctx, s): return [c["name"] for c in seen(ctx,s) if c["kind"]=="object" and c["name"]]  # the things in the scene that must stay as they are

def camera_way(t):
    """What the camera does in a take, see moved.path(). A clip that cannot be read costs the film nothing."""
    try: return [list(x) for x in moved.path(OUTDIR/t["clip"])]
    except Exception as e: print("movement:",repr(e)[:200]); return []

def happenings(t, act, moves):
    """What happens in a take and should not, or the other way round, in words, or ""."""
    pics=[OUTDIR/f"{uuid.uuid4().hex}.jpg" for _ in props.MOMENTS]
    try:
        for at,pic in zip(props.MOMENTS,pics): P.frame_at(OUTDIR/t["clip"],t["sec"]*at,pic)
        return reviewer.happens([str(p) for p in pics],act,moves,True)
    finally:
        for p in pics: rid(p)

def painted(t):
    """The writing that the video model put into a take, or "": LTX-2 paints false subtitles, which come and go with the voice. At .3 all 21 of them were read and nothing in 76 clips without, in the middle only 14 (T5576).
    What cannot be read is no subtitle but a tattoo or a label, and what the first picture has too is not the video model's."""
    pic=OUTDIR/f"{uuid.uuid4().hex}.jpg"; can=lambda said: "" if said==reviewer.UNREAD else said
    try: P.frame_at(OUTDIR/t["clip"],t["sec"]*.3,pic); said=can(reviewer.letters(str(pic),True))
    finally: rid(pic)
    had=can(reviewer.letters(str(OUTDIR/t["image"]),True)) if said and t["image"] else ""
    return "" if {*said.lower().split()}&{*had.lower().split()} else said

def check(j, ctx, i, fix, more=False):
    """QC a scene's take unless that is done; with fix, redo a low score from a new image and keep the best take. Between two scenes that stay it is only animated again, so that it still fits there."""
    s=ctx["scenes"][i]; t=take(ctx,s); st=ctx["settings"]
    if not unchecked(ctx,s): return
    things=handled(ctx,s); good=st["qc_threshold"]; steady=[]  # steady: takes with a good picture, in which only something that happens is wrong
    def verdict(t, more=False):
        q=look(j,ctx,s,t["thumb"],"Checking the picture against the script",True); good_picture=q and q["match"]>=good; wrong=[]; act=". ".join(x for x in (motion.action(s),moments.words(s,names(ctx)),s["ending"].rstrip(" ."),turning(ctx,s)) if x)
        flaws=t["flaws"]=t["flaws"] if "flaws" in t else proof.picture(OUTDIR/t["clip"],t["sec"])
        wrong+=[f"{'It is black' if x['what']=='black' else 'Nothing moves'} from {x['at']:.1f} to {x['to']:.1f} s" for x in flaws]
        P.check_stop(); j["step"]="Checking the movement against the script"; way=camera_way(t); stray=moved.strays(way,heading(s))
        if things:
            j["step"]="Checking that things stay the same"; odd=props.look(OUTDIR/t["clip"],t["sec"],things,". ".join(x for x in (motion.action(s) or s["visual"],s["ending"],levels.turns(s) and f"The picture turns into another style: {s['turn']['style']}") if x),True)
            if odd: wrong.append(odd)
        if q and wordless(s,act) and (said:=painted(t)): wrong.append(f"Letters that nobody asked for: {said}")
        if good_picture and (odd:=happenings(t,act,bool(way) or s["motion"] not in ("static","handheld"))): wrong.append(odd)
        if q and wrong: q["match"]=max(0,min(q["match"],good-1)); q["issues"]=". ".join(wrong+[q["issues"]]*(not re.match(r"none\b|$",q["issues"],re.I)))
        if q or stray or flaws: q={**(q or {"match":None,"depicts":"","issues":". ".join(wrong) or "none"}),"way":way}; q["picture"]=q["match"]  # what it is worth when the user says that the camera is right
        if stray or flaws: q["match"]=max(0,min(good if q["match"] is None else q["match"],good-1))
        if good_picture and (wrong or stray): steady.append(t)
        t["qc"]=q; save(ctx)
        if not more: reviewer.unload()
        return q
    known=t.get("flaws"); q=verdict(t,more); torn=bool(t["flaws"])
    if t.get("part") or t.get("mended"): return  # the user changed one moment and wants the rest as it was
    if not (q and fix and st["autofix"]) or q["picture"] is None and (known or not torn) or q["match"]>=st["qc_threshold"]: return  # None: nobody could say whether another take is better
    if s["id"] in j.get("fine",()) and (s.get("vet") or {}).get("match",good)<good: return  # the user took this picture although the checker did not: moving it once more changes nothing
    if more: reviewer.unload()
    first=s["take"]
    def attempt(n):
        if not s["own"] and s["id"] not in j.get("fine",()) and take(ctx,s) not in steady: s["image"]=None  # the picture was fine when only a thing changed, or when the user said so (sheet.py)
        new_take(j,ctx,i,chain=meets(ctx,i))
        return s["take"], verdict(s["takes"][s["take"]]) or torn and {"match":good}  # no model looked, but it is whole
    try: reviewer.improve(q, st["qc_threshold"], st["qc_retries"], attempt)
    finally:  # also when the user stops it half-way: the film keeps the best take, not the last one
        s["take"]=max(range(first,len(s["takes"])), key=lambda k:(s["takes"][k]["qc"] or {"match":good if torn else -1})["match"])
        s["takes"][s["take"]]["again"]=len(s["takes"])-1-first
        if not s["own"]: s["image"]=s["takes"][s["take"]]["image"]
        end_with_take(s)
        if s["take"]!=first and not s["takes"][s["take"]]["follows"]: s["continues"]=False  # it has a first image of its own now
        save(ctx)

def workflows_ready(j, ctx, what, sid):
    """The workflows that a job will draw and animate with, asked before its first picture: hours later is too late to hear that a file is missing."""
    asks={}; one=next((i for i,s in enumerate(ctx["scenes"]) if s["id"]==sid),None); last=one
    while what=="rest" and last+1<len(ctx["scenes"]) and ctx["scenes"][last+1]["continues"]: last+=1
    for i,s in enumerate(ctx["scenes"]):
        if not (to_render(ctx,s) and not s["photo"] if what=="film" else not take(ctx,s) if what=="stills" else one is not None and one<=i<=last): continue
        goes=i and s["continues"] and what!="image"; has=s["own"] or s["image"] and (OUTDIR/s["image"]).is_file() and what not in ("take","image")
        if not (goes or has or with_klein(ctx,s) or stage.start(s) and models.has("references") or drawing(s)): asks.setdefault((drawer(ctx,s),"picture"),[]).append(i+1)
        if what in ("film","take","animate","rest") and not (s["photo"] or steered(s) or mouth(ctx,s)): asks.setdefault((mover(ctx,s),"video"),[]).append(i+1)
    for (model,as_),where in asks.items():
        if not model.startswith(rig.MARK): continue
        P.check_stop(); j["step"]="Checking your workflows"
        try: rig.ready(model,as_,l if as_=="picture" and rig.takes(model,l:=ctx["settings"].get("lora","")) else "")
        except RuntimeError as e: raise RuntimeError(f"Scene {', '.join(map(str,where))}: {e}")

def render(j, ctx, *what, **more):
    """See work(). The models that worked on the film are written down, also when it is stopped.
    shortcut: one list for the whole film, so a model whose take was replaced is still named; keep them with each take when somebody needs it exactly."""
    try: work(j,ctx,*what,**more)
    finally:
        if (now:=sorted({*ctx.get("models",[]),*origin.named()}))!=ctx.get("models",[]): ctx["models"]=now; save(ctx)
def work(j, ctx, what="film", sid=None, text="", who=(), moment=None):
    """film: render what is missing or edited, check, mix. take (new image) / animate (same image) / image: one scene.
    rest: this scene and those that continue its shot. stills: preview images. end: the picture a scene arrives at.
    voice: record one scene's line, or say it again when there is a recording that fits (text: the number of the line that is said again, when there are several). sound: other sound effects for one scene. score: compose another version of the music. cast: draw a cast member anew, or all that have no
    picture. same: compare who and what is seen in several scenes. alike: see one_look(), text is the name and sid the scene. hear: see captions.py, text is the language. retouch: change the picture of a scene or cast member as the text says. change: change a scene's take, see alter(). mend: correct one moment of it, see mended(). speed, fit, place: see recut(), for place text is JSON. pace: see repace(), text is {"points","sync"}."""
    scenes=ctx["scenes"]
    if what in ("cast","retouch","end","voice","sound","score","speed","fit","place","pace","same","alike","hear"):
        j["eta"]=time.time()+15; s=next((s for s in scenes if s["id"]==sid),None); j["scene"]=s and sid
        if what=="score": compose(j,ctx,sum(length(clip_of(ctx,x) or {"sec":x["seconds"]}) for x in scenes)+1+titles.card_sec(ctx["settings"]))
        elif what=="voice": narrations(j,ctx,[s],again=[int(text)] if text else range(len(turns(s))) if current(ctx,s) else ())
        elif what=="same": j["eta"]=time.time()+10+2*len(scenes); same(j,ctx,asked=True)
        elif what=="alike": one_look(j,ctx,text,sid)
        elif what in ("speed","fit","place"): recut(j,ctx,s,what,float(text) if what=="speed" else json.loads(text) if what=="place" else text)
        elif what=="pace": repace(j,ctx,s,**json.loads(text))
        elif what=="sound": effects(j,ctx,s)
        elif what=="hear": captions.hear(j,ctx,sid,text)
        elif what=="cast":
            these=[member(ctx,sid)] if sid else [c for c in ctx["cast"] if not c["image"]]; to_english(j,ctx,[(ctx["style"],""),*((c["look"],c["id"]) for c in these)])
            for c in sorted(these,key=lambda c: bool(c["double"])): c["own"]=False; portrait(j,ctx,c); sid and redrawn(ctx,c)  # a double is drawn from the picture of whom it belongs to
        elif what=="retouch":
            retouch(j,ctx,s or member(ctx,sid),text)
        else:
            i=scenes.index(s)
            if s["continues"] and prev_clip(ctx,i): start=COMFY_IN/last_picture(ctx,i,sid)
            else: stills(j,ctx,[s]); start=OUTDIR/s["image"]
            end_picture(j,ctx,s,start,new=True); outdate(s,picture=False)
        save(ctx); return
    if what not in ("change","mend"): workflows_ready(j,ctx,what,sid)
    if what=="film":  # each kind of work for all scenes at once, as far as the scenes allow: every change of engine reloads gigabytes
        said=narrations(j,ctx,scenes)
        to_english(j,ctx,[x for s in scenes if to_render(ctx,s) and not own_take(s) for x in drawn_words(ctx,s,models.has("references"))])  # also the last pictures, which are drawn between the clips
        stills(j,ctx,[s for i,s in enumerate(scenes) if not (i and s["continues"]) and (to_render(ctx,s) or not own_take(s) and said[i][1]>take(ctx,s)["sec"])],vet=True)
        for i,s in enumerate(scenes):
            t=take(ctx,s)
            if own_take(s) and not s["stale"]:  # another format or frame rate, or narration that is longer than the video
                own=s["takes"][s["take"]]; sec=narration(j,ctx,s)[1]; sec=sec+0.5 if sec>own["length"] else own["length"]
                if not t or abs(sec-t["sec"])>0.1 or t.get("fps",32)!=ctx["settings"]["fps"] or bool(t.get("blur"))!=whole(ctx,s): j["scene"]=s["id"]; j["step"]="Fitting your video"; P.check_stop(); fit(ctx,own,OUTDIR/own["source"],sec); save(ctx)
            elif to_render(ctx,s) or narration(j,ctx,s)[1]>t["sec"]: new_take(j,ctx,i)
            if i+1<len(scenes) and scenes[i+1]["continues"]: check(j,ctx,i,fix=True)  # settle it before the next one starts from it
        todo=[i for i,s in enumerate(scenes) if unchecked(ctx,s)]
        for i in todo: check(j,ctx,i,fix=True,more=i!=todo[-1])
        same(j,ctx)
    elif what=="stills":
        stills(j,ctx,[s for i,s in enumerate(scenes) if not take(ctx,s) and not (i and s["continues"])],vet=True); return
    else:
        i=next(k for k,s in enumerate(scenes) if s["id"]==sid); s=scenes[i]; j["scene"]=sid
        had=s["image"]
        if what=="image": s["image"]=None; keeping(ctx,s,had,lambda: stills(j,ctx,[s])); image_changed(s); save(ctx); return
        if what=="take" and not s["own"]: s["image"]=None
        end=i+1
        while what=="rest" and end<len(scenes) and scenes[end]["continues"]: end+=1
        if what=="change": alter(j,ctx,s,text,who); end=i
        if what=="mend": mended(j,ctx,s,moment); end=i
        for k in range(i,end): j["rest"]=scenes[k:end]; keeping(ctx,s,had,lambda: new_take(j,ctx,k,meet=what!="rest")); check(j,ctx,k,fix=False)
        same(j,ctx)
        if not ctx.get("file") or not all(take(ctx,x) for x in scenes): return  # no film yet to put it in
    mix(j,ctx)

def keeping(ctx, s, had, work):
    """Work that draws the scene's picture anew. When it is stopped or fails before there is one, the scene has the one from before."""
    try: work()
    except BaseException:
        if had and not s["image"]: s["image"]=had; save(ctx)
        raise

def effects(j, ctx, again=None):
    """Sound effects for the scenes that have none, or another version of those in the scene again. Scenes that share a recording get one that is long enough for all."""
    scenes=ctx["scenes"]; full=[(clip_of(ctx,s) or {"sec":s["seconds"]})["sec"] for s in scenes]; have=recordings(ctx)
    if again:
        i=scenes.index(again)
        if have[i]: i=have[i][2]
        else:  # it is heard from the first scene that shares it
            n=i
            while i and not have[i-1] and shares_sound(ctx,i) and sum(full[i-1:n+1])<=LONGEST: i-=1
        todo=[i]
    else: todo=[i for i,s in enumerate(scenes) if sounds(ctx,s) and not have[i]]
    for i in todo: P.in_english(heard(scenes[i]))  # all words first: the writer and ComfyUI do not fit into the memory together
    for i in todo:
        if not again and recordings(ctx)[i]: continue  # the one before it was made for both
        s=scenes[i]; sec=full[i]
        for n in range(i+1,len(scenes)):
            if not shares_sound(ctx,n) or sec+full[n]>LONGEST: break
            sec+=full[n]
        P.check_stop(); j["scene"]=s["id"]; j["step"]="Making sound effects"; old=noises(s)
        with made.noting() as by: src=P.g_sfx(heard(s),sec)
        dst=OUTDIR/f"{ctx['fid']}_{s['id']}_{uuid.uuid4().hex[:6]}_sfx{src.suffix}"; shutil.copy(src,dst); keep_credit(ctx,dst.name,made.got(by,src))
        s["sfx"]={"of":heard(s),"wav":dst.name,"sec":P.ff_dur(dst)}; s["noises"]=[x for x in [*old,s["sfx"]] if x.get("of")==heard(s)][-VERSIONS:]; save(ctx)  # those made from other words go
        for x in old:
            if x not in s["noises"]: discard(x["wav"])
    j["scene"]=None

def composes(ctx): return not ctx.get("song") or bool(ctx["settings"].get("remix",0))
def compose(j, ctx, dur, told=None):
    """Another version of the film's music, dur seconds long; it is the one in the film from now on. told: what music_brief said, when it was asked before."""
    P.check_stop(); song=ctx.get("song"); change=ctx["settings"].get("remix",0); cut=part=None
    j["step"]="Composing music" if not song else "Remixing your music" if change else "Fitting your music"
    if composes(ctx): told=told or music_brief(ctx,dur)
    try:
        src=cut=P.own_sound(OUTDIR/song["wav"], OUTDIR/f"{ctx['fid']}_song.wav", dur, loop=True) if song else None
        with made.noting() as by:
            if told: src,part=sung.compose(j, told["caption"], dur, *([src,change] if song else []), **{**music_options(ctx),**{k:told[k] for k in ("tempo","key","beat","course")}})
        dst=OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_score{src.suffix}"; shutil.copy(src,dst); keep_credit(ctx,dst.name,made.got(by,src,*(credit(ctx,song["wav"]) or [made.own("music")] if song else [])))
    finally:
        if cut: rid(cut)
    m=ctx["score"]={"tags":music_key(ctx),"wav":dst.name,"sec":P.ff_dur(dst),**({"told":told} if told else {}),**({"sung":round(part,2)} if part is not None else {})}; ctx["tunes"].append(m)
    while len(ctx["tunes"])>8: discard(ctx["tunes"].pop(0)["wav"])
    save(ctx); return m

def translated(j, ctx, lines, lang):
    """The lines in another language. What was translated once is kept."""
    known=ctx.setdefault("translated",{}).setdefault(lang,{}); new=[x for x in dict.fromkeys(lines) if x and x not in known]
    if new:
        j["step"]=f"Translating into {LANG_NAMES[lang]}"; P.release("comfy"); done=planner.translate(new,LANG_NAMES[lang])
        if not done: raise RuntimeError("The writer (Ollama) did not translate the subtitles. Check that it is running. Captions in the language that is spoken do not need it.")
        known.update(done); save(ctx)
    return [known.get(x,x) for x in lines]
def spoken_words(ctx):
    """(language, the lines of the finished film in it), as they were spoken when it was mixed."""
    st=ctx["settings"]; x=ctx.get("spoke") or {"lang":st["captions"] and st["captions_lang"] or st["lang"],"words":[x[2] for x in ctx.get("said") or []]}  # before 2026-12-24 a film kept only what its captions say
    return x["lang"],x["words"]
def subtitles(ctx):
    """{language: [(start, seconds, text)]} of the finished film, for every language there is: the spoken one first, then those its words were translated into."""
    said=ctx.get("said") or []; own,words=spoken_words(ctx); have={own:words}
    for lang,known in ctx.get("translated",{}).items():
        if lang in LANG_NAMES and all(w in known for w in words): have.setdefault(lang,[known[w] for w in words])
    return {lang:[(*x[:2],w,*(x[3:] if x[2]==w else [])) for x,w in zip(said,ws)] for lang,ws in have.items()} if said else {}

def sample(ctx, part):
    """A small picture (JPEG) of how the captions, the title or the end card look in this film."""
    st=ctx["settings"]; w,h=frame_size(ctx); k=min(1,800/max(w,h)); w,h=(round(x*k/2)*2 for x in (w,h)); lang=st["captions_lang"] or st["lang"]
    s=next((s for s in ctx["scenes"] if turns(s)),ctx["scenes"][0]); pics=[(take(ctx,x) or {}).get("thumb") or x["image"] for x in [s,*ctx["scenes"]]]
    pic=next((OUTDIR/p for p in pics if p and (OUTDIR/p).is_file()),None); own=logo(ctx); text=next((x["narration"] for x in turns(s)),"")
    f=OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_sample.jpg"
    try: return titles.sample(part,pic,f,w,h,st,lang,ctx.get("translated",{}).get(lang,{}).get(text,text),own and OUTDIR/own).read_bytes()
    finally: rid(f)

def voice_start(said, room, blend):
    """Seconds into the scene at which a voice from off starts: a moment after the cut, or after the transition, if there is room."""
    return round(max(0,min(0.3+(P.BLEND if blend else 0), room-said-0.2)),3) if said else 0

def placed(t, said, room, blend):
    """Seconds into the scene at which its voice starts, and the seconds of the voice that a trimmed start takes away: moving lips keep their voice."""
    if not t.get("lead"): return voice_start(said,room,blend), 0
    at=round(t["lead"]-ends(t)[0],3); return max(0,at), max(0,-at)
def saying(ctx, s, pace=14):
    """Seconds of what is said in a scene. Not spoken yet: as long as such a line usually is, at pace letters a second."""
    n=s.get("narr"); own=recording(s); said=turns(s)
    if not ctx["settings"]["narrate"] or not (own or said): return 0
    return n["sec"] if n and (own or n["key"]==narr_key(ctx,s)) else sum(len(x["narration"]) for x in said)/pace+ANSWER*(len(said)-1)
def lost(ctx, i):
    """Seconds of the scene's line that its trimmed take has no room for."""
    s=ctx["scenes"][i]; t=take(ctx,s)
    if not (t and t.get("trim") and (sec:=saying(ctx,s))): return 0
    room=length(t)-(1/t.get("fps",32) if i else 0); at,skip=placed(t,sec,room,bool(mixes(ctx)[i][0])); return round(max(skip,sec-room+at),1)

# ---------------- a shorter version of a finished film ----------------
SHORTEST = 1.2  # seconds: what a scene without words needs to be understood
def said_for_good(ctx, s):
    """The scene's words cannot become others: lips move with them, the user spoke them, or people answer each other."""
    t=take(ctx,s) or {}; return bool(recording(s) or mouth(ctx,s) or t.get("said") or speech(t,s) or len(turns(s))>1)
def least(ctx, i, said):
    """Seconds that scene i needs when said seconds are spoken in it."""
    s=ctx["scenes"][i]; t=take(ctx,s); long=length(t)
    if speech(t,s): return long
    need=(t["lead"]-ends(t)[0]+said+.2 if t.get("lead") else said+.5+(P.BLEND if mixes(ctx)[i][0] else 0)) if said else 0
    return min(long,max(SHORTEST,need))
def spans(ctx):
    """{scene id: (its first second in the film, the second after it)}"""
    out={}; at=0
    for i,s in enumerate(ctx["scenes"]): t=clip_of(ctx,s); sec=(length(t) if t else s["seconds"])-(1/ctx["settings"]["fps"] if i else 0); out[s["id"]]=(at,at+sec); at+=sec
    return out
def carry(ctx, was):
    """The sounds the user laid under the film go with the scenes they are heard in. was: spans() from before."""
    now=spans(ctx); end=max((b for _,b in now.values()),default=0); out=[]
    for x in ctx.get("sounds",[]):
        for id,(a,b) in was.items():
            if id not in now or not (x["at"]<b and x["at"]+x["len"]>a): continue
            off=max(0,x["at"]-a); c,d=now[id]
            if off<d-c: at=round(c+off,3); out.append({**x,"at":at,"len":round(max(.1,min(x["len"],end-at)),3)}); break
    if "sounds" in ctx: ctx["sounds"]=out
def shorten(ctx, want):
    """Make the film a shorter version of itself, see writer.shorter: only these scenes, with these words. Its takes stay; how much of each is seen is settled by into(), once the new words are spoken."""
    sec=int(want["sec"]); place={s["id"]:i for i,s in enumerate(ctx["scenes"])}; kept=[]; last=None; was=spans(ctx)
    if not 3<=sec<=600: raise ValueError("unknown length")
    for x in want["scenes"]:
        i=place.pop(x["id"]); s=dict(ctx["scenes"][i])
        if "narration" in x and not said_for_good(ctx,s): s["narration"]=str(x["narration"]).strip()[:1000]
        s["continues"]=bool(s["continues"] and i and last==i-1); last=i; kept.append(s)
    if not kept: raise ValueError("no scene")
    edit(ctx,{"scenes":kept}); st=ctx["settings"]; st["card_sec"]=min(st["card_sec"],max(1,sec//5)); carry(ctx,was); ctx["into"]=sec; return ctx
def shares(ctx, said, sec):
    """How long each scene is seen in a film of sec seconds: what it needs for its words, and its part of what is left."""
    long=[length(take(ctx,s)) for s in ctx["scenes"]]; need=[least(ctx,i,x) for i,x in enumerate(said)]
    more=sum(long)-sum(need); k=max(0,min(1,(sec-titles.card_sec(ctx["settings"])-sum(need))/more)) if more>0 else 0
    return [n+(l-n)*k for l,n in zip(long,need)]
def into(j, ctx):
    """Trim the takes so that the film is ctx["into"] seconds long. Only once: after that it is a film like any other."""
    st=ctx["settings"]; voices=lambda: [sec for _,sec in narrations(j,ctx,ctx["scenes"])]; said=voices(); long=shares(ctx,said,ctx["into"])
    over=sum(long)+titles.card_sec(st)-ctx["into"]
    if over>.05 and sum(said)>over and not any(mouth(ctx,s) for s in ctx["scenes"]):  # the voice took longer than expected: it speaks a little faster
        st["speed"]=min(1.5,round(st["speed"]*min(1.2,sum(said)/(sum(said)-over))+.005,2)); long=shares(ctx,voices(),ctx["into"])
    was=spans(ctx); cut=False
    for s,sec in zip(ctx["scenes"],long):
        t=take(ctx,s); a,b=ends(t); off=length(t)-sec
        if cut: s["continues"]=False  # it went on from a picture that is not seen any more
        if cut:=off>.02: trim(t,(a,b+off))
    carry(ctx,was); ctx.pop("into"); save(ctx)

def lay(j, ctx):
    """How the film lies in time: its takes, how long each scene lasts in it, the scenes' [(narration, seconds)], and when each of these starts in its scene with the seconds of it that a trim takes away."""
    takes=[take(ctx,s) for s in ctx["scenes"]]; secs=[length(t)-(1/ctx["settings"]["fps"] if i else 0) for i,t in enumerate(takes)]  # join drops the shared first frame
    voices=narrations(j,ctx,ctx["scenes"]); j["scene"]=None
    return takes,secs,voices,[placed(t,sec,d,bool(m)) for (m,_),t,d,(_,sec) in zip(mixes(ctx),takes,secs,voices)]
def even(j, ctx, takes):
    """What the red, green and blue of each take are multiplied with, so that the scenes match."""
    by=ctx["settings"]["match"] and ctx["settings"]["match_by"]
    if not by or len(takes)<2: return [(1,1,1)]*len(takes)
    j["step"]="Matching the colours"; long=[length(t) for t in takes]
    return grade.gains([grade.measure(OUTDIR/t["clip"],ends(t)[0],d) for t,d in zip(takes,long)], long, *alike(ctx), by/100, [grade.levels(OUTDIR/t["clip"],ends(t)[0],d) for t,d in zip(takes,long)] if ctx["settings"]["match_tone"] and finish.ON else None, [levels.world(ctx,s) for s in ctx["scenes"]])
def enlarge(j, ctx, takes):
    """The clips the film is joined from: the takes, or in a larger film the takes made once more from the user's own files or drawn again with more detail."""
    if not (tall:=lines(ctx)): return [OUTDIR/t["clip"] for t in takes]
    w,h=P.larger(*frame_size(ctx),tall)
    for n,t in enumerate(takes,1):
        if (dst:=large(ctx,t)).is_file(): continue
        P.check_stop(); step=f"{'Fine detail' if redraws(ctx,t) else 'Enlarging'}, scene {n}"; j["step"]=step; part=dst.with_name(dst.stem+"_part.mp4"); fps=t.get("fps",32); src=original(t)
        if redraws(ctx,t):
            t0=time.time()
            with made.noting() as by: P.detail(OUTDIR/t["clip"],part,fps,lambda more:j.__setitem__("step",step+(f", {more}" if more else "")))
            keep_credit(ctx,dst.name,made.got(by)); times.learn("detail",w*h,(time.time()-t0)/(t["sec"]*fps*w*h/1e6))
        else:
            whole_,to=(t["plain"]["sec"],dst.with_name(dst.stem+"_even.mp4")) if src and t.get("pace") else (t["sec"],part)  # time changes only once it has its size
            if src and t.get("photo"): P.photo(OUTDIR/src,to,w,h,whole_-1/fps,fps,t["move"],t.get("blur",False),**as_laid(t))
            else: P.own_clip(OUTDIR/(src or t["clip"]),w,h,to,whole_,fps,**({"speed":t.get("speed",1),"whole":t.get("blur",False),**as_laid(t)} if src else {}))
            if to is not part:
                try: pace.film(to,part,t["pace"],fps,t["sec"])
                finally: rid(to)
        os.replace(part,dst); save(ctx)  # save: the time that is left counts from it
    return [large(ctx,t) for t in takes]
def join(ctx, takes, clips, gains, out, last=False):
    """clips: the pictures of the takes, whole; what is trimmed off is left out here. last: no text and no larger size comes after it."""
    st=ctx["settings"]; return P.concat_clips(clips, out, st["fps"], [TRANSITIONS.get(m,"") for m,_ in mixes(ctx)], st["fade"], titles.card_sec(st), [ends(t) for t in takes], gains, [sec for _,sec in mixes(ctx)], [levels.look(ctx,s) for s in ctx["scenes"]], last, [s.get("closer",0) for s in ctx["scenes"]],
        aims=[None if t.get("blur") or "fit" in (t.get("better") or {}) else t.get("aim") for t in takes])  # seen larger, the part that the user chose stays in view
def tracks(ctx, takes, secs, voices, starts, dur, out):
    """The voice and the effects of the whole film, each as one wav or None. out: name -> file."""
    heard_={}
    def through(wav, s):
        """The file as it is heard in the level of this scene."""
        if not wav or not (how:=levels.sound(ctx,s)): return wav
        if (wav,how) not in heard_: heard_[wav,how]=P.through(OUTDIR/wav,how,out(f"level{len(heard_)}.wav"))
        return heard_[wav,how]
    def spoken(wav, s, d, at, skip):
        """What is said in a scene of d seconds, from its second at on, without the first skip seconds of the file. When somebody in it answers a narrator, each is cut from the file as they are heard."""
        who=inside(ctx,s); on=[p["at"] for p in (s.get("narr") or {}).get("parts",[])]; end=skip+d-at; yield None,at
        if len(on)!=len(who) or len({*who})<2 or not levels.sound(ctx,s): on=[0]; who=[any(who)]
        for a,b,w in zip(on,[*on[1:],end],who):
            if (b:=min(b,end))>(a:=max(a,skip)): yield through(wav,s) if w else wav,b-a,a
    back=(None,-sum(secs)); loud=[s["vol"]/100 for s in ctx["scenes"]]
    laid=lambda talk: [back]+[y for x in ctx.get("sounds",[]) if x["talk"]==talk for y in ((None,x["at"]),(OUTDIR/x["wav"],x["len"],x["from"],x["vol"]/100,any(ramps(x)) and tuple((max(SOFT/4,sec),"tri") for sec in ramps(x))),(None,-x["at"]-x["len"]))]
    def scenes(found, level=1):
        """found: of each scene its sound, the second of it at which the scene begins and the seconds left of it after the scene, or None. What goes on
        crosses over, one recording that runs on is not heard to change, the old sound dies away under a transition, and at a cut both only stay clear of a click."""
        came=(SOFT,"tri")
        for i,(x,d) in enumerate(zip(found,secs)):
            on=0; how="tri"; now,came=came,(SOFT,"tri"); y=found[i+1] if i+1<len(secs) else None
            if not x: yield None,d; continue
            if y and y[0]==x[0] and abs(x[1]+d-y[1])<=1/ctx["settings"]["fps"]+.001: on=SOFT; came=(on,how)
            elif y and y[0]==x[0] and not mixes(ctx)[i+1][1] and x[2]>JUMP: on=JUMP; how="qsin"; came=(on,how)  # something was cut out of one recording: what is behind the voice must not stop for a moment
            elif i+1<len(secs) and (sec:=mixes(ctx)[i+1][1]): on=max(0,min(sec,secs[i+1],x[2]))
            elif i+1<len(secs) and goes_on(ctx,i+1) and found is not says and (sec:=min(CROSS,d/2,secs[i+1]/2,x[2]))>SOFT: on=sec; how="qsin"; came=(on,how)
            yield OUTDIR/x[0],d+on,x[1],loud[i]*level,(now,(on or SOFT,how)); yield None,-on
    late=[(1/ctx["settings"]["fps"]) if i else 0 for i in range(len(takes))]  # the join leaves out the first picture of a clip, so its sound begins there too
    own=lambda x,t,o: x and (x,ends(t)[0]+o,ends(t)[1]); says=[own(through(speech(t,s),s),t,o) for s,t,o in zip(ctx["scenes"],takes,late)]
    voice=P.build_track([x for (wav,_),d,(at,skip),s in zip(voices,secs,starts,ctx["scenes"]) for x in spoken(wav,s,d,at,skip)]+[back,*scenes(says)]+laid(True), dur, out("voice.wav"))  # back to the start: both may speak in one scene
    made=recordings(ctx) if ctx["settings"]["sfx"] else [None]*len(takes)
    heard_in=[not speech(t,s) and own(through(clip_sound(t,s),s),t,o) or x and (through(x[0]["wav"],s),x[1],x[0]["sec"]-x[1]-d) for s,t,x,d,o in zip(ctx["scenes"],takes,made,secs,late)]
    # each place has one recording that runs on: where the film comes back to it, it goes on from where it stopped
    places=[air(ctx,s) for s in ctx["scenes"]]; under=[None]*len(takes); long={}
    for i,(x,d) in enumerate(zip(places,secs)):
        if x: under[i]=[x["wav"],long.get(x["wav"],0),0]; long[x["wav"]]=long.get(x["wav"],0)+d
    more=max([CROSS,*(sec for _,sec in mixes(ctx))]); files={}
    for n,(wav,d) in enumerate(long.items()): files[wav]=out(f"air{n}.wav"); P.ff("-stream_loop","-1","-i",OUTDIR/wav,"-t",f"{d+more:.3f}",files[wav])
    under=[x and (through(files[x[0]],s),x[1],long[x[0]]+more-x[1]-d) for x,d,s in zip(under,secs,ctx["scenes"])]
    return voice, P.build_track([*scenes(heard_in),*([back,*scenes(under,AIR)] if files else []),*laid(False)], dur, out("sfx.wav"))

def lines_at(ctx, secs, voices, starts):
    """When each line is said in the film: [(scene, number of the line, from, to)]."""
    out=[]; at=0
    for s,d,(wav,sec),(on,skip) in zip(ctx["scenes"],secs,voices,starts):
        if wav: out+=[(s["id"],n,max(at+on,at+on-skip+p["at"]),min(at+d,at+on-skip+p["at"]+p["sec"])) for n,p in enumerate((s.get("narr") or {}).get("parts") or [{"at":0,"sec":sec}])]
        at+=d
    return [x for x in out if x[3]>x[2]]
def lips_match(j, ctx, s, t):
    """Kept with the take: {wav: the voice, late: seconds by which its lips are later than that voice, None when it cannot be told}. None: nobody's lips had to follow a voice here, or the faces cannot be found."""
    n=s.get("narr"); wav=n and n["wav"]
    if not wav or not t.get("lead") or t.get("small") or not t.get("said") or outdated(ctx,s) or not faces.ready(): return None
    if (t.get("lips") or {}).get("wav")!=wav:
        P.check_stop(); j["step"]="Checking the lips against the voice"; rate=25; moves=faces.mouth(OUTDIR/t["clip"],rate)
        t["lips"]={"wav":wav,"late":None if moves is None else proof.lips(moves,rate,P.read_wav(OUTDIR/wav),t["lead"])}
    return t["lips"]

def addon_key(ctx, model): st=ctx["settings"]; return f"{st['lora']}|{model}",{"weight":st.get("lora_weight",.8),"words":P.trigger(st["lora"])}
def addon_plain(ctx):
    """The film's add-on was tried with the model that draws, as it is set now, and the pictures looked the same with and without it. None: not tried."""
    st=ctx["settings"]; model=st["imgmodel"] if st["imgmodel"]!="auto" else ctx.get("auto_model")
    if not st.get("lora") or not model: return None
    k,how=addon_key(ctx,model); x=models.stored("addons.json").get(k); return None if not x or not x["shows"] and x["how"]!=how else not x["shows"]
def try_addon(j, ctx, s, model):
    """Does the add-on change how this model draws? One small picture with it and one without, from the same seed, and one more pair when they look the same; once for the two of them, and again only when it did nothing and its strength or its words are others now."""
    st=ctx["settings"]; k,how=addon_key(ctx,model); was=models.stored("addons.json").get(k)
    if not st["qc_check"] or was and (was["shows"] or was["how"]==how): return
    j["step"]="Checking the style add-on"; w,h=frame_size(ctx); z=min(1,(400000/(w*h))**.5); w,h=(max(256,round(x*z/16)*16) for x in (w,h)); words=picture_words(ctx,s)+P.FINE
    pair=lambda seed: proof.style(*(faces.read(P.picture(words,model,w,h,lora,how["weight"],seed=seed)) for lora in (st["lora"],"")))
    try:
        far=pair(7)
        if far<proof.STYLE: far=max(far,pair(8))  # before a good add-on is said to do nothing
    except Exception as e: print("trying the add-on:",repr(e)[:300]); return  # the film goes on, nothing is said about it
    with models.lock: models.store("addons.json",{**models.stored("addons.json"),k:{"shows":far>=proof.STYLE,"far":far,"how":how}})

def examined(ctx, takes, secs, file):
    """What was looked at in this film, what was made again by itself, and what is wrong with the finished file: {faults, scenes, pictures, clips, lines, voices, words, again}. Only what really was looked at is counted."""
    st=ctx["settings"]; card=titles.card_sec(st); plan=sum(secs)+card; free=[]; at=0
    fade=st["fade"] if isinstance(st["fade"],(tuple,list)) else (st["fade"],)*2
    if fade[0]: free.append((0,.8))
    if fade[1] or card: free.append((sum(secs)-1,plan))
    for s,t,sec,(m,took) in zip(ctx["scenes"],takes,secs,mixes(ctx)):
        if m: free.append((at,at+took))
        if own_take(s) or s["photo"] or any(x["what"]=="black" for x in t.get("flaws",[])): free.append((at,at+sec))  # the user's own, or named at the scene
        at+=sec
    lines=[p for s in ctx["scenes"] if st["narrate"] and current(ctx,s) for p in lines_of(s["narr"])]; looked=[(p.get("proof") or {}).get("looked",[]) for p in lines]
    return {"faults":proof.whole(OUTDIR/file,plan,free),"scenes":len(takes),"pictures":sum(bool(t["qc"]) and t["qc"].get("picture",0) is not None for t in takes),"clips":sum("flaws" in t for t in takes),
            "lines":len(lines),"voices":sum("sound" in x for x in looked),"words":sum("words" in x for x in looked),"again":sum(t.get("again",0) for t in takes)+sum((p.get("proof") or {}).get("again",0) for p in lines)}

def mix(j, ctx):
    """Stitch the takes in the film and master narration, effects and music. Sound that still fits is reused."""
    fid=ctx["fid"]; st=ctx["settings"]; tmp=[]; j["scene"]=None; j["eta"]=0
    def out(name): tmp.append(OUTDIR/f"{fid}_{name}"); return tmp[-1]
    if ctx.get("into"): into(j,ctx)
    takes,secs,voices,starts=lay(j,ctx); music=None; gains=even(j,ctx,takes)
    clips=enlarge(j,ctx,takes); short=LARGE.get(st["upscale"],0); text=titles.key(st,logo(ctx),written(ctx)); grows=short and min(P.ff_size(clips[0]))!=short
    j["step"]="Joining the scenes"; silent=join(ctx, takes, clips, gains, out("silent.mp4"), last=not (text or grows)); dur=P.ff_dur(silent)
    said,spoke,lang=captions.said(j,ctx,takes,secs,voices,starts)
    words=[(round(sum(secs[:i]),3),secs[i],*w) for i,w in enumerate(written(ctx)) if w[0]]
    m=ctx.get("score") or {}; stale=st["music"] and (m.get("tags")!=music_key(ctx) or m["sec"]<dur-1 or not (OUTDIR/m["wav"]).is_file()); told=None
    if stale and composes(ctx): j["step"]="Thinking about the music"; told=music_brief(ctx,dur)  # before the effects: the writer and ComfyUI do not fit into the memory together
    if st["sfx"]: effects(j,ctx)
    voice,sfx=tracks(ctx,takes,secs,voices,starts,dur,out)
    if st["music"]:
        if stale: m=compose(j,ctx,dur,told)
        music=OUTDIR/m["wav"]
    ctx["models"]=sorted({*ctx.get("models",[]),*origin.named()}); at=lines_at(ctx,secs,voices,starts); clear={}
    def under(heard): found,low=proof.covered(heard,at,st["autofix"]); clear.update(found); return low
    P.check_stop(); j["step"]="Mixing the sound"; mixed=P.master_mix(silent, voice, music, sfx, out("mixed.mp4"), [st[k]/100 for k in ("vol_voice","vol_music","vol_sfx")], any(map(speech,takes,ctx["scenes"])) or any(x["talk"] for x in ctx.get("sounds",[])),*([under] if st["qc_check"] and at else []))
    final=OUTDIR/f"{fid}_film{uuid.uuid4().hex[:8]}.mp4"  # a new name each time: the browser may still be playing the old file
    pic=logo(ctx); pic=pic and OUTDIR/pic
    if text: j["step"]="Adding the text"; titles.finish(mixed, final, short, lettered(ctx), lang, said, pic, st["fps"], st["fade"], words)
    elif grows: j["step"]=f"Upscaling to {st['upscale']}"; P.upscale_video(mixed, final, short)
    else: shutil.copy(mixed, final)
    rid(silent); origin.put(final,*marked(ctx))
    ctx["checked"]=None
    if st["qc_check"]:
        j["step"]="Checking the film"
        try:
            lips=[(s["id"],x["late"]) for s,t in zip(ctx["scenes"],takes) if (x:=lips_match(j,ctx,s,t)) and x["late"] is not None]; plain=addon_plain(ctx)
            ctx["checked"]={**examined(ctx,takes,secs,final.name),"clear":clear.get("looked",0),"spoken":len(at),"lowered":clear.get("lowered",0),"covered":clear.get("covered",[]),"lips":len(lips),"late":[{"scene":s,"sec":x} for s,x in lips if abs(x)>=proof.OFF_LIPS],"addon":plain is not None}
        except Exception as e: print("checking the film:",repr(e)[:300])  # the film is there, only nobody looked at it
    old=[ctx.get("file"),*(x["file"] for x in ctx.get("exports",[]))]; ctx["file"]=final.name; ctx["had"]=had(ctx); ctx["exports"]=[]; ctx["said"]=said; ctx["spoke"]=spoke; ctx["words"]=words; ctx["built"]=signature(ctx); ctx["credited"]=made.rows(uses(ctx)); save(ctx)
    for f in tmp+[OUTDIR/x for x in old if x]:
        try: f.unlink(missing_ok=True)
        except OSError: pass  # still open in a player; removed with the film
