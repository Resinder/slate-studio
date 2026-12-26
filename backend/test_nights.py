"""Self-check for the films for the night (tonight.py, web/nights.py), through the HTTP API with fake engines. Run: python test_nights.py [turn] [back] [stopped] [failing] [crash] [order]"""
import os, shutil, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_film as t
from test_film import api
from test_space import small, start
import awake, film, night, tonight
import pipeline as P
from web import jobs, nights

used=[10**6]; awake.unused=lambda: used[0]  # for how long nobody has touched the computer
def say(fail=None, **k): return api("POST","/tonight",k,fail)
def see(): return api("GET","/tonight")
def new(): return small()["fid"]
def has(): return [(x["fid"],x["state"]) for x in see()["films"]]
def until(what, sec=60):
    end=time.time()+sec
    while not what(): nights.step(); assert time.time()<end,(has(),see()["waits"]); time.sleep(.02)
def ready(fid): return api("GET",f"/film/{fid}")["status"]=="done"
def halfway(fid): return any(s["takes"] for s in film.load(fid)["scenes"]) and jobs.running(fid)
def clear(): say(remove=[f for f,_ in has()]); say(on=False,back=True,**{"from":0}); used[0]=10**6; night.path().unlink(missing_ok=True)

def test_turn():
    """One after another, not before the hour, and all of it is in the report, however short it was."""
    a,b,c=new(),new(),new(); say(add=["nothing"],fail=400); night.LONG=10**6
    s=say(add=[a,b,c,a]); assert [x["fid"] for x in s["films"]]==[a,b,c] and s["sec"]>0 and not s["on"]
    assert [x["fid"] for x in say(order=[c,a])["films"]]==[c,a,b]; nights.step(); assert not jobs.running(c)
    s=say(on=True,**{"from":time.time()+3600}); nights.step(); assert s["waits"]=="time" and not jobs.running(c)
    say(**{"from":0}); say(remove=[b]); until(lambda: not see()["on"]); assert ready(c) and ready(a) and not ready(b) and not has()
    films=api("GET","/night")["films"]; assert [(f["fid"],f["end"]) for f in films]==[(a,"done"),(c,"done")], films
    say(add=[a],fail=400); say(on=True,fail=400)

def test_back():
    """Somebody uses the computer again: the film stops, what is finished stays, and it goes on when they have left."""
    a=new(); used[0]=5; say(add=[a],on=True); nights.step(); assert see()["waits"]=="used" and not jobs.running(a)
    used[0]=nights.QUIET; until(lambda: halfway(a)); used[0]=1; until(lambda: not jobs.running(a)); until(lambda: has()==[(a,"waiting")]); s=see(); assert s["on"] and s["waits"]=="used" and not ready(a), s
    assert any(x["takes"] for x in film.load(a)["scenes"]); used[0]=nights.QUIET; until(lambda: ready(a)); until(lambda: not see()["on"]); assert [len(x["takes"]) for x in film.load(a)["scenes"]]==[1,1,1], "a clip was made twice"
    # where the system does not tell, another order counts; and nobody is asked when it shall not stop
    b,c=new(),new(); used[0]=None; say(add=[b],on=True); assert not see()["knows"]; until(lambda: halfway(b)); api("POST",f"/film/{c}/render",{"what":"film"}); nights.step(); until(lambda: ready(c)); assert not ready(b); until(lambda: ready(b))
    d=new(); used[0]=1; say(add=[d],on=True,back=False); until(lambda: ready(d))

def test_stopped():
    """Stop on the film ends the list, and Stop on the list ends the film."""
    a,b=new(),new(); say(add=[a,b],on=True); until(lambda: halfway(a)); api("POST",f"/cancel/{a}",{}); until(lambda: tonight.making() is None); s=see(); assert not s["on"] and has()==[(a,"waiting"),(b,"waiting")]
    say(on=True); until(lambda: jobs.running(a)); say(on=False); until(lambda: tonight.making() is None); assert has()==[(a,"waiting"),(b,"waiting")] and not ready(a)
    say(on=True); until(lambda: jobs.running(a)); say(remove=[a]); until(lambda: ready(b)); assert not ready(a)

def test_failing():
    """One that fails, or that cannot even begin, does not hold up the others, and the report says why."""
    a,b,c=new(),new(),new(); m=film.load(b); m["scenes"][1]["visual"]=""; film.save(m); real=P.first_frame
    def broken(*x,**k): raise RuntimeError("the engine fell")
    say(add=[a,b,c],on=True); P.first_frame=broken; until(lambda: (a,"failed") in has()); P.first_frame=real; until(lambda: ready(c)); until(lambda: not see()["on"])
    assert has()==[(a,"failed"),(b,"failed")]; f={x["fid"]:x for x in api("GET","/night")["films"]}; assert "fell" in f[a]["error"] and "no description" in f[b]["error"] and f[c]["end"]=="done", f
    say(add=[a],on=True); until(lambda: ready(a)); assert has()==[(b,"failed")]

def test_crash():
    """What was being made when Slate ended goes on after the start; what ends it every time is left out."""
    a,b=new(),new(); say(add=[a,b],on=True); tonight.change(a,"making",tries=1); nights.resume(); assert has()==[(a,"waiting"),(b,"waiting")] and see()["on"]
    tonight.change(a,"making",tries=3); nights.resume(); assert has()[0]==(a,"failed"); until(lambda: ready(b)); assert not ready(a) and "3 times" in next(f for f in api("GET","/night")["films"] if f["fid"]==a)["error"]
    # without the disk no film is there: the list stays. A film that was deleted leaves it
    say(add=[a],on=True); was=nights.place.gone; nights.place.gone=lambda: "x"; nights.step(); assert has()==[(a,"waiting")]; nights.place.gone=was; api("DELETE",f"/item/{a}"); until(lambda: not tonight.load()["films"])

def test_order():
    """Episodes chosen in any order stand in their own, and a hundred films are listed in a moment."""
    a,b,c=new(),new(),new(); api("POST","/projects",{"ids":[a,b],"name":"Box"}); api("POST","/series",{"name":"Box"}); real=nights.serial.episodes; nights.serial.episodes=lambda n: [{"fid":a},{"fid":b}]
    assert nights.in_turn([b,c,a])==[a,b,c] and nights.in_turn([c,b,a])==[c,a,b]; nights.serial.episodes=real
    ids=[new() for _ in range(100)]; say(add=ids); at=time.time(); see(); sec=time.time()-at; assert len(has())==100 and sec<2, sec

if __name__=="__main__":
    try:
        start()
        for n in sys.argv[1:] or ("turn","back","stopped","failing","crash","order"): globals()["test_"+n](); clear(); print(n,"ok",flush=True)
    except BaseException: traceback.print_exc(); sys.stderr.flush(); os._exit(1)
    print("ok: the films for the night",flush=True); P.STOP.set(); shutil.rmtree(t.TMP,ignore_errors=True); os._exit(0)
