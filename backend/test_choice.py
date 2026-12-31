"""Self-check for choice.py: a set that stands in works only for who has it and switched it on, and the graph, the credits and the page say so. No engine needed."""
import sys, threading, time
from pathlib import Path
import test_film as t  # its engines and its own folders
import choice, config, made, models, pipeline as P

have=set(); models.has=lambda sid: sid in have; api=t.api
def refused(id, on):
    api("POST","/models/instead",{"id":id,"on":on},fail=400)
    try: choice.switched(id,on)
    except models.Problem as e: return str(e)
def composed(**how):
    """The graph of a piece of music, and who the credits name."""
    seen=[]; run,P.comfy_run=P.comfy_run,lambda g,*a,**k: seen.append(g) or t.TMP/"x.flac"; ff,P.ff=P.ff,lambda *a: None; closed,P.closed=P.closed,lambda f,*a: (f,0); pause,P.pause=P.pause,lambda f: 0; to,P.to_input=P.to_input,lambda f,tag: "in.wav"
    try: P.g_music("calm piano",5,**how)
    finally: P.comfy_run,P.ff,P.pause,P.to_input,P.closed=run,ff,pause,to,closed
    g=seen[-1]
    with made.noting() as by: made.graph(g,"a/x.flac")
    return g,[e["name"] for e in made.got(by)]

