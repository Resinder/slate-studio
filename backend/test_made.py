"""What made each result: read from the graphs that run, kept with every file of a film, and told in one list. Run: python test_made.py"""
import io, json, threading, time, zipfile
import test_film as t  # its engines and its own folders
import film, filmfile, made, models, pipeline as P, planner
from config import OUTDIR

def graphs():
    models.store("models.json",{"loras/ink.safetensors":{"name":"Ink","by":"somebody","ads":False,"licence":"","url":"https://civitai.com/models/1"},"checkpoints/my/anime.safetensors":{"name":"Anime","by":"Ada","ads":None,"licence":"","url":""}})
    run=lambda out,**inputs: made.graph({str(n):{"inputs":{k.rstrip("_"):v}} for n,(k,v) in enumerate(inputs.items())},out)
    with made.noting() as by: run("a/slate_1_.png",ckpt_name="my\\anime.safetensors",lora_name="sub/ink.safetensors",vae_name="ae.safetensors",seed=5,text="a secret wish")
    [e]=made.got(by); assert (e["job"],e["name"],e["file"],e["by"],e["seed"])==("pictures","Anime","anime.safetensors","Ada",5),e
    assert e["addons"][0]["file"]=="ink.safetensors" and "secret" not in json.dumps(e) and "\\" not in json.dumps(e),e
    # both halves of a model and its own add-ons are one; of sets that share a file, the one with the most of the graph
    wan=[p.split("/")[-1] for _,p,folder,_ in next(s for s in models.MODEL_SETS if s["id"]=="video")["files"]]
    with made.noting() as by: run("a/clip.mp4",**{"unet_name"+"_"*n:f for n,f in enumerate(wan)},noise_seed=9)
    assert [(e["name"],e["job"],e["addons"],e["seed"]) for e in made.got(by)]==[("Wan 2.2 image to video","video",[],9)],by
    with made.noting() as by: run("a/clip.mp4",ckpt_name="ltx-2-19b-dev-fp8.safetensors",lora_name="ltx-2-19b-lora-camera-control-static.safetensors")
    assert [e["name"] for e in made.got(by)]==["LTX-2"],by
    # of several tries, the seed of the one that was kept; one list inside another; another thread has its own
    with made.noting() as outer, made.noting() as by:
        for n in (1,2): run(f"a/song_{n}_.flac",ckpt_name="ace_step_1.5_turbo_aio.safetensors",seed=n)
        threading.Thread(target=lambda: made.note("speech")).start()
    [e]=made.got(by,"b/song_1__cut.flac"); assert (e["job"],e["seed"])==("music",1) and made.got(by)[0]["seed"]==2 and len(outer)==2,e
    # what stands in the way of paid work
    e=made.named("picture"); assert [made.warns(x) for x in (e,made.named("acting"),{**e,"addons":[{"ads":False}]},{**e,"ads":None,"licence":""},{**e,"licence":"FLUX non-commercial"},made.own("video"))]==["","limit","no","unknown","limit",""]
    assert all(made.named(s["id"])["licence"] and s.get("ads") is not None for s in models.MODEL_SETS)
    models.store("models.json",{})

