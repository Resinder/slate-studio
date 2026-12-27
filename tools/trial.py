"""Try this copy of Slate Studio on the real graphics card: one short film with a narrator, a character who speaks, effects and music. In the end it says "passed", or what failed.

    python -X utf8 tools/trial.py [--slate FOLDER] [--folder FOLDER] [--workflow FILE.json] [--addon NAME]

Run it with the Python that runs Slate. The code is that of this copy; ComfyUI, the models and the speech programs are those of the Slate Studio that is installed: the one that runs, or --slate.
They are only read. The trial has a folder, data and ports of its own, and the models are links in it. It does not begin while another Slate has a job, and stops when one gets a job.
It ends what it started, and nothing else. The film stays. Exit code: 0 passed, 1 failed, 2 not tried or stopped."""
import argparse, http.client, json, os, re, runpy, shutil, socket, subprocess, sys, threading, time, urllib.error, urllib.request, uuid
from pathlib import Path
import psutil

ROOT=Path(__file__).resolve().parents[1]; MARK="slate-trial.txt"
PORT=7985; ENGINES=17890  # the first of five
LONGEST=5400  # seconds. Slate itself expects about 300 for this film on an RTX 5070 Ti, before it has measured the computer
ADA="c00001"; CAST=[{"id":ADA,"kind":"person","name":"Ada","look":"a woman of 40 with short grey hair, in a yellow raincoat"}]
SCENES=[{"id":"a00001","visual":"A small harbour at dawn, fishing boats rock gently, gulls circle over the water","narration":"The harbour wakes slowly, one boat after another.","sound":"small waves against wooden boats, gulls","seconds":4},
    {"id":"a00002","visual":"Ada stands on the quay and looks into the camera, boats behind her","narration":"I have waited all night for this boat.","speaker":ADA,"cast":[ADA],"lips":True,"sound":"wind, a ship's horn far away","seconds":4}]

class Stop(Exception): """The trial cannot begin or go on, which says nothing about the build."""

def ask(url, body=None, kind="application/json", wait=60):
    if body is not None and not isinstance(body,bytes): body=json.dumps(body).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url,body,{"Content-Type":kind}),timeout=wait) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: raise RuntimeError(f"{url.split('/',3)[-1]}: {e.code} {e.read().decode(errors='replace')[:300]}")

# ---------------- the other Slates ----------------
def listeners():
    """{port: process id} of what listens on this computer; None on macOS, which tells only about our own programs."""
    try: return {c.laddr.port:c.pid for c in psutil.net_connections("tcp") if c.status==psutil.CONN_LISTEN}
    except psutil.AccessDenied: return None
def taken(port):
    """Asked at the port itself: that works on macOS too."""
    with socket.socket() as s: s.settimeout(1); return s.connect_ex(("127.0.0.1",port))==0
def asked(): return int(p) if (p:=os.environ.get("SLATE_PORT","").strip()).isdigit() else 7860
def others():
    """The ports at which another Slate may answer."""
    if (open_:=listeners()) is None: return [p for p in {7860,asked()} if p!=PORT]  # shortcut: on macOS a Slate at a third port is not seen
    def slate(pid):
        try: return any(Path(a).name in ("server.py","pretend.py") for a in psutil.Process(pid).cmdline())
        except (psutil.Error,ValueError): return False
    return [p for p,pid in open_.items() if p!=PORT and (p in (7860,asked()) or pid and slate(pid))]
def jobs(port):
    """The jobs of the Slate at this port; None when it does not answer, () when it is another program."""
    for _ in range(2):
        try: d=ask(f"http://127.0.0.1:{port}/health",wait=10); return d.get("jobs") or () if isinstance(d,dict) and "runs" in d else ()
        except (OSError,ValueError,RuntimeError,http.client.HTTPException) as e:
            if not isinstance(getattr(e,"reason",e),TimeoutError): return ()
def alone():
    """Stop when another Slate works, or may be working."""
    for p in others():
        if (j:=jobs(p)) is None: raise Stop(f"The program at port {p} does not answer. It may be a Slate Studio at work.")
        if j: raise Stop(f"The Slate Studio at port {p} has a job.")

