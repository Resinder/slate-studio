"""Slate Studio — copies: everything that was made (OUTDIR: films with their takes, pictures, sounds, posters), copied to another disk or a shared folder while nothing renders, and brought back from there, also on another computer.
The copies are the files as they are, in <the folder the user chose>/Slate Studio films. What was copied once is not copied again, and nothing there is ever deleted: what is deleted here stays there.
The note of a film goes last, so what it names is there already. DATA/copies.json: {folder, since: when it was chosen, at: when everything was copied last}."""
import contextlib, json, os, re, threading, time
from pathlib import Path
import config, dub, film, filmfile, place, report, setup, trash
import models as M
from awake import awake
from config import OUTDIR
from filmfile import Problem

NAME="Slate Studio films"; MARK="about.json"  # MARK: without it the disk is not connected. An empty folder is what is left of a share on Linux, and films would fill the disk under it
OURS=re.compile(r"(?a:[0-9a-f]{12}(?![0-9a-f])[\w.-]*)"); PASSING=(".tmp",place.HALF)
EVERY=120; AGAIN=24*3600; OLD=3*24*3600  # seconds: between two looks at the films, until the other folder is compared again though nothing changed, and until the page warns
START=time.time()
sent={}; newer=set()   # {file: (size, time)} as it is known to be there; the ids that another computer changed later
doing={}; why=""       # {done, of} in bytes while it copies; what went wrong last
rest=0.                # until then no file here is held open, see let_go
kick=threading.Event(); lock=threading.RLock()  # lock: one at a time looks after the folder

class Wait(Exception):
    """Something is being made, or a film deleted: the rest comes later."""

def note(): return {"folder":"","since":0,"at":0,**config.read_own(config.DATA/"copies.json",{})}
def keep(**new): config.DATA.mkdir(parents=True,exist_ok=True); config.put(config.DATA/"copies.json",json.dumps({**note(),**new}).encode())
def there(s=None): return Path((s or note())["folder"])/NAME
def ready(home): return (home/MARK).is_file()
def missing(home): return Problem(f"The folder for the copies is not there: {home.parent}. Connect the disk, or switch on the computer that shares it.")

def files(d):
    """{name: (size, time)} of what belongs to something that was made. An empty file is what a full disk or a power cut leaves: it must not take the place of a good one."""
    out={}
    with os.scandir(d) as all_:
        for f in all_:
            if not OURS.fullmatch(f.name) or f.name.endswith(PASSING): continue
            try: s=f.stat()
            except OSError: continue  # deleted a moment ago
            if f.is_file() and s.st_size: out[f.name]=(s.st_size,s.st_mtime_ns)
    return out
def reads(f):
    """Is it a note that can be read?"""
    try: return isinstance(json.loads(f.read_text(encoding="utf-8")),dict)
    except (OSError,ValueError): return False
def by_id(all_):
    """{id: its files, the notes last}"""
    out={}
    for n in sorted(all_,key=lambda n: (n.endswith(".json"),n)): out.setdefault(n[:12],[]).append(n)
    return out

def bring_file(a, b, was, step=lambda n: None):
    """Copy file a to b, whole or not at all, with its time. was: its (size, time) when it was looked at. False when it has changed since: it is not finished."""
    half=b.with_name(b.name+place.HALF)
    try:
        with a.open("rb") as r, half.open("wb") as w:
            while part:=r.read(2**23): step(len(part)); w.write(part)
            w.flush(); os.fsync(w.fileno())
        now=a.stat()
        if (now.st_size,now.st_mtime_ns)!=was or half.stat().st_size!=was[0] or a.suffix==".json" and not reads(half): return False
        with contextlib.suppress(OSError): os.utime(half,ns=(was[1],)*2)  # some shares do not let us: then the copy counts as made now
        config.swap(half,b); return True
    finally:
        with contextlib.suppress(OSError): half.unlink(missing_ok=True)

# ---------------- there ----------------
def choose(folder):
    """The folder that the user typed; "" ends the copying. What was copied stays."""
    folder=str(folder).strip().strip('"')
    if folder:
        where=Path(os.path.abspath(folder))
        if not Path(folder).is_absolute(): raise M.Problem("Give the whole path, for example E:\\Backup or \\\\nas\\films." if os.name=="nt" else "Give the whole path, for example /media/you/backup.")
        if where.name==NAME: where=where.parent
        if config.HERE.parent in (where,*where.parents) or any(place.HOME/p in (where,*where.parents) for p in place.PARTS): raise M.Problem("This is inside a folder of Slate Studio itself. Choose one on another disk.")
        setup.writable(where/NAME)
        if not ready(where/NAME): config.put(where/NAME/MARK,json.dumps({"what":"Copies of what was made with Slate Studio. To bring them back, choose the folder above this one on its Setup page."}).encode())
    with lock:
        global why
        if not folder or str(where)!=note()["folder"]: keep(folder=folder and str(where),since=time.time(),at=0); sent.clear(); newer.clear()
        why=""
    kick.set()

def stop():
    if M.busy() or M.leaving or time.time()<rest: raise Wait()
def let_go():
    """The user deletes something: on Windows a file that is being copied could not be moved away."""
    global rest; rest=time.time()+10
