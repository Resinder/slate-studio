"""Slate Studio — sides: a person seen from the left, from behind, from above…, as they are usually or in one of their looks. Kept with the entry (library.py: pictures, one for each side of a look),
drawn from the picture of that look or the user's own. A scene that shows somebody from a side is drawn from that side: what no picture shows, the picture model makes up, differently every time."""
import filecmp, re, tempfile
from pathlib import Path
import cv2
import faces, film, library, looks, stage
import pipeline as P
from config import OUTDIR

BODY = "Full body from head to feet, standing, "
VIEWS = {"quarter":(768,1344,BODY+"almost facing the camera, the body and the head turned only slightly to the left, about 20 degrees. Both eyes, both cheeks and the whole mouth can be seen, the eyes look just past the camera."),  # {role: width, height, words}; the words come from a trial with a real person of the library
    "left":(768,1344,BODY+"seen exactly from the side in strict profile, facing the left edge of the picture."),
    "right":(768,1344,BODY+"seen exactly from the side in strict profile, facing the right edge of the picture."),
    "back":(768,1344,BODY+"seen exactly from behind, the back to the camera, only the back of the head and of the clothes can be seen, no face."),
    "above":(1024,1024,"Seen from high above, the camera looks steeply down on the top of the head, the shoulders and the floor around the feet."),
    "below":(768,1024,"Seen from below, the camera is near the floor and looks steeply up, the eyes look over the camera."),
    "face":(1024,1024,"Extreme close-up of the face, straight from the front, the eyes and the skin are sharp."),
    "profile":(1024,1024,"Close-up of the head in strict profile, facing the left edge of the picture.")}
SHOWS = {"quarter":"turned three quarters","left":"from the side, facing left","right":"from the side, facing right","back":"from behind, without the face","above":"from above","below":"from below"}  # what a scene's picture is told about its reference
MEASURED = ("quarter","below","face")  # on the others the face check sees too little of the face to say anything
GOOD = ("agreed","same","close","")  # library.mark(): what a scene may be drawn from
SEEN = r"\b(?:seen|shown|shot|filmed|viewed|view)\s+(?:\w+ly\s+|straight\s+)?from\s+"
BACK = re.compile(SEEN+r"(?:behind|the back)\b(?!\s+(?:a|an|the|his|her|their|some)\b)|\bback view\b|\bback\s+(?:is\s+)?(?:turned\s+)?to(?:wards?)?\s+(?:the\s+)?(?:camera|viewer|us)\b",re.I)
SIDE = re.compile(r"(?<!light )(?<!lit )(?<!wind )\bfrom the side\b(?! of)|\bin (?:strict |full )?profile\b|\bside view\b",re.I)
QUARTER = re.compile(r"\bthree[- ]quarters?\b(?! of)",re.I)
RIGHT = re.compile(r"\b(?:fac|look|turn|walk|run|mov)\w*\s+(?:to(?:wards?)?\s+)?(?:the\s+)?right\b",re.I)

def of(e, look=""): return {p["role"]:p for p in e["pictures"] if p["role"] in library.SIDES and p.get("look","")==look}
def one(e, sid):
    if not (x:=next((x for x in e["pictures"] if x["id"]==sid),None)): raise KeyError(sid)
    return x
def checked(eid, look="", roles=()):
    """The entry, when it can have these sides."""
    e=library.get(eid); look and looks.one(e,look)
    if e["kind"]!="person": raise ValueError("Only a person is kept from every side.")
    if any(r not in library.SIDES for r in roles): raise ValueError("unknown choice")
    if not library.state(e,look): raise ValueError("Add a picture first. Every side is drawn from it.")
    return e
def others(e, look, role): return [p for p in e["pictures"] if (p["role"],p.get("look",""))!=(role,look)]
def keep(eid, look, role, pic, **more):
    """Put this picture at this side, in the place of the one that was there. The list is read anew: another may have come while this one was drawn."""
    with library.lock: e=checked(eid,look,[role]); return library.put(eid,pictures=[*others(e,look,role),{"role":role,"look":look,"file":pic,**more}])
def photo(eid, look, role, pic): return keep(eid,look,role,pic,agreed=True)
def agree(eid, sid, agreed):
    with library.lock: e=library.get(eid); x=one(e,sid); return library.put(eid,pictures=[{**p,"agreed":agreed is True} if p is x else p for p in e["pictures"]])
