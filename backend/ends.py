"""Slate Studio — how an episode of a series begins and ends: "previously", the opening, the end credits and "next time".
All of it is ordinary scenes of the film, so that they can be cut, moved and changed like any other; `part` says what a scene is and `came` where it is from: [film, scene], or [entry, its mark] for one that the series keeps.
A series keeps the scenes of its opening and its end credits as entries, see series.entry; their clips are in DATA/series/. An entry without a clip is words on black."""
import hashlib, json, re, shutil, uuid
import cv2
import numpy as np
import film, origin, planner, projects, series
import pipeline as P
from config import DATA, LANG_NAMES, OUTDIR, rid

PARTS = film.PARTS  # recap and opening stand at the beginning of a film, the others at its end, in this order
KEPT = ("opening","credits")
MOST = 12  # scenes in one part
GLIMPSE = 3  # seconds of a scene in which nobody says anything
SAYS = {"recap":{"en":"Previously","tr":"Önceki bölümlerde","es":"Anteriormente","de":"Was bisher geschah","fr":"Précédemment","it":"Negli episodi precedenti","pt":"Anteriormente","ru":"В предыдущих сериях","ja":"これまでのあらすじ","zh":"前情提要","ar":"في الحلقات السابقة","hi":"अब तक"},
        "next":{"en":"Next time","tr":"Gelecek bölümde","es":"En el próximo episodio","de":"Nächstes Mal","fr":"Prochainement","it":"Nel prossimo episodio","pt":"No próximo episódio","ru":"В следующей серии","ja":"次回","zh":"下集预告","ar":"في الحلقة القادمة","hi":"अगली बार"}}
def says(part, lang): return SAYS[part].get(lang,SAYS[part]["en"])

def root(ctx): return (ctx.get("root") or {}).get("film") or ctx["fid"]
def named(ctx):
    """The name of the series that this film is an episode of, "" for none. Every answer that shows a film asks this, so it opens no other film."""
    here=projects.all_(); of_=here.get(root(ctx)); name=here.get(ctx["fid"]) or of_
    return name if ctx["mode"]!="ad" and name==of_ and name in series.all_() and film.manifest(root(ctx)).is_file() else ""
def of(ctx):
    """(the name of the series, its episodes, which of them this film is), or ("",[],0) when it is in none. A version of an episode counts as that episode."""
    if not (name:=named(ctx)): return "",[],0
    films=series.episodes(name); n=next((n for n,x in enumerate(films) if x["fid"]==root(ctx)),None)
    return ("",[],0) if n is None else (name,films,n)
def told(ctx, s): return " ".join(x["narration"] for x in film.turns(s))
def mark(e): return hashlib.sha1(json.dumps(e,sort_keys=True).encode()).hexdigest()[:12]

def fill(text, name, n, ctx):
    """The words of the series with what is true for this episode."""
    who="\n".join(c["name"] for c in ctx["cast"] if c["kind"]=="person" and c["name"]); return re.sub(r"\{(series|episode|title|cast)\}",lambda m: {"series":name,"episode":str(n),"title":ctx["title"],"cast":who}[m[1]],text)

# ---------------- a scene as a file, and back ----------------
def voice(ctx, s, t):
    """(from, to) in seconds of the whole clip: when somebody speaks in this take, or None."""
    if not (ctx["settings"]["narrate"] and film.current(ctx,s)): return None
    i=ctx["scenes"].index(s); sec=s["narr"]["sec"]; at,skip=film.placed(t,sec,film.length(t),bool(film.mixes(ctx)[i][0])); return film.ends(t)[0]+at-skip,film.ends(t)[0]+at-skip+sec
def pack(ctx, s, out):
    """The take that a scene shows, whole, with everything that is heard in it, as one mp4. Returns {talk: when somebody speaks, by: what made it}."""
    t=film.take(ctx,s); sec=t["sec"]; talk=voice(ctx,s,t); laid=[]; at=0.
    def lay(wav, a, long, loud=1.):
        nonlocal at; skip=max(0,-a); a=max(0,a); long=min(long-skip,sec-a)
        if long>0: laid.extend([(None,a-at),(OUTDIR/wav,long,skip,loud)]); at=a+long
    if talk: lay(s["narr"]["wav"],talk[0],talk[1]-talk[0])
    own=film.clip_sound(t,s); x=not own and ctx["settings"]["sfx"] and film.effect(ctx,s)
    if own: lay(own,0,sec,s["vol"]/100)
    elif x: lay(x["wav"],0,sec,.7*s["vol"]/100)
    wav=out.with_suffix(".wav")
    try:
        heard=P.build_track(laid,sec,wav) if laid else None
        P.ff("-i",OUTDIR/t["clip"],*(["-i",heard] if heard else []),"-map","0:v:0",*(["-map","1:a:0","-c:a","aac","-b:a","192k"] if heard else []),"-c:v","copy",out)
    finally: rid(wav)
    who=film.seen_from(ctx,s,t)
    if src:=origin.source(who): origin.put(out,src)
    if not talk and film.speech(t,s): talk=film.ends(t)[0],sec-film.ends(t)[1]
    return {"talk":talk,"by":film.taken_by(ctx,s,t)}
