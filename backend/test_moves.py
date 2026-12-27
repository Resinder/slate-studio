"""Self-check for camera moves: which model films a scene, what its first picture shows, and what the page says about it. No engine needed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.COMFY_IN=TMP/"in"; config.OUTDIR.mkdir(); config.COMFY_IN.mkdir()
import animate, film, motion, planner, pipeline as P

HAVE=set(); film.models.has=lambda sid: sid in HAVE; mine=[]; animate.usable=lambda: [*mine,*["ltx-2"]*("quick" in HAVE)]; animate.titles=lambda: {"mine":"My Wan","ltx-2":"LTX-2"}
def scene(**k): return {**film.new_scene("aaaaaa"),**planner.normalize_scene({"visual":"An old man on a pier","angle":"eye level",**k})}
def ctx(s, **st): return {"fid":"0"*12,"style":"ink","cast":[],"mode":"film","settings":{**film.DEFAULTS,**st},"scenes":[s]}
def by(move, shot="", put=(), **st): s={**scene(motion=move,shot=shot),**dict(put)}; return film.films(ctx(s,**st),s)

# auto: what rises goes to LTX-2, sideways and everything else stays with Wan
HAVE|={"video","quick"}; assert [by(m) for m in ("aerial","crane up","crane down","truck left","truck right","static","orbit")]==["ltx-2","ltx-2"]+["auto"]*5
# it climbs only from a wide picture: from a closer one it comes back to the face. Nobody knows how wide the user's own picture is, or the last one of the scene before
assert [by("aerial",x) for x in ("wide","extreme wide","medium","close-up","full")]==["ltx-2","ltx-2","auto","auto","auto"] and by("aerial",put={"own":True})==by("crane up",put={"continues":True})=="auto" and by("aerial","wide",{"own":True})=="ltx-2"
wide=config.SHOTS["wide"]; s=scene(motion="aerial"); assert wide in film.prompt(ctx(s),s,still=True) and wide not in film.prompt(ctx(scene()),scene(),still=True)
s=scene(motion="crane down",shot="medium"); assert config.SHOTS["medium"] in film.prompt(ctx(s),s,still=True) and config.STARTS["crane down"] not in film.prompt(ctx(s),s,still=True)
assert by("aerial",vidmodel="mine")=="mine" and by("static",vidmodel="ltx-2")=="ltx-2"             # the user chose
s=scene(motion="aerial",action="He waves"); c=ctx(s); assert film.quick(c,s) and "pier" in film.prompt(c,s) and film.quick(c,scene()) is False and film.cost(c,s)==s["seconds"]*film.FIRST["ltx-2"]
HAVE.discard("quick"); assert by("aerial")=="auto" and not film.quick(c,s) and "pier" not in film.prompt(c,s)
HAVE.clear(); HAVE.add("quick"); assert by("truck left")=="auto" and film.quick(ctx(scene()),scene())  # the only one there is
mine.append("mine"); assert by("aerial")=="ltx-2" and by("truck left")=="auto" and not film.quick(ctx(scene()),scene()); mine.clear()

# whether the picture is meant to show one person and nobody else: then a second large face in it is theirs, see faces.doubles
kaya,hoca,gym={**film.new_member(kind="person",name="Kaya",look="the boy with a white shirt"),"id":"cccccc"},{**film.new_member(kind="person",name="Hoca"),"id":"bbbbbb"},{**film.new_member(kind="place",name="Gym",look="an old gym with a big window"),"id":"eeeeee"}
def alone(words, *cast, **k): s=scene(visual=words,cast=[x["id"] for x in cast],**k); return film.alone({**ctx(s),"style":"A photo of real people","cast":[kaya,hoca,gym]},s,list(cast))
assert alone("Kaya hits the punching bag",kaya,gym) and not alone("Kaya hits the punching bag",gym) and not alone("Kaya looks at the corner",kaya,hoca)
assert not any(alone(x,kaya,gym) for x in ("Kaya boxes in front of a crowd","Kaya looks into the mirror","Kaya hits the bag, a man watches","Kaya kum torbasına vuruyor"))
gym["look"]="a crowded hall with a ring"; assert not alone("Kaya hits the punching bag",kaya,gym)

# a move down begins high: the first picture shows it from above, and the words for the video only say down
high=config.STARTS["crane down"]; s=scene(motion="crane down"); c=ctx(s); still=film.prompt(c,s,still=True); assert high in still and wide in still and config.ANGLES["eye level"] not in still and "above" not in config.MOTION_EN["crane down"]
assert high not in film.prompt(c,scene(),still=True) and config.ANGLES["eye level"] in film.prompt(c,scene(),still=True)
s=scene(motion="crane down",angle="overhead"); assert config.ANGLES["overhead"] in film.prompt(ctx(s),s,still=True) and high not in film.prompt(ctx(s),s,still=True)
s=scene(motion="crane down",stage=[{"id":"a","pose":"stand"}]); assert high not in film.prompt(ctx(s),s,still=True)  # the stage has its own camera
def drawn(**k): s=scene(**k); s.update(image="a.png",takes=[{"clip":"c.mp4","image":"a.png","thumb":"a.png"}],take=0); return ctx(s)
def edit(**k): film.edit(c,{"scenes":[{**c["scenes"][0],**k}]}); return c["scenes"][0]["image"]
c=drawn(shot="wide"); assert edit(motion="aerial")=="a.png" and edit(motion="crane down") is None and edit(motion="static")=="a.png"  # another first picture, and the old one again
c=drawn(); assert edit(motion="truck left")=="a.png" and edit(motion="aerial") is None      # it is drawn wide for this move
c=drawn(shot="medium"); assert edit(motion="aerial")==edit(motion="crane down")=="a.png"     # the user's shot stays

# what the page says
HAVE.clear(); assert film.filmed(ctx(scene()),scene()) is None
HAVE|={"video","quick"}; says=lambda s,**st: film.filmed(ctx(s,**st),s); assert says(scene())[0]=="Wan 2.2" and says(scene(motion="aerial"))[0]=="LTX-2" and "up" in says(scene(motion="aerial"))[1]
assert "wide shot" in says(scene(motion="aerial",shot="medium"))[1] and says(scene(motion="aerial",shot="medium"))[0]=="Wan 2.2" and "wide shot" not in says(scene(shot="medium"))[1] and "wide shot" in planner.SCENE
down="The camera hardly goes down with the models here"
assert all(down in says(scene(motion="crane down"),vidmodel=m)[1] for m in ("auto","ltx-2")) and says(scene(motion="crane down"))[0]=="Wan 2.2" and down not in says(scene(motion="crane down"),vidmodel="mine")[1] and down not in says(scene(motion="crane up"))[1]
assert says(scene(),vidmodel="mine")==["My Wan","you chose it"] and says(scene(photo=True)) is None
# a single clip goes the same way: its first picture is seen from above, the words for the video are not
import inspect, web.quick as quick
def clip(**k):
    got={}; d={n:(p.default.default if hasattr(p.default,"default") else p.default) for n,p in inspect.signature(quick.generate).parameters.items()}
    P.first_frame=lambda words,*a,**k: got.update(first=words) or "a.png"
    def film_it(words,*a,**k): got.update(said=words,model=k["model"]); raise RuntimeError("seen enough")
    P.render_one_scene=film_it; quick.start_job=lambda jid,run,**k: run({})
    try: quick.generate(**{**d,"topic":"a pier","angle":"eye level",**k})
    except RuntimeError as e: assert str(e)=="seen enough",e
    return got
quick.can_animate=lambda m: None; quick.draw.usable=lambda *a: ["m"]; c=clip(motion="crane down"); assert high in c["first"] and config.ANGLES["eye level"] not in c["first"] and high not in c["said"] and c["model"]=="auto", c
c=clip(motion="aerial"); assert c["model"]=="ltx-2" and config.ANGLES["eye level"] in c["first"] and wide in c["first"], c
c=clip(motion="aerial",shot="medium"); assert c["model"]=="auto" and wide not in c["first"], c
assert clip(motion="aerial",vidmodel="mine")["model"]=="mine" and high not in clip(motion="crane down",angle="overhead")["first"]

# a move that words alone do not bring about gets a last picture, drawn from the first; only with Automatic and when nobody said otherwise
ENDS=config.ENDS; HAVE.clear(); HAVE.update({"video","quick","references"}); film.save=lambda c: None
def lands(put=(), have=None, st=(), **k): s={**scene(**k),**dict(put)}; return film.lands(ctx(s,**dict(st)),s)
assert all(lands(motion=m)==ENDS[m] for m in ("crane down","zoom out","tilt up")) and not any(lands(motion=m) for m in ("static","orbit","truck left","dolly in"))
assert lands(motion="aerial",shot="medium")==ENDS["aerial"]  # Wan films that one
for put in ({"end_own":True,"end":"e.png"},{"vidmodel":"ltx-2"},{"photo":True},{"stage_end":[{"id":"a","pose":"stand"}]},{"reworded":{"camera":{"text":"It sinks a little","of":"x"}}}): assert not lands(put,motion="crane down"),put
assert not lands(st={"vidmodel":"mine"},motion="zoom out") and lands(motion="zoom out",ending="the door is open")
for m in ("aerial","crane up"):  # with a last picture Wan rises and keeps the place; LTX-2 where the user or the stage decides the end, or without FLUX.2 klein
    assert lands(motion=m)==ENDS[m] and by(m)=="auto" and says(scene(motion=m))[0]=="Wan 2.2" and "arrive" in says(scene(motion=m))[1] and by(m,put={"stage_end":[{"id":"a","pose":"stand"}]})=="ltx-2"
    HAVE.discard("references"); assert by(m)=="ltx-2" and not lands(motion=m); HAVE.add("references"); HAVE.discard("video"); assert by(m)=="ltx-2" and not lands(motion=m); HAVE.add("video")
s=scene(motion="crane down"); assert "arrive" in says(s)[1] and down not in says(s)[1]; HAVE.discard("references"); assert not lands(motion="crane down") and down in says(s)[1]; HAVE.add("references")
HAVE.discard("quick"); assert lands(motion="crane up")==ENDS["crane up"]; HAVE.add("quick")

drew=[]; odd=[]; looked=[]; start=config.COMFY_IN/"start.png"; start.write_bytes(b"x"); (config.OUTDIR/"a.png").write_bytes(b"x"); (config.OUTDIR/"kaya.png").write_bytes(b"x"); P.release=lambda e: None
def klein(words,refs,w,h): drew.append((words,[r.name for r in refs])); return start
P.klein=klein; film.drawn=lambda draw,w,h: draw(w,h); film.reviewer.arrived=lambda first,last,move: looked.append((first,last)) or (odd.pop(0) if odd else "")
def end(s, new=False, **st): drew.clear(); looked.clear(); return film.end_picture({},{**ctx(s,**st),"cast":[{**kaya,"image":"kaya.png"}]},s,start,new)
s={**scene(motion="crane down",cast=["cccccc"]),"image":"a.png"}; pic=end(s); assert pic.name==s["end"] and pic.is_file() and len(drew)==len(looked)==1 and ENDS["crane down"] in drew[0][0] and "Kaya is the person from image 2" in drew[0][0] and drew[0][1]==["start.png","kaya.png"] and looked[0]==(str(start),str(pic)),(s,drew)
assert end(s)==pic and not drew; s["image"]="b.png"; assert end(s)!=pic and len(drew)==1  # another first picture, another last one
odd[:]=["It is another place"]; s["image"]="c.png"; assert end(s) and len(drew)==2 and not odd
odd[:]=["x","x"]; s["image"]="d.png"; had=set(config.OUTDIR.iterdir()); assert end(s) is None and len(drew)==2 and set(config.OUTDIR.iterdir())==had  # filmed as before, and nothing is left lying about
odd[:]=["x","x"]; s.update(image="e.png",ending="the lamp is out"); assert end(s) and len(drew)==3 and ENDS["crane down"] in drew[1][0] and "the lamp is out" in drew[1][0] and ENDS["crane down"] not in drew[2][0]  # then only what the user said
s={**scene(motion="tilt up",cast=["cccccc"]),"image":"a.png"}; assert end(s,qc_check=False) and not looked and drew[0][1]==["start.png"]  # nobody is asked back into the sky
odd[:]=["x"]; assert end(s,True) and len(drew)==1 and not looked; odd.clear()  # the user asked for it and looks at it
c=ctx({**s,"takes":[{"clip":"c.mp4","image":"a.png","thumb":"a.png","ending":["",[],"old.png"]},{"clip":"d.mp4","image":"a.png","thumb":"a.png","ending":["",[],"new.png"]}],"take":1,"end":"new.png"})
film.edit(c,{"scenes":[{**c["scenes"][0],"take":0}]}); assert c["scenes"][0]["end"]=="old.png"; film.edit(c,{"scenes":[{**c["scenes"][0],"motion":"static"}]}); assert c["scenes"][0]["end"] is None  # it goes with its take and its move

# the checker: small questions, weighed here, and no answer costs nothing
import importlib, reviewer; importlib.reload(reviewer); answers={}; asked=[]; reviewer.unload=lambda: None
def man(tall, looks="grey hair, black coat"): return {"kind":"person","what":"man","looks":looks,"height":tall,"clear":tall>=30}
pier={"kind":"place","what":"pier","looks":"wood","height":100,"clear":True}; pics={"a":[man(85),pier],"tiny":[man(4),pier],"near":[man(75),pier],"heads":[man(10),man(8),pier],"empty":[pier]}
reviewer.notes=lambda p,more=False: pics.get(p); reviewer._ask=lambda content,form,pics=(),more=False,**k: asked.append(form["properties"]) or answers.get("view" if pics else "same")
def arrived(last, move, camera=None, first="a", **same): asked.clear(); answers.clear(); answers.update({"view":{"camera":camera}}|{"same":same} if camera or same else {}); return reviewer.arrived(first,last,move)
lost="The camera is not where it should arrive"; assert not any(arrived(p,m) for p in ("tiny","near","nobody answers") for m in ENDS if (p,m) not in (("tiny","crane down"),("tiny","tilt up"),("near","zoom out")))
assert set(ENDS)==set(config.SEEN_FROM)|{"zoom out"} and not arrived("near","crane down","eye level",place=True,people=True) and arrived("near","crane down","high above")==lost
assert not arrived("tiny","crane up","high above",place=True) and "people" not in asked[-1] and arrived("near","crane up","eye level")==lost  # too small to be told
assert not arrived("tiny","zoom out",place=True) and arrived("near","zoom out",place=True)==lost and not arrived("empty","zoom out",place=True)
assert arrived("heads","tilt up","looking up",place=True)=="Nobody is left of the people" and not arrived("near","tilt up","looking up",place=True,people=True) and not arrived("empty","tilt up","looking up",first="empty",place=True)
assert arrived("near","crane down","high above",place=False,people=False)==lost+". It is another place. It is somebody else"
print("ok: who films a move, where it begins and arrives, what the page says")
