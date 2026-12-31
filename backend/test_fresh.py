"""Self-check for fresh.py: a small copy of Slate is updated with git and from a ZIP file, and a local server plays GitHub. Run: python test_fresh.py"""
import io, json, os, shutil, subprocess, sys, threading, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); import config, scratch
TMP=scratch.folder(); config.DATA=TMP/"data"
import fresh, models as M

OLD={"requirements.txt":"numpy\n","docs/news.md":"## 0.9\n\n- One\n","backend/server.py":"old","backend/gone.py":"x","start-slate.bat":"old","backend/version.txt":"a"*40}
NEW={"requirements.txt":"numpy\n","backend/server.py":"new","backend/more/fresh.py":"new","start-slate.bat":"new","backend/version.txt":"b"*40}
def write(root,files):
    for n,t in files.items(): (root/n).parent.mkdir(parents=True,exist_ok=True); (root/n).write_text(t)
def packed(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for n,t in files.items(): z.writestr("slate-studio-main/"+n,t)
    return b.getvalue()
answers={}  # address: (status, body)
class Site(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        code,b=answers.get(self.path,(404,b"")); self.send_response(code); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
web=ThreadingHTTPServer(("127.0.0.1",0),Site); threading.Thread(target=web.serve_forever,daemon=True).start(); URL=f"http://127.0.0.1:{web.server_port}"
def refuse(e): raise e
def refused(fn,*a):
    try: fn(*a)
    except M.Problem as e: return str(e)
    raise AssertionError("not refused")
def compare(v,status,*messages):
    answers[f"/compare/{v}...main"]=200,json.dumps({"status":status,"base_commit":{"commit":{"committer":{"date":"2026-12-01T10:00:00Z"}}},"commits":[{"commit":{"message":m}} for m in messages]}).encode()

def main():
    fresh.NEWS=URL+"/compare/"; fresh.SOURCE=URL; ZIP="/archive/refs/heads/main.zip"

    # ---- a copy from a ZIP file ----
    home=fresh.HOME=TMP/"zip"; write(home,{**OLD,"data/keys.json":"mine","backend/outputs/film.json":"mine"}); mine=lambda: [(home/f).read_text() for f in ("data/keys.json","backend/outputs/film.json")]==["mine"]*2
    assert fresh.version()==("a"*40,"zip")
    compare("a"*40,"ahead","Draw it","Merge pull request #1 from x/y\n\nNow it draws","Fix it","Merge pull request #2 from x/z\n\nNow it sings")
    n=fresh.news(); assert n["new"]==["Now it sings","Now it draws"] and n["date"].startswith("2026-12-01") and not n["note"],n
    compare("a"*40,"ahead","One\n\nmore","Two"); assert fresh.news()["new"]==["Two","One"]
    compare("a"*40,"identical"); assert fresh.news()["new"]==[] and not fresh.news()["note"]
    answers["/compare/"+"a"*40+"...main"]=403,b""; assert "403" in refused(fresh.news)
    del answers["/compare/"+"a"*40+"...main"]; assert "changes of its own" in fresh.news()["note"]  # a commit that GitHub does not know

    same=lambda files: all((home/n).read_text()==t for n,t in files.items())
    assert "could not be downloaded" in refused(fresh.get) and same(OLD)
    answers[ZIP]=200,b"no zip"; assert "damaged" in refused(fresh.get) and same(OLD)
    answers[ZIP]=200,packed({"x.txt":"y"}); assert "damaged" in refused(fresh.get) and same(OLD)
    answers[ZIP]=200,packed({**NEW,"requirements.txt":"--not-a-package\nslate studio has no such package\n"}); assert "packages" in refused(fresh.get) and same(OLD)
    # a file that cannot be replaced: everything goes back
    answers[ZIP]=200,packed(NEW); real=os.replace; done=[]
    def stuck(a,b):
        if len(done)==2: raise PermissionError("in use")
        done.append(b); real(a,b)
    os.replace=stuck
    try: assert "everything is as it was" in refused(fresh.get)
    finally: os.replace=real
    assert len(done)==2 and same(OLD) and not (home/"backend/more/fresh.py").exists()
    steps=[]; fresh.get(steps.append); assert same(NEW) and mine() and len(steps)==2 and fresh.version()==("b"*40,"zip")
    assert (config.DATA/"update.before/backend/server.py").read_text()=="old" and not (config.DATA/"update.new").exists() and not (config.DATA/"update.zip").exists()
    # ---- and back ----
    b=fresh.before(); assert (b["from"],b["number"],b["added"])==("a"*40,"0.9",["backend/more/fresh.py"]),b
    (home/"backend/version.txt").write_text("c"*40); assert fresh.before() is None and "no version before" in refused(fresh.back)  # somebody unpacked another one over it
    (home/"backend/version.txt").write_text("b"*40); done=[]; os.replace=stuck
    try: assert "everything is as it was" in refused(fresh.back) and same(NEW) and fresh.before()==b
    finally: os.replace=real
    fresh.back(); assert same(OLD) and not (home/"backend/more/fresh.py").exists() and mine() and fresh.version()==("a"*40,"zip") and fresh.before() is None
    fresh.get(); assert same(NEW) and fresh.before()["from"]=="a"*40  # and forward again
    answers[ZIP]=200,packed(NEW); fresh.get(); assert fresh.before() is None  # nothing was newer, and the files from before are gone
    (home/"backend/version.txt").write_text("$Format:%H$"); assert fresh.version()==("","") and "does not know" in fresh.news()["note"] and refused(fresh.get)

    # ---- a copy made with git ----
    def git(where,*a): return subprocess.run(["git","-c","user.name=t","-c","user.email=t@example.com","-c","commit.gpgsign=false",*a],cwd=where,check=True,capture_output=True,text=True).stdout.strip()
    source=TMP/"source.git"; write(source,OLD); git(source,"init","-q","-b","main"); git(source,"add","-A"); git(source,"commit","-q","-m","old"); old=git(source,"rev-parse","HEAD")
    home=fresh.HOME=TMP/"clone"; git(TMP,"clone","-q",str(source),str(home)); write(home,{"data/keys.json":"mine","backend/outputs/film.json":"mine"}); (home/".git/info/exclude").write_text("data/\noutputs/\n")
    fresh.SOURCE=str(TMP/"source"); assert fresh.version()==(old,"git")
    (source/"backend/gone.py").unlink(); write(source,NEW); git(source,"add","-A"); git(source,"commit","-q","-m","new"); new=git(source,"rev-parse","HEAD")
    compare(old,"ahead","new"); assert fresh.news()["new"]==["new"] and not fresh.news()["note"]
    (home/"start-slate.bat").write_text("my own"); assert "changes of its own" in fresh.news()["note"] and "Git says" in refused(fresh.get)
    assert fresh.version()[0]==old and (home/"start-slate.bat").read_text()=="my own" and (home/"backend/server.py").read_text()=="old"  # what somebody changed stays
    git(home,"checkout","-q","--","."); git(home,"checkout","-q","-b","mine"); assert fresh.news()["note"]; git(home,"checkout","-q","main")
    fresh.get(); assert fresh.version()==(new,"git") and (home/"backend/server.py").read_text()=="new" and not (home/"backend/gone.py").exists() and mine()
    b=fresh.before(); assert (b["from"],b["to"],b["how"])==(old,new,"git"); fresh.get(); assert fresh.before()==b  # there was nothing newer
    git(home,"checkout","-q","-b","other"); assert fresh.before() is None; git(home,"checkout","-q","main")
    (home/"start-slate.bat").write_text("my own"); assert "Git says" in refused(fresh.back) and fresh.version()[0]==new and (home/"start-slate.bat").read_text()=="my own"; git(home,"checkout","-q","--",".")
    fresh.back(); assert fresh.version()==(old,"git") and (home/"backend/server.py").read_text()=="old" and mine() and fresh.before() is None
    os.environ["SLATE_IMAGE"]="1"; fresh.get.__globals__["note"](new,"0.9"); assert fresh.before() is None; del os.environ["SLATE_IMAGE"]; (config.DATA/"update.json").unlink()

    # ---- looking without being asked: once a day, for this version, and never in the way ----
    asked=[]; real=fresh.news,fresh.get; kept=lambda: M.stored(fresh.FOUND); S=fresh.SETTINGS; gives=lambda n,note="": lambda: asked.append(1) or {"date":"","new":["x"]*n,"note":note,"source":""}
    fresh.news=gives(2); fresh.watch(); fresh.watch(); assert asked==[1] and kept()["of"]==old and fresh.found(old)["count"]==2 and fresh.found("d"*40) is fresh.found("") is None
    M.store(fresh.FOUND,{**kept(),"at":1}); fresh.news=lambda: refuse(OSError("no internet")); fresh.watch(); assert kept()["at"]==1 and fresh.found(old)  # asked again in an hour
    fresh.news=gives(3,"changes of its own"); fresh.watch(); assert len(asked)==2 and fresh.found(old) is None  # it could not be installed here
    M.store(fresh.FOUND,{**kept(),"of":"d"*40}); fresh.news=gives(0); fresh.watch(); assert len(asked)==3 and fresh.found(old) is None  # updated since
    S["updates"]="off"; M.store(fresh.FOUND,{"of":old,"at":1,"count":4}); fresh.watch(); assert len(asked)==3 and fresh.found(old) is None and not fresh.first(True)
    # installed at the start: one try for each find, and the page opens after it
    S.pop("updates"); assert fresh.found(old) and not fresh.first(True); S["updates"]="auto"; assert fresh.found(old) is None
    fresh.get=lambda step: refuse(M.Problem("no internet")); assert not fresh.first(True) and fresh.found(old)["count"]==4; assert fresh.opened() and not fresh.opened()
    fresh.get=lambda step: asked.append("got"); assert not fresh.first(True) and asked[-1]!="got"
    fresh.news=gives(1); fresh.look(); assert fresh.first(False) and asked[-1]=="got" and not fresh.first(False) and not fresh.opened()
    fresh.look(); os.environ["SLATE_IMAGE"]="1"; assert not fresh.first(True); del os.environ["SLATE_IMAGE"]
    fresh.get=real[1]; (fresh.look(),compare(old,"ahead","new")); fresh.news=real[0]; fresh.look(); assert fresh.first(True) and fresh.version()==(new,"git") and fresh.opened() and not fresh.first(True); fresh.back()
    S.pop("updates"); (config.DATA/fresh.FOUND).unlink()

    # ---- what is new: once, and only what came since ----
    assert fresh.STORY and all(x["text"] for x in fresh.STORY) and fresh.NUMBER==fresh.STORY[0]["version"], "docs/news.md"
    order=[[*map(int,x["version"].split("."))] for x in fresh.STORY]; assert order==sorted(order,reverse=True) and len({*map(tuple,order)})==len(order), "docs/news.md: the newest first"
    write(home,{"docs/news.md":"# News\n\n<!-- - no -->\n\n## 0.10\n\n- It sings\n- It draws\n\n## 0.9\n\n- It speaks\n\n## 0.8\n\n- It is there\n"}); was=fresh.STORY,fresh.NUMBER; fresh.STORY=fresh.story(); fresh.NUMBER="0.10"
    assert fresh.STORY[0]=={"version":"0.10","text":["It sings","It draws"]} and len(fresh.STORY)==3,fresh.STORY
    fresh.SETTINGS.pop("news",None); assert [x["version"] for x in fresh.unseen()]==["0.10"]
    fresh.SETTINGS["news"]="0.8"; assert [x["version"] for x in fresh.unseen()]==["0.10","0.9"]
    fresh.seen(); assert fresh.unseen()==[] and M.stored("settings.json")["news"]=="0.10"
    fresh.SETTINGS["news"]="0.11"; fresh.seen(); assert fresh.unseen()==[] and fresh.SETTINGS["news"]=="0.11"  # after going back: not told again with the next update
    fresh.STORY,fresh.NUMBER=was; fresh.SETTINGS.pop("news")

    # ---- the server: an update starts Slate again, and pages hear which version runs ----
    from test_film import api, PORT, fake_engines
    import server, uvicorn, time
    from web import jobs, studio
    fake_engines(); threading.Thread(target=uvicorn.Server(uvicorn.Config(server.app,port=PORT,log_level="error")).run,daemon=True).start()
    for _ in range(100):
        try: h=api("GET","/health"); break
        except OSError: time.sleep(.1)
    assert h["runs"]==studio.RUNS and not h["outdated"]
    studio.SINCE=0; assert api("GET","/health")["outdated"]; studio.SINCE=time.time()
    M.store(fresh.FOUND,{"of":studio.RUNS,"at":5,"count":2}); assert not studio.RUNS or api("GET","/health")["comes"]=={"count":2,"at":5}
    if studio.RUNS: assert api("GET","/news")["updates"]=="tell"
    api("POST","/setup/updates",{"way":"never"},fail=400); api("POST","/setup/updates",{"way":"off"}); assert api("GET","/health")["comes"] is None and M.stored("settings.json")["updates"]=="off"; api("POST","/setup/updates",{"way":"tell"}); assert "updates" not in M.stored("settings.json")
    got=[]; starts=[]; fresh.get=lambda step: got.append(1); studio.restart=lambda: starts.append(1)
    j=api("POST","/setup/version")["job_id"]
    for _ in range(100):
        if api("GET","/status/"+j)["status"]!="running": break
        time.sleep(.05)
    assert api("GET","/status/"+j)["status"]=="done" and got==starts==[1]
    n=api("GET","/news"); assert n["version"]==fresh.NUMBER and n["new"]==fresh.STORY[:1] and n["all"]==fresh.STORY and n["back"] is None; assert api("POST","/news",{})["new"]==[]==api("GET","/news")["new"]
    went=[]; fresh.back=lambda step: went.append(1); j=api("POST","/setup/version/back")["job_id"]
    while api("GET","/status/"+j)["status"]=="running": time.sleep(.05)
    assert went==[1] and starts==[1,1]; starts.pop()
    # shutting down from the page: not in the middle of a render, and only after the answer
    studio.SERVER=type("S",(),{"should_exit":False})(); end=threading.Event(); jobs.start_job("busy",lambda j: end.wait(20)); api("POST","/quit",fail=409); end.set()
    while jobs.JOBS["busy"]["status"]=="running": time.sleep(.05)
    api("POST","/quit"); assert not studio.SERVER.should_exit; time.sleep(1); assert studio.SERVER.should_exit; studio.SERVER=None; studio.M.leaving=False
    def broken(step): raise M.Problem("No space")
    fresh.get=broken; j=api("POST","/setup/version")["job_id"]; time.sleep(.5); s=api("GET","/status/"+j); assert s["error"]=="No space" and starts==[1],s

main(); print("ok: news, zip, git, going back, server",flush=True); shutil.rmtree(TMP,ignore_errors=True); os._exit(0)
