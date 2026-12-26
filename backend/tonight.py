"""Slate Studio — tonight: the films that are made one after another while nobody uses the computer, in DATA/tonight.json. What came of it is told by night.py; web/nights.py does the work.
{on, from: not before (seconds since 1970, 0: at once), back: stop when somebody uses the computer again, films: [{fid, state: waiting | making | failed, tries: how often it began without coming to an end, why}]}. A film that is ready leaves the list."""
import json, threading
import config

TRIES = 3  # a film during which the computer or Slate stopped so often is left out, or it would keep the others waiting for ever
lock = threading.RLock()

def path(): return config.DATA/"tonight.json"
def load():
    with lock: return {"on":False,"from":0,"back":True,"films":[],**config.read_own(path(),{})}
def save(s): config.DATA.mkdir(parents=True,exist_ok=True); config.put(path(),json.dumps(s,ensure_ascii=False).encode("utf-8","replace"))
def change(fid, state, why="", tries=None):
    """Set how it stands with one film; "" takes it out."""
    with lock:
        s=load(); s["films"]=[x for x in s["films"] if x["fid"]!=fid or state]
        for x in s["films"]:
            if x["fid"]==fid: x.update(state=state,why=why,tries=x["tries"] if tries is None else tries)
        save(s)
def making(): return next((x["fid"] for x in load()["films"] if x["state"]=="making"),None)
