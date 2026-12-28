"""Self-check for room.py: what goes with a model, what stays because another model needs it, files that a program holds. In a folder of small files, with no engine."""
import os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_animate import TMP, WAN, WHOLE  # it sets the folders of config
import contextlib, io, json
import animate, config, draw, engines, film, models, presets, room
import pipeline as P
from web import jobs, store

KIND={}  # path -> what stands in the file
models.header=lambda path: (KIND.get(Path(path).relative_to(config.MODELS).as_posix(),{"other":[1]}),{})
models.start_scan=lambda *a: None; models.has_keys=lambda: {}
def put(path, kind=None):
    f=config.MODELS/path; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(WHOLE)
    if kind: KIND[path]=kind
def paths(sid): return [f"{f[2]}/{Path(f[1]).name}" for s in config.MODEL_SETS if s["id"]==sid for f in s["files"]]
def left(): return {f.relative_to(config.MODELS).as_posix() for f in config.MODELS.rglob("*") if f.is_file()}
def ids(): return [r["id"] for r in store.models_installed()["rows"]]
def row(id): return next(r for r in store.models_installed()["rows"] if r["id"]==id)
def drop(*what): before=left(); store.models_delete([*what]); return before-left()
def refused(words, *what):
    before=left()
    try: store.models_delete([*what])
    except store.HTTPException as e: assert words in e.detail and e.status_code in (400,409),(words,e.detail)
    else: raise AssertionError(f"nobody said: {words}")
    return before-left()