def drop(eid, sid):
    with library.lock: e=library.get(eid); one(e,sid); return library.put(eid,pictures=[p for p in e["pictures"] if p["id"]!=sid])
def turn(eid, lid, role, look=""):
    """A look that only shows the person from another side becomes that side, without being drawn again."""
    with library.lock:
        e=checked(eid,look,[role]); x=looks.one(e,lid)
        if lid==look or not x["file"]: raise ValueError("unknown choice")
        if of(e,lid): raise ValueError("This look has sides of its own. Remove them first.")
        return library.put(eid,looks=[l for l in e["looks"] if l is not x],pictures=[*others(e,look,role),{"role":role,"look":look,"file":x["file"],"of":library.state(e,look),"alike":x["alike"],"agreed":True}])

def missing(e, look=""): have=of(e,look); return [r for r in library.SIDES if r not in have or library.mark(have[r],e)=="old"]
def rest(e, look, role, anew=()):
    """What a kept side shows of this person that the picture from the front often does not -> (a picture, what it is), or None. Without it the shoes, a bag and the hair behind the head are made up anew for every side.
    Measured: only the back may see the whole of it. The others then stand as the person in it does, so they see the legs, and the right side sees them in a mirror. anew: sides that are drawn again themselves."""
    have=of(e,look); pic=next((library.file(e["id"],have[r]["file"]) for r in ("left","quarter","back") if r!=role and r not in anew and r in have and library.mark(have[r],e) in GOOD),None)
    if not pic or role in ("below","face","profile"): return None
    if role=="back": return pic,"Image 2 shows the same person from another side: the same hair, the same shoes, the same length of the clothes, and everything that is carried."
    im=faces.read(pic); im=cv2.flip(im,1) if role=="right" else im; return (faces.write(im[int(im.shape[0]*.52):],"legs_"+Path(pic).stem),"Image 2 shows only the legs and the shoes of this person: the same clothes there and the same shoes.") if im.shape[0]>=1.5*im.shape[1] else None
def draw(e, base, role, seen=None):
    """One side of the person in the picture base -> (a file, how much the face looks like theirs, or None). seen: from rest()."""
    w,h,view=VIEWS[role]; up=faces.close_up(base) if role=="face" and faces.ready() else None; im=faces.read(base); shod=not seen and BODY in view and im.shape[0]<1.5*im.shape[1]; got=[]  # without a word about shoes, 2 of 11 came out barefoot
    words=f"The same {e['facts'].get('who') or 'person'} from image 1, with the same face, the same hair, the same build and the same clothes"+(", the face as in the close-up in image 2" if up else "")+"."+(" "+seen[1] if seen else " The feet are in shoes that go with the clothes." if shod else "")+f" {view} Plain light grey studio background, soft even light, one single person, in the same style as image 1."
    for _ in range(looks.TRIES if role in MEASURED else 1):
        P.check_stop(); pic=film._retry(lambda: P.klein(words,[base,*([up] if up else []),*([seen[0]] if seen else [])],w,h)); like=looks.likeness(base,pic) if role in MEASURED else None; got.append((pic,like))
        if like is None or like>=faces.SAME: return got[-1]
    return max(got,key=lambda x:x[1])
def make(j, eid, look="", roles=()):
    """Draw these sides, or without any those that are missing, and keep each as soon as it is there -> the entry. j["sides"]: [which one, of how many]."""
    e=checked(eid,look,roles); todo=sorted([r for r in library.SIDES if r in roles] or missing(e,look),key=lambda r: r!="left")  # the left one first: it shows the most of what the others take from it
    for n,role in enumerate(todo):
        P.check_stop(); j.update(step=f"Drawing side {n+1} of {len(todo)}",sides=[n+1,len(todo)]); e=checked(eid,look); name=library.state(e,look); base=library.file(eid,name); have=of(e,look)
        with tempfile.TemporaryDirectory(prefix="slate_",ignore_cleanup_errors=True) as tmp:
            left=have.get("left") if role=="right" and not (len(todo)==1 and "right" in have) else None
            if left and library.mark(left,e) in GOOD:  # shortcut: the other side is this one in a mirror, so that both fit; a scar or a parting changes sides with it. Drawing the right side again draws it by itself
                pic=Path(tmp)/"right.png"; cv2.imencode(".png",cv2.flip(faces.read(library.file(eid,left["file"])),1))[1].tofile(pic); like=None
            else: pic,like=draw(e,base,role,rest(e,look,role,todo[n:]))
            e=keep(eid,look,role,Path(pic),of=name,alike=like)
    return e

