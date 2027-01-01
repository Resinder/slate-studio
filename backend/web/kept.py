"""Slate Studio — HTTP: what is kept for every film: the library, brands, presets and how names are said, and all of it as one file."""
import contextlib, json, re, time, uuid
from urllib.parse import quote
import ages, backup, brands, faces, film, keeper, library, logo, looks, planner, poster, presets, projects, reviewer, series, setup, sides, spoken, typefaces, webpage
import models as M
import pipeline as P
from config import OUTDIR
import cv2, numpy as np
from fastapi import APIRouter, Form, Body, File, UploadFile, HTTPException
from fastapi.responses import FileResponse, Response, StreamingResponse
from web.common import from_library, inside, let_go, no_room, picture_at, picture_in, receive, swept
from web.films import get_film
from web.jobs import start_job
from web.logos import read_logo

router=APIRouter()

def by_hand(e):
    """What the user gives an entry makes it their own: a film asks before it changes it (keeper.py)."""
    return library.show(library.put(e["id"],**{"from":None}) if e["from"] else e)

@contextlib.contextmanager
def one_picture(file):
    """An uploaded picture, upright, as a file that is gone afterwards."""
    tag=f"lib_{uuid.uuid4().hex[:12]}"
    try:
        raw=receive(file,tag)
        if P.probe(raw)[0]!="image": raise ValueError("There is no picture in this file.")
        yield P.own_photo(raw,OUTDIR/f"{tag}.png")
    except ValueError as e: raise HTTPException(400,str(e))
    except RuntimeError as e: print("library picture:",e); no_room(e); raise HTTPException(400,"Slate Studio cannot read this file. Save it as JPG or PNG and try again.")
    finally:
        for f in OUTDIR.glob(f"{tag}*"): f.unlink(missing_ok=True)

@router.get("/library")
def library_all(): return {"items":[library.show(e) for e in library.entries()],"keeps":keeper.on()}

@router.get("/library/uses")
def library_uses():
    """What each project uses: {name: ids of entries}. A series also has what no episode shows yet."""
    uses={}
    for fid,name in projects.all_().items():
        if not film.manifest(fid).is_file(): continue
        try: uses.setdefault(name,set()).update(library.used(film.load(fid)))
        except Exception as e: print("library: uses:",fid,repr(e)[:200])  # one film that is broken must not hide the others
    for name,s in series.all_().items(): uses.setdefault(name,set()).update(c["id"] for c in s["cast"])
    here={e["id"] for e in library.entries()}; return {"uses":{n: sorted(ids&here) for n,ids in uses.items() if ids&here}}

@router.post("/library/keeps")
def library_keeps(on:bool=Body(...,embed=True)):
    """Whether whom a film draws goes to the library by itself."""
    setup.save(**{keeper.OFF:not on}); return {"keeps":keeper.on()}

@router.get("/library/file")
def library_pack(ids:str):
    """These entries, with commas between them, as one file that POST /backup brings in on another computer."""
    some=[from_library(library.get,i) for i in dict.fromkeys(ids.split(","))]; name=some[0]["name"] if len(some)==1 else f"Library, {len(some)} entries"
    return StreamingResponse(backup.pack(backup.only(some)),media_type="application/octet-stream",headers={"Content-Disposition":f"attachment; filename*=UTF-8''{quote(re.sub(r'[^\w ,-]+','',name)[:60].strip() or 'Library')}.slatebackup"})

