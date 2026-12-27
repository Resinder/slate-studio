"""Self-check for copies.py: what was made is copied to another folder, wiped here, brought back, and is the same. Run: python test_copies.py"""
import hashlib, json, os, shutil, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); import config, scratch
TMP=scratch.folder().resolve(); HERE=TMP/"slate/backend"; HERE.mkdir(parents=True); FAR=TMP/"nas"
config.HERE=config.FILMS=HERE; config.DATA=TMP/"slate/data"; config.OUTDIR=HERE/"outputs"; config.OUTDIR.mkdir(); config.AWAY=None; config.SETTINGS.clear()
import copies, place, trash
import models as M
from fastapi import HTTPException
from web import files as web_files, jobs, studio

studio.outdated=lambda: False; A,B,C,D="a"*12,"b"*12,"c"*12,"d"*12; OUT=config.OUTDIR; HOME=FAR/copies.NAME; OLD=time.time()-9000
def put(name, data, at=OLD, d=OUT):
    f=d/name; f.write_bytes(data if isinstance(data,bytes) else json.dumps(data).encode()); os.utime(f,(at,at)); return f
def film(id, title, at=OLD): put(f"{id}.job.json",{"fid":id,"title":title,"mode":"film","scenes":[],"settings":{}},at)
def tree(d): return {f.name:(hashlib.sha256(f.read_bytes()).hexdigest(),round(f.stat().st_mtime)) for f in d.iterdir() if f.name!=copies.MARK}
def refused(fn, *a):
    try: fn(*a)
    except (M.Problem,copies.Problem) as e: return str(e)
    raise AssertionError("not refused")
def again(): copies.sent.clear(); copies.newer.clear()  # as after a start
def wipe():
    for f in OUT.iterdir(): f.unlink()

# ---- the folder ----
assert "whole path" in refused(copies.choose,"nas") and "Slate Studio itself" in refused(copies.choose,HERE/"x") and "Slate Studio itself" in refused(copies.choose,HERE.parent)
copies.step(); assert not copies.why and not copies.status()["folder"] and not copies.overdue()
copies.choose(f' "{FAR}" '); assert copies.status()["folder"]==str(FAR) and copies.status()["same"] and copies.kick.is_set()
copies.choose(HOME); assert copies.status()["folder"]==str(FAR)  # the folder inside, as somebody on another computer may choose it

# ---- what is made is copied, once ----
film(A,"The lighthouse"); put(f"{A}_s1_take.mp4",b"take"*3_000_000); put(f"{A}_post.json",{"cover":None}); put(f"{B}.json",{"kind":"picture","title":"A cat"}); put(f"{B}.png",b"png"); film(C,"Deleted")
for n in ("lib_x.png",f"{A}_x.mp4.tmp",f"{A}_empty.mp4"): put(n,b"" if "empty" in n else b"x")
mine={n:x for n,x in tree(OUT).items() if copies.OURS.fullmatch(n) and not n.endswith(".tmp") and "empty" not in n}
copies.step(); assert not copies.why,copies.why
assert tree(HOME)==mine and len(mine)==6 and time.time()-copies.status()["at"]<60 and not copies.doing
made=[]; whole=copies.bring_file
def counted(a, b, *x): made.append(a.name); return whole(a,b,*x)
copies.bring_file=counted
copies.step(); again(); copies.keep(at=OLD-1e6); copies.step(); assert not made  # nothing twice, also after a start
film(A,"The lighthouse at night",OLD+60); put(f"{A}_s1_new.mp4",b"new"); copies.step(); assert made==[f"{A}_s1_new.mp4",f"{A}.job.json"],made  # the note last
film(A,"The lighthouse at nighT",OLD+61); copies.step(); assert b"nighT" in (HOME/f"{A}.job.json").read_bytes()  # as long as before, a second later

# ---- a damaged note does not take the place of the good one, and what another computer changed later stays ----
good=(HOME/f"{A}.job.json").read_bytes(); put(f"{A}.job.json",b"\0"*50,OLD+90); copies.step(); assert (HOME/f"{A}.job.json").read_bytes()==good and not copies.why
film(A,"The lighthouse at nighT",OLD+61); put(f"{B}.json",{"kind":"picture","title":"Changed elsewhere"},time.time(),HOME); again(); copies.step()
assert b"elsewhere" in (HOME/f"{B}.json").read_bytes() and copies.status()["newer"]==1

