"""Slate Studio — HTTP: who stands where in a scene."""
import base64, copy, json, uuid
import layout, moments, planner, posed, stage
import models as M
import cv2, numpy as np
from fastapi import APIRouter, Body, File, Form, UploadFile, HTTPException
from web.common import inside, picture_in

router=APIRouter()

@router.post("/stage")
def stage_preview(scene:dict=Body(...), w:int=Body(832), h:int=Body(480), moment:int|None=Body(None)):
    """How the scene's camera sees its stage at the beginning and at the end. moment: the number of a key moment, which is drawn instead of them. Nothing is saved."""
    s=planner.normalize_scene(scene); s["continues"]=scene.get("continues") is True; w,h=(max(64,min(4096,x)) for x in (w,h)); s["moments"]=moments.filled(s); out={"stage":s["stage"],"stage_end":s["stage_end"]}
    if moment is not None and 0<=moment<len(s["moments"]) and stage.start(s): return {**out,"moment":moment_seen(s,moment,w,h)}
    for k,there in (("start",stage.start(s)),("end",s["stage_end"])):
        if there: out[k]=stage_seen(*stage.preview(s,w,h,k=="end"))
    return out
def moment_seen(s, n, w, h, size=640):
    """The picture of a key moment, who stands how in it, and what is wrong with it. The camera is that of the beginning."""
    all_,wrong=moments.tracks(s); now=moments.people(s,all_,min(s["moments"][n]["t"],s["seconds"])); return {**stage_seen(*stage.preview({**s,"stage":now},w,h,still=s,size=size)),"people":now,"wrong":wrong.get(n,"")}

@router.post("/stage/play")
def stage_play(scene:dict=Body(...), w:int=Body(832), h:int=Body(480)):
    """How the people on the stage move from moment to moment: where their joints are in each picture. The page draws them."""
    s=planner.normalize_scene(scene); s["continues"]=scene.get("continues") is True
    if not stage.start(s): raise HTTPException(400,"There is nobody on the stage at the beginning of this scene.")
    return moments.played(s,*(max(64,min(4096,x)) for x in (w,h)))

def stage_seen(jpg, cam, outside): return {"out":outside,"image":"data:image/jpeg;base64,"+base64.b64encode(jpg).decode(),"camera":cam}

@router.post("/stage/pull")
def stage_pull(scene:dict=Body(...), w:int=Body(832), h:int=Body(480), end:bool=Body(False), id:str=Body(...), grip:str=Body(...), x:float|None=Body(None), y:float|None=Body(None), near:float=Body(0), moment:int|None=Body(None)):
    """Somebody's hand, foot, knee, elbow or upper body goes to a point of the picture (0 to 1), or nearer to the camera (metres): how the limbs are then, and a small picture."""
    s=planner.normalize_scene(scene); s["continues"]=scene.get("continues") is True; w,h=(max(64,min(4096,v)) for v in (w,h)); m=None
    if moment is not None and 0<=moment<len(s["moments"]) and stage.start(s): m=s["moments"][moment]; now=moments.people(s,moments.tracks(s)[0],min(m["t"],s["seconds"]))
    who=next((p for p in now if p["id"]==id),None) if m else next((p for p in (s["stage_end"] if end else stage.start(s)) if p["id"]==id),None)
    if grip not in stage.GRIPS or not who or "thing" in stage.POSES[who["pose"]] or (x is None)!=(y is None) or not all(stage.real(v) for v in (near,x or 0,y or 0)): raise HTTPException(400,"There is nothing to move here.")
    if m:  # of a blow only what the user corrects is kept: the rest goes on following the move
        limbs=stage.pull(who,stage.setting(s,w,h)[1],grip,*(v if v is None else max(0,min(1,v)) for v in (x,y)),max(-1,min(1,near))); mine=next((p for p in m["people"] if p["id"]==id),None)
        if "blow" in m: limbs={**(mine or {}).get("limbs",{}),**{k:v for k,v in limbs.items() if v!=who.get("limbs",{}).get(k)}}
        m["people"]=[p for p in m["people"] if p["id"]!=id]+[{**who,"limbs":limbs}]; return {"limbs":limbs,**moment_seen(s,moment,w,h,360)}
    was=copy.deepcopy(s); inside=lambda v: v if v is None else max(0,min(1,v)); who["limbs"]=stage.pull(who,stage.setting(was,w,h,end)[1],grip,inside(x),inside(y),max(-1,min(1,near)))
    return {"limbs":who["limbs"],**stage_seen(*stage.preview(s,w,h,end,was,360))}

@router.post("/stage/photo")
def stage_photo(file:UploadFile=File(...)):
    """How the person in a photo holds their body. The photo is not kept."""
    if not M.has("pose"): raise HTTPException(400,"Taking a pose from a photo needs the pose reader. You can download it on the Models page.")
    pic=picture_in(file,f"pose_{uuid.uuid4().hex[:8]}","photo")
    try: got=posed.read(cv2.imdecode(np.fromfile(pic,np.uint8),cv2.IMREAD_COLOR))
    finally: pic.unlink(missing_ok=True)
    if not got: raise HTTPException(422,"Nobody was found in this photo. Take one that shows a person from the head to the hips at least.")
    return stage.checked([got])[0]

@router.post("/sketch/photo")
def sketch_photo(file:UploadFile=File(...)):
    """A photo or a comic panel as a drawing of its lines, and who is in it: {image, people: [{x, y, size, joints, pose, limbs, turn}]} (posed.everybody), places in shares of the picture. The photo is not kept."""
    pic=picture_in(file,f"pose_{uuid.uuid4().hex[:8]}","photo")
    try: im=cv2.imdecode(np.fromfile(pic,np.uint8),cv2.IMREAD_COLOR)
    finally: pic.unlink(missing_ok=True)
    h,w=im.shape[:2]; people=[{**p,"x":p["x"]/w,"y":p["y"]/h,"size":p["size"]/h,"joints":[j and [j[0]/w,j[1]/h] for j in p["joints"]]} for p in posed.everybody(im)] if M.has("pose") else []
    return {"image":"data:image/png;base64,"+base64.b64encode(cv2.imencode(".png",layout.lines(im))[1]).decode(),"people":people}

@router.post("/sketch/stage")
def sketch_stage(file:UploadFile=File(...), said:str=Form("{}"), scene:str=Form("{}"), w:int=Form(832), h:int=Form(480)):
    """The people of a drawing on the stage, as a proposal: {stage, shot, aim}. said: see layout.checked. Nothing is saved."""
    try: said,scene=json.loads(said),json.loads(scene); s=planner.normalize_scene(scene)
    except (ValueError,TypeError,AttributeError): raise HTTPException(400,"unknown sketch")
    im=cv2.imdecode(np.frombuffer(file.file.read(40_000_001)[:40_000_000],np.uint8),cv2.IMREAD_COLOR); w,h=(max(64,min(4096,v)) for v in (w,h))
    if im is None: raise HTTPException(400,"This is not a picture.")
    got=layout.placed(im,layout.checked(said),s,w,h)
    if not got: raise HTTPException(422,"Nobody is drawn in this sketch. Draw each person in their own colour.")
    return got
