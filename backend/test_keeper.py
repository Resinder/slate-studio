"""Self-check for what films put in the library by themselves, through the HTTP API with the fake engines of test_film.py. Run: python test_keeper.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import io
import backup, filmfile, keeper, series
from config import SETTINGS

SMALL={"fmt":"Custom","cw":64,"ch":64,"sfx":False,"music":False}
def items(): return api("GET","/library")["items"]
def named(name): return [e for e in items() if e["name"]==name]
def asked(v): return api("GET",f"/film/{v['fid']}/newer")
def who(v, name): return next(c for c in api("GET",f"/film/{v['fid']}")["cast"] if c["name"]==name)
def raw(e): e=library.get(e["id"]); return (library.folder(e["id"])/e["image"]).read_bytes()
def new(*cast, **line):
    """A film with this cast, {name, look}, all of them in the first scene; line: what the first scene says, and who."""
    v=api("POST","/film",{"synopsis":"x","settings":SMALL}); v=edit(v,cast=[{"kind":"person",**c} for c in cast]); s=v["scenes"]; s[0].update(cast=[c["id"] for c in v["cast"]],narration="",**line)
    if "speaker" in line: s[0]["speaker"]=next(c["id"] for c in v["cast"] if c["name"]==line["speaker"])
    return edit(v,scenes=s)
def answer(v, name, say, fail=None): return api("POST",f"/film/{v['fid']}/kept",{"member":who(v,name)["id"],"say":say},fail)

def test_keeper():
    fake_engines(); HAVE.add("references"); faces.ready=lambda: False
    threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: assert items()==[]; break
        except OSError: time.sleep(0.2)

    # drawn once: it is in the library, says which film it is from, and a second render makes no second one
    v=new({"name":"Işık","look":"a woman"},{"name":"","look":"a man"}); v=run(v,"cast"); c=who(v,"Işık"); [e]=items()
    assert e["name"]=="Işık" and e["from"]=={"fid":v["fid"],"title":"Robot","cid":c["id"]} and c["saved"]==e["id"] and raw(e)==(OUT/c["image"]).read_bytes() and not e["sample"],(e,c)  # who has no name cannot be found again
    v=run(v,"stills"); assert len(items())==1 and asked(v)=={"items":[],"who":[],"changed":[]},asked(v)
    # the voice that was made up for her comes later, and goes to the same entry
    s=v["scenes"]; s[0].update(narration="I am here.",speaker=c["id"]); v=run(edit(v,scenes=s),"voice",s[0]["id"]); [e]=items(); assert e["sample"]["sec"]==v["scenes"][0]["line"]["sec"],e; wav=e["sample"]["wav"]
    v=run(v,"voice",v["scenes"][0]["id"]); assert items()[0]["sample"]["wav"]==wav  # the same voice, said again
    v=edit(v,cast=[{**x,"manner":"an old woman, hoarse"} if x["id"]==c["id"] else x for x in v["cast"]]); v=run(v,"voice",v["scenes"][0]["id"]); assert items()[0]["sample"]["wav"]!=wav  # another voice
    # undo takes back what was drawn, not that she is kept
    r=api("POST",f"/film/{v['fid']}/render",{"what":"cast","scene":c["id"]}); before=raw(e); wait(v["fid"]); assert len(items())==1 and raw(e)!=before
    api("POST",f"/film/{v['fid']}/back",{"to":r["was"]}); assert who(v,"Işık")["saved"]==e["id"] and asked(v)["items"]==[],asked(v); v=run(v,"stills"); assert len(items())==1 and raw(e)==before

    # another picture updates the entry while only this film has it. Its looks stay, and say that they are from an earlier picture
    look=library.put(e["id"],looks=[{"name":"Ill","words":"pale","file":library.file(e["id"],library.get(e["id"])["image"]),"of":library.get(e["id"])["image"]}])["looks"][0]; v=run(v,"cast",c["id"]); [e]=items()
    assert raw(e)==(OUT/who(v,"Işık")["image"]).read_bytes()!=before and [(l["id"],l["mark"]) for l in e["looks"]]==[(look["id"],"old")],e
    # another film uses her: now it asks. The answer goes for this picture only
    w=api("POST","/film",{"synopsis":"x","settings":SMALL,"blank":True,"cast":[e["id"]]}); before=raw(e); v=run(v,"cast",c["id"]); assert raw(e)==before and [x["id"] for x in asked(v)["changed"]]==[c["id"]] and asked(v)["items"]==[],asked(v)
    answer(v,"Işık","apart"); assert asked(v)["changed"]==[] and raw(e)==before; v=run(v,"cast",c["id"]); assert asked(v)["changed"]; answer(v,"Işık","update"); assert asked(v)["changed"]==[] and raw(e)==(OUT/who(v,"Işık")["image"]).read_bytes()
    assert [x["what"] for x in asked(w)["items"]]==[["picture"]] and len(items())==1; answer(v,"Işık","nonsense",400); answer(w,"Işık","update",400)  # nothing new in that film
    # a series counts as another user. When nobody else has her any more, the film updates her again
    api("DELETE",f"/item/{w['fid']}"); note=config.DATA/"series.json"; note.write_text(json.dumps({"S":{**series.new(),"cast":[{"id":e["id"],"look":"","after":""}]}})); before=raw(e); v=run(v,"cast",c["id"]); assert raw(e)==before and asked(v)["changed"]
    note.unlink(); v=run(v,"stills"); assert raw(e)!=before and asked(v)["changed"]==[]
    # deleting the entry keeps the film, and the film does not bring it back
    api("DELETE",f"/library/{e['id']}"); v=run(v,"cast",c["id"]); assert items()==[] and who(v,"Işık")["image"]
    api("POST",f"/deleted/{e['id']}/restore",{}); assert len(items())==1

    # the same name and kind from another film: nothing is merged. Işık, IŞIK and ışık are one name
    x=new({"name":"IŞIK","look":"a girl"},{"name":"Işık","kind":"place","look":"a bar"}); [q]=asked(x)["who"]; assert q["id"]==who(x,"IŞIK")["id"] and [(m["id"],m["name"],m["from"]) for m in q["entries"]]==[(e["id"],"Işık","Robot")],q  # before anybody is drawn
    x=run(x,"cast"); assert sorted(m["kind"] for m in items())==["person","place"] and len(asked(x)["who"])==1 and not who(x,"IŞIK").get("saved")
    r=answer(x,"IŞIK","another"); assert asked(x)["who"]==[] and len(items())==3 and who(x,"IŞIK")["saved"]==named("IŞIK")[0]["id"]
    y=new({"name":"ışık","look":"a girl"}); assert len(asked(y)["who"][0]["entries"])==2; api("POST",f"/film/{y['fid']}/bring",{"entry":e["id"],"member":y["cast"][0]["id"]}); assert asked(y)["who"]==[] and who(y,"ışık")["saved"]==e["id"]; run(y,"stills"); assert len(items())==3

    # deleting the film keeps the entry
    api("DELETE",f"/item/{x['fid']}"); assert len(items())==3 and raw(named("IŞIK")[0])
    # what the user saves or changes by hand is theirs: a film asks before it changes it
    def form(**d): return send("/library",None,**d)
    mine=named("IŞIK")[0]; form(id=mine["id"],name="Mira",kind="person"); assert named("Mira")[0]["from"] is None and api("POST",f"/library/{e['id']}/copy",{})["from"] is None
    # so are the looks of a person and the sound of a place that the user gives by hand
    l=new({"name":"Lale","look":"a girl"},{"name":"Liman","kind":"place","look":"a harbour"}); l=run(l,"cast"); [la],[li]=named("Lale"),named("Liman"); assert la["from"] and li["from"]
    done=lambda r: next(s for _ in range(600) if (s:=api("GET",f"/status/{r['job_id']}"))["status"]!="running" or time.sleep(.05)); done(api("POST",f"/library/{la['id']}/looks",{"words":"a red coat"})); done(api("POST",f"/library/{li['id']}/ambience",{"words":"gulls"}))
    [la],[li]=named("Lale"),named("Liman"); assert la["looks"] and la["from"] is None and li["sample"] and li["from"] is None,(la,li); before=raw(la); l=run(l,"cast",l["cast"][0]["id"]); assert raw(la)==before and len(asked(l)["changed"])==1
    # somebody who got a look by hand before they first spoke: the voice that is made up for them goes there all the same, and the next film of the series speaks with it
    SERIES="Kıyı"; k=new({"name":"Kaya","look":"a man"}); k=run(k,"cast"); [ka]=named("Kaya"); done(api("POST",f"/library/{ka['id']}/looks",{"words":"at home"})); [ka]=named("Kaya"); assert ka["from"] is None and not ka["sample"]; before=raw(ka)
    api("POST","/projects",{"ids":[k["fid"]],"name":SERIES}); api("POST","/series",{"name":SERIES}); says=lambda v,name,line,s=0: run(edit(v,scenes=[{**x,"narration":line,"speaker":who(v,name)["id"],"cast":[who(v,name)["id"]]} if i==s else x for i,x in enumerate(v["scenes"])]),"voice",v["scenes"][s]["id"])
    k=says(k,"Kaya","Here I am."); [ka]=named("Kaya"); voice_of=lambda e: (library.folder(e["id"])/library.get(e["id"])["sample"]["wav"]).read_bytes(); assert voice_of(ka)==(OUT/k["scenes"][0]["line"]["wav"]).read_bytes() and ka["from"] is None and ka["looks"] and raw(ka)==before and asked(k)["changed"]==[],(ka,asked(k))
    k2=api("POST","/film",{"synopsis":"x","settings":SMALL,"blank":True,"cast":[ka["id"]],"series":SERIES}); k2=edit(k2,scenes=k2["scenes"] or [{"id":"new"}]); LIKE.clear(); k2=says(k2,"Kaya","Again."); assert LIKE and {(OUT/n).read_bytes() for n in LIKE}=={voice_of(ka)} and asked(k2)["changed"]==[],LIKE
    # an entry that has a voice is not changed by itself: the film says that they speak with another one here. The answer goes for this voice only
    heard=voice_of(ka); hoarse=lambda v,m: edit(v,cast=[{**c,"manner":m} for c in v["cast"]]); k=says(hoarse(k,"hoarse"),"Kaya","Here I am."); [x]=asked(k)["changed"]; assert voice_of(ka)==heard and x=={"id":who(k,"Kaya")["id"],"voice":named("Kaya")[0]["sample"]["wav"],"here":k["scenes"][0]["line"]["wav"]},x
    answer(k,"Kaya","aside"); assert asked(k)["changed"]==[] and voice_of(ka)==heard; k=says(hoarse(k,"high"),"Kaya","Here I am."); assert asked(k)["changed"]; answer(k,"Kaya","voice"); assert asked(k)["changed"]==[] and voice_of(ka)==(OUT/k["scenes"][0]["line"]["wav"]).read_bytes()!=heard
    assert [x["what"] for x in asked(k2)["items"]]==[["voice"]] and asked(k2)["changed"]==[]; answer(k,"Kaya","voice",400)
    # the user's own recording in the library stays; one that they take out stays out
    rec=media("own.wav","-f","lavfi","-i","sine=f=300:d=4"); u=run(new({"name":"Uma","look":"a woman"}),"cast"); [um]=named("Uma"); send("/library",rec,_field="recording",_name="own.wav",id=um["id"],name="Uma",kind="person"); heard=voice_of(um); u=says(u,"Uma","Hello."); assert voice_of(um)==heard and asked(u)["changed"][0]["here"]==u["scenes"][0]["line"]["wav"]
    answer(u,"Uma","voice"); assert voice_of(um)!=heard; form(id=um["id"],name="Uma",kind="person",without="voice"); u=says(u,"Uma","Hello again.",1); assert not named("Uma")[0]["sample"] and asked(u)["changed"]==[]
    gone=library.file(ka["id"],library.get(ka["id"])["sample"]["wav"]); wav=gone.read_bytes(); gone.unlink(); k=says(hoarse(k,"low"),"Kaya","Here I am."); assert asked(k)["changed"]; gone.write_bytes(wav)  # a lost file breaks nothing
    form(id=ka["id"],name="Kaya",kind="person",without="voice"); k2=says(k2,"Kaya","Once more."); assert not named("Kaya")[0]["sample"]  # nor does a film bring back its copy
    # nothing new: no other film is read for it
    seen=[]; real,keeper.elsewhere=keeper.elsewhere,lambda *a: seen.append(1) or real(*a); o=run(new({"name":"Oğuz","look":"a man"}),"cast"); o=run(o,"stills"); assert not seen; run(o,"cast",o["cast"][0]["id"]); assert seen; keeper.elsewhere=real
    z=new({"name":"Bo","look":"a boy"}); z=run(z,"cast"); assert named("Bo")[0]["from"]; api("POST",f"/film/{z['fid']}/keep",{"member":z["cast"][0]["id"]}); [bo]=named("Bo"); assert bo["from"] is None; before=raw(bo)
    z=run(z,"cast",z["cast"][0]["id"]); assert raw(bo)==before and asked(z)["changed"]
    # an entry in the library without a picture is not filled without a question either
    ada=form(name="Ada",kind="person",look="a nurse"); a=new({"name":"Bea","look":"x"}); a=api("POST",f"/film/{a['fid']}/bring",{"entry":ada["id"],"member":a["cast"][0]["id"]}); a=run(a,"cast"); assert not named("Ada")[0]["image"] and asked(a)["changed"]; answer(a,"Bea","update"); assert named("Ada")[0]["image"] and not named("Bea")

    # a photo of the user's own is not drawn: it goes there with the voice that was made up, not before
    pic=media("me.png","-f","lavfi","-i","color=red:s=64x64","-frames:v","1"); p=new({"name":"Ed","look":"a man"},speaker="Ed"); film_=film.load(p["fid"]); (TMP/"me.png").write_bytes(pic); film.attach(film_,"cast",p["cast"][0]["id"],{"image":film.keep_picture(film_,"x",TMP/"me.png")}); film.save(film_)
    p=run(api("GET",f"/film/{p['fid']}"),"stills"); assert not named("Ed"); s=p["scenes"]; s[0]["narration"]="Hello."; p=run(edit(p,scenes=s),"voice",s[0]["id"]); [ed]=named("Ed"); assert ed["own"] and ed["image"] and ed["sample"]

    # a full disk: the film keeps its picture, the job is fine, and the entry is made the next time. When only the film could not note it, there are still not two
    copy=shutil.copy; full=lambda a,b,*k: (_ for _ in ()).throw(OSError(errno.ENOSPC,"No space left")) if "library" in str(b) else copy(a,b,*k)
    f=new({"name":"Gül","look":"a girl"}); shutil.copy=full
    try: f=run(f,"cast")
    finally: shutil.copy=copy
    assert not named("Gül") and (OUT/who(f,"Gül")["image"]).is_file() and not f["error"]; f=run(f,"stills"); assert len(named("Gül"))==1
    ctx=film.load(f["fid"]); g=ctx["cast"][0]; [g.pop(k,None) for k in ("saved","base","kept")]; film.save(ctx); assert asked(f)["who"]==[]; f=run(f,"stills"); assert len(named("Gül"))==1 and who(f,"Gül")["saved"]==named("Gül")[0]["id"]
    # stopped or failed half-way: who is drawn by then is kept
    g=new({"name":"Naz","look":"a girl"},{"name":"Oya","look":"TINY"}); klein=P.klein; P.klein=lambda prompt,*k,**m: (_ for _ in ()).throw(RuntimeError("no")) if "TINY" in prompt else klein(prompt,*k,**m)
    api("POST",f"/film/{g['fid']}/render",{"what":"cast"}); assert wait(g["fid"],ok=False)["error"]; P.klein=klein; assert named("Naz") and not named("Oya")

    # as a file: the same people. On a computer that does not have them they are new
    def back(ctx): return filmfile.unpack(io.BytesIO(b"".join(filmfile.pack(ctx))))
    f2=back(film.load(f["fid"])); assert f2["cast"][0]["saved"]==named("Gül")[0]["id"]; api("DELETE",f"/library/{named('Gül')[0]['id']}"); f3=back(film.load(f["fid"])); assert not f3["cast"][0].get("saved")
    # a backup keeps where they are from
    e=library.get(named("Naz")[0]["id"]); assert e["from"]["cid"] and backup.an_entry(json.loads(json.dumps(e)),lambda n: True)["from"]==e["from"]
    # the user's own voices stand before those of films, however new these are
    lib=[v["id"][4:] for v in library.voices()]; own=[library.get(i)["from"] is None for i in lib]; assert own==sorted(own,reverse=True) and len({*own})==2,own

    # switched off: nothing goes there, nothing is asked; and on again
    assert api("GET","/library")["keeps"] is True and api("POST","/library/keeps",{"on":False})=={"keeps":False}; n=len(items()); h=run(new({"name":"Can","look":"a man"},{"name":"Naz","look":"x"}),"cast"); assert len(items())==n and asked(h)=={"items":[],"who":[],"changed":[]}
    assert api("POST","/library/keeps",{"on":True})["keeps"] and "keeper_off" in SETTINGS and not SETTINGS["keeper_off"]; h=run(h,"stills"); assert named("Can") and len(asked(h)["who"])==1

if __name__ == "__main__":
    test_keeper(); shutil.rmtree(TMP,ignore_errors=True); print("keeper self-check OK")