# ---------------- what the installed Slate has ----------------
def installed(given):
    """(folder, its settings with comfyui and models filled in) of the Slate whose engines and models are used."""
    if not given:
        for p in others():
            try: d=ask(f"http://127.0.0.1:{p}/setup",wait=30); given=d["home"]; break
            except (OSError,ValueError,KeyError,TypeError,RuntimeError,http.client.HTTPException): pass
    home=Path(given or ROOT).resolve(); note=home/"data"/"settings.json"
    try: own=json.loads(note.read_text(encoding="utf-8"))
    except FileNotFoundError: own={}
    except ValueError: raise Stop(f"{note} cannot be read.")
    import config
    app=next(filter(None,map(config.comfy_in,filter(None,(own.get("comfyui"),home,home.parent,Path(sys.executable).parent.parent,Path.home())))),None)
    if not app: raise Stop(f"No ComfyUI was found for the Slate Studio in {home}. Name the installed one with --slate.")
    models=Path(own.get("models") or app/"models")
    if not models.is_dir(): raise Stop(f"The folder with the models is not there: {models}")
    return home,{"comfyui":str(app),"models":str(models),**({"writer":own["writer"]} if own.get("writer") else {})}
def link(models, to):
    """The same folders, new ones, with links to the files: what Slate or an engine adds, moves or deletes there never reaches the real folder."""
    seen=set()
    for at,folders,files in os.walk(models,followlinks=True):
        real=os.path.realpath(at)
        if real in seen: folders.clear(); continue  # a folder that leads back to itself
        seen.add(real); new=to/os.path.relpath(at,models); new.mkdir(parents=True,exist_ok=True)
        for f in files:
            if f.endswith(".part"): continue  # a download that is not finished
            src=os.path.realpath(os.path.join(at,f))
            try: os.symlink(src,new/f)
            except OSError:  # Windows lets only some people make them
                try: os.link(src,new/f)
                except OSError as e: raise Stop(f"The models cannot be linked ({e}). Choose a --folder on the disk that holds them ({models}), or turn on Windows' Developer Mode.")
def unlink(to):
    """Only the links go. No junctions are in there: link() makes real folders."""
    shutil.rmtree(to,ignore_errors=True)
def make_home(home):
    """The trial's own folder. One that holds anything else is never touched."""
    if home.exists() and any(home.iterdir()) and not (home/MARK).is_file(): raise Stop(f"{home} is not empty and no trial made it. Choose another --folder.")
    home.mkdir(parents=True,exist_ok=True); (home/MARK).write_text("tools/trial.py works in this folder and may delete what is in models.\n",encoding="utf-8")

# ---------------- this copy as a server ----------------
def serve(theirs, parent, engines):
    """In a process of its own: this copy's server, with the trial's ports and the installed programs."""
    sys.path.insert(0,str(ROOT/"backend")); import config
    config.COMFY_PORT=engines; config.COMFY,config.VOICE,config.STEADY,config.ACTED,config.NATURAL=(f"http://127.0.0.1:{engines+n}" for n in range(5))  # before the other modules copy them
    data=Path(theirs)/"data"; config.SPEECH=data/"speech"/config.SPEECH.name; config.DUB=data/"dub"; config.NATURAL_HOME=data/"natural"
    def watch():  # whoever ends the trial by force must not leave its engines on the card
        try: psutil.Process(parent).wait()
        except psutil.Error: pass
        sys.modules["engines"].end() if "engines" in sys.modules else None; os._exit(1)
    threading.Thread(target=watch,daemon=True).start()
    sys.argv=[str(ROOT/"backend"/"server.py"),"--served"]; runpy.run_path(sys.argv[0],run_name="__main__")

