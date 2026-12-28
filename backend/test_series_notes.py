"""Self-check for the maker's own notes of a series and for what a project uses, through the HTTP API. The writer here repeats everything it is told: what an episode must not name, it must not have heard. Run: python test_series_notes.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planner; WRITER=planner.plan_film  # test_film puts another one there
from test_film import *
import io, urllib.parse
import backup, library, projects, series

SECRET="Kerem has an incurable brain tumour"; N="Ring"
def blab(messages, **k):
    role,asked=(m["content"] for m in messages); HEARD_.append(asked)
    if "keep the story" in role: return json.dumps({"text":"Kerem wins a fight."})
    if "recognise languages" in role: return '{"lang":"en"}'
    if "revises a storyboard" in role: return json.dumps({"visual":asked,"openings":[{"way":w,"visual":w+asked} for w in ("One","Two")]})
    return json.dumps({"title":"x","style":"film","cast":[],"scenes":[{"visual":asked,"narration":asked}]})
HEARD_=[]

def test_notes():
    config.DATA=TMP/"data"; fake_engines(); planner.plan_film=WRITER; planner._llm_chat=blab
    threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: api("GET","/series"); break
        except OSError: time.sleep(0.2)
    pic=TMP/"p.png"; pic.write_bytes(media("p.png","-f","lavfi","-i","color=red:s=64x64","-frames:v","1"))
    small={"fmt":"Custom","cw":64,"ch":64,"sfx":False,"music":False,"lang":"en"}
    kerem,elif_,far=(library.put(None,pic,name=n,kind="person",look="somebody")["id"] for n in ("Kerem","Elif","Stranger"))
    first=api("POST","/film",{"synopsis":"a boxer","settings":small,"cast":[kerem,elif_]})["fid"]
    api("POST","/projects",{"ids":[first],"name":N}); s=api("POST","/series",{"name":N}); assert s["notes"]=={"truths":[],"threads":""},s["notes"]
    truth={"text":SECRET,"shown":"He is often tired and blames the training.","ep":3,"knows":[{"id":kerem,"ep":1},{"id":elif_,"ep":3}]}
    say=lambda truths,threads="",fail=None,name=N: api("POST","/series/notes",{"name":name,"truths":truths,"threads":threads},fail)
    new=lambda: api("POST","/film",{"synopsis":"he trains","settings":small,"series":N,"cast":[kerem]}); words=lambda fid: film.manifest(fid).read_text(encoding="utf-8")
    assert say([truth],"Who sent the letter?")["notes"]=={"truths":[truth],"threads":"Who sent the letter?"}

    # the second episode does not name it, whatever the writer does: it has not heard it. It hears what may be seen, and who keeps something back
    two=new()["fid"]; w=words(two)
    assert "tumour" not in w and "tumour" not in "".join(HEARD_),w
    assert "blames the training" in w and "keeps something back: Kerem. " in w and "Who sent the letter?" in w,w
    # from the third on it may come out, and whoever learns it now may speak of it
    three=new()["fid"]; w=words(three); assert SECRET in w and "Kerem, Elif" in w and "blames the training" not in w,w
    # who learns it later still does not speak as if they knew
    say([{**truth,"ep":2,"knows":[{"id":kerem,"ep":1},{"id":elif_,"ep":9}]}]); four=new()["fid"]; w=words(four); assert SECRET in w and "as if they did: Elif." in w,w
    # nobody said when: never
    say([{**truth,"ep":0}]); w=words(new()["fid"]); assert "tumour" not in w and "keeps something back: Kerem, Elif." in w,w  # though episodes 3 and 4 have told it: the recap reads those

    # changes to an episode that is there keep to it as well: by its number, not by that of the last one
    say([truth]); job=lambda fid,path,**b: done(api("POST",f"/film/{fid}/{path}",b)["job_id"])
    def done(jid):
        while (j:=api("GET",f"/status/{jid}"))["status"]=="running": time.sleep(.05)
        assert j["status"]=="done",j; return json.dumps(j["result"])
    sid=lambda fid: film.load(fid)["scenes"][0]["id"]
    for fid,hears in ((two,False),(three,True)):
        for _ in (job(fid,"rewrite",wish="more rain",scene=sid(fid)),job(fid,"rewrite",wish="",scene=sid(fid),add=True),job(fid,"openings")):
            n=HEARD_[-1]; assert (SECRET in n)==hears and ("keeps something" in n)!=hears,(fid,n)
    # an ad or another film in the project is no episode: it hears what may be seen, and nothing else
    ad=film.load(first); ad.update(fid="ab"*6,mode="ad"); film.save(ad); projects.put(["ab"*6],N); assert "tumour" not in series.hint(film.load("ab"*6)) and "blames the training" in series.hint(film.load("ab"*6))
    assert series.hint({**ad,"fid":"cd"*6})==""

    # what is not a note is not kept; too many are refused, never cut
    assert say([{"text":" ","shown":"","ep":4,"knows":[]},{**truth,"ep":-5,"knows":[{"id":"../x","ep":1},{"id":kerem,"ep":1},{"id":kerem,"ep":2}]}])["notes"]["truths"]==[{**truth,"ep":0,"knows":[{"id":kerem,"ep":1}]}]
    say([truth]*(series.TRUTHS+1),fail=400); say([{"text":5}],fail=400); say([{**truth,"text":"x"*5000}],fail=400); say([],name="nobody",fail=404)
    say([truth],"Open"); api("POST","/series/change",{"name":N,"preset":""}); assert api("GET","/series/one?name=Ring")["notes"]=={"truths":[truth],"threads":"Open"}

    # another name, Undo of "Remove the project" and the backup keep them; put together with another series, both keep theirs
    api("POST","/projects/name",{"was":N,"name":"Ring 2"}); gone=api("DELETE","/projects?name=Ring%202"); api("POST","/projects",{"ids":gone["ids"],"name":N,"was":gone["was"]}); assert series.get(N)["notes"]["truths"]==[truth]
    raw=b"".join(backup.pack(backup.kept())); here=config.DATA; config.DATA=TMP/"second"; backup.unpack(io.BytesIO(raw)); assert series.get(N)["notes"]=={"truths":[truth],"threads":"Open"}; config.DATA=here
    assert series.clean({"cast":[]})["notes"]=={"truths":[],"threads":""}  # an older backup has none
    order=len(series.get(N)["order"]); series.put("Bell",notes={"truths":[{**truth,"text":"b"}],"threads":"Two"}); series.rename("Bell",N); got=series.get(N)["notes"]
    assert [(t["text"],t["ep"],t["knows"][0]["ep"]) for t in got["truths"]]==[(SECRET,3,1),("b",3+order,1+order)] and got["threads"]=="Open\nTwo",got  # its episodes come after the others now

    # the library: what one project uses, also a voice, and also what a series has that no episode shows
    voice=library.put(None,sample={"wav":media_file("v.wav"),"name":"v","sec":2},name="Teller",kind="voice")["id"]; ctx=film.load(first); library.to_film(ctx,voice,voice=True); film.save(ctx)
    lone=api("POST","/film",{"synopsis":"x","settings":small,"cast":[far]})["fid"]; api("POST","/projects",{"ids":[lone],"name":"Client"}); uses=api("GET","/library/uses")["uses"]
    assert set(uses)=={N,"Client"} and {kerem,elif_,voice}<=set(uses[N]) and far not in uses[N] and uses["Client"]==[far],uses
    api("POST","/series/change",{"name":N,"add":[far]}); assert far in api("GET","/library/uses")["uses"][N]
    api("POST","/series/change",{"name":N,"out":[elif_]}); assert elif_ in api("GET","/library/uses")["uses"][N]  # the episodes still show her
def media_file(name): f=TMP/name; f.write_bytes(media(name,"-f","lavfi","-i","sine=d=2")); return f

if __name__=="__main__":
    test_notes(); print("ok: series notes",flush=True); P.STOP.set(); shutil.rmtree(TMP,ignore_errors=True); os._exit(0)
