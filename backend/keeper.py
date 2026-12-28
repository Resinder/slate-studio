"""Slate Studio — keeper: whom a film draws, or gives a voice, is in the library by itself, so that a character is there for the next film without a button.
It looks after every job of a film. Such an entry says which film it is from (`from`: {fid, title, cid}) until the user saves or changes it by hand: then it is theirs, and a film asks before it changes it.
Only a voice that is missing is no question: whoever the entry is from, the first film that gives them one puts it there, so that they speak with it in the next film too.
What needs the user is asked in the film (asks): is this the one of the same name in the library, and may a new picture go where others use it too.
A cast member knows: saved, the entry; base, the picture the two had in common; kept, what this film put there; another, the name that is somebody else's; apart, the picture that stays in this film; aside, the voice that does."""
import contextlib, filecmp
import config, film, library
from planner import known_as

OFF = "keeper_off"  # in the settings
def on(): return not config.SETTINGS.get(OFF)

def there(c): return bool(c["image"]) and (film.OUTDIR/c["image"]).is_file()
def elsewhere(ctx, c):
    """Does another film, a series or a preset use this entry, or somebody else in this film? An id is found by its letters: that is quick with hundreds of films, and when in doubt it says yes."""
    eid=c["saved"]; me=film.manifest(ctx["fid"]).name
    def names(p):
        try: return eid.encode() in p.read_bytes()
        except FileNotFoundError: return False
        except OSError: return True
    return any(x is not c and x.get("saved")==eid for x in ctx["cast"]) or any(names(p) for p in (*config.DATA.glob("*.json"),*film.OUTDIR.glob("*.job.json")) if p.name!=me)
def made(ctx, c, e): f=e["from"] or {}; return (f.get("fid"),f.get("cid"))==(ctx["fid"],c["id"])
def ours(ctx, c, e): return made(ctx,c,e) and not elsewhere(ctx,c)  # the film may change it without a question
def pending(c, e):
    """The film has a new picture of them, and the library still the one from before, or none. When both have changed, library.newer says so."""
    if not there(c) or e["kind"]!=c["kind"] or c["image"]==c.get("base"): return False
    if not e["image"]: return True
    old=film.OUTDIR/(c.get("base") or "?"); now=library.folder(e["id"])/e["image"]; return old.is_file() and now.is_file() and filecmp.cmp(old,now,shallow=False)
def update(ctx, c, e):
    """The film's picture, with the words it was drawn from, goes to the entry. Looks that were drawn from the one before stay and say so (library.mark)."""
    e=library.put(e["id"],film.OUTDIR/c["image"],look=c["look"] or e["look"],own=c["own"]); c["base"]=c["image"]; c.pop("left",None); c["kept"]={**(c.get("kept") or {}),"pic":c["image"]}
def voice(ctx, c, e):
    """The voice they speak with in this film, when the entry has none or another one; else None. One that the user took out of the entry stays out."""
    k=c.get("kept") or {}; there=(e["sample"] or {}).get("wav")
    if not c["kind"]==e["kind"]=="person" or k.get("wav") and (not there or k["wav"]==there and k.get("said")==library.speaks_as(ctx,c["id"])[1:3]): return None
    own=copied(c)
    if not own and film.owner(ctx,c): return None  # a double: the voice is kept with whom it belongs to
    if own and own.get("of") or not (s:=library.heard(ctx,c["id"])): return None  # it came from the library: library.newer says when that has another one
    s=own or s; f=there and library.file(e["id"],there); return None if f and filecmp.cmp(film.OUTDIR/s["wav"],f,shallow=False) else s
def copied(c):
    """The recording that their voice in this film is copied from, or None: it was made up."""
    s=c["sample"]; return s if s and not c["voice"] and not s.get("air") and (film.OUTDIR/s["wav"]).is_file() else None
def free(ctx, c, e):
    """May their voice go to the entry without a question? It has none, or still the one that this film gave it."""
    k=c.get("kept") or {}; return not e["sample"] or bool(k.get("said")) and k.get("wav")==e["sample"]["wav"] and ours(ctx,c,e)
def speak(ctx, c, e, s):
    speed=c["speed"] if e["sample"] or e["speed"]==1 else e["speed"]  # a pace that the user gave an entry without a voice is theirs
    e=library.put(e["id"],sample={**{k:v for k,v in s.items() if k not in ("saved","of","speed")},"wav":film.OUTDIR/s["wav"]},speed=speed)
    c["kept"]={"pic":c.get("base"),**(c.get("kept") or {}),"said":library.speaks_as(ctx,c["id"])[1:3],"wav":e["sample"]["wav"]}; c.pop("aside",None)
    if copied(c): c["sample"]={**c["sample"],"of":e["sample"]["wav"]}