def facing(ctx, s, staged):
    """{id of a cast member, or "" for everybody: the sides that fit how the scene shows them, the best first}. Nobody is in it who is seen from the front, or of whom nothing tells."""
    if staged:
        bodies,cam=stage.setting(s,*film.frame_size(ctx)); out={}
        for b in bodies:
            if b.box: continue
            to=stage.unit(cam["pos"]-b.J["head"]); f=b.face(cam,bodies); d=f@to; side="left" if f@cam["right"]<0 else "right"
            out[b.who["who"]]=["back"] if stage.away(b,cam,bodies) else ["above"] if to[1]>.75 else ["below"] if to[1]<-.5 else [side] if d<.35 else ["quarter"] if d<.8 else []
        return out
    if got:={"overhead":["above"],"low":["below"],"ground":["below"],"from behind":["back"]}.get(s["angle"]): return {"":got}
    if len([c for c in film.seen(ctx,s) if c["kind"]=="person"])!=1: return {}  # the words do not tell of whom they speak
    text=" ".join(film.english(ctx,x) or x for x in (s["visual"],s["blocking"]) if x)
    if BACK.search(text): return {"":["back"]}
    if s["angle"]=="profile" or SIDE.search(text): return {"":["right","left"] if RIGHT.search(text) else ["left","right"]}
    return {"":["quarter"]} if s["angle"]=="three-quarter" or QUARTER.search(text) else {}
def chosen(ctx, s, here, staged):
    """{id of a cast member: {"role", "file", "face": a close-up that fits it, or None}} for those of whom the library has the side that this scene shows. They are read from the library each time:
    a film holds no copies of them, and a side that comes later helps its next picture. Only while the film shows the person as the library does: a picture that the film changed is of somebody in other clothes."""
    if not any(c["kind"]=="person" and c.get("saved") for c in here): return {}
    fits=facing(ctx,s,staged); out={}
    for c in here:
        if c["kind"]!="person" or not c.get("saved") or not (want:=fits.get(c["id"],fits.get("",[]))): continue
        try:
            e=library.get(c["saved"]); look=(film.worn(s,c) or {}).get("id",""); base=library.state(e,look); base=base and library.file(e["id"],base); mine=OUTDIR/(c["image"] or "")
            if not base or not mine.is_file() or not filecmp.cmp(base,mine,shallow=False): continue
            have={r:library.file(e["id"],p["file"]) for r,p in of(e,look).items() if (m:=library.mark(p,e)) in GOOD and not (r=="face" and m not in ("agreed","same"))}
        except (KeyError,OSError): continue  # drawn from the front, as without a library
        if role:=next((r for r in want if have.get(r)),None): out[c["id"]]={"role":role,"file":near(have[role],"" if staged else s["shot"]) if role=="back" else have[role],"face":have.get("profile" if role in ("left","right") else "face")}
    return out
def unseen(s, got):
    """The scene, as its picture is told about it: of those who are drawn from behind the words do not say how they look. Measured: a face or a beard in the words is drawn on the back of the head."""
    return {**s,"unseen":ids} if (ids:=[k for k,x in got.items() if x["role"]=="back"]) else s
def near(pic, shot):
    """The back of somebody for a closer shot: only the upper half, or else what is on the head gets lost and the shot comes out wider."""
    if shot in ("","extreme wide","wide","full") or (im:=faces.read(pic)).shape[0]<1.5*im.shape[1]: return pic
    return faces.write(im[:int(im.shape[0]*.55)],"back_"+Path(pic).stem)
def told(got, here, first):
    """What the picture model is told about those references. first: the number of the picture of the first of here."""
    return "".join(f"Image {n} shows {c['name'] or 'the person'} {SHOWS[got[c['id']]['role']]}. " for n,c in enumerate(here,first) if c["id"] in got)
