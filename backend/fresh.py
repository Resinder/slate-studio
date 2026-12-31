"""Slate Studio — its own updates: which version this is, what is new in it, what has come to GitHub since, getting it, and going back. A copy made with git is updated with git, an
unpacked ZIP file by putting the new files in the place of the old ones. data/ and backend/outputs/ are not in either, so they stay as they are."""
import filecmp, os, re, shutil, subprocess, sys, time, urllib.error
import models as M, setup
from config import *

# everybody gets main, which only takes what passed the tests: a fix does not wait for a release
SOURCE="https://github.com/Resinder/slate-studio"; NEWS="https://api.github.com/repos/Resinder/slate-studio/compare/"; HOME=HERE.parent

def git(*args):
    try: r=subprocess.run(["git",*args],cwd=HOME,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=600,env={**os.environ,"GIT_TERMINAL_PROMPT":"0"})
    except (OSError,subprocess.TimeoutExpired) as e: raise M.Problem(f"Git could not be used: {e}")
    if r.returncode: raise M.Problem("Git says: "+r.stderr.strip()[-300:])
    return r.stdout.strip()
def version():
    """(commit, "git" or "zip"), or two empty strings when this copy does not know. GitHub writes the commit into version.txt of its ZIP files (.gitattributes)."""
    try:
        if (HOME/".git").exists(): return git("rev-parse","HEAD"),"git"
        return re.match(r"[0-9a-f]{40}",(HOME/"backend/version.txt").read_text())[0],"zip"
    except (M.Problem,OSError,TypeError): return "",""

def story():
    """docs/news.md: what is new in each version, the newest first. Its first number is the one of this version."""
    try: t=(HOME/"docs/news.md").read_text(encoding="utf-8")
    except OSError: return []
    return [{"version":v,"text":re.findall(r"(?m)^- (.+?)\s*$",body)} for v,body in re.findall(r"(?ms)^## (\d+(?:\.\d+)+)\s*$(.*?)(?=^## |\Z)",t)]
STORY=story(); NUMBER=STORY[0]["version"] if STORY else ""  # of the program that runs, whatever happens to its files
def unseen():
    """What nobody has read yet (settings: news). Who comes from a copy without numbers sees only the newest."""
    order=lambda v: [*map(int,v.split("."))]; seen=SETTINGS.get("news")
    return [x for x in STORY if order(x["version"])>order(seen)] if seen else STORY[:1]
def seen():
    if unseen(): setup.save(news=NUMBER)

OWN="This copy has changes of its own, so Slate Studio does not update it. Do it yourself with git."
IMAGE="This Slate Studio came as a container image, which does not change itself. Build or get the new image, then start the container again: docs/docker.md says how."
def news():
    """What this version is, and the titles of what came after it, the newest first. note: why it cannot be updated from here."""
    v,how=version(); out={"date":"","new":[],"note":"","source":SOURCE}
    if not v: return {**out,"note":IMAGE if os.environ.get("SLATE_IMAGE") else "This copy does not know which version it is. Get the newest one from GitHub and move your folders data and backend/outputs into it."}
    try: c,_=M.fetch_json(NEWS+v+"...main")
    except urllib.error.HTTPError as e:
        if e.code==404: return {**out,"note":OWN}
        raise M.Problem(f"GitHub did not say whether there is a new version ({e.code}). Try again in an hour.")
    said=[x["commit"]["message"].strip().splitlines() for x in reversed(c["commits"])]
    out["date"]=c["base_commit"]["commit"]["committer"]["date"]; out["new"]=[m[-1] for m in said if m[0].startswith("Merge pull request")] or [m[0] for m in said]
    if c["status"] not in ("ahead","identical") or c["status"]=="ahead" and how=="git" and (git("rev-parse","--abbrev-ref","HEAD")!="main" or git("status","--porcelain","--untracked-files=no")): out["note"]=OWN
    if os.environ.get("SLATE_IMAGE") and out["new"]: out["note"]=IMAGE
    return out

# ---- without being asked: once a day it looks, and says what it found or installs it (settings: updates) ----
WAYS=("tell","auto","off"); FOUND="comes.json"  # of: the version it was looked for, at, count, tried: installing it by itself was begun, open: the page has to be opened after that
def way(): return SETTINGS.get("updates") or "tell"
def look():
    """news(), and what it found is kept for the pages."""
    v,_=version(); n=news()
    try: v and M.store(FOUND,{"of":v,"at":time.time(),"count":0 if n["note"] else len(n["new"])})
    except OSError as e: print("update: not kept,",e)
    return n
def watch():
    """Called every hour. An error, for example no internet, is no news: the next hour tries again."""
    f=M.stored(FOUND)
    if way()=="off" or os.environ.get("SLATE_IMAGE") or f.get("of")==version()[0] and abs(time.time()-f["at"])<86400: return
    try: look()
    except (M.Problem,OSError,ValueError,KeyError) as e: print("update:",e)
def found(v):
    """What a page tells the user who has version v, or None. Who has it installed by itself hears of it only when that failed."""
    f=M.stored(FOUND); tell=way()=="tell" or way()=="auto" and f.get("tried")
    return {"count":f["count"],"at":f["at"]} if tell and v and f.get("of")==v and f.get("count") else None
def first(opening, step=lambda s:None):
    """At the start, before anything runs that it could interrupt: install what was found, when the user wants that. True: Slate has to start again. One try for each find, or a bad one would hold up every start."""
    f=M.stored(FOUND)
    if way()!="auto" or os.environ.get("SLATE_IMAGE") or not f.get("count") or f.get("tried") or f["of"]!=version()[0]: return False
    try: M.store(FOUND,{**f,"tried":True,"open":opening}); get(step); return True
    except (M.Problem,OSError) as e: print("update:",e); return False