def black(ctx):
    w,h=film.frame_size(ctx); f=OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}.png"; f.write_bytes(cv2.imencode(".png",np.zeros((h,w,3),np.uint8))[1].tobytes()); return f.name
def clip_scene(ctx, raw, name, by, **more):
    """A new scene of this film that shows the video raw, which is taken away."""
    try: new=film.prepare(ctx,"picture",raw,name)
    finally: rid(raw)
    s=film.new_scene(visual=name[:200],**more); s.update(image=new["image"],own=True,shape={new["image"]:new["take"]["shape"]},takes=[new["take"]],take=0)
    for f in (new["image"],new["take"]["source"]): film.keep_credit(ctx,f,by)
    return s
def raw_file(ctx): return OUTDIR/f"{ctx['fid']}_{uuid.uuid4().hex[:6]}_upload.mp4"

def around(t, a, b):
    """Show the seconds a to b of a clip, as far as it has them."""
    film.trim(t,(max(0,a),max(0,t["sec"]-b)))
def glimpse(ctx, src, sid, part, line):
    """A scene of another episode as a scene of this one: what is said in it, or as long as the line over it takes."""
    s=next((s for s in src["scenes"] if s["id"]==sid),None); t=s and film.take(src,s)
    if not t: raise KeyError(sid)
    raw=raw_file(ctx); got=pack(src,s,raw); n=clip_scene(ctx,raw,s["visual"] or src["title"],got["by"],narration=line); a,b=film.ends(t); b=t["sec"]-b; talk=got["talk"]
    n.update(part=part,came=[src["fid"],sid],speech=bool(talk),mute=bool(line))
    if talk and not line: around(n["takes"][0],talk[0]-.3,talk[1]+.4)
    else: long=max(GLIMPSE,len(line)/12+1); mid=(a+b)/2; a=max(0,min(mid-long/2,t["sec"]-long)); around(n["takes"][0],a,a+long)
    return n
def kept_scene(ctx, e, part, name, n):
    """An entry of the series as a scene of this film."""
    text={"text":fill(e["text"],name,n,ctx),"text_at":e["text_at"],"text_size":e["text_size"]}; had={"part":part,"came":[e["id"],mark(e)]}
    if not e["clip"]:
        s=film.new_scene(**planner.normalize_scene({"photo":True,"seconds":e["sec"],**text})); f=black(ctx); s.update(image=f,own=True,shape={f:1},**had); return s
    raw=raw_file(ctx); shutil.copyfile(series.folder()/e["clip"],raw); s=clip_scene(ctx,raw,name,e["credits"],**text); s.update(speech=e["speech"],enter=e["enter"],enter_sec=e["enter_sec"],**had); film.trim(s["takes"][0],e["trim"]); return s

# ---------------- into a film ----------------
def picked(want, part):
    """[(film, scene, line)] as the page chose them."""
    got=[(str(x["film"]),str(x["scene"])," ".join(str(x.get("line") or "").split())[:300]) for x in want.get(part) or []]
    if len(got)>MOST: raise ValueError(f"Choose at most {MOST} scenes.")
    return got
