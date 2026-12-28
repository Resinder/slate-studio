"""Slate Studio — levels of reality: which scenes are now, which are a memory, which are only imagined. A level is an entry of the film (ctx["levels"]) that the user makes, changes and removes:
{id, name, style: how its scenes are drawn instead of the film's style, finish: its tone instead of the film's (finish.LOOKS), sound: what everything in it is heard through (VOICE_EFFECTS)}.
What is empty is as in the film. A scene names its level by the id; without one it is now, and the film as it always was. Tone and sound are laid on when the film is put together, so only another style draws scenes again."""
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
def style(ctx, s): return of(ctx,s).get("style") or ctx["style"]
def look(ctx, s): return of(ctx,s).get("finish") or ctx["settings"]["finish"]
def sound(ctx, s): return VOICE_EFFECTS.get(of(ctx,s).get("sound"),"")
def world(ctx, s):
    """Scenes of different worlds are meant to look different: their colours are not matched, and nobody compares them. "": that of the film."""
    l=of(ctx,s); return l["id"] if l.get("style") or l.get("finish") else ""
def key(ctx):
    """What the finished file has of the levels; None when no scene has one that changes it, so that older films stay up to date."""
    all_=[[world(ctx,s),of(ctx,s).get("finish",""),of(ctx,s).get("sound","")] for s in ctx["scenes"]]; return all_ if any(map(any,all_)) else None
