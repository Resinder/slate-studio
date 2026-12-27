"""Self-check for the render times that are learned on this computer (times.py). No engine is needed. Run: python test_times.py"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch
TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.OUTDIR.mkdir()  # before the imports below copy them
import film, models, times

GPU="Card A"; models.hardware=lambda: {"gpu":GPU,"vram":0,"ram":0}
SMALL,HD=832*480,1280*720
def restart(): times._known=None
def scene(ctx, **k): s={**film.new_scene(),"visual":"a pier","seconds":5,**k}; ctx["scenes"].append(s); return s

assert times.per("wan",SMALL) is None
for x in (6,5,60,5.5,5.2): times.learn("wan",SMALL,x)
restart(); assert times.per("wan",SMALL)==5.5  # kept, and one slow render does not spoil it
for x in (4,4,4): times.learn("wan",SMALL,x)
assert times.per("wan",SMALL)==4 and len(json.loads(times.NOTE.read_text())["took"]["wan|-1"])==times.KEEP  # the old ones go
assert times.per("wan",480*832)==4 and times.per("wan",HD)==4 and times.per("ltx-2",SMALL) is None  # another size of the same model is nearer than another card
times.learn("wan",HD,9); assert times.per("wan",HD)==9 and times.per("wan",SMALL)==4

# whose card it is
GPU=""; restart(); assert times.per("wan",HD)==9; times.learn("wan",HD,9)  # nobody can say now
GPU="AMD graphics card"; restart(); assert times.per("wan",HD)==9
GPU="Card B"; restart(); assert times.per("wan",HD) is None; times.learn("wan",HD,2); restart(); assert times.per("wan",HD)==times.per("wan",SMALL)==2
GPU="Card C"; times.learn("ltx-2",HD,7); assert times.per("wan",HD) is None and times.per("ltx-2",HD)==7  # the engine names another one than the system did

# a broken file is ignored, and written anew
for bad in (b"",b"\0"*50,b"\xff{",b"[]",b'{"card":"Card C"}',b'{"card":1,"took":{"wan|0":[3]}}',b'{"card":"Card C","took":[1]}',b'{"card":"Card C","took":{"wan|0":["3"],"wan|1":[NaN],"wan|2":[-1],"wan|3":[],"wan|4":"9"}}'):
    times.NOTE.write_bytes(bad); restart(); assert times.per("wan",HD) is None, bad
times.learn("wan",HD,3); restart(); assert times.per("wan",HD)==3

# a disk that is full does not lose the clip
put=times.put
def full(*a): raise OSError("disk full")
times.put=full; times.learn("wan",HD,3); times.put=put

# what the page says of a film
times.NOTE.unlink(); restart(); models.has=lambda sid: sid in ("video","quick")
ctx={"fid":"0"*12,"settings":{**film.DEFAULTS},"scenes":[],"cast":[]}; s=scene(ctx); w,h=film.frame_size(ctx); units=5*16*w*h/1e6
assert film.guessed(ctx,[s]) and not film.guessed(ctx,[]) and not film.guessed(ctx,[{**s,"photo":"x.png"}]) and abs(film.cost(ctx,s)-units*film.RATE)<.01
times.learn("wan",w*h,10); assert not film.guessed(ctx,[s]) and abs(film.cost(ctx,s)-units*10)<.01
ctx["settings"]["vidmodel"]="ltx-2"; assert film.guessed(ctx,[s]) and film.cost(ctx,s)==5*film.FIRST["ltx-2"]  # each model by itself
print("ok: times")
