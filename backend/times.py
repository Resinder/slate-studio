"""Slate Studio — times: how long this graphics card takes to animate, learned from real renders and kept over a restart in
data/times.json: {card, took: {"model|size class": [seconds per unit of the last renders]}}. Which unit, film.cost knows."""
import json, math, statistics, threading
import models
from config import *

KEEP = 5  # so many last renders count, by the middle one: one slow render does not spoil it
NOTE = DATA/"times.json"
lock = threading.Lock(); _known = None  # {card, took}, once it was read

def card():
    """"" when nobody can name it now: that is no other card. On Linux the system has one name for all of AMD's, the engine tells them apart."""
    name=models.hardware().get("gpu") or ""; return "" if name=="AMD graphics card" else name
def _read():
    """What was learned on this card. A damaged file is ignored: it is only measured again."""
    global _known
    if _known is None:
        try:
            d=json.loads(NOTE.read_text(encoding="utf-8")); was=d["card"]; took={k:v[-KEEP:] for k,v in d["took"].items() if v and all(type(x) in (int,float) and 0<x<1e6 for x in v)}
            if not isinstance(was,str): raise ValueError(was)
        except (OSError,ValueError,KeyError,TypeError,AttributeError): was,took="",{}
        now=card(); _known={"card":now or was,"took":took if not (now and was) or now==was else {}}
    return _known
def _key(model, area): return f"{model}|{round(math.log2(area/1e6))}"  # a class ends where the picture has twice the pixels

def learn(model, area, per):
    """per: seconds per unit of a render that has just ended."""
    global _known
    models.hardware.at=0; now=card()  # the engine runs now, so it is the one to say which card it uses
    with lock:
        d=_read(); took=d["took"] if not (now and d["card"]) or now==d["card"] else {}; k=_key(model,area)
        _known={"card":now or d["card"],"took":{**took,k:[*took.get(k,[]),round(per,4)][-KEEP:]}}
        try: DATA.mkdir(parents=True,exist_ok=True); put(NOTE,json.dumps(_known).encode())
        except OSError as e: print("cannot keep the render times:",e)  # no reason to lose the clip
def per(model, area):
    """Seconds per unit, or None when this model was never measured here. A size that was not is taken from the others of the model."""
    with lock: took=_read()["took"]
    got=took.get(_key(model,area)) or [x for k,v in took.items() if k.rsplit("|",1)[0]==model for x in v]
    return statistics.median(got) if got else None
def measured(model, area):
    """Was this model measured here in this size? A larger picture takes longer than its pixels say."""
    with lock: return bool(_read()["took"].get(_key(model,area)))