def run():
    """Copy what is new or has changed since. A film at a time, the one that changed last first."""
    global why
    s=note(); home=there(s)
    if not s["folder"] or place.gone(): return
    here=files(OUTDIR)
    if time.time()-s["at"]>AGAIN: sent.clear(); newer.clear()
    elif all(sent.get(n)==x for n,x in here.items()): return  # and the other disk may sleep
    if not ready(home): raise missing(home)
    has=files(home); todo={}
    for n,(size,at) in here.items():
        size2,at2=has.get(n,(-1,0))  # the times differ by up to two seconds on some disks
        if n in sent and sent[n]!=(size,at) or at>at2+2e9 or size!=size2 and at>at2-2e9: todo[n]=(size,at)
        else:
            sent[n]=(size,at)
            if size!=size2: newer.add(n[:12])
    late=False
    if todo:
        def step(n): stop(); doing["done"]+=n
        doing.update(done=0,of=sum(size for size,_ in todo.values()))
        try:
            with awake("Copying your films"):
                for id,names in sorted(by_id(todo).items(),key=lambda x: -max(todo[n][1] for n in x[1])):
                    filmfile.room(sum(todo[n][0] for n in names),"copy",home)
                    for n in names:
                        stop()
                        try: done=bring_file(OUTDIR/n,home/n,todo[n],step)
                        except FileNotFoundError:
                            if (OUTDIR/n).exists(): raise
                            done=False  # deleted a moment ago
                        if not done: late=True; break  # it changes just now, or its note is damaged: the good copy stays, and so does the note that names the older files
                        sent[n]=todo[n]; newer.discard(id)
        finally: doing.clear()
    if not ready(home): raise missing(home)  # pulled out meanwhile
    why=""
    if not late or all(sent.get(n)==x or n.endswith(".json") and not reads(OUTDIR/n) for n,x in files(OUTDIR).items()): keep(at=time.time())
def step():
    """run(), and what went wrong in words for the page."""
    global why
    with lock:
        was=why
        try: run()
        except Wait: pass
        except Problem as e: why=str(e)
        except OSError as e: print("copies:",repr(e)[:300]); why=f"Slate Studio cannot write to {there()}." if ready(there()) else str(missing(there()))
        if why and why!=was: report.say(f"The films were not copied. {why}")
def work():
    while True:
        kick.wait(EVERY); kick.clear()
        try: stop()
        except Wait: continue
        try: step()
        except Exception as e: print("copies:",repr(e)[:300])
def start(): threading.Thread(target=work,daemon=True).start()

def overdue():
    """For how many days nothing was copied, when that is too long; else 0. After a start there are ten minutes to do it."""
    s=note(); far=time.time()-max(s["at"],s["since"])
    return int(far/86400) if s["folder"] and far>OLD and not doing and time.time()-START>600 else 0
def status():
    """What the Setup page shows. same: the copies are on the disk that they should protect from."""
    s=note(); home=there(s); away=bool(s["folder"]) and not ready(home)
    try: same=bool(s["folder"]) and not away and os.stat(home).st_dev==os.stat(OUTDIR).st_dev
    except OSError: same=False
    return {"folder":s["folder"],"at":s["at"],"away":away,"same":same,"old":time.time()-max(s["at"],s["since"])>OLD,"doing":dict(doing),"why":"" if away else why,"newer":len(newer)}

# ---------------- and back ----------------
def main(names): return next((n for end in (".job.json","_dub.json",".json") for n in names if n==n[:12]+end),"")
def is_here(id, names):
    """Is it on this computer, and can it be read?"""
    m=main(names); return reads(OUTDIR/m) if m else all((OUTDIR/n).is_file() for n in names)
def items():
    """What the folder holds, the last changed first. here: it is on this computer; deleted: it is under Recently deleted."""
    home=there()
    if not ready(home): raise missing(home)
    has=files(home); out=[]
    for id,names in by_id(has).items():
        out.append({"id":id,**trash.told(home,id),"at":max(has[n][1] for n in names)/1e9,"size":sum(has[n][0] for n in names),"here":is_here(id,names),"deleted":trash.at(id).is_dir()})
    return sorted(out,key=lambda x: -x["at"])

def back(ids, say=lambda done,of: None, stop=lambda: None):
    """Bring these back -> {back: how many, failed: [the names of those that could not be read]}. What is here stays as it is; what was only deleted comes out of Recently deleted, as it was then."""
    home=there()
    if place.gone(): raise Problem("The disk with your films is not connected. Connect it, or choose another folder for them under “Your films”. Then bring them back.")
    if not ready(home): raise missing(home)
    has=files(home); of_=by_id(has); ids=[i for i in dict.fromkeys(ids) if i in of_ and not is_here(i,of_[i])]; came=0; failed=[]; done=0
    bin_=[i for i in ids if trash.at(i).is_dir()]; ids=[i for i in ids if i not in bin_]
    for i in bin_:
        with film.lock, dub.lock: ok=trash.back(i)
        if ok: came+=1
        else: failed.append(trash.told(trash.at(i),i)["title"])
    def missing_(n): return not reads(OUTDIR/n) if n.endswith(".json") else not (f:=OUTDIR/n).is_file() or f.stat().st_size!=has[n][0]
    todo={i:[n for n in of_[i] if missing_(n)] for i in ids}; of=sum(has[n][0] for x in todo.values() for n in x); filmfile.room(of,"copy")
    def step(n):
        nonlocal done
        stop(); done+=n; say(done,of)
    for i,names in todo.items():
        new=[]
        try:
            for n in names:
                stop(); to=OUTDIR/n
                if n.endswith(".json") and to.exists(): os.replace(to,to.with_name(f"{n}.damaged-{time.time_ns()}"))  # as config.read_own does
                if not to.exists(): new.append(to)
                if not bring_file(home/n,to,has[n],step): raise Problem(n)
            came+=1
        except BaseException as e:
            for f in new: config.rid(f)  # half a film helps nobody
            if not isinstance(e,(Problem,FileNotFoundError)): raise
            print("copies:",i,repr(e)[:200])
            if not ready(home): raise missing(home)
            failed.append(trash.told(home,i)["title"])
    return {"back":came,"failed":failed}
