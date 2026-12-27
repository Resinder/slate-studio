"""Self-check for tools/trial.py, without a graphics card: the models are only linked, another Slate's job comes first, the server it starts is its own and ends, and what counts as passed. Run: python test_trial.py"""
import copy, http.server, json, os, socket, subprocess, sys, threading
from pathlib import Path
sys.path[:0]=[(ROOT:=Path(__file__).resolve().parents[1]).as_posix()+"/tools",str(ROOT/"backend")]
import scratch; TMP=scratch.folder(); os.environ["SLATE_HOME"]=str(TMP/"own")
import psutil, trial

def free(n):
    """The first of n ports in a row that nobody has."""
    for at in range(21000+os.getpid()%500*20,32000,20):
        try:
            for p in range(at,at+n):
                with socket.socket() as s: s.bind(("127.0.0.1",p))
            return at
        except OSError: pass
def stopped(fn, *a):
    try: fn(*a)
    except trial.Stop as e: return str(e)
    raise AssertionError("it went on")

def test_links():
    real=TMP/"real"; (real/"loras"/"mine").mkdir(parents=True); f=real/"loras"/"mine"/"a.safetensors"; f.write_bytes(b"weights"); (real/"slate_1.part").write_bytes(b"half"); to=TMP/"models"
    trial.link(real,to); there=to/"loras"/"mine"/"a.safetensors"; assert there.read_bytes()==b"weights" and not (to/"slate_1.part").exists()
    (to/"loras"/"new.txt").write_text("x"); there.unlink(); assert f.read_bytes()==b"weights" and not (real/"loras"/"new.txt").exists()  # what is done in the trial's folder stays there
    there.parent.rmdir(); trial.unlink(to); trial.link(real,to); trial.unlink(to); assert not to.exists() and f.read_bytes()==b"weights"

def test_folder():
    """A folder with anything in it that no trial made is left alone."""
    full=TMP/"full"; (full/"models").mkdir(parents=True); assert "not empty" in stopped(trial.make_home,full) and [x.name for x in full.iterdir()]==["models"]
    trial.make_home(TMP/"own"); trial.make_home(TMP/"own")

