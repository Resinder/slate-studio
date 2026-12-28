"""Self-check for the page on which every scene is approved (sheet.py) and the report on the first page (night.py), through the HTTP API with fake engines. Run: python test_sheet.py [sheet] [preview] [taken] [meanwhile] [many] [night]"""
import os, shutil, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_film as t
from test_film import api, edit, run, wait
from test_space import start
import film, night, reviewer, sheet
import pipeline as P

SCORES=[]; WORDS=[]  # what the checker says next, and what it was asked about
def judge(pic, words, *a): WORDS.append(words); m=SCORES.pop(0) if SCORES else 90; return {"match":m,"depicts":"x","issues":"the robot is missing" if m<50 else "none"}
def clips(): return [c for c in t.CALLS if c[0]=="clip"]
def say(v, what, *ids, text="", fail=None): return api("POST",f"/film/{v['fid']}/sheet",{"scenes":list(ids),"what":what,"text":text},fail)
def see(v): return api("GET",f"/film/{v['fid']}/sheet")
def new(**st): return api("POST","/film",{"synopsis":"a robot","settings":{"fmt":"Custom","cw":64,"ch":64,"music":False,**st}})

def test_preview():
    """The job that draws only the pictures checks them as well: the film leaves pictures alone that are there."""
    v=new(); SCORES[:]=[30,90,80]; v=run(v,"stills"); s=v["scenes"]; assert not SCORES and not clips() and t.CALLS.count("image")==3 and s[0]["vet"]["match"]==80 and s[0]["vet"]["first"]["match"]==30 and s[2]["vet"]["match"]==90, (SCORES,t.CALLS,s)

def test_sheet():
    v=new(); fid=v["fid"]; a,b,c=(s["id"] for s in v["scenes"])  # b goes on from a; only a speaks
    p=see(v); assert p["make"]=={"new":2,"again":0,"lines":1,"look":0} and p["making"]>0 and not p["ready"] and not p["animate"], p
    api("POST",f"/film/{fid}/render",{"what":"approved"},400)
    # pictures, the line and the verdicts; a weak picture is drawn again, and the page can say why
    SCORES[:]=[30,90,80]; v=run(v,"sheet"); s=v["scenes"]; assert not clips() and t.CALLS.count("image")==3 and v["status"]=="draft" and s[0]["line"]["fresh"], (t.CALLS,v)
    assert s[0]["vet"]["match"]==80 and s[0]["vet"]["first"]=={"match":30,"issues":"the robot is missing"} and s[2]["vet"]["match"]==90 and "first" not in s[2]["vet"] and all(x["vet"]["image"]==x["image"] for x in (s[0],s[2])) and not s[1]["image"], s
    p=see(v); assert not any(p["make"].values()) and p["making"]==0, p; api("POST",f"/film/{fid}/render",{"what":"sheet"},400)
    # what may be said of which scene
    say(v,"redo",b,fail=400); say(v,"change",b,text="x",fail=400); say(v,"change",a,fail=400); say(v,"fine","ffffff",fail=404); say(v,"great",a,fail=422)
    p=say(v,"fine",b); assert p["said"][b]["what"]=="fine" and not p["ready"], p  # it waits for the one it goes on from
    assert next(x["undecided"] for x in api("GET","/films")["items"] if x["fid"]==fid)==2  # what a tile says of it
    p=say(v,"redo",c); assert p["make"]["again"]==1 and p["making"]>0, p
    old=[x["image"] for x in s]; t.HAVE.add("references"); say(v,"change",a,text="make it night"); v=run(v,"sheet"); s=v["scenes"]; p=see(v)
    assert s[0]["image"]!=old[0] and s[2]["image"]!=old[2] and any("make it night" in x[0] for x in t.ASKED) and list(p["said"])==[b] and s[0]["vet"]["image"]==s[0]["image"], (p,t.ASKED)
    t.HAVE.discard("references")
    # only what is fine is animated, the rest waits; and the time is that of these scenes
    p=say(v,"fine",a); assert p["ready"]==[a,b] and 0<p["animate"]<api("GET",f"/film/{fid}")["estimate"], p
    v=run(v,"approved"); assert [bool(x["takes"]) for x in v["scenes"]]==[True,True,False] and not v["file"] and v["status"]=="partial" and v["scenes"][0]["image"]==s[0]["image"], v
    # a changed scene has to be approved again; undoing the change brings the word back
    say(v,"fine",c); x=v["scenes"]; was=x[2]["narration"]; x[2]["narration"]="Look."; v=edit(v,scenes=x); assert c not in see(v)["said"]; x=v["scenes"]; x[2]["narration"]=was; v=edit(v,scenes=x); assert see(v)["ready"]==[c], see(v)
    # the last ones finish the film. The checker does not like the clip: it is animated again, but the picture that was approved stays
    SCORES[:]=[20,85]; pic=v["scenes"][2]["image"]; v=run(v,"approved"); s=v["scenes"][2]; assert v["status"]=="done" and len(s["takes"])==2 and {x["image"] for x in s["takes"]}=={pic} and "image" not in t.CALLS, (t.CALLS,s)
    api("DELETE",f"/item/{fid}")

