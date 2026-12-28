"""Self-check for ages.py: a boxer as a child and as a youth: what stays, what is left out, the voice, the tie, and the writer who takes the right one in a flashback. Run: python test_ages.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import ages, backup, faces, library, looks
from fastapi import HTTPException
from web import films, kept, jobs

REAL=planner.plan_film
def refused(code,do):
    try: do()
    except HTTPException as e: assert e.status_code==code,e
    else: raise AssertionError("not refused")
def done(got):
    while jobs.JOBS[got["job_id"]]["status"]=="running": time.sleep(.05)
    return jobs.JOBS[got["job_id"]]
pic=lambda n: (f:=TMP/f"{n}.png").write_bytes(n.encode()) and f
FACTS={"who":"boxer","age":"27","eyes":"green eyes","skin":"olive","hair":"short black hair","marks":"freckles, a tattoo on the arm","clothes":"red shorts, boxing gloves"}

def test_made():
    config.DATA=TMP/"ages"; fake_engines(); faces.ready=lambda: False; asked=[]; drawn=[]; said=[]; n=iter(range(99)); chat=planner._llm_chat; speak=P.g_voice
    def klein(prompt,refs,w,h): asked.append((prompt,[Path(r).name for r in refs])); drawn.append(pic(f"young{next(n)}")); return drawn[-1]
    def g_voice(text,**k): said.append((text,k)); return speak(text)
    P.klein=klein; P.g_voice=g_voice; planner._llm_chat=lambda m,**k: json.dumps({"sex":"male","hair":"short black hair, a neat side parting","clothes":"a striped jumper and long trousers"})
    e=library.put(image=pic("kaya"),name="Kaya",kind="person",facts=FACTS); eid=e["id"]
    job=done(kept.age_make(eid,"child",8,"Küçük Kaya","Merhaba, ben Kaya.")); c=library.get(job["result"]["id"]); f=c["facts"]; words,refs=asked[0]
    assert c["name"]=="Küçük Kaya" and refs==[e["image"]] and f=={"who":"boy","age":"8","eyes":"green eyes","skin":"olive","height":"1.28 m","hair":"short black hair, a neat side parting","marks":"freckles","clothes":"a striped jumper and long trousers"},f
    assert "at the age of 8, a boy" in words and "fully dressed in a striped jumper" in words and "on the skin: freckles;" in words and "tattoo on" not in words and "glove" not in words and "red shorts" not in words,words
    assert c["young"]=={"of":eid,"as":"child","pic":e["image"],"drawn":c["image"]} and c["asks"]=={"gender":"male","age":"child","pitch":"high pitch"} and c["sample"]["said"]=="Merhaba, ben Kaya." and said[0][1]["instruct"]=="male, child, high pitch"
    # without the writer: what the facts say, and always dressed. No voice: the picture stays
    def down(*a,**k): raise OSError("no Ollama")
    planner._llm_chat=down; P.g_voice=down; y=ages.make({"step":""},eid,"youth",text="Hi"); assert y["name"]=="Kaya as a youth" and y["facts"]["hair"]=="black hair" and y["facts"]["clothes"]==ages.CLOTHES and y["facts"]["who"]=="teenager" and y["sample"] is None,y
    assert [x["id"] for x in library.ages(eid)]==[c["id"],y["id"]] and library.grown(c)["id"]==eid
    # again: the same entry, its own words, voice and facts stay
    library.put(c["id"],facts={**f,"hair":"curly black hair"},name="Kaya at 8"); r=ages.make({"step":""},eid,"child",text="x"); assert r["id"]==c["id"] and r["name"]=="Kaya at 8" and r["image"]!=c["image"]==c["young"]["drawn"] and r["young"]["drawn"]==r["image"] and "curly black hair" in asked[-1][0] and r["sample"]==library.get(c["id"])["sample"] and len(library.entries())==3
    # still grown up: only the face is shown to the picture model, and the second time the words make them small; another face is no reason, nobody can tell
    faces.ready=lambda: True; faces.known=lambda p: (1,(0,0,9,9)); up=pic("face"); close=faces.close_up; faces.close_up=lambda p: up; scores=[.6,.2]; faces.alike=lambda a,b: scores.pop(0); asked.clear(); ages.make({"step":""},eid,"child"); assert not scores and [r for _,r in asked]==[["face.png"]]*2 and "whose face is in image 1" in asked[0][0] and "middle of the picture" in asked[1][0] and "middle of the picture" not in asked[0][0]
    for stage,who,years,here in (("youth","teenager","16",[.73,.86]),("child","boy","8",[.77,.56])):  # never young enough: the last one is drawn from words alone, and taken without a look
        scores=[*here]; asked.clear(); r=ages.make({"step":""},eid,stage); words,refs=asked[-1]; assert not scores and len(asked)==3 and refs==[] and library.file(r["id"],r["image"]).read_bytes()==drawn[-1].read_bytes()
        assert words.startswith(f"{who}, age {years}, eyes green eyes, skin olive, hair ") and "marks freckles" in words and "fully dressed in " in words and not ages.re.search("image 1|same person|tattoo|height|glove",words),words
    assert ages.told({"rest":"red hair, a smile"},8).startswith("child, age 8, red hair, a smile, fully dressed in "+ages.CLOTHES)
    for stage,score in (("youth",.69),("child",.51)): scores=[score]; asked.clear(); ages.make({"step":""},eid,stage); assert not scores and len(asked)==1  # young enough
    faces.close_up=close; faces.ready=lambda: False
    # what cannot be
    bare=library.put(name="Bo",kind="person")["id"]; cup=library.put(name="Cup",kind="object",image=pic("cup"))["id"]; teen=library.put(name="Ece",kind="person",image=pic("ece"),facts={"who":"girl","age":"14"})["id"]
    for i,stage,years in ((bare,"child",8),(cup,"child",8),(eid,"baby",1),(c["id"],"child",8),(teen,"youth",16),(teen,"child",40)): refused(400,lambda: kept.age_make(i,stage,years,"",""))
    refused(404,lambda: kept.age_make("0"*12,"child",8,"",""))
    # somebody who is there already; one place for each age; a copy is somebody else; who loses the grown one stands alone
    refused(400,lambda: kept.age_tie(eid,bare,"child")); refused(400,lambda: kept.age_tie(teen,c["id"],"child")); kept.age_untie(c["id"]); assert kept.age_tie(eid,bare,"child")["young"]["as"]=="child" and [x["id"] for x in library.ages(eid)]==[bare,y["id"]]
    assert library.copy(bare)["young"] is None; kept.age_untie(bare); kept.age_tie(eid,c["id"],"child")
    # a backup brings the tie back, and none that is made up
    there=lambda n: bool(n); assert backup.an_entry(library.get(c["id"]),there)["young"]==library.get(c["id"])["young"]
    try: backup.an_entry({**library.get(c["id"]),"young":{"of":"../x","as":"child"}},there); raise AssertionError("believed")
    except ValueError: pass
    library.delete(eid); assert library.grown(library.get(c["id"])) is None; library.restore(eid); assert library.grown(library.get(c["id"]))
    planner._llm_chat=chat; P.g_voice=speak

def test_flashback():
    """The child takes the place of the grown one in the scenes that play years ago, and nowhere else."""
    config.DATA=TMP/"flash"; fake_engines(); faces.ready=lambda: False; planner.plan_film=REAL; chat=planner._llm_chat; asked=[]
    kaya=library.put(image=pic("k"),name="Kaya Demir",kind="person",facts=FACTS); child=library.put(image=pic("c"),name="Küçük Kaya",kind="person",look="boy, age 8",sample={"wav":wav_of(),"name":"v","sec":1},young={"of":kaya["id"],"as":"child"}); library.put(image=pic("y"),name="Genç Kaya",kind="person",look="teenager",young={"of":kaya["id"],"as":"youth"})
    plan={"title":"t","style":"s","cast":[{"name":"Tom","look":"a man"}],"scenes":[{"visual":"Kaya Demir wraps his hands","cast":["Kaya Demir"],"speaker":"Kaya Demir","narration":"One more."},{"visual":"Years ago: Kaya hits a sack beside Tom. Kaya Demir's hands hurt","cast":["Kaya Demir","Tom"],"speaker":"Kaya Demir","narration":"Again!"},{"visual":"Tom waits","cast":["Tom"]}]}
    answer={"1":"today","2":"As a child","3":"as a child"}
    planner._llm_chat=lambda m,**k: asked.append(m[1]["content"]) or json.dumps(answer if "how old everybody" in m[0]["content"] else plan)
    ctx=films.new_film("x","film","",3,{"lang":"en","dialogue":True},"",known=[library.get(kaya["id"])]); by={c["name"]:c for c in ctx["cast"]}; one,two,three=ctx["scenes"]; me,small,tom=by["Kaya Demir"]["id"],by["Küçük Kaya"]["id"],by["Tom"]["id"]
    assert {*by}=={"Kaya Demir","Küçük Kaya","Tom"} and by["Küçük Kaya"]["saved"]==child["id"] and by["Küçük Kaya"]["sample"] and by["Küçük Kaya"]["image"]  # the youth is in no scene, so not in the film
    assert one["cast"]==[me] and one["speaker"]==me and set(two["cast"])=={small,tom} and two["speaker"]==small and three["cast"]==[tom],ctx["scenes"]
    assert two["visual"]=="Years ago: Küçük Kaya hits a sack beside Tom. Küçük Kaya's hands hurt" and "Kaya Demir wraps" in one["visual"],two["visual"]
    assert "as a child or as a teenager" in asked[0] and "- as a child (boy, age 8)" in next(a for a in asked if "how old" in a)
    # both chosen: their names are told apart, and a scene with both keeps both
    asked.clear(); plan["scenes"]=[{"visual":"Kaya Demir looks at Küçük Kaya","cast":["Kaya Demir","Küçük Kaya"]},{"visual":"Küçük Kaya runs","cast":["Küçük Kaya"]}]; answer={"1":"as a child","2":"as a child"}
    ctx=films.new_film("x","film","",2,{"lang":"en"},"",known=[library.get(kaya["id"]),library.get(child["id"])]); by={c["name"]:c["id"] for c in ctx["cast"]}; assert [set(s["cast"]) for s in ctx["scenes"]]==[{by["Kaya Demir"],by["Küçük Kaya"]},{by["Küçük Kaya"]}] and len(by)==3,ctx["scenes"]
    # who is only heard remembers it, and is grown up; no answer: everybody is
    known=[{**library.get(kaya["id"]),"ages":[library.get(child["id"])]}]; p=planner._with(known,{"title":"t","style":"s","scenes":[{"visual":"Kaya Demir runs","cast":["Kaya Demir"],"speaker":"Kaya Demir","narration":"I was eight.","lips":False}]}); answer={"1":"as a child"}; planner.who_is_young(p,known); s=p["scenes"][0]; me=next(c["id"] for c in p["cast"] if c["name"]=="Kaya Demir"); assert s["speaker"]==me and me not in s["cast"] and len(s["cast"])==1
    p=planner._with(known,{"title":"t","style":"s","scenes":[{"visual":"Kaya Demir runs","cast":["Kaya Demir"]}]}); planner._llm_chat=lambda *a,**k: "no idea"; planner.who_is_young(p,known); assert len(p["cast"])==1; planner._llm_chat=chat
def wav_of(): f=TMP/"v.wav"; P.ff("-f","lavfi","-i","sine=d=1",f); return f

if __name__=="__main__": test_made(); test_flashback(); shutil.rmtree(TMP,ignore_errors=True); print("ages self-check OK")