def opened():
    """Whether the start before this one, which only installed a version, was to open the page. serve() opens it for the first start alone."""
    f=M.stored(FOUND); was=f.pop("open",False)
    if was: M.store(FOUND,f)
    return was

def packages(wanted):
    """Install what the new version needs before anything changes: without it Slate would not start again."""
    if wanted.split()==(HOME/"requirements.txt").read_text(encoding="utf-8").split(): return
    r=subprocess.run([sys.executable,"-I","-m","pip","install","--no-warn-script-location",*(x for x in map(str.strip,wanted.splitlines()) if x and x[0] not in "#-")],capture_output=True,text=True,errors="replace")
    if r.returncode: print("update:",r.stderr[-900:]); raise M.Problem("The packages that the new version needs could not be installed. Slate Studio has not changed. Check your internet connection and try again.")

def swap(root, old):
    """Put the files of root in the place of those here, which go to old. When one cannot be replaced, all go back. -> those that were not here before."""
    files=[f.relative_to(root) for f in root.rglob("*") if f.is_file()]; files=[f for f in files if not ((HOME/f).is_file() and filecmp.cmp(root/f,HOME/f,False))]
    files.sort(key=lambda f: f.name=="version.txt"); shutil.rmtree(old,ignore_errors=True); done=[]  # the version last: until then it is the old one
    try:
        for f in files:
            if (HOME/f).is_file(): (old/f).parent.mkdir(parents=True,exist_ok=True); shutil.copy2(HOME/f,old/f)
            (HOME/f).parent.mkdir(parents=True,exist_ok=True); os.replace(root/f,HOME/f); done.append(f)
    except OSError as e:
        for f in done:
            if (old/f).is_file(): shutil.copy2(old/f,HOME/f)
            else: (HOME/f).unlink()
        raise M.Problem(f"A file could not be replaced, so everything is as it was: {e}")
    return [f.as_posix() for f in files if not (old/f).is_file()]

BEFORE=DATA/"update.before"  # the files that the last update replaced
def before():
    """What the last update replaced, or None: there was none, or this copy has changed in another way since."""
    b=M.stored("update.json")
    if not b or os.environ.get("SLATE_IMAGE") or version()!=(b["to"],b["how"]): return None
    return b if (git("rev-parse","--abbrev-ref","HEAD")=="main" if b["how"]=="git" else BEFORE.is_dir()) else None
def note(was, number, added=()):
    v,how=version()
    if v==was: return
    try: M.store("update.json",{"from":was,"to":v,"how":how,"number":number,"at":time.time(),"added":list(added)})
    except OSError as e: print("update: no way back,",e)  # the update itself is there
def back(step=lambda s:None):
    """Bring this copy to the version before the last update. When something goes wrong, it stays what it was. Slate has to start again afterwards."""
    b=before(); step("Going back to the version before")
    if not b: raise M.Problem("There is no version before this one to go back to.")
    if b["how"]=="git": packages(git("show",b["from"]+":requirements.txt")); git("reset","--keep",b["from"])  # --keep: what somebody changed stays, or git refuses
    else:
        if (BEFORE/"requirements.txt").is_file(): packages((BEFORE/"requirements.txt").read_text(encoding="utf-8"))
        new=DATA/"update.new"; undone=DATA/"update.undone"
        try: shutil.rmtree(new,ignore_errors=True); shutil.copytree(BEFORE,new)  # a copy: when it fails, one can try again
        except OSError as e: raise M.Problem(f"The files of the version before could not be copied, and nothing has changed: {e}")
        swap(new,undone)
        for f in b["added"]:
            try: (HOME/f).unlink(missing_ok=True)
            except OSError as e: print("update:",e)  # nothing uses it any more
        for d in (new,undone,BEFORE): shutil.rmtree(d,ignore_errors=True)
    (DATA/"update.json").unlink(missing_ok=True)

def get(step=lambda s:None):
    """Bring this copy to the newest version. When something goes wrong, it stays what it was. Slate has to start again afterwards."""
    if os.environ.get("SLATE_IMAGE"): raise M.Problem(IMAGE)
    was,how=version(); number=next((x["version"] for x in story()),""); step("Getting the new version")
    if how=="git": git("fetch",SOURCE+".git","main"); packages(git("show","FETCH_HEAD:requirements.txt")); git("merge","--ff-only","FETCH_HEAD"); note(was,number); return
    if how!="zip": raise M.Problem("This copy does not know which version it is.")
    DATA.mkdir(exist_ok=True); part=DATA/"update.zip"; new=DATA/"update.new"
    try:
        with M.ask(SOURCE+"/archive/refs/heads/main.zip") as r, open(part,"wb") as f: shutil.copyfileobj(r,f)
    except OSError as e: raise M.Problem(f"The new version could not be downloaded, and nothing has changed: {e}")
    setup.unpack(part,new); root=next((d for d in new.iterdir() if (d/"backend/server.py").is_file()),None)
    if not root: setup.damaged(part,new)
    packages((root/"requirements.txt").read_text(encoding="utf-8")); step("Putting the new files in place")
    (DATA/"update.json").unlink(missing_ok=True); added=swap(root,BEFORE)
    part.unlink(); shutil.rmtree(new,ignore_errors=True); note(was,number,added)
