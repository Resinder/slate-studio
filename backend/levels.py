"""Slate Studio — levels of reality: which scenes are now, which are a memory, which are only imagined. A level is an entry of the film (ctx["levels"]) that the user makes, changes and removes:
{id, name, style: how its scenes are drawn instead of the film's style, finish: its tone instead of the film's (finish.LOOKS), sound: what everything in it is heard through (VOICE_EFFECTS)}.
What is empty is as in the film. A scene names its level by the id; without one it is now, and the film as it always was. Tone and sound are laid on when the film is put together, so only another style draws scenes again.
Here is also which style a scene is drawn in: its own words (s["style"]), else those of its level, else the film's; and how far it has turned into another one: s["turn"] = {style: the other one, from, until: how much of it there is in
the first and in the last picture (STEPS), first: what goes ahead}. The same share at both ends is one step of a turn over several scenes, two shares are a turn inside the shot."""
import re
import finish
from config import VOICE_EFFECTS

MOST = 12
START = [{"id":"000001","name":"Memory","style":"","finish":"vintage","sound":"far away"},{"id":"000002","name":"Imagined","style":"","finish":"cool thriller","sound":"large room"}]  # what a film begins with; changed and removed like the user's own

def checked(given):
    """The levels from a page or a file, with nothing but what belongs there."""
    if not isinstance(given,list): raise ValueError("levels come as a list")
    out={}
    for x in given[:MOST]:
        if re.fullmatch("[0-9a-f]{6}",i:=str(x.get("id",""))): out.setdefault(i,{"id":i,"name":" ".join(str(x.get("name") or "").split())[:40],"style":str(x.get("style") or "").strip()[:1000],
            "finish":f if (f:=x.get("finish")) in [*finish.LOOKS] else "","sound":w if (w:=x.get("sound")) in [*VOICE_EFFECTS] else ""})
    return list(out.values())
def of(ctx, s):
    """The level of this scene; {} is now."""
    return next((l for l in ctx.get("levels",[]) if l["id"]==s.get("level")),{}) if s.get("level") else {}
def begun(ctx, s):
    """The style the scene is in, before it turns into another."""
    return s.get("style") or of(ctx,s).get("style") or ctx["style"]
def style(ctx, s):
    """The style its first picture is drawn in. A picture on the way to another one is drawn in the first style, and then again from that: see mixed()."""
    t=s.get("turn"); return t["style"] if t and t["from"]==100 else begun(ctx,s)

STEPS = (0,25,50,75,100)  # percent of the other style. No finer: the picture model is told in words, and there are no more words than these that it tells apart
HOW = {0:"Draw {} wholly in style one.", 25:"Draw {} still in style one, but already with the colours and the light of style two.", 50:"Draw {} half way between the two: the proportions and the depth of style one, the surfaces and the colours of style two.",
       75:"Draw {} in style two, but keep the real proportions and the depth of style one.", 100:"Draw {} wholly in style two."}
FIRST = ("","place","people")
def turned(x):
    """A turn from a page or a file, with nothing but what belongs there; {}: the scene stays in its style."""
    if not isinstance(x,dict) or not (to:=str(x.get("style") or "").strip()[:1000]): return {}
    a,b=(min(STEPS,key=lambda step: abs(step-float(x.get(k) or 0))) for k in ("from","until")); return {"style":to,"from":a,"until":max(a,b),"first":x["first"] if x.get("first") in FIRST else ""}
def going(s):
    """The turn as far as it shows; {} also for a scene that is only its beginning, with nothing of the other style in it yet."""
    t=s.get("turn") or {}; return t if t.get("until") else {}
def step(s):
    """Is its first picture on the way between two styles?"""
    return bool(s.get("turn")) and 0<s["turn"]["from"]<100
def turns(s):
    """Does it turn while it is seen?"""
    return bool(s.get("turn")) and s["turn"]["from"]<s["turn"]["until"]
def mixed(turn, share, one, two):
    """The words for a picture with this share of the other style. What goes ahead is done when the other begins."""
    if share==100: return f"Draw all of it in this style: {two}"
    place,people=(share,share) if not turn["first"] else (min(100,2*share),max(0,2*share-100))[::1 if turn["first"]=="place" else -1]
    how=HOW[share].format("all of it") if place==people else f"{HOW[place].format('the place and everything in it')} {HOW[people].format('the people')}"
    return f"Style one: {one}. Style two: {two}. {how}".rstrip(".")
def look(ctx, s): return of(ctx,s).get("finish") or ctx["settings"]["finish"]
def sound(ctx, s): return VOICE_EFFECTS.get(of(ctx,s).get("sound"),"")
def world(ctx, s):
    """Scenes of different worlds are meant to look different: their colours are not matched, and nobody compares them. "": that of the film."""
    l=of(ctx,s); t=going(s); return ":".join(x for x in (l["id"] if l.get("style") or l.get("finish") else "",s.get("style"),t and f"{t['style']} {t['from']} {t['until']}") if x)
def key(ctx):
    """What the finished file has of the levels; None when no scene has one that changes it, so that older films stay up to date."""
    all_=[[world(ctx,s),of(ctx,s).get("finish",""),of(ctx,s).get("sound","")] for s in ctx["scenes"]]; return all_ if any(map(any,all_)) else None
