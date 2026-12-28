"""Self-check for marks.py: what happened to somebody holds from its scene on, changes, ends, and goes into the next episode. Run: python test_marks.py"""
import copy, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import filmfile, marks, series
from web import films

STAYS=writer.stays  # fake_engines puts another one in its place
def ring(n=6):
    """A film with Kaya in every scene and Ada in the first, each scene with a take."""
    ctx=film.create("x","film","",{},{"title":"t","style":"ink","cast":[],"scenes":[{"visual":f"Round {i}"} for i in range(1,n+1)]})
    kaya,ada=(film.new_member(name=x,look=y) for x,y in (("Kaya","a boxer"),("Ada","a trainer"))); ctx["cast"]=[kaya,ada]
    for i,s in enumerate(ctx["scenes"]): s.update(cast=[kaya["id"],*([ada["id"]] if not i else [])],takes=[{"clip":f"{i}.mp4","thumb":"x.jpg","image":f"{i}.png","follows":None,"size":[64,64],"sec":1}],take=0,image=f"{i}.png")
    return ctx,kaya["id"],[s["id"] for s in ctx["scenes"]]
def send(ctx, steps=None, scenes=None, **more):
    cast=[{**c,**({"marks":[{"stays":True,"steps":[{"scene":s,"words":w,**(l[0] if l else {})} for s,w,*l in steps]}]} if steps is not None and c["name"]=="Kaya" else {})} for c in ctx["cast"]]
    return film.edit(ctx,{"cast":cast,"scenes":copy.deepcopy(ctx["scenes"]) if scenes is None else scenes,**more})
words=lambda ctx: [marks.of(s,ctx["cast"][0]["id"])["words"] for s in ctx["scenes"]]

def test_course():
    ctx,kaya,ids=ring(); film.edit(ctx,{"scenes":copy.deepcopy(ctx["scenes"])}); assert not any("marked" in s or s["stale"] for s in ctx["scenes"])  # nothing happened: nothing is new
    send(ctx,[(ids[1],"a cut."),(ids[3],"a scab"),(ids[5],"")]); assert words(ctx)==["","a cut","a cut","a scab","a scab",""],words(ctx)
    assert [s["stale"] for s in ctx["scenes"]]==[False,True,True,True,True,False] and [bool(s["image"]) for s in ctx["scenes"]]==[True,False,False,False,False,True]
    # the models are told, beside the usual look; who speaks too; a scene before it is not
    two=ctx["scenes"][1]; assert "Kaya: a boxer. "+marks.SHOWN+"a cut" in film.describe(ctx,two) and marks.SHOWN not in film.describe(ctx,ctx["scenes"][0]); two.update(speaker=kaya,narration="Ow"); assert "a cut" in film.spoken(ctx,two)
    ctx["english"]={"Kaya: ein Schnitt":"a gash"}; two["marked"][kaya]["words"]="ein Schnitt"; assert ("ein Schnitt",kaya) in film.drawn_words(ctx,two) and "Kaya: a boxer. "+marks.SHOWN+"a gash" in film.picture_words(ctx,two); two["marked"][kaya]["words"]="a cut"
    # only what changes gets old; the same said again does not; and undo brings the take back
    for s in ctx["scenes"]: s["stale"]=False
    send(ctx,[(ids[1],"a cut"),(ids[3],"a scar"),(ids[5],"")]); assert [s["stale"] for s in ctx["scenes"]]==[False,False,False,True,True,False]
    send(ctx,[(ids[1],"a cut"),(ids[3],"a scab"),(ids[5],"")]); assert not any(s["stale"] for s in ctx["scenes"])
    # a page from before says nothing about it, and changes nothing
    film.edit(ctx,{"cast":[{k:v for k,v in c.items() if k!="marks"} for c in ctx["cast"]],"scenes":[{k:v for k,v in s.items() if k not in ("marked","unmarked")} for s in ctx["scenes"]]}); assert words(ctx)[1]=="a cut" and not any(s["stale"] for s in ctx["scenes"])
    # a memory: not there, and there again after it
    x=copy.deepcopy(ctx["scenes"]); x[2]["unmarked"]=[kaya]; send(ctx,scenes=x); assert words(ctx)==["","a cut","","a scab","a scab",""] and ctx["scenes"][2]["stale"]; x[2]["unmarked"]=[]; send(ctx,scenes=x); assert words(ctx)[2]=="a cut"
    # its scene goes: it begins in the next one; the last scene goes: so does what began there. Undo sends the steps as they were
    was=copy.deepcopy(ctx["cast"][0]["marks"]); x=copy.deepcopy(ctx["scenes"]); send(ctx,scenes=x[:1]+x[2:]); assert words(ctx)==["","a cut","a scab","a scab",""] and ctx["cast"][0]["marks"][0]["steps"][0]["scene"]==ids[2]
    ctx["cast"][0]["marks"]=was; send(ctx,scenes=x); assert words(ctx)==["","a cut","a cut","a scab","a scab",""] and not ctx["scenes"][1]["stale"]
    send(ctx,scenes=x[:1]+x[3:]); assert words(ctx)==["","a scab","a scab",""]; send(ctx,scenes=x[:1]); assert ctx["cast"][0]["marks"]==[]
    # scenes in another order: it holds from its scene on, wherever that is
    ctx,kaya,ids=ring(3); send(ctx,[(ids[1],"a cut")]); x=copy.deepcopy(ctx["scenes"]); send(ctx,scenes=[x[1],x[0],x[2]]); assert words(ctx)==["a cut"]*3
    # two at once, and who is not in the scene has none
    ctx["cast"][0]["marks"]+=marks.checked([{"steps":[{"scene":ids[2],"words":"sweat"}]}]); x=copy.deepcopy(ctx["scenes"]); x[0]["cast"]=[]; send(ctx,scenes=x); assert words(ctx)==["","a cut","a cut; sweat"],words(ctx)