@router.post("/library")
def library_put(id:str=Form(""), kind:str=Form("person"), name:str=Form(""), look:str=Form(""), about:str=Form(""), speed:float=Form(1.0), photo:UploadFile=File(None),
    recording:UploadFile=File(None), without:list[str]=Form([]), more:str=Form("")):
    """Create or change an entry. about: what is true about it, for the writer. without: photo and/or voice, to remove them.
    photo may be a video: a picture is taken out of it, and somebody who has no voice yet gets the one that is heard in it.
    more: facts, tags and liked as JSON; what is not in it stays as it is. Facts, unless empty, become the look."""
    try: said=json.loads(more or "{}"); extra={k:type(library.MORE[k])(said[k]) for k in ("facts","tags","liked") if k in said}
    except (ValueError,TypeError): raise HTTPException(400,"unknown choice")
    if not name.strip(): raise HTTPException(400,"Give it a name.")
    tag=f"lib_{uuid.uuid4().hex[:12]}"; new={}
    try:
        if photo and photo.filename:
            raw=receive(photo,tag)
            shows,heard=P.probe(raw)
            if shows not in ("image","video"): raise ValueError("There is no picture in this file.")
            if shows=="video" and heard and kind=="person" and not (recording and recording.filename) and not (id and from_library(library.get,id)["sample"]):
                try: wav=P.own_voice(raw,OUTDIR/f"{tag}_v.wav"); new.update(voice="",sample={"wav":wav,"name":photo.filename[:120],"sec":P.ff_dur(wav)})
                except ValueError: pass  # too short, or silent: the picture is still wanted
            new.update(image=P.own_photo(faces.shown(raw,OUTDIR/f"{tag}_f.png",kind=="person") if shows=="video" else raw,OUTDIR/f"{tag}.png"),own=True)
        elif "photo" in without: new.update(image=False,own=False)
        if recording and recording.filename:
            raw=receive(recording,tag)
            if not P.probe(raw)[1]: raise ValueError("There is no sound in this file.")
            wav=P.own_voice(raw,OUTDIR/f"{tag}.wav"); new.update(voice="",sample={"wav":wav,"name":recording.filename[:120],"sec":P.ff_dur(wav)})
        elif "voice" in without: new.update(voice="",sample=False)
        extra["from"]=None  # what the user makes or changes by hand is their own
        return library.show(from_library(library.put,id,kind=kind,name=name.strip()[:60],look=look.strip()[:1000],about=about.strip()[:2000],speed=max(0.5,min(1.5,speed)),**extra,**new))
    except ValueError as e: raise HTTPException(400,str(e))
    except RuntimeError as e: print("library:",e); no_room(e); raise HTTPException(400,"Slate Studio cannot read this file. Save it as JPG, PNG, MP3 or WAV and try again.")
    finally:
        for f in OUTDIR.glob(f"{tag}*"): f.unlink(missing_ok=True)

@router.post("/library/sort")
def library_sort(look:str=Body(...), kind:str=Body("person")):
    """Sort one text about somebody or something into the fields of its kind, as a job. Nothing is kept: the user sees it first."""
    if kind not in library.FACTS or not look.strip(): raise HTTPException(400,"There is nothing to sort.")
    def work(j): j["step"]="Sorting"; P.release("comfy"); return library.facts(planner.sorted_out(look[:1000],kind,library.FACTS[kind]),kind)
    return start_job(uuid.uuid4().hex[:12],work)

@router.post("/library/{id}/looks")
def look_draw(id:str, ideas:list[str]=Body([]), words:str=Body(""), name:str=Body(""), look:str=Body(""), after:str=Body("")):
    """Draw a new look of a person, a place or a thing from ready ideas (GET /options: look_ideas, for each kind) and words, or draw one (look) again. after: of a place, the look with another side of it whose light this is.
    A job; its result is the entry."""
    words=" ".join(words.split())[:500]; from_library(looks.checked,id,look,ideas,after)
    if not (ideas or words or look): raise HTTPException(400,"Say first what is different.")
    def work(j):
        if words: P.release("comfy")  # the writer reads them first
        try: return by_hand(looks.make(j,id,ideas,words,name.strip(),look,after))
        except KeyError: raise RuntimeError("This is not there any more.")
    return start_job(uuid.uuid4().hex[:12],work)
@router.post("/library/{id}/ages")
def age_make(id:str, stage:str=Body(...), years:int=Body(0), name:str=Body(""), text:str=Body("")):
    """Make a person as a child or a youth (stage, GET /options: ages): an entry of its own, drawn from their picture, with a voice that says the text first. When there is one, only its picture is drawn again. A job; its result is that entry."""
    from_library(ages.checked,id,stage,years)
    def work(j):
        try: return library.show(ages.make(j,id,stage,years," ".join(name.split()),text))
        except KeyError: raise RuntimeError("This is not there any more.")
        except ValueError as e: raise RuntimeError(str(e))
    return start_job(uuid.uuid4().hex[:12],work)