# ---- it waits while something is made, and is not at the end then ----
was=copies.note()["at"]; film(D,"Another"); put(f"{D}_t.mp4",b"d"*20_000_000); busy=M.busy; n=[0]
def soon(): n[0]+=1; return n[0]>4
M.busy=soon; copies.step(); assert not (HOME/f"{D}.job.json").exists() and not list(HOME.glob("*.moving")) and copies.note()["at"]==was and not copies.why and not copies.doing
M.busy=busy; copies.let_go(); copies.step(); assert not (HOME/f"{D}.job.json").exists(); copies.rest=0; copies.step(); assert (HOME/f"{D}.job.json").is_file()

# ---- nothing is deleted there ----
assert web_files.delete_item(C)=={"ok":True}; copies.rest=0; again(); copies.step(); assert (HOME/f"{C}.job.json").is_file()
at={x["id"]:x for x in copies.items()}; assert at[C]["deleted"] and not at[C]["here"] and at[A]["here"] and at[A]["title"]=="The lighthouse at nighT" and at[A]["kind"]=="film" and at[B]["kind"]=="picture"

# ---- the disk is not connected: said, and nothing is written in its place ----
film(D,"Another one",OLD+5); os.rename(FAR,TMP/"off"); HOME.mkdir(parents=True); copies.step(); assert "not there" in copies.why and not list(HOME.iterdir()) and copies.status()["away"] and "not there" in refused(copies.items)
shutil.rmtree(FAR); os.rename(TMP/"off",FAR); copies.step(); assert not copies.why and not copies.status()["away"]
copies.keep(at=time.time()-5*86400,since=1); assert copies.status()["old"] and copies.overdue()==0; copies.START-=700; assert copies.overdue()==5 and studio.health()["uncopied"]==5
again(); copies.step(); assert not copies.overdue()

# ---- wiped here, or another computer: everything comes back, the same to the byte ----
def job(ids):
    j=studio.setup_copies_back(ids)["job_id"]
    while jobs.JOBS[j]["status"]=="running": time.sleep(.02)
    assert jobs.JOBS[j]["status"]=="done",jobs.JOBS[j]; return jobs.JOBS[j]["result"]
wipe(); shutil.rmtree(trash.DIR); (config.DATA/"copies.json").unlink(); again(); copies.choose(FAR); far=tree(HOME)
copies.step(); assert tree(HOME)==far  # an empty Slate changes nothing there
assert {x["id"]:x["here"] for x in studio.setup_copies_all()["items"]}==dict.fromkeys((A,B,C,D),False)
assert job([A])=={"back":1,"failed":[]} and set(tree(OUT))=={n for n in far if n.startswith(A)}
assert job([A,B,C,D])=={"back":3,"failed":[]} and tree(OUT)==far; made.clear(); again(); copies.step(); assert not made

# ---- what is here stays; a damaged film comes back with the damaged note beside it; a deleted one as it was when it was deleted ----
film(A,"Mine, changed",OLD+500); assert job([A])["back"]==0 and b"Mine, changed" in (OUT/f"{A}.job.json").read_bytes()
put(f"{A}.job.json",b"\0\0",OLD+600); assert job([A])["back"]==1 and (OUT/f"{A}.job.json").read_bytes()==good and len(list(OUT.glob("*.damaged-*")))==1
film(D,"Changed, then deleted",OLD+700); assert trash.put(D) and job([D])["back"]==1 and b"then deleted" in (OUT/f"{D}.job.json").read_bytes() and not trash.at(D).is_dir()

# ---- one that is damaged there is named, the others come, and nothing half stays ----
wipe(); put(f"{B}.json",b"{",OLD,HOME); got=job([A,B]); assert got["back"]==1 and len(got["failed"])==1 and not list(OUT.glob(f"{B}*")) and not list(OUT.glob("*.moving"))
os.rename(FAR,TMP/"off")
try: studio.setup_copies_all(); raise AssertionError
except HTTPException as e: assert e.status_code==409 and "not there" in e.detail
copies.choose(""); assert not copies.status()["folder"] and (TMP/"off"/copies.NAME).is_dir()
print("ok: copies")
