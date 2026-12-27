"""Self-check for the voice studio (web/voices.py) through the HTTP API, with the fake engines of test_film.py. Run: python test_voices.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_library import *
import backup

def voice(eid, data, fail=None, **files):
    head=lambda n,more="": f'--B\r\nContent-Disposition: form-data; name="{n}"{more}\r\n\r\n'.encode()
    body=b"".join(head(k)+str(x).encode()+b"\r\n" for k,x in data.items())+b"".join(head(k,f'; filename="{n}"')+x+b"\r\n" for k,(n,x) in files.items())+b"--B--\r\n"
    r=urllib.request.Request(f"http://127.0.0.1:{PORT}/library/{eid}/voice",data=body,headers={"Content-Type":"multipart/form-data; boundary=B"})
    try: d=json.loads(urllib.request.urlopen(r,timeout=30).read())
    except urllib.error.HTTPError as e: assert e.code==fail,(e.code,e.read()); return None
    assert not fail,d; return d
def attempt(**b): ASKED.clear(); LIKE.clear(); return job(api("POST","/voice/try",{"text":"A sentence that is long enough to copy a voice from it.",**b}))

def test_voices():
    config.DATA=TMP/"data"; fake_engines(); real=P.in_english; P.in_english=lambda w: {"yorgun":"tired"}.get(w,w)
    threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: assert items()==[]; break
        except OSError: time.sleep(0.2)

    # a voice from words; the user's own words are put into English by themselves
    a=attempt(instruct="a female voice, husky timbre",own="yorgun"); assert ASKED[0][1]["instruct"]=="a female voice, husky timbre, tired" and LIKE==[None],ASKED
    # the same voice, changed: it is copied from the one before, by the engine that follows words
    b=attempt(voice=a,instruct="a lively voice",change=True); assert LIKE==[a] and ASKED[0][1]["instruct"]=="a lively voice" and ASKED[0][1]["acted_only"],(LIKE,ASKED)
    attempt(voice=a,instruct="ignored"); assert LIKE==[a] and ASKED[0][1]["instruct"]==""
    api("POST","/voice/try",{"text":"x","change":True},fail=400); api("POST","/voice/try",{"text":"x","voice":"try_../x.wav"},fail=404); api("POST","/voice/try",{"text":"x","voice":"try_"+"0"*12+".wav"},fail=404)

    # a voice without a person
    voice("new",{"file":a},400); voice("new",{"called":"x"},400); voice("new",{"file":"../x.wav","called":"x"},404); voice("0"*12,{"file":a},404); voice("new",{"file":a,"called":"x","asks":"[]"},400); voice("new",{"file":a,"called":"x","asks":"{"},400); assert items()==[]
    asks={"gender":"female","timbre":"husky timbre","own":"yorgun","evil":"x","age":"evil"}
    e=voice("new",{"file":a,"called":" Anlatıcı ","asks":json.dumps(asks),"said":"Some words.","speed":1.2}); assert (e["kind"],e["name"],e["speed"],e["asks"],e["sample"]["said"])==("voice","Anlatıcı",1.2,{"gender":"female","timbre":"husky timbre","own":"yorgun"},"Some words."),e
    lib="lib:"+e["id"]; attempt(voice=lib); assert ASKED[0][1]["words"]=="Some words."; attempt(voice=lib,instruct="calm",change=True); assert "words" not in ASKED[0][1] and LIKE==[e["sample"]["wav"].split("/")[-1]]

    # the same voice in other moods: one recording for each, kept with the voice and gone with it
    mood=lambda m,ok=True: job(api("POST",f"/library/{e['id']}/mood",{"mood":m,"text":"Come here."}),ok)
    for m in ("sad","shouting","sad"): ASKED.clear(); e=mood(m); assert ASKED[0][1]["how"]==m
    assert [x["mood"] for x in e["samples"]]==["shouting","sad"] and all(fetch(x["wav"])[:4]==b"RIFF" for x in e["samples"]) and len(list((config.DATA/"library"/e["id"]/"more").iterdir()))==2,e
    api("POST",f"/library/{e['id']}/mood",{"mood":"evil","text":"x"},fail=400); api("POST",f"/library/{e['id']}/mood",{"mood":"sad","text":" "},fail=400); api("POST","/library/"+"0"*12+"/mood",{"mood":"sad","text":"x"},fail=404)
    # a backup keeps all of it
    x,=backup.read(__import__("zipfile").ZipFile(__import__("io").BytesIO(b"".join(backup.pack(backup.kept())))))["library"]; assert (x["asks"],x["sample"]["said"],len(x["samples"]))==(e["asks"],"Some words.",2),x
    e=voice(e["id"],{"speed":.9}); assert e["speed"]==.9 and len(e["samples"])==2 and e["asks"] and e["name"]=="Anlatıcı",e  # only its pace
    was=e["sample"]["wav"]; e=voice(e["id"],{"file":b}); assert e["sample"]["wav"]!=was and e["samples"]==[] and e["asks"]=={} and e["name"]=="Anlatıcı",e
    speak=P.g_voice  # another voice was chosen while a mood was being spoken: it is not kept as a mood of that one
    def slow(*a,**k): f=speak(*a,**k); voice(e["id"],{"file":a_}); return f
    a_=a; P.g_voice=slow; assert "changed meanwhile" in mood("sad",False) and items()[0]["samples"]==[]; P.g_voice=speak

    # a recording for a person; too short, silent, or for a thing
    rec=media("v.wav","-f","lavfi","-i","sine=d=4"); p=form({"name":"Ayşe","look":"a woman"}); cup=form({"name":"Cup","kind":"object"})
    voice(p["id"],{},400,recording=("s.wav",media("s.wav","-f","lavfi","-i","sine=d=1"))); voice(p["id"],{},400,recording=("x.wav",b"no")); voice(cup["id"],{"file":a},400)
    p=voice(p["id"],{"name":"Ayşe, who agreed","said":"unknown"},recording=("v.wav",rec)); assert (p["sample"]["name"],p["look"],p["kind"])==("Ayşe, who agreed","a woman","person") and "said" not in p["sample"],p
    api("POST",f"/library/{cup['id']}/mood",{"mood":"sad","text":"x"},fail=400); assert not list(OUT.glob("lib_*"))

    # somebody who came from a film by themselves is the user's own once they get a voice, a pace or a mood here: the film must not take that back (keeper.py)
    film_s={"from":{"fid":"0"*12,"title":"x","cid":"aaaaaa"}}
    for change in (lambda: voice(p["id"],{"file":a}),lambda: voice(p["id"],{"speed":1.1}),lambda: job(api("POST",f"/library/{p['id']}/mood",{"mood":"sad","text":"x"}))):
        library.put(p["id"],**film_s); assert change()["from"] is None and library.get(p["id"])["from"] is None
    # in a film the pace comes with the voice, for the narrator alone and for somebody of the cast; saving it again keeps both
    v=api("POST","/film",{"synopsis":"x","settings":{"fmt":"Custom","cw":64,"ch":64}}); fid=v["fid"]; bring=lambda **b: api("POST",f"/film/{fid}/bring",{"voice":True,**b})
    v=bring(entry=e["id"]); assert v["narrator_saved"]==e["id"] and film.voice_of(film.load(fid),{"speaker":""})[2]["speed"]==.9,v
    v=edit(v,cast=[{"kind":"person","name":"Tom","look":"a man"}]); tom=v["cast"][0]["id"]; voice(p["id"],{"speed":1.3}); v=bring(entry=p["id"],member=tom); assert v["cast"][0]["speed"]==1.3 and film.voice_of(film.load(fid),{"speaker":tom})[2]["speed"]==1.3,v
    api("POST",f"/film/{fid}/keep",{"name":"Anlatıcı"}); n=items_by(e["id"]); assert n["speed"]==.9 and "speed" not in n["sample"] and len(items())==3,n
    # kept again with the same sound, a voice loses neither its moods nor its description
    mood("whispering"); api("POST",f"/film/{fid}/keep",{"name":"Anlatıcı"}); assert [x["mood"] for x in items_by(e["id"])["samples"]]==["whispering"]
    P.in_english=real
def items_by(eid): return next(x for x in items() if x["id"]==eid)

if __name__ == "__main__":
    test_voices(); shutil.rmtree(TMP,ignore_errors=True); print("voices self-check OK")
