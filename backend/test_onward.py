"""Self-check for one thing that is different from a scene on, with the fake engines of test_film.py. Run: python test_onward.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import filmfile, library, onward

def test_onward():
    config.DATA=TMP/"data"; fake_engines(); threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: api("GET","/films"); break
        except OSError: time.sleep(0.2)
    def pic(n): f=TMP/f"{n}.png"; f.write_bytes(media(f"m{n}.png","-f","lavfi","-i",f"testsrc=s=64x64,hue=h={n*40}","-frames:v","1")); return f
    wav=TMP/"deep.wav"; wav.write_bytes(media("d.wav","-f","lavfi","-i","sine=f=200:d=4"))
    kaya=library.put("",pic(1),name="Kaya",kind="person",look="a boxer in a grey coat"); dressed=lambda: library.put(kaya["id"],looks=[{"name":"Red coat","words":"a red coat","of":kaya["image"],"file":pic(2)},{"name":"Ill","of":kaya["image"],"file":pic(3)}])
    old=library.put("",pic(4),name="Old Kaya",kind="person",look="a man of 70"); hall=library.put("",pic(5),name="Harbour",kind="place",look="a harbour"); deep=library.put("",name="Deep",kind="voice",sample={"wav":wav,"name":"deep","sec":4.0,"said":"One two."}); library.put(deep["id"],speed=1.2)

    v=api("POST","/film",{"blank":True,"synopsis":"","settings":{"fmt":"Custom","cw":64,"ch":64,"narrate":True,"music":False,"qc_check":False,"finish":"none"}}); fid=v["fid"]; at=f"/film/{fid}"; K,G,Y="aaaaa1","aaaaa2","aaaaa3"; ids=[f"bbbbb{n}" for n in range(6)]
    api("POST",at+"/bring",{"entry":kaya["id"]}); v=api("GET",at); K=v["cast"][0]["id"]; dressed(); red,ill=(l["id"] for l in library.get(kaya["id"])["looks"])
    v=edit(v,cast=v["cast"]+[{"id":G,"kind":"place","name":"Gym","look":"an old gym"},{"id":Y,"kind":"person","name":"Young Kaya","look":"a boy"}])
    scenes=[{"visual":"Kaya in the Gym","narration":"I am here.","speaker":K,"cast":[K,G]},{"visual":"Kaya's fists, Young Kaya watches","cast":[K,Y,G]},{"visual":"An empty street"},{"visual":"Kaya hits","cast":[K,G],"continues":True},
        {"visual":"kaya sits","cast":[K,G],"continues":True,"narration":"Enough.","speaker":K,"replies":[{"speaker":Y,"narration":"No."}]},{"visual":"Night","narration":"So it ended."}]
    v=edit(v,scenes=[{"id":i,"seconds":2,**s} for i,s in zip(ids,scenes)]); v=run(v); assert states(v)==["ok"]*6 and v["status"]=="done",v
    # one scene of it shows a picture of the user's own
    ask=lambda what,member,to="",scene=ids[1],every=False,fail=None,**k: api("POST",at+"/onward",{"what":what,"member":member,"to":to,"scene":scene,"every":every,**k},fail)
    rows=lambda x: {r["id"]:r for r in x["scenes"]}; files=lambda: {f.name for f in OUT.glob(fid+"*")}; again=lambda x: [r["id"] for r in x["scenes"] if r["again"]]; by=lambda v: {s["id"]:s for s in v["scenes"]}

    # a coat: the list first, which changes nothing and leaves no file behind
    was=film.manifest(fid).read_bytes(); had=files(); x=ask("look",K,red); assert again(x)==[ids[1],ids[3],ids[4]] and x["sec"]>0 and [r["again"] for r in x["scenes"]]==["picture","clip","clip"] and not any(r["lines"] or r["why"] or r["cut"] for r in x["scenes"]),x
    assert film.manifest(fid).read_bytes()==was and files()==had
    assert again(ask("look",K,red,every=True))==[ids[0],ids[1],ids[3],ids[4]]
    n=ask("look",K,red,go=True); assert [s["wears"].get(K) for s in n["scenes"]]==[None,red,None,red,red,None] and states(n)==["ok","stale","ok","stale","stale","ok"] and [l["name"] for l in n["cast"][0]["looks"]]==["Red coat"],n  # only this look came along
    assert not again(ask("look",K,red)) and ask("look",K,red)["sec"]==0 and all(r["same"] for r in ask("look",K,red)["scenes"])  # nothing is left to change
    v=api("POST",at+"/back",{"to":n["was"]}); assert states(v)==["ok"]*6 and not any(s["wears"] for s in v["scenes"])
    # in the middle of a shot nobody changes a coat: there it begins with a cut, and what goes on from it stays one shot
    x=ask("look",K,red,ids[4]); assert [(r["id"],r["again"],r["cut"]) for r in x["scenes"]]==[(ids[4],"clip",True)],x
    n=ask("look",K,red,ids[4],go=True); assert [s["continues"] for s in n["scenes"]]==[False,False,False,True,False,False]; v=api("POST",at+"/back",{"to":n["was"]})
    had=files(); ask("look",K,"ffffff",fail=404); ask("look","ffffff",red,fail=404); ask("look",K,red,"ffffff",fail=404); ask("evil",K,red,fail=400); assert files()==had

    # another place, out of the library, and the words follow
    n=ask("who",G,hall["id"],go=True); H=n["cast"][-1]["id"]; assert n["cast"][-1]["name"]=="Harbour" and [H in s["cast"] for s in n["scenes"]]==[False,True,False,True,True,False] and [G in s["cast"] for s in n["scenes"]]==[True]+[False]*5,n
    n=ask("who",G,H,ids[0],go=True); assert n["scenes"][0]["visual"]=="Kaya in the Harbour" and len(n["cast"])==4; v=n
    had=files(); ask("who",H,Y,fail=400); ask("who",H,H,fail=400); ask("who",H,old["id"],go=True,fail=400); assert files()==had
    # somebody else: they also speak there. Where the new one is already, and in a longer name, nothing changes
    x=ask("who",K,Y,ids[0]); assert rows(x)[ids[1]]["why"]=="both" and not rows(x)[ids[1]]["again"] and rows(x)[ids[0]]["lines"]==1,x
    n=ask("who",K,old["id"],go=True); O=n["cast"][-1]["id"]; s=by(n); assert s[ids[1]]["visual"]=="Old Kaya's fists, Young Kaya watches" and s[ids[4]]["speaker"]==O and s[ids[4]]["replies"][0]["speaker"]==Y and s[ids[0]]["speaker"]==K,n; v=api("POST",at+"/back",{"to":n["was"]})

    # in a sketch of the user's own the new one stands where the old one stood
    ctx=film.load(fid); ctx["scenes"][3]["sketch"]={"image":"x.png","who":[K,"","",""],"found":[]}; onward.change(ctx,"who",K,O if any(c["id"]==O for c in ctx["cast"]) else old["id"],ids[1]); assert ctx["scenes"][3]["sketch"]["who"][0] not in (K,"") and ctx["scenes"][3]["sketch"]["who"][0] in ctx["scenes"][3]["cast"],ctx["scenes"][3]

    # a voice: spoken again from there on, the pictures stay; the person keeps the usual one before
    v=run(v); x=ask("voice",K,deep["id"]); assert [(r["id"],r["again"],r["lines"]) for r in x["scenes"]]==[(ids[4],"",1)] and x["sec"]>0,x
    n=ask("voice",K,deep["id"],go=True); LIKE.clear(); new=n["scenes"][4]["voiced"][K]["wav"]; n=run(n); x=ask("voice",K,deep["id"]); assert x["sec"]==0 and rows(x)[ids[4]]["same"],x; assert LIKE.count(new)==1 and n["status"]=="done" and not clips(),(LIKE,CALLS)
    assert [round(film.voice_of(film.load(fid),film.load(fid)["scenes"][i])[2].get("speed",1),1) for i in (0,4)]==[1,1.2] and "voice" in film.holds(film.load(fid)) and new in film.shows(film.load(fid))
    # it goes along in a film file, whose names are not believed
    back=filmfile.unpack(io.BytesIO(b"".join(filmfile.pack(film.load(fid))))); assert (OUT/back["scenes"][4]["voiced"][K]["wav"]).is_file() and back["scenes"][4]["voiced"][K]["speed"]==1.2,back["scenes"][4]
    x=ask("voice",K,""); assert rows(x)[ids[4]]["lines"]==1; n=ask("voice",K,"",go=True); assert not n["scenes"][4]["voiced"] and n["scenes"][4]["line"]["fresh"] is False
    n=ask("voice",onward.TELLER,deep["id"],go=True); assert n["scenes"][5]["voiced"]["narrator"]["name"]=="Deep"; n=run(n); assert n["scenes"][5]["line"]["fresh"]
    n=ask("voice",K,deep["id"],every=True,go=True); assert n["cast"][0]["sample"]["name"]=="Deep" and not any(K in (s.get("voiced") or {}) for s in n["scenes"]),n
    ask("voice",G,deep["id"],fail=400) if any(c["id"]==G and c["kind"]!="person" for c in n["cast"]) else None; ask("voice",K,hall["id"],fail=400)
    # what is the user's own stays as it is, and the list says why
    ctx=film.load(fid); ctx["scenes"][1]["own"]=True; film.save(ctx); x=ask("look",K,red); assert rows(x)[ids[1]]["why"]=="picture" and ids[1] not in again(x),x
    n=ask("look",K,red,go=True); assert not n["scenes"][1]["wears"] and n["scenes"][3]["wears"]=={K:red}

if __name__ == "__main__":
    test_onward(); shutil.rmtree(TMP,ignore_errors=True); print("onward self-check OK")
