"""Slate Studio — quality: the one choice for a new film, instead of a size, fine detail and sound effects each on their own. It says what a choice sets and how long the film then takes on this
computer. A film keeps only the settings, so everything can still be changed one by one; whoever names no quality (the API, a preset) gets film.DEFAULTS as before."""
import math
import film, models, times
from config import FORMATS

KINDS = ("quick","good","best")
HD = 1280*720      # pixels that Best animates
RAM, VRAM = 30, 15 # GB that takes; a computer with 32 GB and a card with 16 GB report a little less
GB = 2**30

def short_of():
    """What this computer lacks for Best: "ram", "vram" or "". What nobody can tell is in nobody's way."""
    hw=models.hardware(); return "ram" if 0<hw["ram"]<RAM*GB else "vram" if 0<hw["vram"]<VRAM*GB else ""
def larger(w, h):
    """The format settings for the same shape in HD, or {} when it is that large already."""
    if w*h>=.95*HD: return {}
    near=next((k for k,(a,b) in FORMATS.items() if a*b==HD and abs(a/b/(w/h)-1)<.05),None)
    if near: return {"fmt":near}
    k=math.sqrt(HD/(w*h)); return {"fmt":"Custom","cw":int(w*k)//16*16,"ch":int(h*k)//16*16}  # multiples of 16 for Wan
def settings(kind, st):
    """The settings of a new film with this quality; st: the ones chosen for it so far. Without a model the rest of the choice still counts. Best is Good where the computer cannot do it."""
    if not kind: return st
    if kind=="quick": return {**st,"upscale":"None","detail":False,"sfx":False}
    hd=larger(*film.frame_size({"settings":{**film.DEFAULTS,**st}})) if kind=="best" and not short_of() else {}
    return {**st,"upscale":"1080p","detail":models.has("detail"),"sfx":models.has("effects"),**hd}

def told(st, mode, seconds):
    """[{id, seconds, guessed, short, detail, sfx, size}] for no quality ("", what the settings say) and each kind. seconds: how long each scene gets; none: the time is None.
    short: what the computer lacks for it. guessed: something in it was never measured on this card, or not in this size. A film that is not written yet: one line and one sound a scene."""
    out=[]; seconds=[max(1,min(60,s)) for s in seconds]
    for kind in ("",*KINDS):
        ctx={"fid":"0"*12,"title":"","synopsis":"","style":"","mode":mode,"cast":[],"tunes":[],"settings":{**film.DEFAULTS,**settings(kind,st)},
             "scenes":[film.new_scene(visual="a place",sound="wind",narration=f"Line {n}.",seconds=s) for n,s in enumerate(seconds)]}
        now=ctx["settings"]; w,h=film.frame_size(ctx); s=ctx["scenes"][:1]
        far=bool(s) and (film.guessed(ctx,s) or not times.measured(film.timed(ctx,s[0]),w*h) or film.finer(ctx) and times.per("detail",w*h) is None)
        out.append({"id":kind,"seconds":film.estimate(ctx) if s else None,"guessed":far,"short":short_of() if kind=="best" else "","detail":bool(film.finer(ctx)),"sfx":now["sfx"],"size":now["upscale"]})
    return out
