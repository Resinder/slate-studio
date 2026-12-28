"""Slate Studio — onward: one thing is different from a scene on, or in all scenes: how somebody or something looks, who or what is there in its place, or a voice.
change() does it to the film it is given. The list that the user sees first is made by doing it to a copy (told), so nothing else can happen than what the list says."""
import copy, json, re
import film, library, planner

WHAT = ("look","who","voice")
WRITTEN = ("visual","action","blocking","ending","sound")  # here a name is only for the models and the writer. What is said out loud stays
TELLER = "narrator"  # who speaks without being in the cast

def renamed(ctx, old, new, text):
    """The text with the new name in the place of the old one. A longer name with the old one in it is somebody else's: "Young Kaya" is not "Kaya"."""
    names=[c["name"] for c in ctx["cast"] if c["name"]]; mine={old["name"]}; first=old["name"].split()[0]
    if old["kind"]=="person" and first!=old["name"] and planner.named(old,first,ctx["cast"]): mine.add(first)
    row=sorted({*names,*mine},key=len,reverse=True); return re.sub(r"(?<!\w)(?:"+"|".join(map(re.escape,row))+r")(?!\w)",lambda m: new["name"] if m[0] in mine else m[0],text)

def swapped(ctx, s, old, new):
    """The scene with the new one wherever it names the old one: in the cast, as who speaks, on the stage, and in whatever else its content says by id."""
    mine={k:s[k] for k in planner.normalize_scene(s) if k in s}; mine=json.loads(json.dumps(mine).replace(f'"{old["id"]}"',f'"{new["id"]}"')); mine["off"]=[i for i in mine["off"] if i!=new["id"]]
    if old["name"] and new["name"]:
        for k in WRITTEN: mine[k]=renamed(ctx,old,new,mine[k])
    return {**s,**mine}

def stays(ctx, s, what, member, new):
    """Why nothing can change in this scene, or ""."""
    if what=="voice": return "recording" if film.recording(s) else ""
    if film.own_take(s): return "video"
    if s["own"]: return "picture"
    return "both" if new and new["id"] in s["cast"] else ""

def change(ctx, what, member, to, scene, every=False):
    """what: look (to: one of its looks in the film or in the library, "" as usual), who (to: somebody of the cast, or an entry of the library) or voice (member: TELLER for the narrator; to: an entry of the library, "" the usual one).
    -> (the ids of the scenes it is meant for, {id: why it stays}, the id of the scene that begins with a cut now, or "")."""
    if what not in WHAT: raise ValueError("unknown choice")
    at=next((i for i,s in enumerate(ctx["scenes"]) if s["id"]==scene),None)
    if at is None: raise KeyError(scene)
    row=ctx["scenes"][0 if every else at:]; c=None if what=="voice" and member==TELLER else film.member(ctx,member); new=None
    if what=="voice":
        if c and c["kind"]!="person": raise ValueError("Only a person can have a voice.")
        voice=None
        if to:
            e=library.get(to); s=e["sample"]
            if not s or s.get("air"): raise ValueError("There is no voice in this entry.")
            if every: library.to_film(ctx,to,c["id"] if c else "",True)
            else:
                had=next((v["wav"] for x in ctx["scenes"] for v in (x.get("voiced") or {}).values() if v.get("of")==s["wav"] and (film.OUTDIR/v["wav"]).is_file()),None)  # the same voice once more: its lines are still right
                voice={**{k:v for k,v in s.items() if k!="credits"},"name":e["name"],"speed":e["speed"],"of":s["wav"],"wav":had or film.keep_picture(ctx,"voice",library.folder(to)/s["wav"])}
                if s.get("credits"): film.keep_credit(ctx,voice["wav"],s["credits"])
        for s in row:
            s["voiced"]={**{k:v for k,v in (s.get("voiced") or {}).items() if k!=member},**({member:voice} if voice else {})}
        heard=[s for s in row if any((film.says(ctx,x) or {"id":TELLER})["id"]==member for x in film.turns(s))]
        why={s["id"]:x for s in heard if (x:=stays(ctx,s,what,c,None))}; return [s["id"] for s in heard],why,""
    if what=="look":
        if to: library.one_look(ctx,c["id"],to)
    else:
        if to==c["id"] or to==c.get("saved"): raise ValueError("This is the same one.")
        new=next((x for x in ctx["cast"] if x["id"]==to or x.get("saved")==to),None)
        if (new or library.get(to))["kind"]!=c["kind"]: raise ValueError("Choose a person for a person, a place for a place and a thing for a thing.")
        if not new: library.to_film(ctx,to); new=ctx["cast"][-1]
    meant=[s for s in row if c["id"] in s["cast"]]; why={s["id"]:x for s in meant if (x:=stays(ctx,s,what,c,new))}; cut=""; scenes=[]
    for i,s in enumerate(ctx["scenes"]):
        if not any(s is x for x in meant) or s["id"] in why: scenes.append(s); continue
        x=swapped(ctx,s,c,new) if new else {**s,"wears":{**{k:v for k,v in (s.get("wears") or {}).items() if k!=c["id"]},**({c["id"]:to} if to else {})}}
        if i and i==at and not every and s["continues"] and c["id"] in ctx["scenes"][i-1]["cast"] and (new or (s.get("wears") or {}).get(c["id"],"")!=to): x["continues"]=False; cut=s["id"]  # nobody changes a coat in the middle of a shot
        scenes.append(x)
    film.edit(ctx,{"scenes":copy.deepcopy(scenes)})
    for s in ctx["scenes"] if new else ():  # who stands where in the user's own sketch is no field of the page
        if s["id"] not in why and any(s["id"]==x["id"] for x in meant) and s.get("sketch"): s["sketch"]["who"]=[new["id"] if i==c["id"] else i for i in s["sketch"]["who"]]
    return [s["id"] for s in meant],why,cut

def told(ctx, *asked):
    """What change() would do, for the page: {scenes: [{id, again: picture (drawn and filmed), clip (filmed) or "", lines: how many are spoken again, cut, new: it is not made yet, same: it is like this already, why: it stays}], sec: how much longer the film takes to make, guessed}. The film stays as it is."""
    after=copy.deepcopy(ctx)
    try:
        meant,why,cut=change(after,*asked); rows=[]; again=[]
        for was,s in zip(ctx["scenes"],after["scenes"]):
            redo=film.to_render(after,s) and not film.to_render(ctx,was); lines=spoken(after,s)-spoken(ctx,was)
            if redo: again.append(s)
            if not (redo or lines>0 or s["id"] in meant): continue
            rows.append({"id":s["id"],"again":"" if not redo else "picture" if was["image"] and not s["image"] else "clip","lines":max(0,lines),"cut":s["id"]==cut,"new":film.to_render(ctx,was) or asked[0]=="voice" and spoken(ctx,was)>0,"same":content(ctx,was)==content(after,s),"why":why.get(s["id"],"")})
        return {"scenes":rows,"sec":round(max(0,film.estimate(after)-film.estimate(ctx))),"guessed":film.guessed(after,again)}
    finally:
        for f in film.shows(after)-film.shows(ctx):
            if f.startswith(ctx["fid"]+"_"): film.discard(f)
def content(ctx, s): return [s["cast"],s.get("wears"),s["continues"],[film.voice_of(ctx,x)[1:] for x in film.turns(s)]]
def spoken(ctx, s):
    """How many of the scene's lines have to be spoken before the film is finished."""
    if not ctx["settings"]["narrate"] or film.recording(s): return 0
    had=[n["key"] for n in film.recorded(s)]; return sum(film.narr_key(ctx,x) not in had for x in film.turns(s))