if __name__=="__main__":
    threading.Thread(target=lambda: t.uvicorn.run(t.server.app,host="127.0.0.1",port=t.PORT,log_level="error"),daemon=True).start(); time.sleep(2)
    with_xl=lambda: composed(seed=5)
    # everybody gets the first one, also who has downloaded the other
    have|={"music","music_xl"}; assert choice.used("music")=="music" and P.composer()=="ACE-Step 1.5"
    g,who=with_xl(); assert g["ms"]["inputs"]["model"]==["ck",0] and "xl" not in g and g["ks"]["inputs"]["seed"]==5 and who==["ACE-Step 1.5"],(g,who)
    # switched on: only the model changes; what reads the words and the VAE stay
    s={x["id"]:x for x in api("POST","/models/instead",{"id":"music_xl","on":True})["sets"]}; assert s["music_xl"]["chosen"] and not s["music"]["chosen"] and models.stored("settings.json")["instead"]==["music_xl"]
    g,who=with_xl(); assert g["ms"]["inputs"]["model"]==["xl",0] and g["te"]["inputs"]["clip"]==["ck",1] and g["da"]["inputs"]["vae"]==["ck",2] and who==["ACE-Step 1.5 XL"]==[P.composer()],(g,who)
    assert composed(song="a.wav")[0]["ms"]["inputs"]["model"]==["xl",0]
    # its file is gone: the first one works again, and comes back into its own when the file does
    have.discard("music_xl"); assert choice.used("music")=="music" and with_xl()[1]==["ACE-Step 1.5"]; assert "not here yet" in refused("music_xl",True); have.add("music_xl"); assert choice.used("music")=="music_xl"
    api("POST","/models/instead",{"id":"music_xl","on":False}); assert choice.used("music")=="music" and not config.SETTINGS["instead"] and "nothing to choose" in refused("music",True) and "nothing to choose" in refused("gone",True)
    # the switch for one start is stronger than the settings, both ways
    choice.SAID="music_xl"; assert choice.used("music")=="music_xl" and "SLATE_INSTEAD" in refused("music_xl",True); config.SETTINGS["instead"]=["music_xl"]; choice.SAID="0"; assert choice.used("music")=="music"; choice.SAID=None; config.SETTINGS["instead"]=[]
    # ACE Music V1 Flash has a graph of its own. It takes the place of the other that stands in, and what the user set stands in its plan
    have.add("music_flash"); P.engines.ready=lambda *a: None; asked=[]; P.jget=lambda url,*a: asked.append(url) or {"TextEncodeAceMusicFlash":{}}
    api("POST","/models/instead",{"id":"music_xl","on":True}); api("POST","/models/instead",{"id":"music_flash","on":True}); assert config.SETTINGS["instead"]==["music_flash"] and choice.used("music")=="music_flash"
    g,who=composed(seed=5,tempo=90,key="Bb minor",beat="6",course="[Intro]"); te=g["te"]["inputs"]; plan=te["plan_mode.plan"].split("\n")
    assert who==["ACE Music V1 Flash"]==[P.composer()] and asked[0].endswith("/object_info/TextEncodeAceMusicFlash") and te["caption"]=="calm piano. Instrumental." and te["lyrics"]=="" and te["duration"]==15,(who,te)
    assert plan==["bpm: 90",'caption: "calm piano. Instrumental."',"duration: 15","keyscale: B♭ minor",'language: "unknown"',"timesignature: 6/8"] and g["la"]["inputs"]["seconds"]==["te",1] and g["te"]["inputs"]["seed"]==g["ks"]["inputs"]["seed"]==5,plan
    te=composed(lyrics="la "*1300,language="no",ends="end")[0]["te"]["inputs"]; assert te["duration"]==9 and 'language: "no"' in te["plan_mode.plan"] and "Instrumental" not in te["caption"] and len(te["caption"]+te["lyrics"])<=4096
    with made.noting() as by: made.graph(g,"a/x.flac")
    e=made.got(by)[0]; assert e["url"]=="https://acemusic.ai" and "acemusic.ai" in e["credit"] and made.told([e])[0]["warn"]=="limit",e
    g,who=composed(song="a.wav"); assert g["ck"]["inputs"]["ckpt_name"].startswith("ace_step_1.5") and who==["ACE-Step 1.5"],who  # a song of the user's is changed by the usual one
    P.jget=lambda *a: {}
    try: composed(); assert 0
    except RuntimeError as e: assert "needs ComfyUI 0.49" in str(e)
    api("POST","/models/instead",{"id":"music_flash","on":False}); assert not config.SETTINGS["instead"]; have.discard("music_flash")
    # Wan: only the two speed-ups change, high stays with high; it needs Slate's Wan, and a model with the speed-up built in gets none
    def filmed():
        seen=[]; P.animate.pick=lambda model: None; real,P.filmed=P.filmed,lambda g,*a: seen.append(g); P.release=lambda *a: None; P.comfy_i2v("a.png","p",33,64,64,24,seed=5); P.filmed=real; g=seen[0]
        with made.noting() as by: made.graph(g,"a/x.mp4")
        return [(g[k]["inputs"]["lora_name"],g[k]["inputs"]["model"]) for k in ("lhi","llo")],[(e["name"],e["addons"]) for e in made.got(by)],{k:n for k,n in g.items() if k not in ("lhi","llo")}
    have|={"video","video_1022"}; loras,who,rest=filmed(); assert loras==[("wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",["mhi",0]),("wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",["mlo",0])] and who==[("Wan 2.2 image to video",[])],(loras,who)
    choice.SAID="music_xl,video_1022"; loras,who,same=filmed(); assert [x.split("_noise")[0][-4:].strip("_") for x,_ in loras]==["high","low"] and all("1022" in x for x,_ in loras) and [m for _,m in loras]==[["mhi",0],["mlo",0]] and who==[("Wan 2.2, speed-up 1022",[])] and same==rest,(loras,who); choice.SAID=None
    # nobody is told to get one that stands in: "Download what is missing" and the first film leave it out
    for card,why in (({"vram":16*models.GB},"already"),({"vram":7*models.GB,"shared":True},"larger card")):  # also on a small Mac, where all memory is one
        models.hardware=lambda: {"gpu":"card","ram":32*models.GB,**card}
        for x in api("GET","/models/installed")["sets"]:
            if x["instead"]: assert not x["advised"] and not x["needed"] and not x["first"] and (why in x["why"] or not x["id"].startswith("music_")),x
    # the comparing tool makes each with both, from one seed
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools")); import compare_sets as c
    ran=[]; out=t.TMP/"x.flac"; out.write_bytes(b"x"); c.P.g_music=lambda seconds,seed,**k: ran.append((choice.used("music"),seed)) or out
    c.main("music",t.TMP/"compared",3); assert {*ran}=={("music",3),("music_xl",3)} and len([*(t.TMP/"compared").iterdir()])==2*len(c.MUSIC); choice.SAID=None
    ran.clear(); c.P.ff=lambda *a: ran.append("both"); c.P.picture=lambda *a,**k: out; c.P.to_input=lambda f,tag: ran.append("start") or "in.png"; c.draw.usable=lambda: ["z"]; c.P.comfy_i2v=lambda start,words,frames,w,h,fps,seed: ran.append((choice.used("video"),seed,words)) or out
    c.main("video",t.TMP/"clips",3); clips=[x for x in ran if isinstance(x,tuple)]; n=len(c.SCENES); assert ran.count("start")==ran.count("both")==n and [(s,w) for _,s,w in clips[:n]]==[(s,w) for _,s,w in clips[n:]] and [x[0] for x in clips]==["video"]*n+["video_1022"]*n; choice.SAID=None
    print("ok: who does the work, the switch, the credits, the comparison")
