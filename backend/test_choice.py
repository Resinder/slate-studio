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
    seen=[]; run,P.comfy_run=P.comfy_run,lambda g,*a,**k: seen.append(g) or t.TMP/"x.flac"; ff,P.ff=P.ff,lambda *a: None; pause,P.pause=P.pause,lambda f: 0; to,P.to_input=P.to_input,lambda f,tag: "in.wav"
    try: P.g_music("calm piano",5,**how)
    finally: P.comfy_run,P.ff,P.pause,P.to_input=run,ff,pause,to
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
    # nobody is told to get one that stands in: "Download what is missing" and the first film leave it out
    for card,why in (({"vram":16*models.GB},"already"),({"vram":7*models.GB,"shared":True},"larger card")):  # also on a small Mac, where all memory is one
        models.hardware=lambda: {"gpu":"card","ram":32*models.GB,**card}
        for x in api("GET","/models/installed")["sets"]:
            if x["instead"]: assert not x["advised"] and not x["needed"] and not x["first"] and (why in x["why"] or x["id"]!="music_xl"),x
    # the comparing tool makes each with both, from one seed
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools")); import compare_sets as c
    ran=[]; out=t.TMP/"x.flac"; out.write_bytes(b"x"); c.P.g_music=lambda seconds,seed,**k: ran.append((choice.used("music"),seed)) or out
    c.main("music",t.TMP/"compared",3); assert {*ran}=={("music",3),("music_xl",3)} and len([*(t.TMP/"compared").iterdir()])==2*len(c.MUSIC); choice.SAID=None
    print("ok: who does the work, the switch, the credits, the comparison")
