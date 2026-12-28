"""Slate Studio — HTTP: how an episode begins and ends, and what its series keeps for that. See ends.py."""
import re, uuid
import ends, film, made, planner, series
import pipeline as P
from fastapi import APIRouter, Body, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from web.common import from_library, no_room, receive
from web.films import get_film, idle, shown
from web.jobs import GPU, start_job

router=APIRouter()

def careful(fn, *args):
    """from_library, for what works with ffmpeg."""
    try: return from_library(fn,*args)
    except RuntimeError as e: print("ends:",e); no_room(e); raise HTTPException(400,"Slate Studio cannot read this video.")

@router.get("/film/{fid}/ends")
def film_ends(fid:str): return from_library(ends.shown,get_film(fid))
@router.post("/film/{fid}/ends")
def film_ends_put(fid:str, want:dict=Body(...,embed=True)):
    """Lay "previously", the opening, the end credits and "next time" into an episode, as scenes that can be changed like any other. want: see ends.build; a part that it does not name is taken out."""
    idle(fid); ctx=get_film(fid); rev=film.mark(ctx)
    try: parts=careful(ends.build,ctx,want)
    except (TypeError,AttributeError): raise HTTPException(400,"unknown choice")
    with film.lock:
        idle(fid); now=get_film(fid)
        if film.mark(now)!=rev: raise HTTPException(409,"The film was changed in the meantime. Try it again.")
        was=film.snapshot(now); now["credits"]={**ctx.get("credits",{}),**now.get("credits",{})}; ends.put(now,parts); film.save(now)
    return shown(now,was)
@router.post("/film/{fid}/ends/lines")
def film_ends_lines(fid:str, want:dict=Body(...,embed=True)):
    """A job: the writer proposes what the narrator says over the chosen scenes, see ends.propose. Nothing is changed."""
    ctx=get_film(fid)
    def work(j):
        if not GPU.locked(): P.release("comfy")
        try: return ends.propose(ctx,want,lambda text: j.update(step=text))
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as e: print("ends: lines:",repr(e)[:200]); raise RuntimeError("The writer (Ollama) did not answer. Check that it is running.")
        finally: planner.meanwhile()
    return start_job(uuid.uuid4().hex[:12],work,beside=True,title="Previously and next time",what="write")

@router.post("/series/ends/keep")
def series_keep(name:str=Body(...), part:str=Body(...), film_:str=Body(...,alias="film"), scenes:list[str]=Body(...)):
    """These scenes of a film are the opening or the end credits of the series. part: opening or credits."""
    careful(ends.keep,name,part,get_film(film_),scenes); return series.show(name)
@router.post("/series/ends")
def series_ends(name:str=Body(...), part:str=Body(...), scenes:list[dict]=Body(...)):
    """The scenes of a part, in their order: {id, text, text_at, text_size, sec}. One that is left out is taken out; one without an id is new, words on black."""
    try: from_library(ends.change,name,part,scenes)
    except TypeError: raise HTTPException(400,"unknown choice")
    return series.show(name)
@router.post("/series/ends/file")
def series_ends_file(name:str=Form(...), part:str=Form(...), file:UploadFile=File(...)):
    """A video of the user's own as one more scene of a part."""
    from_library(series.get,name); raw=receive(file,f"ser_{uuid.uuid4().hex[:12]}")
    try: careful(lambda: ends.add_file(name,part,raw,made.given(raw,"video")))
    finally: raw.unlink(missing_ok=True)
    return series.show(name)
@router.get("/series/ends/{file}")
def series_ends_clip(file:str):
    f=series.folder()/file
    if not re.fullmatch(series.CLIP,file) or not f.is_file(): raise HTTPException(404,"This is not there any more.")
    return FileResponse(f,media_type="video/mp4",headers={"X-Content-Type-Options":"nosniff"})