def test_look():
    """A step can show a look; what the scene says itself goes first."""
    ctx,kaya,ids=ring(4); pic=film.OUTDIR/f"{ctx['fid']}_l.png"; pic.write_bytes(b"x"); c=ctx["cast"][0]; c["image"]="base.png"; c["looks"]=[{"id":i,"name":n,"look":w,"how":"","of":"","file":pic.name} for i,n,w in (("aaaaaa","Torn","a boxer in a torn shirt"),("bbbbbb","Coat","a boxer in a coat"))]
    send(ctx,[(ids[1],"dirt",{"look":"aaaaaa"}),(ids[3],"")]); m=film.members(ctx,ctx["scenes"][1])[0]; assert (m["image"],m["look"],m["marked"])==(pic.name,"a boxer in a torn shirt","dirt") and film.members(ctx,ctx["scenes"][3])[0]["image"]=="base.png"
    ctx["scenes"][2]["wears"]={kaya:"bbbbbb"}; assert film.members(ctx,ctx["scenes"][2])[0]["look"]=="a boxer in a coat"
    # a film file carries it all, in its bounds
    film.save(ctx); f=TMP/"m.slate"; f.write_bytes(b"".join(filmfile.pack(ctx))); got=filmfile.unpack(f); assert got["cast"][0]["marks"]==ctx["cast"][0]["marks"] and [s.get("marked") for s in got["scenes"]]==[s.get("marked") for s in ctx["scenes"]]
    c=marks.checked([{"id":"../x","steps":[{"scene":"no","words":"a"},{"scene":"a"*6,"words":"b"*999,"look":"../y"}]},{"steps":[]},{"steps":[{"scene":"b"*6,"words":""}]}]); assert len(c)==1 and re.fullmatch("[0-9a-f]{6}",c[0]["id"]) and c[0]["steps"]==[{"scene":"a"*6,"words":"b"*marks.WORDS,"look":""}] and marks.checked(None)==[]
    for r in marks.READY: assert {*r}=={"name","names","kind","stays","steps"} and r["kind"] in planner.KINDS and all(0<len(s)<=marks.WORDS for s in r["steps"]),r