@router.post("/library/{id}/tie")
def age_tie(id:str, entry:str=Body(...), stage:str=Body(...)):
    """Somebody who is in the library already (entry) is this person as a child or a youth."""
    return library.show(from_library(ages.tie,id,entry,stage))
@router.delete("/library/{id}/tie")
def age_untie(id:str): return library.show(from_library(library.put,id,young=None))
@router.post("/library/{id}/ambience")
def ambience_make(id:str, words:str=Body("",embed=True)):
    """Record the sound of a place, one that runs on under every scene there: what is heard, or without words what it looks like. A job; its result is the entry."""
    words=" ".join(words.split())[:200]; from_library(looks.heard,id)
    if not M.has("effects"): raise HTTPException(400,"The sound of a place needs Stable Audio 3. You can download it on the Models page, or use a recording.")
    def work(j):
        try: return by_hand(looks.ambience(j,id,words))
        except KeyError: raise RuntimeError("This is not there any more.")
    return start_job(uuid.uuid4().hex[:12],work)
@router.post("/library/{id}/ambience/file")
def ambience_file(id:str, file:UploadFile=File(...)):
    """The user's own recording as the sound of a place."""
    from_library(looks.heard,id); tag=f"lib_{uuid.uuid4().hex[:12]}"
    try:
        raw=receive(file,tag)
        if not P.probe(raw)[1]: raise ValueError("There is no sound in this file.")
        return by_hand(from_library(looks.sound,id,raw,file.filename or "Recording"))
    except ValueError as e: raise HTTPException(400,str(e))
    except RuntimeError as e: print("ambience:",e); no_room(e); raise HTTPException(400,"Slate Studio cannot read this file. Save it as MP3 or WAV and try again.")
    finally:
        for f in OUTDIR.glob(f"{tag}*"): f.unlink(missing_ok=True)
@router.delete("/library/{id}/ambience")
def ambience_drop(id:str): from_library(looks.heard,id); return by_hand(from_library(library.put,id,sample=False))
@router.post("/library/{id}/looks/{look}")
def look_change(id:str, look:str, change:dict=Body(...)):
    """Its name, how the voice changes, what is different in it as scenes are told ({field: words}, the whole of it: GET /options look_fields), or agreed: the user says that this is them."""
    from_library(lambda: looks.one(library.get(id),look))
    if not isinstance(change.get("changes",{}),dict): raise HTTPException(400,"not a text")
    return by_hand(from_library(looks.keep,id,look,**{k:v for k,v in change.items() if k in ("name","how","agreed","changes")}))
@router.post("/library/{id}/looks/{look}/photo")
def look_photo(id:str, look:str, file:UploadFile=File(...), painted:bool=Form(False)):
    """Another picture for a look. painted: it is the one from before with a part drawn anew, not a photo that the user vouches for."""
    from_library(lambda: looks.one(library.get(id),look))
    with one_picture(file) as pic: return by_hand(from_library(looks.photo,id,look,pic,painted is True))
@router.delete("/library/{id}/looks/{look}")
def look_drop(id:str, look:str): return by_hand(from_library(looks.drop,id,look))

@router.post("/library/{id}/sides")
def sides_draw(id:str, look:str=Body(""), roles:list[str]=Body([])):
    """Draw a person from other sides (GET /options: sides), as they are in this look or, without one, usually. Without roles: those that are missing or drawn from an earlier picture. Each is kept as soon as it is there.
    A job; its result is the entry."""
    from_library(sides.checked,id,look,roles)
    def work(j):
        try: return by_hand(sides.make(j,id,look,roles))
        except KeyError: raise RuntimeError("This is not there any more.")
    return start_job(uuid.uuid4().hex[:12],work)
@router.post("/library/{id}/photos")
def photo_add(id:str, file:UploadFile=File(...), role:str=Form(""), look:str=Form(""), name:str=Form("")):
    """The user's own picture of somebody or something in the library: with a role one side of a person, in this look or the usual one; without a role a new look with this name."""
    from_library(sides.checked,id,look,[role]) if role else from_library(looks.checked,id)
    with one_picture(file) as pic: return by_hand(from_library(sides.photo,id,look,role,pic) if role else from_library(looks.keep,id,uuid.uuid4().hex[:6],**looks.own(library.get(id),pic),name=" ".join(name.split())[:60] or "Another look",words=""))