def test_others():
    """A Slate with a job, or one that does not answer, is waited for by nobody: the trial stops. An idle one and other programs do not matter."""
    answer=[b""]; hang=threading.Event()
    class Other(http.server.BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_GET(self):
            if answer[0] is None: hang.wait(20); return
            self.send_response(200); self.end_headers(); self.wfile.write(answer[0])
    s=http.server.ThreadingHTTPServer(("127.0.0.1",0),Other); threading.Thread(target=s.serve_forever,daemon=True).start(); port=s.server_port; was=trial.others; trial.others=lambda: [port]
    try:
        for a in (b'{"runs":"a","jobs":[]}',b"another program",b"[]"): answer[0]=a; trial.alone()
        answer[0]=json.dumps({"runs":"a","jobs":[{"id":"x"}]}).encode(); assert "has a job" in stopped(trial.alone)
        ask,trial.ask=trial.ask,lambda url,wait: ask(url,wait=.3); answer[0]=None
        try: assert "does not answer" in stopped(trial.alone)
        finally: trial.ask=ask; hang.set()
    finally: trial.others=was; s.shutdown()
    os.environ["SLATE_PORT"]=str(port)
    if trial.listeners() is not None: assert port in trial.others() or port not in trial.listeners()
    del os.environ["SLATE_PORT"]

def test_server():
    """It runs with its own folder and ports and the installed speech programs, and nothing of it is left."""
    trial.ENGINES=free(6); trial.PORT=trial.ENGINES+5; home=TMP/"own"; trial.make_home(home); theirs=TMP/"theirs"; app=TMP/"app"; (app/"comfy").mkdir(parents=True); (theirs/"data").mkdir(parents=True)
    (app/"main.py").write_text("import http.server,sys\nclass H(http.server.BaseHTTPRequestHandler):\n    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b'{}')\nhttp.server.HTTPServer(('127.0.0.1',int(sys.argv[sys.argv.index('--port')+1])),H).serve_forever()\n")
    (theirs/"data"/"settings.json").write_text(json.dumps({"comfyui":str(app),"models":str(TMP/"real"),"api_open":True,"films":str(theirs/"films")})); before=sorted(theirs.rglob("*"))
    at,settings=trial.installed(theirs); assert at==theirs.resolve() and set(settings)=={"comfyui","models"},settings
    was,trial.others=trial.others,lambda: []; s=trial.Studio(home,theirs,settings)
    try:
        s.ready(); d=trial.ask(s.url+"/setup"); assert Path(d["home"])==home and Path(d["models"])==home/"models" and Path(d["comfyui"])==app,d
        tree=s.tree(); assert len(tree)>1 and trial.ask(f"http://127.0.0.1:{trial.ENGINES}/system_stats")=={}
        assert "is taken" in stopped(trial.Studio,home,theirs,settings)
        trial.others,jobs,trial.jobs=lambda: [1],trial.jobs,lambda p: [{"id":"x"}] if p==1 else jobs(p); s.looked=0; assert "has a job" in stopped(s.tick)  # another Slate gets a job meanwhile
        trial.jobs=jobs
        two=object.__new__(trial.Studio); two.__dict__.update(s.__dict__,mine=False,home=TMP/"another",proc=psutil.Popen([sys.executable,"-c","input()"],stdin=subprocess.PIPE)); assert "Another trial" in stopped(two.ready)
        two.end(); assert s.proc.poll() is None and two.proc.poll() is not None and "runs" in trial.ask(s.url+"/health")  # it ended its own program and left ours
    finally: s.end(); trial.others=was
    assert not any(p.is_running() and p.status()!=psutil.STATUS_ZOMBIE for p in tree) and sorted(theirs.rglob("*"))==before and s.ram,tree

def test_killed():
    """Whoever ends the trial by force ends its server too."""
    code="import sys; sys.path.insert(0,sys.argv[1]); import trial; from pathlib import Path; trial.PORT,trial.ENGINES=map(int,sys.argv[2:4]); trial.others=lambda: []; h=Path(sys.argv[4]); s=trial.Studio(h,Path(sys.argv[5]),{'comfyui':sys.argv[6],'models':''}); s.ready(); print(*(p.pid for p in s.tree()),flush=True); input()"
    p=subprocess.Popen([sys.executable,"-X","utf8","-c",code,str(ROOT/"tools"),str(trial.PORT),str(trial.ENGINES),*map(str,(TMP/"own",TMP/"theirs",TMP/"app"))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    tree=[psutil.Process(int(n)) for n in p.stdout.readline().split()]; assert len(tree)>1; p.kill(); p.wait(); _,left=psutil.wait_procs(tree,timeout=30); assert not [x for x in left if x.status()!=psutil.STATUS_ZOMBIE],left

def test_no_git():
    """The film is made by then: a computer without git still gets its verdict."""
    path=os.environ["PATH"]; os.environ["PATH"]=str(TMP)
    try: assert trial.build()=="unknown"
    finally: os.environ["PATH"]=path
    assert trial.build()

def test_verdict():
    scene=lambda speaker: {"speaker":speaker,"take":0,"takes":[{"said":speaker and ["x"],"flaws":[],"qc":{"match":90,"issues":"none"}}],"line":{"weak":[],"unsure":[]},"effect":{"wav":"x"}}
    good={"status":"done","error":None,"settings":{"qc_threshold":40},"scenes":[scene(""),scene("a")],"music":{},"checked":{"faults":[],"scenes":2,"pictures":2,"clips":2,"lines":2,"voices":2,"words":2}}; good["music"]={"wav":"x"}
    def of(change, **more): v=copy.deepcopy(good); change(v); return trial.verdict(v,**more)
    take=lambda v,n: v["scenes"][n]["takes"][0]
    assert of(lambda v: None)==([],[])
    for change,word in ((lambda v: v.update(status="partial",error="no card"),"no card"),(lambda v: v["scenes"][1].update(takes=[]),"scene 2 has no video"),(lambda v: take(v,1).update(said=None),"lips"),(lambda v: v["scenes"][0].update(line=None),"nobody says"),
        (lambda v: v["scenes"][0].update(effect=None),"no effects"),(lambda v: v["scenes"][0]["line"]["weak"].append({"n":0,"what":"cut","text":"boat"}),"scene 1, voice: cut text boat"),(lambda v: take(v,0)["flaws"].append({"what":"black","at":1,"to":2}),"black at 1 to 2"),
        (lambda v: take(v,0)["qc"].update(match=20,issues="no boats"),"no boats"),(lambda v: v.update(music=None),"no music"),(lambda v: v.pop("checked"),"did not check"),(lambda v: v["checked"]["faults"].append({"what":"ends"}),"the film: ends")):
        bad,_=of(change); assert len(bad)==1 and word in bad[0],(word,bad)
    assert of(lambda v: v["checked"].update(words=0))==([],["words looked at: 0 of 2"])  # nobody looked: said, and not called a fault of this copy
    made=[{"name":"Z-Image","addons":[{"file":"ink.safetensors"}]}]; assert of(lambda v: None,made=made,addon="ink")==([],[]) and "ink2" in of(lambda v: None,made=made,addon="ink2")[0][0]

if __name__=="__main__":
    for t in (test_links,test_folder,test_others,test_server,test_killed,test_no_git,test_verdict): t(); print("ok:",t.__name__,flush=True)