def build(ctx, want):
    """{part: its scenes} as the user wants them, for put(). What the film has already is taken as it is, with everything the user changed about it. want: {recap: [{film, scene, line}], opening, credits: whether they are in it, renew: the parts to be taken from the series again, next: like recap, line: what is said over black when nothing of the next episode is shown}.
    It works with ffmpeg, so it does not hold the lock."""
    name,films,n=of(ctx)
    if not name: raise ValueError("This film is not an episode of a series.")
    here=lambda part: [s for s in ctx["scenes"] if s.get("part")==part]; by={x["fid"]:x for x in films}; keeps=series.get(name); out={}; lang=ctx["settings"]["lang"]
    for part,some in (("recap",films[:n]),("next",films[n+1:])):
        had={tuple(s["came"] or ()):s for s in here(part)}; out[part]=[]
        for fid,sid,line in picked(want,part):
            if fid not in {x["fid"] for x in some}: raise KeyError(fid)
            s=had.pop((fid,sid),None)
            if s and s["narration"]!=line: s={**s,"narration":line,"mute":bool(line)}
            out[part].append(s or glimpse(ctx,by[fid],sid,part,line))
    if not out["next"] and (line:=" ".join(str(want.get("line") or "").split())[:300]):
        s=next((s for s in here("next") if not s["came"]),None) or kept_scene(ctx,{**series.entry({"text":says("next",lang),"text_at":"middle","text_size":"large"}),"id":""},"next",name,n+1); s.update(came=[],narration=line)
        if not film.recording(s) and s["seconds"]<(sec:=round(len(line)/12+1.5,2)): s["seconds"]=sec; film.outdate(s,picture=False)
        out["next"]=[s]
    for part in KEPT:
        old=here(part); out[part]=[] if not want.get(part) else old if old and part not in (want.get("renew") or []) else [kept_scene(ctx,e,part,name,n+1) for e in keeps[part]]
    for part in SAYS:  # the words over the first one, unless the user has put others there
        first,*rest=out[part] or [None]; ours=says(part,lang); old=here(part); wanted=not old or any(s["text"]==ours for s in old)
        for s in rest:
            if s["text"]==ours: s["text"]=""
        if first and not first["text"] and not any(s["text"] for s in rest) and wanted: first.update(text=ours,text_at="top",text_size="medium")
    return out
def put(ctx, parts):
    """Lay these parts into the film, in place of what it has of them. The caller holds film.lock."""
    was=film.spans(ctx); new={s["id"] for x in parts.values() for s in x}; old=[s for s in ctx["scenes"] if s.get("part") in PARTS]; own=[s for s in ctx["scenes"] if s not in old]
    for a,b in zip([None,*ctx["scenes"]],ctx["scenes"]):  # what went on from a scene that is not before it any more starts with a cut
        if b in own and a in old: b["continues"]=False
    if own and (parts["recap"] or parts["opening"]): own[0]["continues"]=False
    ctx["scenes"]=[*parts["recap"],*parts["opening"],*own,*parts["credits"],*parts["next"]]
    ctx["removed"]=[s for s in ctx.get("removed",[]) if s["id"] not in new]+[s for s in old if s["id"] not in new]
    if any(s["narration"] for k in SAYS for s in parts[k]): ctx["settings"]["narrate"]=True
    film.carry(ctx,was)
def dress(ctx, name):
    """A new episode begins and ends as the series does. ctx is not saved yet, and not in the series."""
    keeps=series.get(name)
    if not any(keeps[k] for k in KEPT): return
    n=len(series.show(name)["told"])+1; put(ctx,{"recap":[],"next":[],**{k:[kept_scene(ctx,e,k,name,n) for e in keeps[k]] for k in KEPT}})

def shown(ctx):
    """What the page needs to choose: {series, n, before, after: [{fid, title, n, scenes}], opening, credits: the entries of the series, here: what is in the film, changed: the parts that the series has otherwise by now, says}."""
    name,films,n=of(ctx)
    if not name: raise KeyError(ctx["fid"])
    def scenes(x): return [{"id":s["id"],"thumb":t["thumb"],"words":told(x,s)[:200],"visual":s["visual"][:200],"recall":bool(s.get("recall"))} for s in x["scenes"] if not s.get("part") and (t:=film.take(x,s))]
    some=lambda films,at: [{"fid":x["fid"],"title":x["title"],"n":i,"scenes":scenes(x)} for i,x in enumerate(films,at)]
    keeps=series.get(name); here={p:[{"came":s["came"],"line":s["narration"]} for s in ctx["scenes"] if s.get("part")==p] for p in PARTS}
    return {"series":name,"n":n+1,"before":some(films[:n],1),"after":some(films[n+1:],n+2),**{k:keeps[k] for k in KEPT},"here":here,"own":scenes(ctx),"most":MOST,
            "changed":[k for k in KEPT if here[k] and [s["came"] for s in here[k] if s["came"]]!=[[e["id"],mark(e)] for e in keeps[k]]]}

