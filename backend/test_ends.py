"""Self-check for the beginning and the end of an episode through the HTTP API, with the fake engines of test_film.py. Run: python test_ends.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import io
import backup, ends, planner, projects, series, titles

def test_roll():
    """Words that roll up come in under the picture and are gone over it; the opening title waits for "previously"."""
    st={**titles.DEFAULTS,"title_text":"Ring"}; s=titles.script(640,360,30,{**st,"title_from":6},"en",[],False,[(20,8,"Ring\n\nKaya","roll","medium")])
    assert r"{\an8\move(320,360,320,-" in s and r"Ring\N\NKaya" in s and "0:00:20.00,0:00:28.00,Words" in s and "0:00:06.40,0:00:09.60,Title" in s,s
    assert len(planner.normalize_scene({"text":"x"*3000,"text_at":"roll"})["text"])==2000 and len(planner.normalize_scene({"text":"x"*3000})["text"])==300

def test_ends():
    config.DATA=TMP/"data"; fake_engines()
    def nobody(*a,**k): raise OSError("no writer")
    planner._llm_chat=nobody; planner.plan_film=lambda *a,**k: planner.normalize_plan({"title":"Gölge","scenes":[{"visual":"A ring","narration":"Kaya çalışıyor.","seconds":2},{"visual":"A shadow","narration":"Gölge kıpırdıyor.","seconds":2}]})
    threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: api("GET","/series"); break
        except OSError: time.sleep(.2)
    small={"fmt":"Custom","cw":64,"ch":64,"sfx":False,"music":False,"lang":"tr","qc_check":False}; N="Ring"
    def job(j):
        while (x:=api("GET","/status/"+(j.get("job_id") or j["fid"])))["status"]=="running": time.sleep(.02)
        return x
    def rendered(**b):
        v=api("POST","/film",{"synopsis":"a boxer","settings":small,**b}); x=job(api("POST",f"/film/{v['fid']}/render",{"what":"film"})); assert x["status"]=="done",x; return v["fid"]
    get=lambda f: api("GET","/film/"+f); see=lambda f,fail=None: api("GET",f"/film/{f}/ends",fail=fail); put=lambda f,fail=None,**w: api("POST",f"/film/{f}/ends",{"want":w},fail)
    one=rendered(); see(one,404); assert get(one)["series"]==""
    api("POST","/projects",{"ids":[one],"name":N}); api("POST","/series",{"name":N}); two=rendered(series=N); assert get(two)["series"]==N and all(not s["part"] for s in get(two)["scenes"])
    # the page needs only the name of the series: showing a film opens no other episode
    real,opened=series.episodes,[]; series.episodes=lambda *a,**k: (opened.append(a),real(*a,**k))[1]
    assert get(two)["series"]==N and not opened,opened; see(two); assert opened; series.episodes=real

    # a scene is marked while the film is made, and saving something else does not lose it
    v=get(one); a,b=[s["id"] for s in v["scenes"]][:2]; api("POST","/film/"+one,{"scenes":[{**s,"recall":s["id"]==a} for s in v["scenes"]]}); assert [s["recall"] for s in get(one)["scenes"]][:2]==[True,False]
    x=see(two); assert (x["n"],x["series"],[e["fid"] for e in x["before"]],x["after"])==(2,N,[one],[]) and [s["id"] for s in x["before"][0]["scenes"] if s["recall"]]==[a] and see(one)["after"][0]["fid"]==two,x

    # previously: with a line over it the clip is silent, without one its own words are heard; the first says what this is, in the language of the film
    story=[s["id"] for s in get(two)["scenes"]]; v=put(two,recap=[{"film":one,"scene":a,"line":"Kaya gölgesini gördü."},{"film":one,"scene":b}]); r=v["scenes"][:2]
    assert [s["part"] for s in v["scenes"]]==["recap"]*2+[""]*len(story) and [s["came"] for s in r]==[[one,a],[one,b]] and r[0]["text"]=="Önceki bölümlerde" and not r[1]["text"] and r[0]["mute"] and not r[1]["mute"],r
    t0,t1=(s["takes"][0] for s in r); line=film.load(one)["scenes"][1]["narr"]; assert t0["source"] and r[1]["speech"] and t1["sound"] and P.loudest(OUT/t1["sound"])>-60 and film.length(t0)>=min(t0["sec"],3)-.1 and film.length(t1)<=line["sec"]+.8,(t0,t1,line)
    assert film.credit(film.load(two),t0["source"])==film.taken_by(film.load(one),film.load(one)["scenes"][0],film.load(one)["scenes"][0]["takes"][0]) and "ai" in film.origin.who(OUT/t0["source"])
    # what the user changed about one stays when another is added, and the order is theirs
    ctx=film.load(two); film.trim(ctx["scenes"][1]["takes"][0],(.2,.1)); film.save(ctx); keep=r[1]["id"]
    v=put(two,recap=[{"film":one,"scene":b},{"film":one,"scene":a,"line":"Başka."}]); assert [s["id"] for s in v["scenes"][:2]]==[keep,r[0]["id"]] and v["scenes"][0]["takes"][0]["trim"] and v["scenes"][1]["narration"]=="Başka." and sum(bool(s["text"]) for s in v["scenes"][:2])==1,v["scenes"][:2]
    # it is no part of the story, and nothing that a later episode looks back to
    assert "Başka" not in str(series.told_by(film.load(two))) and all(s["id"] in story for s in see(two)["own"])
    put(two,404,recap=[{"film":two,"scene":story[0]}]); put(two,404,recap=[{"film":one,"scene":"0"*6}]); put(two,400,recap=[{"film":one,"scene":a}]*13); put(two,400,recap="x"); back=api("POST",f"/film/{two}/back",{"to":v["was"]}); assert back["scenes"][0]["id"]==r[0]["id"]

    # next time: from the next episode, or a line on black
    v=put(one,next=[{"film":two,"scene":story[0],"line":"Kim o?"}]); assert v["scenes"][-1]["part"]=="next" and v["scenes"][-1]["text"]=="Gelecek bölümde"
    v=put(two,line="Gölge geri dönecek mi?"); s=v["scenes"][-1]; assert not any(x["part"]=="recap" for x in v["scenes"]) and s["photo"] and s["narration"]=="Gölge geri dönecek mi?" and s["text"]=="Gelecek bölümde" and s["came"]==[]; assert put(two,line="Kim?")["scenes"][-1]["id"]==s["id"]

    # the opening and the end credits are kept with the series
    keep=lambda part,sids,fail=None,f=one: api("POST","/series/ends/keep",{"name":N,"part":part,"film":f,"scenes":sids},fail); say=lambda part,l,fail=None: api("POST","/series/ends",{"name":N,"part":part,"scenes":l},fail)
    keep("opening",[],400); keep("theme",[a],400); s=keep("opening",[a]); e,=s["opening"]; f=series.folder()/e["clip"]; assert f.is_file() and e["speech"]; api("GET","/series/ends/..%2Fseries.json",fail=404)
    s=say("opening",[{"id":e["id"]},{"text":"{series}\nBölüm {episode}: {title}","text_at":"middle","sec":4}]); assert s["opening"][0]==e and s["opening"][1]["clip"]=="" and s["opening"][1]["sec"]==4
    s=say("credits",[{"text":"{series}\n\n{cast}","text_at":"roll","sec":9}]); raw=media("o.mp4","-f","lavfi","-i","testsrc=s=65x49:d=1","-f","lavfi","-i","sine=d=1","-shortest"); n=len(s["credits"])
    ends.add_file(N,"credits",(TMP/"o.mp4",(TMP/"o.mp4").write_bytes(raw))[0],[]); assert len(series.get(N)["credits"])==n+1; say("credits",[{"id":series.get(N)["credits"][0]["id"]}])
    v=put(two,opening=True,credits=True); o=[s for s in v["scenes"] if s["part"]=="opening"]; c=v["scenes"][-1]; assert [s["part"] for s in v["scenes"]]==["opening"]*2+[""]*len(story)+["credits"] and o[1]["text"]==f"Ring\nBölüm 2: {v['title']}" and c["photo"] and c["seconds"]==9 and c["text_at"]=="roll" and see(two)["changed"]==[],v["scenes"]
    # changed in the series since: the film stays, says so, and takes it when told to
    say("opening",[{"id":e["id"],"text":"RING"}]); assert see(two)["changed"]==["opening"] and put(two,opening=True,credits=True)["scenes"][0]["id"]==o[0]["id"]; v=put(two,opening=True,credits=True,renew=["opening"]); assert v["scenes"][0]["text"]=="RING" and see(two)["changed"]==[]
    # it is all a film: it renders, and is up to date
    put(two,recap=[{"film":one,"scene":a,"line":"Kaya gölgesini gördü."}],opening=True,credits=True); x=job(api("POST",f"/film/{two}/render",{"what":"film"})); v=get(two); assert x["status"]=="done" and v["status"]=="done" and abs(P.ff_dur(OUT/v["file"])-sum(film.length(film.take(film.load(two),s)) for s in film.load(two)["scenes"]))<.6,x
    # a new episode has the opening and the credits by itself, with its own number
    say("opening",[{"text":"{episode}"}]); v=api("POST","/film",{"synopsis":"on","settings":small,"series":N}); assert v["scenes"][0]["text"]=="3" and v["scenes"][-1]["part"]=="credits"

    # the writer proposes one line for each scene; it says so when it is silent
    lines=lambda **w: job(api("POST",f"/film/{two}/ends/lines",{"want":w})); assert "did not answer" in lines(recap=[{"film":one,"scene":a}])["error"]; asked=[]
    planner._llm_chat=lambda m,**k: (asked.append(m[1]["content"]),json.dumps({"lines":["Bir.","İki."]} if "one for each" in m[1]["content"] else {"lines":["Tek."],"text":"What was."}))[1]
    x=lines(recap=[{"film":one,"scene":a},{"film":one,"scene":b}],ask=True)["result"]; assert x=={"recap":["Bir.","İki."],"next":[],"line":"Tek."} and "in Turkish" in asked[-1] and any("The story so far" in q for q in asked),(x,asked)

    # the backup has the clips; without a clip the rest still comes
    say("opening",[]); keep("opening",[b]); raw=b"".join(backup.pack(backup.kept())); clip=series.get(N)["opening"][0]["clip"]; config.DATA=TMP/"second"; assert backup.unpack(io.BytesIO(raw))["series"]==[1,0] and (series.folder()/clip).is_file() and series.get(N)["opening"][0]["clip"]==clip
    assert series.clean({**series.get(N),"opening":[{"clip":"../x.mp4","sec":1},{"clip":"0000aaaa.mp4","sec":1},{"text":"a"}]})["opening"][0]["text"]=="a"

if __name__=="__main__":
    test_roll(); test_ends(); print("ok: ends",flush=True); P.STOP.set(); shutil.rmtree(TMP,ignore_errors=True); os._exit(0)
