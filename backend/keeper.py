"""Slate Studio — keeper: whom a film draws, or gives a voice, is in the library by itself, so that a character is there for the next film without a button.
It looks after every job of a film. Such an entry says which film it is from (`from`: {fid, title, cid}) until the user saves or changes it by hand: then it is theirs, and a film asks before it changes it.
What needs the user is asked in the film (asks): is this the one of the same name in the library, and may a new picture go where others use it too.
A cast member knows: saved, the entry; base, the picture the two had in common; kept, what this film put there; another, the name that is somebody else's; apart, the picture that stays in this film."""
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
    """The voice that was made up for them, when the entry has none, or still the one that this film gave it and they speak differently now; else None."""
    k=c.get("kept") or {}
    if c["kind"]!="person" or e["sample"] and not (k.get("said") and k["said"]!=library.speaks_as(ctx,c["id"])[1:3] and k.get("wav")==e["sample"]["wav"]): return None
    return library.heard(ctx,c["id"])
def speak(ctx, c, e, s):
    e=library.put(e["id"],sample={**s,"wav":film.OUTDIR/s["wav"]},speed=c["speed"]); c["kept"]={**(c.get("kept") or {}),"said":library.speaks_as(ctx,c["id"])[1:3],"wav":e["sample"]["wav"]}

def namesakes(ctx, c, every):
    """Entries of the same name and kind, when nobody has said yet whether they are the same one. The one that this film made of them is no question."""
    name=known_as(c["name"]); used={x.get("saved") for x in ctx["cast"]}
    return [] if not name or c.get("saved") or c.get("another")==name else [e for e in every if e["kind"]==c["kind"] and known_as(e["name"])==name and e["id"] not in used and not made(ctx,c,e)]

def look_after(ctx, c, every):
    """One cast member. Returns whether the film has to be saved."""
    if c.get("saved"):
        try: e=library.get(c["saved"])
        except KeyError: return False  # the user deleted it: it stays deleted
        if not made(ctx,c,e): return False
        new,said=pending(c,e),voice(ctx,c,e)
        if not (new or said) or elsewhere(ctx,c): return False  # elsewhere last: it reads every film
        if new: update(ctx,c,e)
        if said: speak(ctx,c,e,said)
        return True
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
    """What the film asks: {who: [{id, entries}], those who may be somebody in the library; changed: [{id, image, film}], who has a new picture here that others would get too}."""
    if not on(): return {"who":[],"changed":[]}
    every=library.entries() if any(not c.get("saved") for c in ctx["cast"]) else []; who=[]; changed=[]
    for c in ctx["cast"]:
        if same:=namesakes(ctx,c,every): who.append({"id":c["id"],"scenes":sum(c["id"] in s["cast"] and bool(s["image"] or s["takes"]) and not film.own_take(s) for s in ctx["scenes"]),"entries":[{"id":e["id"],"name":e["name"],"image":e["image"] and f"/library/{e['id']}/{e['image']}?small=1","from":(e["from"] or {}).get("title","")} for e in same[:3]]}); continue
        if not c.get("saved") or c.get("apart")==c["image"]: continue
        try: e=library.get(c["saved"])
        except KeyError: continue
        if pending(c,e) and not ours(ctx,c,e): changed.append({"id":c["id"],"image":e["image"] and f"/library/{e['id']}/{e['image']}?small=1"})
    return {"who":who,"changed":changed}
def answer(ctx, cid, say):
    """another: not the one in the library. update: the new picture goes there. apart: it stays in this film."""
    c=film.member(ctx,cid)
    with library.lock:
        if say=="another": c["another"]=known_as(c["name"]); keep(ctx)
        elif say=="apart": c["apart"]=c["image"]
        elif say=="update":
            e=library.get(c.get("saved") or "")
            if not pending(c,e): raise ValueError("The library has this picture already, or a newer one.")
            update(ctx,c,e)
        else: raise ValueError("unknown choice")