def propose(ctx, want, say=lambda text: None):
    """What the narrator could say: {recap: [a line for each chosen scene], next: the same, line: one for black when nothing of the next episode is chosen}. OSError, ValueError when the writer does not answer."""
    name,films,n=of(ctx)
    if not name: raise ValueError("This film is not an episode of a series.")
    lang=LANG_NAMES.get(ctx["settings"]["lang"],"English"); by={x["fid"]:x for x in films}; out={"recap":[],"next":[],"line":""}
    for part in SAYS:
        some=[]
        for fid,sid,_ in picked(want,part):
            if not (s:=next((s for s in by[fid]["scenes"] if s["id"]==sid),None)): raise KeyError(sid)
            some.append((s["visual"],told(by[fid],s)))
        if part=="recap" and some: say("Reading the earlier episodes"); series.tell(name)
        story=series.before(name,{x["fid"] for x in films[:n]}) if part=="recap" and some else ""
        if some: say("Writing what was before" if part=="recap" else "Writing what comes next"); out[part]=planner.ends_lines(part,story,some,lang)
    if not out["next"] and want.get("ask"): say("Writing what comes next"); out["line"]=planner.ends_lines("next","",[(a,"") for a,_ in series.told_by(ctx)][-6:],lang,True)[0]
    return out

# ---------------- what the series keeps ----------------
def keep(name, part, ctx, sids):
    """These scenes of a film are the opening, or the end credits, of its series from now on."""
    some=[s for s in ctx["scenes"] if s["id"] in sids]
    if part not in KEPT or not 0<len(some)<=MOST: raise ValueError(f"Choose at most {MOST} scenes.")
    if any(not film.take(ctx,s) and not s["photo"] for s in some): raise ValueError("Render these scenes first.")
    out=[]; series.folder().mkdir(parents=True,exist_ok=True)
    for s in some:
        e={"id":uuid.uuid4().hex[:6],**{k:s[k] for k in ("text","text_at","text_size","enter","enter_sec")}}; t=film.take(ctx,s)
        if s["photo"] and s["image"] and (OUTDIR/s["image"]).is_file() and (im:=cv2.imread(str(OUTDIR/s["image"]))) is not None and im.max()<8: out.append(series.entry({**e,"sec":s["seconds"]})); continue
        if not t: raise ValueError("Render these scenes first.")
        f=series.folder()/f"{uuid.uuid4().hex[:8]}.mp4"; got=pack(ctx,s,f); out.append(series.entry({**e,"clip":f.name,"sec":t["sec"],"trim":film.ends(t),"speech":bool(got["talk"]),"credits":got["by"]}))
    with series.lock: series.get(name); series.put(name,**{part:out})
def change(name, part, want):
    """The entries of a part as the page has them, matched by id; one without a known id is new: words on black."""
    if part not in KEPT or len(want)>MOST: raise ValueError(f"Choose at most {MOST} scenes.")
    with series.lock:
        have={e["id"]:e for e in series.get(name)[part]}; out=[]
        for x in want: old=have.pop(str(x.get("id")),None) or {"id":uuid.uuid4().hex[:6]}; said={k:x[k] for k in ("text","text_at","text_size") if k in x}; out.append(series.entry({**old,**said,**({"sec":x["sec"]} if "sec" in x and not old.get("clip") else {})}))
        series.put(name,**{part:out})
def add_file(name, part, raw, by):
    """A video of the user's own, for example an opening made elsewhere. Kept as an mp4 that every browser plays."""
    kind,sound=P.probe(raw)
    if part not in KEPT or kind!="video": raise ValueError("There is no video in this file.")
    if len(series.get(name)[part])>=MOST: raise ValueError(f"Choose at most {MOST} scenes.")
    series.folder().mkdir(parents=True,exist_ok=True); f=series.folder()/f"{uuid.uuid4().hex[:8]}.mp4"; src=origin.source(origin.who(raw))
    P.ff("-i",raw,"-map","0:v:0",*(["-map","0:a:0","-c:a","aac","-b:a","192k"] if sound else []),"-t","120","-vf",P.even(raw)+"scale='trunc(iw/2)*2':'trunc(ih/2)*2',setsar=1,"+(P.sdr(raw) or "null"),"-c:v","libx264","-pix_fmt","yuv420p","-preset","fast","-crf","16","-movflags","+faststart",f)
    if src: origin.put(f,src)
    with series.lock: series.put(name,**{part:[*series.get(name)[part],series.entry({"id":uuid.uuid4().hex[:6],"clip":f.name,"sec":P.ff_dur(f),"speech":sound,"credits":by})]})
