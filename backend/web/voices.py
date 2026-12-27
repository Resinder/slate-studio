"""Slate Studio — HTTP: the voice of an entry in the library: a voice that was tried out or recorded, its pace, and the same voice in other moods."""
import json, uuid
import library
import pipeline as P
from config import OUTDIR, VOICE_HOW, rid
from fastapi import APIRouter, Body, File, Form, HTTPException, UploadFile
from web.common import from_library, no_room, receive, tried
from web.jobs import start_job
from web.kept import by_hand

router=APIRouter()
MOODS=[*VOICE_HOW["mood"],*VOICE_HOW["body"]]

@router.post("/library/{id}/voice")
def voice_keep(id:str, file:str=Form(""), recording:UploadFile=File(None), name:str=Form(""), said:str=Form(""), asks:str=Form("{}"), speed:float=Form(0), called:str=Form("")):
    """Give a person or a voice of the library another voice: file, the result of /voice/try, or a recording; with neither, only its pace changes. id "new": make a voice without a person, called so.
    name: what the recording is, or whose voice; said: the words in it, when they are known; asks: how it was described (GET /options: voice_design, and own, in the user's words); speed: 0 leaves it as it is."""
    tag=f"lib_{uuid.uuid4().hex[:12]}"; own=bool(recording and recording.filename); new={"from":None,**({"speed":max(.5,min(1.5,speed))} if speed else {})}  # what the user gives an entry makes it their own, see keeper.py
    try:
        if id!="new":
            if from_library(library.get,id)["kind"] not in ("person","voice"): raise ValueError("Only a person can have a voice.")
        elif not called.strip(): raise ValueError("Give it a name.")
        elif not (own or file): raise ValueError("Choose a voice first.")
        else: new.update(kind="voice",name=called.strip()[:60])
        if own or file:
            raw=receive(recording,tag) if own else tried(file)
            if not P.probe(raw)[1]: raise ValueError("There is no sound in this file.")
            wav=P.own_voice(raw,OUTDIR/f"{tag}.wav")
            new.update(voice="",asks=library.asks(json.loads(asks)),sample={"wav":wav,"name":(name.strip() or (recording.filename if own else "Made in the voice studio"))[:120],"sec":P.ff_dur(wav),**({"said":said.strip()[:500]} if said.strip() and not own else {})})
        return library.show(from_library(library.put,"" if id=="new" else id,**new))
    except (ValueError,TypeError,AttributeError) as e: raise HTTPException(400,str(e) if type(e) is ValueError else "unknown choice")
    except RuntimeError as e: print("voice:",e); no_room(e); raise HTTPException(400,"Slate Studio cannot read this file. Save it as MP3 or WAV and try again.")
    finally:
        for f in OUTDIR.glob(f"{tag}*"): rid(f)

@router.post("/library/{id}/mood")
def voice_mood(id:str, mood:str=Body(...), text:str=Body(...)):
    """Say the text in the voice of this entry as somebody who is sad, whispers or shouts (GET /options: voice_how), and keep it there. A job; its result is the entry."""
    if mood not in MOODS: raise HTTPException(400,"unknown choice")
    if not text.strip(): raise HTTPException(400,"Write something to say.")
    s=from_library(library.get,id)["sample"]; who=from_library(library.speaks,"lib:"+id)
    if not who: raise HTTPException(400,"There is no voice in this entry.")
    def work(j):
        j["step"]="Speaking"; wav=P.g_voice(text[:500],**who,how=mood)
        try: return by_hand(library.moody(id,s["wav"],mood,wav,text[:200],P.ff_dur(wav)))
        except KeyError: raise RuntimeError("This is not there any more.")
        except ValueError as e: raise RuntimeError(str(e))
        finally: rid(wav)
    return start_job(uuid.uuid4().hex[:12],work)
