"""Self-check for "Automatic: …": the name on the page is the model that then draws, animates or speaks. Every case asks the page's side first and then lets film.py work, with engines that only say who was called. No engine needed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.COMFY_IN=TMP/"in"; config.OUTDIR.mkdir(); config.COMFY_IN.mkdir()
import animate, draw, film, planner, pipeline as P, web.quick as quick
from fastapi import HTTPException

HAVE={"picture","references","video","quick","lips","speech"}; film.models.has=lambda sid: sid in HAVE
MODELS={"z_image_turbo_bf16":"zit","sdxl":"sdxl","qwen":"qwen"}; TITLES={"z_image_turbo_bf16":"Z-Image Turbo","sdxl":"Old one","qwen":"Qwen"}; LORAS={"ink":"sdxl","odd":"nobody"}
draw.usable=lambda lora="": [n for n,f in MODELS.items() if not lora or f==LORAS[lora]]; draw.titles=lambda: TITLES; best=draw.best; draw.best=lambda names: [n for n in names if n.startswith("z_image")] or [n for n in names if n!="sdxl"] or list(names)
animate.usable=lambda: ["ltx-2"]*("quick" in HAVE); animate.titles=lambda: {"ltx-2":"LTX-2"}

class Seen(Exception): pass
CALLED=[]
def png(name="x"): f=config.COMFY_IN/f"{name}.png"; f.write_bytes(b"x"); return f
P.release=lambda *a: None; P.check_stop=lambda: None; film._retry=lambda f: f(); film.save=lambda ctx: None; film.to_english=lambda *a: None; film.faces.ready=lambda: False
P.klein=lambda words,refs,w,h,*a: CALLED.append("FLUX.2 klein") or png("k")
P.first_frame=lambda words,model,*a: CALLED.append(TITLES[model]) or png("f").name
def stop(name): CALLED.append(name); raise Seen
P.talk=lambda *a,**k: stop("LTX-2"); P.follow=lambda *a,**k: stop("SCAIL-2")
P.render_one_scene=lambda *a,**k: stop("LTX-2" if a[10]==animate.QUICK else animate.auto())
film.narrations=lambda j,ctx,scenes: [("a.wav",1) for _ in scenes]; film.stills=lambda *a,**k: None; film.landing=lambda *a: None; P.to_input=lambda *a: "a.png"

ADA={**film.new_member(kind="person",name="Ada",look="a woman in a coat"),"id":"aaaaaa","image":"ada.png"}; (config.OUTDIR/"ada.png").write_bytes(b"x")
def scene(sid="bbbbbb", **k): own={x:k.pop(x) for x in ("imgmodel","vidmodel") if x in k}; return {**film.new_scene(sid),**planner.normalize_scene({"visual":"Ada on a pier",**k}),"image":"ada.png",**own}
def ctx(*scenes, cast=(), **st): return {"fid":"0"*12,"title":"","synopsis":"a pier","style":"ink","cast":list(cast),"tunes":[],"mode":"film","settings":{**film.DEFAULTS,**st},"scenes":list(scenes)}
def says(c, i=0): film_,each=film.automatic(c); return film_,each[i]
def used(c, i=0):
    """Who really draws and animates scene i."""
    CALLED.clear(); film.draw({},c,c["scenes"][i]); [drew]=CALLED; CALLED.clear()
    try: film.new_take({},c,i)
    except Seen: pass
    return drew,CALLED[0]
def right(c, drew, moved, i=0):
    """The page, asked before anything is made, and the engines say the same."""
    f,s=says(c,i); told=s["imgmodel"]["name"],s["vidmodel"]["name"]; assert told==(drew,moved)==used(c,i),(told,used(c,i)); assert says(c,i)[1]==s; return f,s

# nobody comes back; a cast; a cast that need not stay the same; a style add-on; somebody who speaks; the camera goes up
f,s=right(ctx(scene()),"Z-Image Turbo","Wan 2.2"); assert s["imgmodel"]["why"]=="words" and f["imgmodel"]=={**s["imgmodel"],"others":[]}
f,s=right(ctx(scene(cast=["aaaaaa"]),cast=[ADA]),"FLUX.2 klein","Wan 2.2"); assert s["imgmodel"]["why"]=="cast"==f["imgmodel"]["why"]
right(ctx(scene(cast=["aaaaaa"]),cast=[ADA],consistent=False),"Z-Image Turbo","Wan 2.2")
f,s=right(ctx(scene(cast=["aaaaaa"]),cast=[ADA],lora="ink"),"Old one","Wan 2.2"); assert s["imgmodel"]["why"]=="addon"
right(ctx(scene(cast=["aaaaaa"],speaker="aaaaaa",narration="Hello there.",lips=True),cast=[ADA]),"FLUX.2 klein","LTX-2")
right(ctx(scene(motion="aerial",shot="wide")),"Z-Image Turbo","Wan 2.2")  # it gets a last picture
HAVE.discard("references"); right(ctx(scene(motion="aerial",shot="wide")),"Z-Image Turbo","LTX-2"); HAVE.add("references")

# scenes that differ are counted; one with a model of its own is not in the film's answer, and says what Automatic would be
talk=lambda sid: scene(sid,cast=["aaaaaa"],speaker="aaaaaa",narration="Hello.",lips=True)
c=ctx(scene("b1b1b1"),scene("b2b2b2"),scene("b3b3b3"),talk("b4b4b4"),talk("b5b5b5"),cast=[ADA]); f,_=says(c); assert (f["vidmodel"]["name"],f["vidmodel"]["others"])==("Wan 2.2",[["LTX-2",2]]) and f["imgmodel"]["others"]==[]
c["scenes"][3]["vidmodel"]=c["scenes"][4]["vidmodel"]="ltx-2"; f,s=says(c,3); assert f["vidmodel"]["others"]==[] and s["vidmodel"]["name"]=="LTX-2"
c=ctx(scene(vidmodel="ltx-2",imgmodel="sdxl"),imgmodel="sdxl",vidmodel="ltx-2"); f,s=says(c); assert [x[k]["name"] for x in (f,s) for k in ("imgmodel","vidmodel")]==["Z-Image Turbo","Wan 2.2"]*2 and used(c)==("Old one","LTX-2")
right(ctx(scene("b1b1b1"),scene(imgmodel="auto",vidmodel="auto"),imgmodel="sdxl",vidmodel="ltx-2"),"Z-Image Turbo","Wan 2.2",1)
# where nothing is drawn or animated there is nothing to say, and a film without scenes still has an answer
assert says(ctx({**scene(),"own":True,"photo":True}))[1]=={"imgmodel":None,"vidmodel":None} and says(ctx(scene("b1b1b1"),{**scene(),"continues":True}),1)[1]["imgmodel"] is None
f,_=film.automatic(ctx(cast=[ADA])); assert (f["imgmodel"]["name"],f["vidmodel"]["name"])==("FLUX.2 klein","Wan 2.2")

# several that are equally good: the writer chooses when it draws, then it stays
MODELS.pop("z_image_turbo_bf16"); MODELS["flux"]="flux"; TITLES["flux"]="Flux"; asked=[]; planner.pick_model=lambda hint,fits: asked.append(fits) or "flux"
c=ctx(scene()); assert says(c)[1]["imgmodel"]=={"name":"","why":"later","lacks":""} and used(c)[0]=="Flux" and says(c)[1]["imgmodel"]["name"]=="Flux" and says(c)[1]["imgmodel"]["why"]=="look"
used(c); assert len(asked)==1

# what is missing is said, and what works instead
HAVE.discard("references"); x=says(ctx(scene(cast=["aaaaaa"]),cast=[ADA]))[1]["imgmodel"]; assert x["name"]!="FLUX.2 klein" and x["lacks"]=="FLUX.2 klein"
x=says(ctx(scene(),lora="odd"))[1]["imgmodel"]; assert x=={"name":"","why":"addon","lacks":""}
kept=dict(MODELS); MODELS.clear(); HAVE.difference_update({"video","quick"}); _,s=says(ctx(scene())); assert (s["imgmodel"]["name"],s["imgmodel"]["lacks"],s["vidmodel"]["name"],s["vidmodel"]["lacks"])==("","Z-Image Turbo","","Wan 2.2 image to video")
MODELS|=kept; HAVE|={"references","video","quick"}

# who reads the narrator: the engine that g_voice then asks
def engine(text, how="", steady=False, words="x"):
    got=[]; real=P._say; P._say=lambda said,n,like,seed,out,me="voice",*a: got.append(me) or stop(me)
    try: P.g_voice(text,like=config.OUTDIR/"ada.png",how=how,lang="en",steady=steady,words=words)
    except Seen: return film.models.titled({"voice":"speech"}.get(got[0],got[0]))
    finally: P._say=real
for have,how,reader,name in (((),"","","VoxCPM2"),(("natural",),"","","FireRedTTS3"),(("natural","steady"),"","steady","ZONOS3-Mini"),(("natural","acting"),"ill","","Drama 3"),(("natural","acting"),"gently","","VoxCPM2")):
    HAVE.difference_update({"natural","steady","acting"}); HAVE.update(have); f,_=says(ctx(scene(narration="It was a quiet morning.",how=how),reader=reader)); even=reader=="steady"
    assert f["voice"]["name"]==name==engine("It was a quiet morning.",how,even,"" if even else "x"),(f["voice"],name,engine("It was a quiet morning.",how,even,"" if even else "x"))

# the voice room, and the voice of a clip: the engine that the job asks, with a voice from the library and without one
def spoken(kind, words, voice="", how=""): return quick.automatic(quick.Clip(kind=kind,voicetext=words,voice=voice,how=how))["voice"]
def speaker(words, voice="", how=""):
    CALLED.clear(); real=P._say; P._say=lambda said,n,like,seed,out,me="voice",*a: out.name.endswith("_design.wav") or stop(me)
    try: quick.run_job({},"0"*12,dict(kind="voice",topic=words,src=None,refs=[],imgmodel="auto",vidmodel="auto",lora="",lips=False,voicetext="",speech=quick.speech(voice,"",1,"",0,how)))
    except Seen: return film.models.titled({"voice":"speech"}.get(CALLED[0],CALLED[0]))
    finally: P._say=real
ours=quick.library.speaks; quick.library.speaks=lambda v: {"like":config.OUTDIR/"ada.png",**({"words":"I said this."} if v=="lib:said" else {})} if v else {}
CALM="It was a quiet morning."
for have,words,voice,how,name in (((),CALM,"","","VoxCPM2"),(("steady",),CALM,"","","ZONOS3-Mini"),(("natural","steady"),CALM,"","","FireRedTTS3"),(("natural","steady"),CALM,"lib:a","","ZONOS3-Mini"),(("natural","steady"),CALM,"lib:said","","FireRedTTS3"),
    (("steady","acting"),CALM,"lib:a","gently","Drama 3"),(("steady",),CALM,"","gently","VoxCPM2"),(("steady",),"Oda 12","","","VoxCPM2"),(("natural","steady"),"Kapı açıldı.","","","FireRedTTS3")):
    HAVE.difference_update({"natural","steady","acting"}); HAVE.update(have)
    for kind in ("voice","video"): told=spoken(kind,words,voice,how); assert told=={"name":name,"why":"","lacks":""} and speaker(words,voice,how)==name,(have,words,voice,how,told,speaker(words,voice,how))
assert spoken("voice"," ") is None and spoken("image","Hi") is None
HAVE.discard("speech"); assert spoken("voice",CALM)["lacks"]=="VoxCPM2" and not spoken("voice",CALM,"lib:a")["lacks"]; HAVE.add("speech"); quick.library.speaks=ours

# a single clip: what the form shows and what the job then does
def clip(**k): c=quick.automatic(quick.Clip(**k)); return tuple(x and x["name"] or x and "lacks "+x["lacks"] for x in (c["imgmodel"],c["vidmodel"]))
planner.pick_model=lambda hint,fits: draw.best(fits)[0]; MODELS.clear(); MODELS.update({"z_image_turbo_bf16":"zit","sdxl":"sdxl"}); quick.film.rig.ready=lambda *a: None; P.probe=lambda f: ("image",False); P.own_photo=lambda f,to: f
P.g_voice=lambda *a,**k: png("v"); P.ff_dur=lambda f: 1; P.picture=lambda words,model,*a,**k: stop(TITLES[model]); P.render_one_scene=lambda *a,**k: stop("LTX-2" if k["model"]==animate.QUICK else animate.auto())
def job(kind="video", start=False, refs=(), lips=False, voicetext="", motion="static", shot="", lora=""):
    CALLED.clear(); src=png("s") if start else None; p=dict(kind=kind,topic="x",src=src,refs=list(refs),imgmodel="auto",vidmodel="auto",lora=lora,lips=lips,voicetext=voicetext,motion=motion,roomy=quick.roomy(shot,src),w=64,h=64,fps=24,seconds=1,scene="x",first="x",change=.5,cutout=False,speech={},restyle="",asked={},take=0,name="")
    try: quick.run_job({},"0"*12,p)
    except (Seen,OSError): pass
    return list(CALLED)
for k in ({},{"motion":"aerial"},{"motion":"aerial","shot":"medium"},{"start":True},{"start":True,"motion":"aerial"},{"start":True,"lips":True,"voicetext":"Hi"},{"lora":"ink"},{"kind":"image"},{"kind":"image","lora":"ink"},{"kind":"image","refs":[png("r")]}):
    said=clip(**{**k,"start":"image" if k.get("start") else "","refs":bool(k.get("refs"))}); assert [x for x in said if x]==job(**k),(k,said,job(**k))
assert clip(start="video")==(None,None); HAVE.discard("lips"); assert clip(start="image",lips=True,voicetext="Hi")==(None,"lacks LTX-2")
print("ok: the name on Automatic is the model that works")