class Studio:
    """The trial's own Slate, and what it costs."""
    def __init__(self, home, theirs, settings):
        self.url=f"http://127.0.0.1:{PORT}"; self.card=self.card_before=self.of=self.ram=0; self.steps={}; self.mine=False; self.looked=0; self.until=time.time()+LONGEST; self.home=home
        for p in (PORT,*range(ENGINES,ENGINES+5)):
            if taken(p): raise Stop(f"Port {p} is taken. Another trial may be running.")
        (home/"data").mkdir(exist_ok=True); (home/"data"/"settings.json").write_text(json.dumps({**settings,"models":str(home/"models")}),encoding="utf-8")
        known=theirs/"data"/"models.json"  # what is known about the models, else Slate reads them all again
        if known.is_file(): shutil.copyfile(known,home/"data"/"models.json")
        self.memory(); self.card_before=self.card
        env={k:v for k,v in os.environ.items() if k not in ("SLATE_COMFY","SLATE_VOICE","SLATE_STEADY","SLATE_ACTING","SLATE_NATURAL","SLATE_MODELS","SLATE_HOST")}|{"SLATE_HOME":str(home),"SLATE_PORT":str(PORT)}
        with (home/"server.log").open("wb") as out: self.proc=psutil.Popen([sys.executable,"-s","-X","utf8",__file__,"--serve",str(theirs),str(os.getpid()),str(ENGINES)],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT)
    def tree(self):
        try: return [self.proc,*self.proc.children(recursive=True)]
        except psutil.Error: return [self.proc]
    def memory(self):
        """The most that was in use: on the whole card, and by the trial's own programs."""
        try: used,of=map(int,subprocess.run(["nvidia-smi","--query-gpu=memory.used,memory.total","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=10).stdout.splitlines()[0].split(",")); self.card=max(self.card,used); self.of=of
        except (OSError,ValueError,IndexError,subprocess.TimeoutExpired): pass
        if hasattr(self,"proc"):
            all_=0
            for p in self.tree():
                try: m=p.memory_info(); all_+=getattr(m,"private",m.rss)
                except psutil.Error: pass
            self.ram=max(self.ram,all_)
    def tick(self):
        """Once a second while something goes on."""
        if self.proc.poll() is not None: raise RuntimeError(f"Slate ended by itself (exit code {self.proc.returncode}): {last_words(self.home/'server.log')}")
        if time.time()>self.until: raise RuntimeError(f"No end after {LONGEST//60} minutes")
        if time.time()-self.looked>4: self.looked=time.time(); self.memory(); alone()
        time.sleep(1)
    def ready(self):
        while True:
            self.tick()
            try:
                if not self.mine and Path(ask(self.url+"/setup",wait=30)["home"])!=self.home: raise Stop(f"Another trial took port {PORT} at the same moment.")
                self.mine=True; e=ask(self.url+"/health",wait=30)["engine"]
            except (OSError,ValueError,http.client.HTTPException): continue
            if e["state"] in ("failed","missing"): raise RuntimeError(f"ComfyUI: {e['error']}")
            if e["state"]=="ready": return
    def follow(self, id):
        """Wait for a job, and count the seconds of its steps."""
        t=time.time()
        while True:
            self.tick()
            try: j=ask(f"{self.url}/status/{id}",wait=30)
            except TimeoutError: continue
            now=time.time(); step=re.sub(r"[ ,:(]*\d.*$","",j.get("step") or "") or "Starting"; self.steps[step]=self.steps.get(step,0)+now-t; t=now
            if j["status"]!="running": return j
    def end(self):
        """Stop what it does and then the server, which ends its engines; and whatever of them is left."""
        all_=self.tree()
        try:
            for j in self.mine and jobs(PORT) or (): ask(f"{self.url}/cancel/{j['id']}",{"sure":True})
            for _ in range(60):
                if not self.mine or not jobs(PORT): break
                time.sleep(1)
            all_=list({*all_,*self.tree()})
            if self.mine: ask(self.url+"/quit",{})
            else: self.proc.kill()  # what answers at the port may be another trial's
        except (OSError,ValueError,KeyError,RuntimeError,http.client.HTTPException) as e: print("ending:",e)
        for p in psutil.wait_procs(all_,timeout=30)[1]:
            try: p.kill()
            except psutil.Error: pass
        psutil.wait_procs(all_,timeout=10)

def build():
    try: return subprocess.run(["git","-C",ROOT,"log","-1","--format=%h %s"],capture_output=True,text=True,encoding="utf-8").stdout.strip() or "unknown"
    except OSError: return "unknown"  # no git here: that must not cost the verdict
def last_words(f):
    try: return " / ".join(f.read_text(encoding="utf-8",errors="replace").strip().splitlines()[-4:])[-500:]
    except OSError: return ""

# ---------------- the film ----------------
def workflow(s, file):
    """Add the workflow, let Slate try it as a model, and give what the film calls it: {imgmodel|vidmodel: name}."""
    raw=json.loads(Path(file).read_text(encoding="utf-8")); raw=raw.get("graph",raw); b=uuid.uuid4().hex  # one that Slate kept has it under graph
    form=f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="trial.json"\r\nContent-Type: application/json\r\n\r\n{json.dumps(raw)}\r\n--{b}--\r\n'
    id=ask(s.url+"/flows",form.encode(),f"multipart/form-data; boundary={b}")["id"]; found=ask(f"{s.url}/flows/{id}")["found"]
    if not found: raise RuntimeError("Slate cannot use this workflow as a picture or video model.")
    as_=next(iter(found)); j=s.follow(ask(f"{s.url}/flows/{id}/try",{"as":as_,"at":found[as_]})["job_id"])
    if j["status"]!="done": raise RuntimeError(f"The workflow does not work: {j['error'] or j['status']}")
    return {"imgmodel" if as_=="picture" else "vidmodel":"flow:"+id}
def film(s, chosen):
    """Make the film, and give (how Slate shows it, what made it)."""
    fid=ask(s.url+"/film",{"blank":True,"settings":{"lang":"en"}})["fid"]
    ask(f"{s.url}/film/{fid}",{"title":"Trial","style":"Cinematic photo, soft morning light","settings":{"sfx":True,"music":True,"qc_check":True,**chosen},"cast":CAST,"scenes":SCENES})
    ask(f"{s.url}/film/{fid}/render",{"what":"film"}); s.follow(fid)
    return ask(f"{s.url}/film/{fid}"),ask(f"{s.url}/film/{fid}/made")["items"]

def say(fault): return " ".join([fault["what"],*(f"{k} {v}" for k,v in fault.items() if k not in ("what","n") and v!="")])
def verdict(v, made=(), addon=""):
    """(what failed, what nobody looked at) of a film, by Slate's own checks (backend/proof.py and film.examined)."""
    bad=[]; blind=[]; c=v.get("checked")
    if v.get("error") or v["status"]!="done": bad.append(v.get("error") or f"the film is not finished ({v['status']})")
    for n,s in enumerate(v["scenes"],1):
        t=s["takes"][s["take"]] if s["takes"] else None; q=(t or {}).get("qc") or {}; l=s.get("line") or {}
        if not t: bad.append(f"scene {n} has no video"); continue
        if s["speaker"] and not t.get("said"): bad.append(f"scene {n}: the lips do not speak")
        if not l: bad.append(f"scene {n}: nobody says the line")
        if not s.get("effect"): bad.append(f"scene {n} has no effects")
        bad+=[f"scene {n}, voice: {say(x)}" for x in l.get("weak",())]+[f"scene {n}, video: {say(x)}" for x in t.get("flaws",())]
        if q.get("match") is not None and q["match"]<v["settings"]["qc_threshold"]: bad.append(f"scene {n} is not what was asked ({q['match']} of 100): {q.get('issues')}")
        blind+=[f"scene {n}, voice, perhaps: {say(x)}" for x in l.get("unsure",())]
    if not v.get("music"): bad.append("there is no music")
    if not c: bad.append("Slate did not check the film")
    else:
        bad+=[f"the film: {say(x)}" for x in c["faults"]]
        blind+=[f"{k} looked at: {c[k]} of {c[of]}" for k,of in (("pictures","scenes"),("clips","scenes"),("voices","lines"),("words","lines")) if c[k]<c[of]]
    if addon and not any(Path(x["file"]).stem==Path(addon).stem for m in made for x in m.get("addons") or ()): bad.append(f"the add-on {addon} was not used")
    return bad,blind

def main():
    a=argparse.ArgumentParser(description=__doc__.split("\n")[0]); a.add_argument("--slate",help="the folder of the installed Slate Studio, when it does not run"); a.add_argument("--folder",default=ROOT.parent/"slate-trial",help="where the trial works and the film stays")
    a.add_argument("--workflow",help="a ComfyUI workflow (JSON) to use as the picture or video model"); a.add_argument("--addon",default="",help="the name of a style add-on among the models"); a=a.parse_args()
    home=Path(a.folder).resolve(); s=None; bad=[]; blind=[]; made=[]; v={}; stop=""
    os.environ["SLATE_HOME"]=str(home); sys.path.insert(0,str(ROOT/"backend"))  # config makes its folders there
    try:
        make_home(home); alone(); theirs,settings=installed(a.slate); unlink(home/"models"); link(settings["models"],home/"models")
        s=Studio(home,theirs,settings); print("Slate starts at",s.url,flush=True); s.ready()
        chosen=workflow(s,a.workflow) if a.workflow else {}
        if a.addon: chosen["lora"]=a.addon
        v,made=film(s,chosen); bad,blind=verdict(v,made,a.addon)
    except Stop as e: stop=str(e)
    except KeyboardInterrupt: stop="You stopped it."
    except (RuntimeError,OSError,ValueError,KeyError) as e: bad=[str(e) or repr(e)]
    finally:
        if s: s.end(); unlink(home/"models")
    if s:
        print("build:   ",build())
        print("seconds: ",f"{sum(s.steps.values()):.0f}:",", ".join(f"{k} {n:.0f}" for k,n in sorted(s.steps.items(),key=lambda x:-x[1])))
        print("memory:  ",f"card {s.card/1024:.1f} of {s.of/1024:.1f} GB ({s.card_before/1024:.1f} before it began)," if s.of else "card unknown,",f"RAM {s.ram/2**30:.1f} GB")
        print("made by: ","; ".join(dict.fromkeys(m["name"] for m in made if m.get("name"))) or "nothing")
        print("film:    ",home/"outputs"/v["file"] if v.get("file") else "none; see "+str(home/"server.log"))
        if blind: print("not sure:","; ".join(blind))
    print("NOT TRIED: "+stop if stop else "FAILED: "+"; ".join(bad) if bad else "PASSED"+(", but see “not sure”" if blind else "")); return 2 if stop else int(bool(bad))

if __name__=="__main__":
    if sys.argv[1:2]==["--serve"]: serve(sys.argv[2],*map(int,sys.argv[3:]))
    else: sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main())