if __name__=="__main__":
    video,change,follow=(set(paths(s)) for s in ("video","change","follow")); shared=video&(change|follow); assert shared and video-shared
    for f in video|change: put(f)
    assert "set:video" in ids() and "set:change" in ids() and not {*ids()}&(video|change) and "set:follow" not in ids()  # what is shared with a set that is not here does not make it one
    # a set goes without what another one needs; with the last one everything goes
    assert drop("set:video")==video-change and "set:video" not in ids()
    refused("not here any more","set:video"); assert drop("set:change")==change and not left()
    for f in video|change: put(f)
    assert drop("set:video","set:change")==video|change
    # sets that share every file: a file goes when nobody is left that needs it
    cut,solid=set(paths("cutout")),set(paths("solid")); assert cut<solid
    for f in solid: put(f)
    assert refused("still needs","set:cutout")==set() and drop("set:cutout","set:solid")==solid

    # a model the user added keeps the parts it draws with, and so do two that share them
    fam=next(k for k,f in draw.FAMILIES.items() if f.get("text")); parts=[f"{draw.PARTS[p][2]}/{Path(draw.PARTS[p][1]).name}" for p in (*draw.FAMILIES[fam]["text"],draw.FAMILIES[fam]["vae"])]
    for f in parts: put(f)
    for n in "ab": put(f"diffusion_models/own_{n}.safetensors")
    every=draw.all_models; draw.all_models=lambda: {n:{"family":fam,"whole":False,"folder":"diffusion_models","file":f"own_{n}.safetensors"} for n in "ab" if f"diffusion_models/own_{n}.safetensors" in left()}
    a,b=(f"diffusion_models/own_{n}.safetensors" for n in "ab"); put("text_encoders/unused.safetensors")
    assert set(row(a)["needs"])=={a,*parts} and row(parts[0])=={"id":parts[0],"files":{parts[0]:len(WHOLE)},"needs":[]}
    refused("still needs",parts[0]); assert drop(parts[0],a)=={a}; put(a); models.remember(a,{"name":"Mine","words":[],"images":[]})
    put("diffusion_models/z_image_turbo_bf16.safetensors"); assert "set:picture" in ids() and parts[0] not in ids() and drop("set:picture")=={"diffusion_models/z_image_turbo_bf16.safetensors"} and "set:picture" not in ids()
    assert drop("text_encoders/unused.safetensors",a)=={"text_encoders/unused.safetensors",a} and a not in models.stored("models.json")
    assert drop(b,*parts)=={b,*parts} and not left(); draw.all_models=every

    # both halves of a video model, and it needs the parts of Slate's own set
    halves=[f"diffusion_models/wan2.2_fine_{h}_noise.safetensors" for h in ("high","low")]
    for f in halves: put(f,WAN)
    for f in animate.SET["files"]:
        if f[2] not in models.MAIN: put(f"{f[2]}/{Path(f[1]).name}")
    r=row(halves[0]); assert {*r["files"]}=={*halves} and halves[1] not in ids() and (left()-{*halves})<={*r["needs"]}
    vae=next(p for p in left() if p.startswith("vae/")); refused("still needs",vae)
    assert drop(halves[0])=={*halves} and drop(vae)=={vae}

    # who names a model: by the film's settings, by a scene, by a preset; an add-on and a model of the same name are two things
    film.OUTDIR=TMP/"films"; film.OUTDIR.mkdir()
    def shot(n, scene={}, **st): (film.OUTDIR/f"{n*12}.job.json").write_text(json.dumps({"fid":n*12,"title":"Film "+n,"settings":{**film.DEFAULTS,**st},"scenes":[{**film.new_scene(),**scene}]}))
    shot("a",lora="sub/ink"); shot("b",{"imgmodel":"ink"}); shot("c",vidmodel=animate.QUICK); shot("d")
    presets.write([{"id":"1","name":"Inky","voice":"","style":"","settings":{"lora":"sub/ink"}},{"id":"2","name":"Plain","voice":"","style":"","settings":{}}])
    by=lambda *p: (lambda r: (sorted(r["films"]),r["presets"]))(store.models_named([*p]))
    assert by("loras/sub/ink.safetensors")==(["Film a"],["Inky"]) and by("diffusion_models/ink.safetensors","vae/x.safetensors")==(["Film b"],[]) and by("loras/ink.safetensors")==([],[])
    assert by(*paths("quick"))==(["Film c"],[]) and by()==([],[])
    for f in halves: put(f,WAN)
    shot("d",vidmodel=next(iter(animate.all_models()))); assert by(halves[1])==(["Film d"],[]); drop(halves[0])

    # every press is one line in the log and one entry for the page
    def told(fn):
        out=io.StringIO()
        with contextlib.redirect_stdout(out): fn()
        return [l for l in out.getvalue().splitlines() if "Delete was pressed" in l]
    put("loras/m.safetensors"); put("loras/n.safetensors"); models.remember("loras/m.safetensors",{"name":"Mine","url":"https://x.org/m","words":[],"images":[]})
    line,=told(lambda: store.models_delete(["loras/m.safetensors","loras/n.safetensors"],"models")); assert "page “models”. 2 of 2 files" in line and "loras/m.safetensors (" in line and "loras/n.safetensors (" in line,line
    last=store.models_installed()["deleted"][0]; assert {f["path"]:(f["name"],f["url"],f["size"]) for f in last["files"]}=={"loras/m.safetensors":("Mine","https://x.org/m",len(WHOLE)),"loras/n.safetensors":("","",len(WHOLE))} and last["at"]
    n=len(room.deleted()); assert not told(lambda: refused("not here any more","loras/none.safetensors")) and len(room.deleted())==n
    for i in range(22): put("loras/n.safetensors"); drop("loras/n.safetensors")
    assert len(room.deleted())==20

    # nothing outside of the list, and nothing while it is used
    put("loras/x.safetensors"); (TMP/"keep.txt").write_text("k")
    for bad in ("../keep.txt","loras/none.safetensors",""): refused("not here any more",bad); refused("not here any more","loras/x.safetensors",bad)
    refused("not here any more"); was=models.busy; models.busy=lambda: True; refused("A render is running","loras/x.safetensors"); models.busy=was
    with jobs.GPU: refused("being made","loras/x.safetensors")
    models.DOWNLOADS["d"]={"id":"d","status":"running","file":"x.safetensors"}; refused("still being downloaded","loras/x.safetensors")
    models.DOWNLOADS["d"]["status"]="done"

    # a file that an engine has open: its memory first, then the engine itself, which starts again when it was wanted
    unlink=Path.unlink; free=[]; said=[]; e=engines.ALL["comfy"]; keep=(P.release,e.stop,e.wake,e.want)
    def held(self, missing_ok=False):
        if self.name.startswith("x") and not free: raise PermissionError("open")
        unlink(self,missing_ok)
    Path.unlink=held; P.release=lambda what: said.append(what); e.stop=lambda: said.append("stop"); e.wake=lambda: said.append("wake"); e.want=True
    try:
        put("loras/y.safetensors"); line,=told(lambda: refused("x.safetensors is open in another program","loras/x.safetensors","loras/y.safetensors")); assert "loras/x.safetensors" in left() and "loras/y.safetensors" not in left() and said==["comfy","voice","stop","wake"],(left(),said)
        assert "1 of 2 files" in line and "Not deleted: loras/x.safetensors (" in line and [f["path"] for f in room.deleted()[0]["files"]]==["loras/y.safetensors"],line
        def broke(what): raise RuntimeError("no answer")
        put("loras/y.safetensors"); P.release=broke
        def half():  # an engine that does not answer ends the press half way
            with contextlib.suppress(RuntimeError,store.HTTPException): store.models_delete(["loras/x.safetensors","loras/y.safetensors"])
        line,=told(half); assert "1 of 2 files" in line and "loras/x.safetensors" in left() and "loras/y.safetensors" not in left(),line
        P.release=lambda what: said.append(what)
        assert "d" in models.DOWNLOADS; said.clear(); e.stop=lambda: (said.append("stop"),free.append(1)); e.want=False
        assert drop("loras/x.safetensors")=={"loras/x.safetensors"} and said==["comfy","voice","stop"] and "d" not in models.DOWNLOADS
        free.clear(); P.release=lambda what: (said.append(what),free.append(1)); said.clear(); put("loras/x.safetensors"); drop("loras/x.safetensors"); assert said==["comfy"]
    finally: Path.unlink=unlink; P.release,e.stop,e.wake,e.want=keep
    # a damaged file of the user's goes too, and needs nothing
    put("loras/z.safetensors"); (config.MODELS/"loras/z.safetensors").write_bytes(WHOLE+b"\0"); assert row("loras/z.safetensors")["needs"]==[] and drop("loras/z.safetensors") and models.installed()["hardware"]["disk"]>0
    print("ok: sets, shared files, parts, halves, refusals, held files")