def listed(v): return t.api("GET",f"/film/{v['fid']}/made")["items"]
def short(items): return [(e["job"],"own" if e.get("own") else "lost" if e.get("lost") else e["name"],e["scenes"]) for e in items]
def mixed():
    """The user's own clip, a drawn scene and two voices."""
    v=t.api("POST","/film",{"synopsis":"A secret robot"}); f="/film/"+v["fid"]
    v=t.send(f+"/upload",t.media("own.mp4","-f","lavfi","-i","testsrc=s=64x64:d=2:r=24"),use="picture",at="0")
    v=t.edit(v,scenes=[v["scenes"][0],{**v["scenes"][1],"narration":"Hello there."},{**v["scenes"][3],"continues":False,"narration":"Another one."}],settings={"music":True,"sfx":False,"fmt":"Custom","cw":64,"ch":64}); say=P.g_voice
    def acted(text,*a,**k):  # the second line is acted by another engine
        note=made.note; made.note=(lambda sid,*x,**y: note("acting",3)) if text=="Another one." else note
        try: return say(text,*a,**k)
        finally: made.note=note
    P.g_voice=acted
    try: v=t.run(v)
    finally: P.g_voice=say
    want=[("writer",planner.LLM_MODEL,[]),("pictures","Z-Image Turbo",[2,3]),("video","own",[1]),("video","Wan 2.2 image to video",[2,3]),("voice","VoxCPM2",[2]),("voice","Drama 3",[3]),("music","ACE-Step 1.5",[])]
    got=listed(v); assert sorted(short(got))==sorted(want),short(got); assert "secret" not in json.dumps(got) and str(OUTDIR) not in json.dumps(got) and "Hello" not in json.dumps(got)
    drama=next(e for e in got if e.get("name")=="Drama 3"); assert drama["warn"]=="limit" and drama["credit"]=="Built with Fish Audio",drama
    assert "credits" not in v and "credited" not in v
    # the list is that of the finished file: what is changed afterwards is not in it until the film is mixed again
    v=t.edit(v,settings={"music":False}); assert short(listed(v))==short(got); v=t.run(v); assert "music" not in [e["job"] for e in listed(v)]
    # a copy, a copied scene and a .slate file know it too; from a file only what is known comes in
    c=t.api("POST",f+"/copy",{}); assert short(listed(c))==short(listed(v))
    ctx=film.load(v["fid"]); s=film.twin(ctx["scenes"][1],"abcdef",ctx); assert film.credit(ctx,s["narr"]["wav"])[0]["name"]=="VoxCPM2"
    data=b"".join(filmfile.pack(ctx)); z=zipfile.ZipFile(io.BytesIO(data)); d=json.loads(z.read("film.json")); assert "credits" not in d["film"] and d["credits"]
    new=filmfile.unpack(io.BytesIO(data)); assert short(made.told(film.made_with(new)))==short(listed(v))
    d["credited"][1].update(url="javascript:alert(1)",file="C:\\Users\\me\\x.gguf",more="?"); out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as y:
        for i in z.infolist(): y.writestr(i.filename,json.dumps(d) if i.filename=="film.json" else z.read(i))
    e=filmfile.unpack(io.BytesIO(out.getvalue()))["credited"][1]; assert e["url"]=="" and e["file"]=="x.gguf" and "more" not in e,e
    # a film from before: nothing is guessed, and the user's own is still known
    for k in ("credits","credited"): ctx.pop(k)
    x=ctx["scenes"][0]; own=x["takes"][x["take"]]; assert film.taken_by(ctx,x,own)==[made.own("video")] and film.taken_by(ctx,x,{**own,"changed":"in snow"})==[made.lost("video")]  # changed by a model, then fitted again
    film.save(ctx); assert sorted(short(listed(v)))==[("pictures","lost",[2,3]),("video","lost",[2,3]),("video","own",[1]),("voice","lost",[2,3]),("writer","lost",[])],short(listed(v))

def results():
    P.picture=lambda prompt,model,w,h,*a,**k: t.config.COMFY_IN/P.first_frame(prompt,model,w,h,"picture")
    j=t.send("/generate",None,kind="image",topic="a secret fox",imgmodel="m"); x=done(j); got=t.api("GET",f"/item/{x}/made")["items"]; assert [(e["name"],e["seed"]) for e in got]==[("Z-Image Turbo",7)] and "secret" not in json.dumps(got),got
    # taken into a film, it is not the user's own
    v=t.api("POST","/film",{"blank":True}); v=t.send(f"/film/{v['fid']}/upload",(OUTDIR/f"{x}.png").read_bytes(),use="picture"); ctx=film.load(v["fid"]); assert film.drawn_by(ctx,ctx["scenes"][0],ctx["scenes"][0]["image"])[0]["name"]=="Z-Image Turbo"
    v=t.send(f"/film/{v['fid']}/upload",t.media("mine.png","-f","lavfi","-i","testsrc=s=64x64:d=1","-frames:v","1"),use="picture",at="1"); ctx=film.load(v["fid"]); assert film.drawn_by(ctx,ctx["scenes"][1],ctx["scenes"][1]["image"])==[made.own("pictures")]
    assert short(listed(v))==[("writer","own",[])]
    n=OUTDIR/f"{x}.json"; d=json.loads(n.read_text()); d.pop("credits"); n.write_text(json.dumps(d)); assert t.api("GET",f"/item/{x}/made")=={"items":None}
    t.api("GET","/item/000000000000/made",fail=404)
def done(j):
    for _ in range(600):
        s=t.api("GET","/status/"+j["job_id"])
        if s["status"]!="running": assert s["status"]=="done",s; return j["job_id"]
        time.sleep(.05)

if __name__=="__main__":
    graphs()
    t.fake_engines(); t.stills.MP=0; threading.Thread(target=lambda: t.uvicorn.run(t.server.app,host="127.0.0.1",port=t.PORT,log_level="error"),daemon=True).start(); time.sleep(2)
    mixed(); results()
    print("ok: what made it")
