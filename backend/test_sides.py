"""Self-check for sides.py: a person from every side, drawn or given, one picture for each side of a look, and a scene that is drawn from the side it shows. Run: python test_sides.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import faces, library, looks, sides, stage
from fastapi import HTTPException, UploadFile
from web import kept, jobs

SCORES=[]; DREW=[]; made_=iter(range(1,250))
def paint(f, n, w=60): im=np.full((40,w,3),n,np.uint8); im[:,:20]=(0,0,200); cv2.imencode(".png",im)[1].tofile(f); return f
def fake():
    config.DATA=TMP/"sides"; fake_engines()
    def klein(words,refs,w,h,*a): DREW.append((words,[Path(r).name for r in refs],(w,h))); return paint(TMP/f"side{(n:=next(made_))}.png",n)
    P.klein=klein; faces.ready=lambda: True; faces.find=lambda im: []; faces.known=lambda p: (Path(p).name,(0,0,9,9)); faces.alike=lambda a,b: SCORES.pop(0) if SCORES else .9; faces.close_up=lambda p: TMP/"up.png"
def refused(code, do):
    try: do()
    except HTTPException as e: assert e.status_code==code,e
    else: raise AssertionError("not refused")
def side(e, role, look=""): return sides.of(e,look).get(role)
def mark(e, role, look=""): return next(p["mark"] for p in library.show(e)["pictures"] if (p["role"],p["look"])==(role,look))

def test_kept():
    fake(); base=paint(TMP/"base.png",250); e=library.put(image=base,name="Ayşe",kind="person",facts={"who":"young woman","hair":"long"}); eid=e["id"]; j={"step":""}
    # all of them, each kept at once; the right side is the left one in a mirror, so seven are drawn
    SCORES[:]=[.3,.7,.6,.1,.3,.2]; e=sides.make(j,eid); assert {p["role"] for p in e["pictures"]}==set(library.SIDES) and j["sides"]==[8,8] and not SCORES,(e["pictures"],SCORES)
    assert len(DREW)==10,len(DREW)  # quarter twice (.3, .7), left, back, above, below once (.6), the face three times, profile
    left,right=(faces.read(library.file(eid,side(e,r)["file"])) for r in ("left","right")); assert np.array_equal(left[:,::-1],right) and not np.array_equal(left,right)
    assert (mark(e,"quarter"),mark(e,"left"),mark(e,"face"),side(e,"face")["alike"])==("same","","close",.3); assert all(w.startswith("The same young woman from image 1") and "long" not in w for w,_,_ in DREW)
    assert next(r for w,r,_ in DREW if "Extreme close-up" in w)==[e["image"],"up.png"] and next(r for w,r,_ in DREW if "the same hair, the same shoes" in w)==[e["image"],Path(side(e,"left")["file"]).name] and sum(len(r)==1 for _,r,_ in DREW)==6 and sides.missing(e)==[],DREW
    DREW.clear(); sides.make({},eid); assert not DREW  # nothing is missing
    was=side(e,"right")["file"]; e=sides.make({},eid,roles=["right"]); assert len(DREW)==1 and "right edge" in DREW[0][0] and side(e,"right")["file"]!=was and len(e["pictures"])==8  # again: by itself, in the place of the old one
    # the user's own picture, and their word that it is them
    e=sides.photo(eid,"","back",base); assert mark(e,"back")=="agreed" and len(e["pictures"])==8; e=sides.agree(eid,side(e,"face")["id"],True); assert mark(e,"face")=="agreed"
    e=sides.drop(eid,side(e,"above")["id"]); assert sides.missing(e)==["above"]
    # another base picture: what was drawn from the old one is missing again, the user's own stays
    e=library.put(eid,paint(TMP/"base2.png",240)); assert mark(e,"left")=="old" and "back" not in sides.missing(e) and len(sides.missing(e))==7
    # a look has sides of its own, and takes them with it
    e=looks.keep(eid,"",name="Ill",words="ill",file=base,of=e["image"],alike=.6,still=False,made=False,agreed=False); lid=e["looks"][-1]["id"]; DREW.clear(); e=sides.make({},eid,lid,["left","back"])
    at=Path(e["looks"][-1]["file"]).name; assert [r for _,r,_ in DREW]==[[at],[at,Path(side(e,"left",lid)["file"]).name]] and set(sides.of(e,lid))=={"left","back"} and len(sides.of(e))==7,DREW
    lost=side(e,"back",lid)["file"]; e=looks.drop(eid,lid); assert len(e["pictures"])==7 and not library.file(eid,lost)
    # a look that only shows another side becomes that side: nothing is drawn, its file stays
    e=looks.keep(eid,"",name="From above",words="",file=base,of=e["image"],alike=.6,still=False,made=False,agreed=False); x=e["looks"][-1]; DREW.clear(); e=sides.turn(eid,x["id"],"above"); assert side(e,"above")["file"]==x["file"] and library.file(eid,x["file"]) and not e["looks"] and mark(e,"above")=="agreed" and not DREW
    # one that stops in the middle keeps what it has
    real=P.klein; left_=[1]; e=library.put(eid,pictures=[])
    def breaks(*a):
        if not left_: raise RuntimeError("no")
        left_.pop(); return real(*a)
    P.klein=breaks; film_retry,film._retry=film._retry,lambda f: f()
    try: sides.make({},eid); raise AssertionError("went on")
    except RuntimeError as x: assert str(x)=="no"
    finally: P.klein,film._retry=real,film_retry
    assert [p["role"] for p in library.get(eid)["pictures"]]==["left"]

def test_agree():
    """The sides agree on what the picture from the front does not show: each sees a kept one, as much of it as does not turn it round."""
    fake(); DREW.clear(); real=P.klein; P.klein=lambda *a: paint(real(*a),next(made_),20); eid=library.put(image=paint(TMP/"half.png",250),name="Can",kind="person")["id"]; e=sides.make({},eid); left=side(e,"left")["file"]; stem=Path(left).stem; shod="The feet are in shoes"
    said=lambda text: next((w,r) for w,r,_ in DREW if text in w)
    assert shod in DREW[0][0] and len(DREW[0][1])==1 and sum(shod in w for w,_,_ in DREW)==1,DREW  # the first one is told to wear shoes, as the picture is cut above them; the others see them
    assert said("same length of the clothes")[1][1]==Path(left).name and sum("only the legs" in w for w,_,_ in DREW)==2  # the back sees all of it; three quarters and above see the legs
    legs=lambda role: sides.rest(library.get(eid),"",role); whole=faces.read(library.file(eid,left)); assert f"legs_{stem}" in legs("quarter")[0].name and np.array_equal(faces.read(legs("quarter")[0]),whole[20:])
    assert np.array_equal(faces.read(legs("right")[0]),whole[20:,::-1]) and not any(legs(r) for r in ("below","face","profile"))
    # not from one that is drawn again itself, nor from one of an earlier picture
    DREW.clear(); sides.make({},eid,roles=["left","quarter","back"]); assert len(DREW[0][1])==1 and len(DREW)==3,DREW
    e=library.get(eid); assert sides.rest(e,"","back",["left","quarter"]) is None; library.put(eid,paint(TMP/"half2.png",240)); assert sides.rest(library.get(eid),"","back") is None
    # a picture from head to foot has its own shoes
    DREW.clear(); tall=library.put(image=paint(TMP/"full.png",250,20),name="Ece",kind="person")["id"]; sides.make({},tall,roles=["left"]); assert shod not in DREW[0][0]

def test_http():
    fake(); base=paint(TMP/"h.png",230); eid=library.put(image=base,name="Bo",kind="person")["id"]; cup=library.put(image=base,name="Cup",kind="object")["id"]; bare=library.put(name="No",kind="person")["id"]
    def up(i, f=base, **k):
        with open(f,"rb") as h: return kept.photo_add(i,UploadFile(h,filename=Path(f).name),**{"role":"","look":"","name":"",**k})
    refused(400,lambda: kept.sides_draw(cup,"",[])); refused(400,lambda: kept.sides_draw(bare,"",[])); refused(400,lambda: kept.sides_draw(eid,"",["front"])); refused(404,lambda: kept.sides_draw(eid,"ffffff",[])); refused(404,lambda: kept.sides_draw("0"*12,"",[]))
    jid=kept.sides_draw(eid,"",["left","face"])["job_id"]
    while jobs.JOBS[jid]["status"]=="running": time.sleep(.05)
    got=jobs.JOBS[jid]["result"]; assert [(p["role"],p["mark"]) for p in got["pictures"]]==[("left",""),("face","same")] and got["pictures"][0]["small"].startswith(f"/library/{eid}/more/"),jobs.JOBS[jid]
    refused(400,lambda: up(eid,role="evil")); refused(404,lambda: up(eid,role="back",look="ffffff")); refused(400,lambda: up(cup,role="back")); bad=TMP/"bad.txt"; bad.write_bytes(b"no"); refused(400,lambda: up(eid,bad,role="back"))
    got=up(eid,role="back"); assert got["pictures"][-1]["role"]=="back" and not list(config.OUTDIR.glob("lib_*")); got=up(eid,name=" Winter  coat "); l=got["looks"][-1]; assert (l["name"],l["mark"])==("Winter coat","agreed") and up(cup)["looks"][-1]["name"]=="Another look"
    sid=got["pictures"][0]["id"]; assert kept.side_agreed(eid,sid,True)["pictures"][0]["mark"]=="agreed"; refused(404,lambda: kept.side_drop(eid,"ffffff"))
    refused(400,lambda: kept.side_from_look(eid,l["id"],"back",l["id"])); got=kept.side_from_look(eid,l["id"],"back",""); assert not got["looks"] and len([p for p in got["pictures"] if p["role"]=="back"])==1; assert len(kept.side_drop(eid,sid)["pictures"])==2

def test_scene():
    """A scene is drawn from the side it shows, and from the front whenever anything speaks against the side."""
    fake(); film.models.has=lambda sid: sid=="references"; base=paint(TMP/"s.png",220); e=library.put(image=base,name="Kaya",kind="person",look="a boxer"); eid=e["id"]
    for r in ("left","right","back","above","below","quarter","profile","face"): e=sides.photo(eid,"",r,paint(TMP/f"{r}.png",next(made_)))
    name=lambda r, look="": Path(side(library.get(eid),r,look)["file"]).name
    ctx={"fid":"0"*12,"style":"ink","mode":"film","settings":{**film.DEFAULTS},"scenes":[],"cast":[]}
    c={**film.new_member(kind="person",name="Kaya",look="a boxer"),"id":"aaaaaa","saved":eid,"image":"kaya.png"}; shutil.copy(library.file(eid,e["image"]),config.OUTDIR/"kaya.png"); ctx["cast"]=[c]
    def scene(**k): s={**film.new_scene("bbbbbb"),**planner.normalize_scene({"visual":"Kaya in the ring","cast":["aaaaaa"],"shot":"medium",**k})}; ctx["scenes"]=[s]; return s
    def role(**k): s=scene(**k); staged,_,here=film.shown(ctx,s); got=sides.chosen(ctx,s,here,staged); return got.get("aaaaaa",{}).get("role")
    for want,k in ((None,{}),("below",{"angle":"low"}),("above",{"angle":"overhead"}),(None,{"angle":"high"}),("back",{"angle":"from behind"}),("left",{"angle":"profile"}),("quarter",{"angle":"three-quarter"}),
        ("back",{"visual":"Kaya seen from behind at the ropes"}),("back",{"visual":"Kaya stands with his back to the camera"}),(None,{"visual":"Kaya steps out from behind the curtain"}),(None,{"visual":"Kaya is seen from behind the counter"}),
        ("left",{"visual":"Kaya from the side, nearly in the dark"}),("right",{"visual":"Kaya in profile, looking to the right"}),(None,{"visual":"Kaya lit from the side, light from the side"}),("quarter",{"blocking":"a three-quarter view"})): assert role(**k)==want,(want,k,role(**k))
    # on the stage its own geometry says it: turned round, and seen from both sides
    at=lambda turn,**k: role(stage=[{"id":"a","who":"aaaaaa","pose":"stand","turn":turn}],**k); seen=[at(t) for t in range(0,360,45)]; assert {None,"left","right","back","quarter"}==set(seen) and seen.count("back")>=1 and seen.index("left")!=seen.index("right"),seen
    s=scene(stage=[{"id":"a","who":"aaaaaa","pose":"stand","turn":next(t for t in range(0,360,45) if at(t)=="left")}]); bodies,cam=stage.setting(s,*film.frame_size(ctx)); assert bodies[0].face(cam,bodies)@cam["right"]<0
    # the picture itself: the side stands where the front stood, the words say so, and the close-up of the face fits it
    def drew(**k): DREW.clear(); s=scene(**k); film.drawn_first({},ctx,s); return DREW[0]
    words,refs,_=drew(angle="profile"); assert refs==[name("left"),name("profile")] and "Kaya is the person from image 1. Image 1 shows Kaya from the side, facing left. Image 2 shows the face of Kaya up close" in words,(words,refs)
    words,refs,_=drew(); assert refs==["kaya.png","up.png"] and "Image 1 shows" not in words and "Kaya: a boxer" in words
    # from behind: no word about their looks, and no face is looked for; a closer shot gets the upper half only
    words,refs,_=drew(angle="from behind"); assert refs==[name("back")] and "Image 1 shows Kaya from behind, without the face. " in words and "a boxer" not in words and ctx["scenes"][0]["likeness"]["who"]=={} and "unseen" not in ctx["scenes"][0],(words,refs)
    got=film.tells(ctx,0)["picture"]; assert "without the face" in got["before"] and not [x for x in got["parts"] if x["part"]=="look_aaaaaa"],got
    ctx["scenes"][0]["reworded"]={"look_aaaaaa":{"text":"a red coat","of":"Kaya: a boxer"}}; assert "a red coat" in str(film.tells(ctx,0)["picture"])  # what the user wrote themselves is said
    tall=TMP/"tall.png"; cv2.imencode(".png",np.zeros((200,100,3),np.uint8))[1].tofile(tall); assert sides.near(tall,"wide")==sides.near(tall,"")==tall and faces.read(sides.near(tall,"medium")).shape[:2]==(110,100) and sides.near(base,"medium")==base
    s=scene(angle="profile"); assert "Image 1 shows Kaya from the side, facing left" in film.tells(ctx,0)["picture"]["before"]
    # not of somebody else, not from an earlier picture, not when the film shows them otherwise, and not without the library
    x=side(library.get(eid),"back"); library.put(eid,pictures=[{**p,"agreed":False,"alike":.01} if p["id"]==x["id"] else p for p in library.get(eid)["pictures"]]); assert role(angle="from behind") is None; sides.agree(eid,x["id"],True); assert role(angle="from behind")=="back"
    library.put(eid,pictures=[{**p,"of":"old.png"} if p["id"]==x["id"] else p for p in library.get(eid)["pictures"]]); assert role(angle="from behind") is None; library.put(eid,pictures=[{**p,"of":""} for p in library.get(eid)["pictures"]])
    paint(config.OUTDIR/"kaya.png",7); assert role(angle="from behind") is None; shutil.copy(base,config.OUTDIR/"kaya.png"); c["saved"]="f"*12; assert role(angle="from behind") is None; c["saved"]=eid
    # a look is drawn from its own sides, never from the usual ones
    coat=paint(TMP/"coat.png",99); e=looks.keep(eid,"",name="Coat",words="coat",file=coat,of="",alike=.9,still=False,made=False,agreed=True); lid=e["looks"][-1]["id"]; shutil.copy(coat,config.OUTDIR/"coat.png"); c["looks"]=[{"id":lid,"name":"Coat","look":"a coat","file":"coat.png","how":"","of":""}]
    s=scene(angle="from behind"); s["wears"]={"aaaaaa":lid}; staged,_,here=film.shown(ctx,s); assert sides.chosen(ctx,s,here,staged)=={}
    sides.photo(eid,lid,"back",base); assert sides.chosen(ctx,s,here,staged)["aaaaaa"]["file"].name==name("back",lid)!=name("back")
    # two people: the words could mean either, the angle means both
    o={**c,"id":"cccccc","name":"Oya","looks":[]}; ctx["cast"]=[c,o]; assert role(cast=["aaaaaa","cccccc"],visual="Kaya in profile beside Oya") is None and role(cast=["aaaaaa","cccccc"],angle="overhead")=="above"

if __name__=="__main__": test_kept(); test_agree(); test_http(); test_scene(); shutil.rmtree(TMP,ignore_errors=True); print("sides self-check OK")