@router.post("/library/{id}/sides/{side}")
def side_agreed(id:str, side:str, agreed:bool=Body(...,embed=True)):
    """Say that this side does show them, whatever the face check says, or take that back."""
    return by_hand(from_library(sides.agree,id,side,agreed))
@router.delete("/library/{id}/sides/{side}")
def side_drop(id:str, side:str): return by_hand(from_library(sides.drop,id,side))
@router.post("/library/{id}/looks/{look}/side")
def side_from_look(id:str, look:str, role:str=Body(...), of:str=Body("")):
    """A look that only shows the person from another side becomes that side, of the usual look or of this other one (of)."""
    from_library(sides.checked,id,of,[role]); return by_hand(from_library(sides.turn,id,look,role,of))

@router.get("/library/{id}/{name:path}")
def library_file(id:str, name:str, small:bool=False):
    """One of its files. small: the picture for a list."""
    f=from_library(library.small if small else library.file,id,name)
    if not f: raise HTTPException(404,"not found")
    return FileResponse(f,media_type="image/webp" if f.suffix==".webp" else None)

@router.delete("/library/{id}")
def library_delete(id:str): return let_go(lambda: from_library(library.delete,id))
@router.post("/library/{id}/copy")
def library_copy(id:str): return library.show(from_library(library.copy,id))

def with_sign(file, change):
    """What change makes of the logo in an uploaded file, or of None without one, as the page shows it."""
    tag=uuid.uuid4().hex[:12]
    try: return brands.show(from_library(change,cv2.imdecode(np.fromfile(picture_in(file,tag,"logo"),np.uint8),cv2.IMREAD_UNCHANGED) if file else None))
    except RuntimeError as e: raise HTTPException(400,str(e))
    finally: swept(tag)
@router.get("/brands")
def brands_all(): return {"items":[brands.show(b) for b in brands.entries()]}
@router.post("/brands")
def brand_new(name:str=Form(""), made:str=Form(""), line:str=Form(""), about:str=Form(""), hue:str=Form(""), file:UploadFile|None=File(None)):
    """A new brand, empty, or with the logo in file or (made) one of the Logo room, with its name, tagline and lettering; the tagline becomes the line under the logo. hue: #rrggbb, for a logo without a colour."""
    note=read_logo(made) if made else None; l=note["logo"] if note else {}
    return with_sign(file,lambda sign: brands.put("",logo.png({**l,"tagline":""},1000) if l else sign,hue,name=name or (l["name"] or note["title"] if l else ""),line=l.get("tagline") or line,about=about,font=l.get("font")))
@router.post("/brands/page")
def brand_page(url:str=Body(...,embed=True)):
    """Whose page on the internet this is: name, line, about, hue and what could be the logo, as the text of an SVG or a data address. Nothing is kept."""
    try: return webpage.owner(url)
    except ValueError as e: raise HTTPException(400,str(e))
@router.post("/brands/{id}")
def brand_change(id:str, change:dict=Body(...)):
    """Change its name, line, colours, lettering, sizes of posters, music or about, what the writer should know; extra: up to five more colours. logos: [{file, dark}], which of its logos stay, and whether they are for a dark ground; {"logo": false} takes them all away. voice: an entry of the library, or "" for none.
    A logo and a voice that were taken out in the last day can be named again, which brings them back."""
    try: return brands.show(from_library(brands.put,id,False if change.get("logo") is False else None,**{k:v for k,v in change.items() if k in ("voice","logos","extra","sizes",*brands.FIELDS,*brands.LOOK)}))
    except (TypeError,AttributeError,KeyError): raise HTTPException(400,"unknown choice")
@router.post("/brands/{id}/logo")
def brand_logo(id:str, file:UploadFile=File(...)):
    """One more logo, or another one in the place of the one of its kind (wide or square, for a light ground or a dark one)."""
    return with_sign(file,lambda sign: brands.put(id,sign))