def test_next_episode():
    one,kaya,ids=ring(3); one["cast"][0]["saved"]="k"*12; one["cast"][0]["marks"]=[{"id":"aaaaaa","stays":True,"steps":[{"scene":ids[2],"words":"a scab","look":""},{"scene":ids[0],"words":"a cut","look":""}]},{"id":"bbbbbb","stays":False,"steps":[{"scene":ids[0],"words":"sweat","look":""}]},{"id":"cccccc","stays":True,"steps":[{"scene":ids[0],"words":"mud","look":""},{"scene":ids[1],"words":"","look":""}]}]
    assert marks.left([one],"k"*12)==[{"words":"a scab","look":""}] and marks.left([one],"other")==[]
    away=ring(2)[0]; away["cast"][0]["saved"]="k"*12
    for s in away["scenes"]: s["cast"]=[]
    assert marks.left([one,away],"k"*12)  # an episode without him heals nothing
    two=ring(3)[0]; two["cast"][0]["saved"]="k"*12; old=series.episodes,series.get; series.episodes=lambda *a: [one]; series.get=lambda n: {"theme":None,"order":[]}
    try: series.begin(two,"S",{},[[],[two["cast"][0]["id"]],[]])
    finally: series.episodes,series.get=old
    assert words(two)==["a scab","","a scab"] and two["cast"][0]["marks"][0]["stays"],words(two)  # the second scene is a flashback

def test_writer():
    ctx,kaya,ids=ring(6); asked=[]; say=[]; chat=planner._llm_chat; planner._llm_chat=lambda m,**k: asked.append(m[1]["content"]) or json.dumps(say[0])
    try:
        say[:]=[{"marks":[{"who":"KAYA","steps":[{"scene":2,"looks":"a cut"},{"scene":"5","looks":""},{"scene":99,"looks":"x"}],"next_episode":True},{"who":"Nobody","steps":[{"scene":1,"looks":"x"}]},{"who":"Ada","steps":[]}],"other_time":[{"who":"Kaya","scenes":[3]},{"who":"Ada","scenes":[1]}]}]
        got=STAYS(ctx); assert "Round 2" in asked[0] and "noted already" not in asked[0]; films.marked(ctx,got); assert words(ctx)==["","a cut","","a cut","",""] and ctx["cast"][1]["marks"]==[] and ctx["cast"][0]["marks"][0]["stays"],words(ctx)
        # it goes on with what is there, and never over the words that stand there
        say[:]=[{"marks":[{"who":"Kaya","goes_on":"m1","steps":[{"scene":2,"looks":"other"},{"scene":4,"looks":"a scab"}]}]}]; films.marked(ctx,STAYS(ctx)); assert "M1, Kaya: scene 2: a cut, scene 5: over" in asked[-1] and words(ctx)==["","a cut","","a scab","",""],asked[-1]
        say[:]=[{"marks":[]}]; assert STAYS(ctx)["marks"][kaya]==ctx["cast"][0]["marks"]
        say[:]=[{"no":1}]
        try: STAYS(ctx); assert False
        except RuntimeError: pass
    finally: planner._llm_chat=chat
    # a new film has it from the start, and is there without it when the writer has no answer
    fake_engines(); plan={"scenes":[{"visual":"Ada falls","cast":["Ada"]},{"visual":"Ada walks","cast":["Ada"]}],"cast":[{"name":"Ada","kind":"person","look":"a woman"}]}; planner.plan_film=lambda *a,**k: planner.normalize_plan(copy.deepcopy(plan))
    writer.stays=lambda c: {"marks":{c["cast"][0]["id"]:marks.checked([{"steps":[{"scene":c["scenes"][1]["id"],"words":"a limp"}]}])},"unmarked":{}}; assert words(films.new_film("x","film","",2,{"lang":"en"},""))==["","a limp"]
    def no(c): raise RuntimeError("no writer")
    writer.stays=no; assert words(films.new_film("x","film","",2,{"lang":"en"},""))==["",""]

if __name__=="__main__": test_course(); test_look(); test_next_episode(); test_writer(); print("ok: marks")
