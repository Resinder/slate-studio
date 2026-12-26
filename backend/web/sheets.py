"""Slate Studio — HTTP: the page on which every scene is approved before it is animated (sheet.py), and the report on the first page (night.py). What they start goes through /film/{fid}/render."""
from typing import Literal
import film, night, sheet
from fastapi import APIRouter, Body, HTTPException
from web.films import get_film

router=APIRouter()

@router.get("/film/{fid}/sheet")
def sheet_get(fid:str):
    """What was said about the scenes, what would be animated now, what is still to be made, and how long both take: see sheet.show."""
    return sheet.show(get_film(fid))

@router.post("/film/{fid}/sheet")
def sheet_say(fid:str, scenes:list[str]=Body(...), what:Literal["","fine","redo","change"]=Body(...), text:str=Body("")):
    """Say of these scenes that they are fine, that their picture is drawn again (redo), or what should be different in it (change, with text). "" takes it back. This also works while the film renders."""
    text=" ".join(text.split())[:1000]
    with film.lock:
        ctx=get_film(fid); at={s["id"]:i for i,s in enumerate(ctx["scenes"])}
        if not all(i in at for i in scenes): raise HTTPException(404,"This scene is not in the film any more.")
        if what=="change" and not text: raise HTTPException(400,"Say what should change.")
        for i in scenes if what in ("redo","change") else []:
            s=ctx["scenes"][at[i]]
            if not sheet.first(ctx,at[i]): raise HTTPException(400,"This scene goes on from the one before it, so it has no picture of its own.")
            if what=="redo" and s["own"]: raise HTTPException(400,"This is your own picture. Take it out of the scene first.")
            if what=="change" and not sheet.drawn(s): raise HTTPException(400,"There is no picture to change yet.")
        sheet.say(ctx,scenes,what,text if what=="change" else "")
        return sheet.show(ctx)

@router.get("/night")
def night_get(): return night.report()
@router.post("/night/read")
def night_read(upto:float=Body(...,embed=True)): night.close(upto); return {"ok":True}