@router.get("/brands/{id}/{name}")
def brand_file(id:str, name:str, w:int=720):
    """Its logo or its voice, or how it looks: sign.png (the logo on its ground), poster.jpg or card.jpg (the end card of an ad), w pixels wide."""
    b=from_library(brands.get,id); w=max(120,min(1920,w))&~1; more={"headers":{"Cache-Control":"max-age=3600"}}
    if name=="sign.png" and (sign:=brands.worn(b)) is not None: return Response(logo.coded(sign),media_type="image/png",**more)
    if name=="poster.jpg": return Response(cv2.imencode(".jpg",brands.poster_sample(b,w),[cv2.IMWRITE_JPEG_QUALITY,90])[1].tobytes(),media_type="image/jpeg",**more)
    if name=="card.jpg": return Response(brands.card_sample(b,w,round(w*9/32)*2),media_type="image/jpeg",**more)
    if not (f:=inside(brands.folder(id),name)): raise HTTPException(404,"not found")
    return FileResponse(f)
@router.delete("/brands/{id}")
def brand_delete(id:str): return let_go(lambda: from_library(brands.delete,id))
@router.post("/brands/{id}/copy")
def brand_copy(id:str): return brands.show(from_library(brands.copy,id))

@router.get("/presets")
def presets_all(): return {"items":from_library(presets.entries)}

@router.post("/presets")
def presets_put(id:str=Body(""), fid:str=Body(""), name:str=Body("")):
    """Rename a preset (id), or make one from a film (fid)."""
    if id: from_library(presets.rename,id,name)
    else:
        with film.lock: ctx=get_film(fid); from_library(presets.from_film,ctx,name); film.save(ctx)
    return presets_all()

@router.delete("/presets/{id}")
def presets_delete(id:str): from_library(presets.delete,id); return {"ok":True}

@router.get("/names")
def names_all(): return {"items":from_library(spoken.names)}
@router.post("/names")
def names_keep(items:list[dict]=Body(...,embed=True)):
    """How names are said, the whole list: [{write, say, lang}]. Lines with a name that sounds different now count as not spoken yet."""
    from_library(spoken.keep,items); return names_all()

@router.get("/fonts")
def fonts_all():
    """The user's own fonts, a family each: {items: [{id, name, faces: [{id, style, weight, ...}]}]}. The id of a face is what a design, a brand or a film names."""
    return {"items":typefaces.listed()}
@router.post("/fonts")
def fonts_add(files:list[UploadFile]=File(...)):
    """TTF, OTF, or a ZIP of them, several at once -> {items, came: [the faces], had: how many of them were here, left: [{name, why}]}."""
    try: got=typefaces.add([(f.filename or "",f.file) for f in files])
    except OSError as e: no_room(e); raise
    return {**got,**fonts_all()}
@router.post("/fonts/{id}")
def font_rename(id:str, name:str=Body(...,embed=True)): return from_library(typefaces.rename,id,name)
@router.delete("/fonts/{id}")
def font_delete(id:str): return let_go(lambda: from_library(typefaces.delete,id))

@router.get("/backup")
def backup_counts():
    """How many of each a backup would hold."""
    return {k:len(v) for k,v in from_library(backup.kept).items()}
@router.get("/backup/file")
def backup_file():
    """What is kept, as one file. Films are saved one by one, see /film/{fid}/file."""
    return StreamingResponse(backup.pack(from_library(backup.kept)),media_type="application/octet-stream",headers={"Content-Disposition":f'attachment; filename="Slate Studio {time.strftime("%Y-%m-%d")}.slatebackup"'})
@router.post("/backup")
def backup_open(file:UploadFile=File(...)):
    """Bring back what is not here yet: {what: [how many came, how many were here]}."""
    return from_library(backup.unpack,file.file)

@router.post("/describe")
def describe(file:str=Body(...), kind:str=Body("person")):
    """Put a picture into words. file: as the UI knows it, a name in outputs or /library/<entry>/<name>."""
    if kind not in reviewer.LOOK: raise HTTPException(400,"unknown kind")
    f=picture_at(file)
    def work(j):
        j["step"]="Looking at the picture"; P.release("comfy")
        try: words=reviewer.describe(f,kind)
        except OSError as e: print("describe:",e); raise RuntimeError("The scene checker (Ollama) did not answer. Check that it is running.")
        if not words: raise RuntimeError({"person":"Slate Studio sees no person in this picture.","place":"Slate Studio sees no place in this picture."}.get(kind,"Slate Studio cannot tell what this picture shows.")+" Write a few words yourself, or take another one.")
        return words
    return start_job(uuid.uuid4().hex[:12],work)