def test_taken():
    """A picture that the user took although the checker did not: its clip is not made twice for the same reason. The one button makes the whole film as before."""
    v=new(qc_retries=1); SCORES[:]=[20,90,20]; v=run(v,"sheet"); a,b,c=v["scenes"]; assert a["vet"]["match"]==20, a
    say(v,"fine",a["id"]); SCORES[:]=[20,90,90]; v=run(v); assert v["status"]=="done" and len(v["scenes"][0]["takes"])==1 and v["scenes"][0]["image"]==a["image"], v["scenes"][0]
    api("DELETE",f"/item/{v['fid']}")

def test_meanwhile():
    """What is said while the film renders is kept: the job saves the film as it had it when it began."""
    v=run(new(),"sheet"); a,_,c=(s["id"] for s in v["scenes"]); say(v,"fine",a); t.HOLD.clear()
    api("POST",f"/film/{v['fid']}/render",{"what":"approved"}); say(v,"fine",c); t.HOLD.set(); v=wait(v["fid"]); assert see(v)["ready"]==[c] and [bool(s["takes"]) for s in v["scenes"]]==[True,False,False], see(v)
    # what was fine when the button was pressed, whenever the job begins: not what became fine since, and not what was taken back
    say(v,"",c); j={"cancel":False}; ctx=film.load(v["fid"]); real=film.new_take,film.render; made=[]; film.new_take=lambda j,ctx,i: made.append(i); film.render=lambda *x: made.append("all")
    try: sheet.animate(j,ctx,{c}); assert not made, made; say(v,"fine",c); sheet.animate(j,ctx,set()); assert not made, made
    finally: film.new_take,film.render=real
    # stopped while a picture is drawn again: the old one stays, and so does the wish
    old=v["scenes"][2]["image"]; say(v,"redo",c); real=P.first_frame
    def stop(*x): raise P.Cancelled()
    P.first_frame=stop; v=run(v,"sheet"); P.first_frame=real; assert v["scenes"][2]["image"]==old and see(v)["make"]["again"]==1, v["scenes"][2]
    api("DELETE",f"/item/{v['fid']}")

def test_many():
    """A hundred scenes: one word for all of them, and an answer that does not take long."""
    v=new(); v=edit(v,scenes=[{**v["scenes"][0],"id":f"{n:06x}","visual":f"scene {n}"} for n in range(100)]); ids=[s["id"] for s in v["scenes"]]; at=time.time(); p=say(v,"fine",*ids); sec=time.time()-at
    assert len(p["ready"])==100 and p["make"]["new"]==100 and sec<5, (sec,p["make"]); assert not say(v,"",*ids)["said"]; api("DELETE",f"/item/{v['fid']}")

def test_night():
    night.path().unlink(missing_ok=True); night.LONG=0
    v=new(); SCORES[:]=[30,90,80,20,90,90,90]; v=run(v); r=api("GET","/night"); f,=r["films"]; s=v["scenes"]; assert v["status"]=="done"
    assert (f["fid"],f["status"],f["end"],f["scenes"],f["pictures"])==(v["fid"],"done","done",3,0) and [(x["what"],x["n"],x["match"],x["why"]) for x in f["again"]]==[("clip",1,20,"the robot is missing")] and not f["looks"], f
    # what is weak now needs a look; when it is mended, nobody is told
    m=film.load(v["fid"]); x=m["scenes"][2]; x["takes"][x["take"]]["qc"]["match"]=10; film.save(m); assert [(x["n"],x["kind"]) for x in api("GET","/night")["films"][0]["look"]]==[(3,"weak")]
    # work that failed says so, a short night is no report, a deleted film is not in it, and what ended after it was made is kept when it is closed
    real=P.first_frame
    def broken(*x): raise RuntimeError("the engine fell")
    w=new(); P.first_frame=broken; api("POST",f"/film/{w['fid']}/render",{"what":"film"}); wait(w["fid"],ok=False); P.first_frame=real; g=api("GET","/night"); assert [(f["fid"],f["end"]) for f in g["films"]]==[(w["fid"],"failed"),(v["fid"],"done")] and "fell" in g["films"][0]["error"], g
    # a film that cannot be told does not take the report of the others with it
    m=film.load(v["fid"]); x=m["scenes"][2]; x["takes"][x["take"]]["qc"]["match"]=None; film.save(m); assert [f["fid"] for f in api("GET","/night")["films"]]==[w["fid"]]
    night.LONG=10**6; assert not api("GET","/night")["films"]; night.LONG=0
    api("POST","/night/read",{"upto":r["upto"]}); assert [f["fid"] for f in api("GET","/night")["films"]]==[w["fid"]]; api("DELETE",f"/item/{w['fid']}"); assert not api("GET","/night")["films"]; api("DELETE",f"/item/{v['fid']}")

if __name__=="__main__":
    try: start(); reviewer.verify_scene=judge; [globals()["test_"+n]() for n in sys.argv[1:] or ("sheet","preview","taken","meanwhile","many","night")]
    except BaseException: traceback.print_exc(); sys.stderr.flush(); os._exit(1)
    print("ok: the page to approve, and the report",flush=True); P.STOP.set(); shutil.rmtree(t.TMP,ignore_errors=True); os._exit(0)