def namesakes(ctx, c, every):
    """Entries of the same name and kind, when nobody has said yet whether they are the same one. The one that this film made of them is no question."""
    name=known_as(c["name"]); used={x.get("saved") for x in ctx["cast"]}
    return [] if not name or c.get("saved") or c.get("another")==name else [e for e in every if e["kind"]==c["kind"] and known_as(e["name"])==name and e["id"] not in used and not made(ctx,c,e)]

def look_after(ctx, c, every):
    """One cast member. Returns whether the film has to be saved."""
    if c.get("saved"):
        try: e=library.get(c["saved"])
        except KeyError: return False  # the user deleted it: it stays deleted
        new=pending(c,e) and ours(ctx,c,e); said=voice(ctx,c,e); said=said if said and free(ctx,c,e) else None  # ours last: it reads every film
        if new: update(ctx,c,e)
        if said: speak(ctx,c,e,said)
        return bool(new or said)
    if not c["name"].strip() or not (there(c) and not c["own"] or c["kind"]=="person" and library.heard(ctx,c["id"])): return False  # who has no name cannot be found again
    if e:=next((e for e in every if made(ctx,c,e)),None):  # the film could not note it: a full disk, a crash
        c["saved"]=e["id"]
        if elsewhere(ctx,c): return True
    elif namesakes(ctx,c,every): return False
    try: library.from_film(ctx,c["id"],itself=True)
    except BaseException: e or c.pop("saved",None); raise
    return True
def keep(ctx):
    """Everybody in this film. The caller holds film.lock, and saves the film when this says True. What goes wrong with one costs neither the film nor the others; the next job tries again."""
    if not on(): return False
    with library.lock:
        every=library.entries(); done=False
        for c in ctx["cast"]:
            try: done=look_after(ctx,c,every) or done
            except Exception as ex: print("not kept in the library:",repr(ex)[:200])
        return done

@contextlib.contextmanager
def after(fid):
    """Goes around the work on a film, also when it is stopped or fails: who is drawn by then is kept."""
    try: yield
    finally:
        try:
            with film.lock:
                if (ctx:=film.load(fid)) and keep(ctx): film.save(ctx)
        except Exception as ex: print("not kept in the library:",repr(ex)[:200])

def asks(ctx):
    """What the film asks: {who: [{id, entries}], those who may be somebody in the library; changed: [{id, image}], who has a new picture here that others would get too, or [{id, voice, here}], who speaks with another voice here than in the library: both recordings}."""
    if not on(): return {"who":[],"changed":[]}
    every=library.entries() if any(not c.get("saved") for c in ctx["cast"]) else []; who=[]; changed=[]
    for c in ctx["cast"]:
        if same:=namesakes(ctx,c,every): who.append({"id":c["id"],"scenes":sum(c["id"] in s["cast"] and bool(s["image"] or s["takes"]) and not film.own_take(s) for s in ctx["scenes"]),"entries":[{"id":e["id"],"name":e["name"],"image":e["image"] and f"/library/{e['id']}/{e['image']}?small=1","from":(e["from"] or {}).get("title","")} for e in same[:3]]}); continue
        if not c.get("saved"): continue
        try: e=library.get(c["saved"])
        except KeyError: continue
        if c.get("apart")!=c["image"] and pending(c,e) and not ours(ctx,c,e): changed.append({"id":c["id"],"image":e["image"] and f"/library/{e['id']}/{e['image']}?small=1"})
        if e["sample"] and c.get("aside")!=library.speaks_as(ctx,c["id"])[1:3] and (s:=voice(ctx,c,e)) and not free(ctx,c,e): changed.append({"id":c["id"],"voice":f"/library/{e['id']}/{e['sample']['wav']}","here":s["wav"]})
    return {"who":who,"changed":changed}
def answer(ctx, cid, say):
    """another: not the one in the library. update: the new picture goes there. apart: it stays in this film. voice, aside: the same for their voice."""
    c=film.member(ctx,cid)
    with library.lock:
        if say=="another": c["another"]=known_as(c["name"]); keep(ctx)
        elif say=="apart": c["apart"]=c["image"]
        elif say=="update":
            e=library.get(c.get("saved") or "")
            if not pending(c,e): raise ValueError("The library has this picture already, or a newer one.")
            update(ctx,c,e)
        elif say=="aside": c["aside"]=library.speaks_as(ctx,cid)[1:3]
        elif say=="voice":
            e=library.get(c.get("saved") or "")
            if not (s:=voice(ctx,c,e)): raise ValueError("The library has this voice already, or a newer one.")
            speak(ctx,c,e,s)
        else: raise ValueError("unknown choice")
