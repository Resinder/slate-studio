"""Slate Studio — series: a project (projects.py) whose episodes have the same cast. In DATA/series.json, by the name of the project: {cast: [{id: an entry of the library, look, after}],
out: whom the user took out, preset, theme, order: the episodes, story: {episode: {title, text, by, of}}, older: {of, text}, opening, credits: the scenes with which every episode begins and ends, see entry() and ends.py, notes: the maker's own, see notes()}. The theme's file is in DATA/series/. A series stays when no episode is left.
Whoever is in an episode belongs to the series by itself. How somebody looks now is what they wore in the last scene that shows them; look is what the user said instead, after that episode; without after it is only what was so when the episodes were last seen."""
import copy, hashlib, json, os, re, shutil, threading, time, uuid
import config, film, library, made, marks, planner, presets, projects

THEME = r"[0-9a-f]{8}\.(wav|mp3|flac|ogg|m4a|opus)"  # sounds only: a backup may come from a stranger, and a browser would run a page
WORDS = 400  # of the story so far for the writer: a local model loses the brief behind more
CLIP = r"[0-9a-f]{8}\.mp4"
MOST = 200  # people, places and things in one series
TRUTHS = 100  # of the maker's own notes
lock = threading.RLock()  # taken after film.lock, before those of presets, library and projects

def new(): return {"cast":[],"out":[],"preset":"","theme":None,"order":[],"story":{},"older":None,"opening":[],"credits":[],"notes":{"truths":[],"threads":""}}
def all_():
    with lock: return config.read_own(config.DATA/"series.json",{})
def folder(): return config.DATA/"series"
def write(all):
    config.DATA.mkdir(parents=True,exist_ok=True); config.put(config.DATA/"series.json",json.dumps(all,ensure_ascii=False).encode()); used={n for s in all.values() for n in media(s)}
    for f in folder().glob("*"):  # a day, so that Undo still finds it
        if f.name not in used and time.time()-config.mtime(f)>86400: f.unlink(missing_ok=True)
def media(s): return [n for n in ((s["theme"] or {}).get("wav"),*(e["clip"] for k in ("opening","credits") for e in s.get(k) or [])) if n]
def let_go(files):
    """They are not used any more: write() takes them away after a day."""
    for n in files:
        if (f:=folder()/n).is_file(): os.utime(f)
def entry(x, there=lambda f: True):
    """One scene that a series keeps, every field read anew: {id, clip: its file, "" for words on black, sec, trim, speech, credits, text, text_at, text_size, enter, enter_sec}. The words may hold {series}, {episode}, {title} and {cast}."""
    clip=x.get("clip") or ""; s=planner.normalize_scene({**{k:x[k] for k in ("text","text_at","text_size","enter","enter_sec") if k in x},"photo":True,"seconds":x.get("sec") or 3})
    if clip and not (re.fullmatch(CLIP,clip) and there(clip)): raise ValueError(clip)
    sec=max(.1,min(36000,float(x["sec"]))) if clip else s["seconds"]; a,b=x.get("trim") or (0,0)
    return {"id":i if re.fullmatch("[0-9a-f]{6}",i:=str(x.get("id") or "")) else uuid.uuid4().hex[:6],"clip":clip,"sec":sec,"trim":[max(0,min(sec,float(a))),max(0,min(sec,float(b)))],"speech":x.get("speech") is True,"credits":made.checked(x.get("credits") or []),**{k:s[k] for k in ("text","text_at","text_size","enter","enter_sec")}}
def get(name): return {**new(),**all_()[name]}
def put(name, **more):
    with lock:
        all=all_(); old=all[name] if name in all else new()
        all[name]={**new(),**old,**more}; let_go({*media(old)}-{*media(all[name])}); write(all)

def episodes(name, order=None):
    """The films of the series, the first one first. Ads, versions of an episode and other works in the project are none."""
    order=get(name)["order"] if order is None else order; ids=[i for i,n in projects.all_().items() if n==name and film.manifest(i).is_file()]; out=[]
    for i in sorted(ids,key=lambda i: (order.index(i) if i in order else len(order),config.mtime(film.manifest(i)))):
        try: ctx=film.load(i)
        except Exception as e: print("series:",i,repr(e)[:200]); continue  # one that is broken must not hide the others
        if ctx["mode"]!="ad" and not (ctx.get("root") or {}).get("film"): out.append(ctx)
    return out
def looks_now(told, films, eid):
    """The look that somebody has at the end of these episodes, "" for the usual one."""
    for ctx in reversed(films):
        if told.get("after")==ctx["fid"]: break
        c=next((c for c in ctx["cast"] if c.get("saved")==eid),None)
        if c and (s:=next((s for s in reversed(ctx["scenes"]) if c["id"] in s["cast"]),None)): return (s.get("wears") or {}).get(c["id"]) or ""
    return told.get("look") or ""
def cast(s, films):
    """Everybody and everything in it that is still in the library, as {id, look, after}. Only people keep a look from one episode to the next: the light of a place belongs to its scene."""
    told={c["id"]:c for c in s["cast"]}; ids=dict.fromkeys([*told,*(c["saved"] for ctx in films for c in ctx["cast"] if c.get("saved") and c["saved"] not in s["out"])]); out=[]
    for i in ids:
        try: e=library.get(i)
        except KeyError: continue
        if e["kind"]=="voice": continue
        look=looks_now(told.get(i,{}),films,i) if e["kind"]=="person" else ""
        out.append({"id":i,"look":look if any(l["id"]==look for l in e["looks"]) else "","after":told.get(i,{}).get("after") or ""})
    return out[:MOST]
def show(name):
    with lock: s=get(name); films=episodes(name,s["order"]); return {**s,"name":name,"cast":cast(s,films),"told":told(s,films),**course(films),"episodes":[ctx["fid"] for ctx in films],"newer":[c["name"] for c in films[-1]["cast"] if library.newer(films[-1],c)] if films else [],"last":[c["saved"] for c in films[-1]["cast"] if c.get("saved")] if films else [],"speaks":{k:films[-1]["settings"][k] for k in ("lang","dialogue")} if films else {}}  # a preset leaves these two to the film
def whole():
    """All of them, each with everybody who is in it, for the backup."""
    with lock: return [{**(s:=show(n)),"cast":[{**c,"after":""} for c in s["cast"]]} for n in all_()]

def keep(name, busy):
    """Whom the episodes made goes to the library, so that nobody has to save anything. busy(fid): it is rendering, so it waits for the next time. The caller holds film.lock."""
    films=episodes(name); known={e["id"]:e["name"].casefold() for e in library.entries()}; here={known[c["id"]] for c in cast(get(name),films) if c["id"] in known}
    for ctx in films:
        if busy(ctx["fid"]): continue
        new_=[c for c in ctx["cast"] if c["image"] and c["name"].strip() and not c.get("saved") and c["kind"]!="voice" and (film.OUTDIR/c["image"]).is_file()]
        for c in new_:
            if (n:=c["name"].strip().casefold()) in here: continue  # the same one, drawn once more for another episode
            library.from_film(ctx,c["id"],itself=True); here.add(n)
        if new_: film.save(ctx)
def start(name, busy=lambda fid: False):
    """Make a series of a project: the preset and the theme come from its last episode."""
    with film.lock, lock:
        if name in all_(): return
        if name not in projects.all_().values(): raise KeyError(name)
        put(name); keep(name,busy); films=episodes(name); more={}
        if films:
            called=name; n=2; taken={p["name"].casefold() for p in presets.read()}
            while called.casefold() in taken: called=f"{name[:55]} {n}"; n+=1  # from_film would write over it
            more["preset"]=presets.from_film(films[-1],called)
            if not busy(films[-1]["fid"]): film.save(films[-1])  # it knows now where its narrator is kept
            if (song:=films[-1].get("song")) and (film.OUTDIR/song["wav"]).is_file(): more["theme"]={**theme(film.OUTDIR/song["wav"],song["name"],song["sec"]),**({"credits":by} if (by:=film.credit(films[-1],song["wav"])) else {})}
        put(name,cast=cast(get(name),films),order=[ctx["fid"] for ctx in films],**more)
def theme(src, name, sec):
    folder().mkdir(parents=True,exist_ok=True); f=folder()/f"{uuid.uuid4().hex[:8]}{src.suffix}"; shutil.copyfile(src,f); return {"wav":f.name,"name":name,"sec":sec}
def change(name, looks=None, add=(), out=(), preset=None):
    """What the user says about it. looks: {entry: look} of now."""
    with lock:
        s=show(name); have={c["id"]:c for c in s["cast"]}
        for i in add:
            if library.get(i)["kind"]=="voice": raise ValueError("This is only a voice. Choose a person, a place or a thing.")
            if len(have)>=MOST: raise ValueError(f"A series holds {MOST} people, places and things.")
            have.setdefault(i,{"id":i,"look":"","after":""})
        for i,l in (looks or {}).items():
            if l and not any(x["id"]==l for x in library.get(i)["looks"]): raise KeyError(l)
            have[i].update(look=l,after=s["episodes"][-1] if s["episodes"] else "")
        if preset and not any(p["id"]==preset for p in presets.read()): raise KeyError(preset)
        put(name,cast=[c for i,c in have.items() if i not in out],out=[i for i in dict.fromkeys([*s["out"],*out]) if i not in add],**({} if preset is None else {"preset":preset}))
def begin(ctx, name, looks, usual=()):
    """A new episode starts with the theme and the levels of reality of the one before, and in the scenes that say nothing else everybody looks as at the end of the one before. looks: {entry: look}. usual: for each scene the ids of those who look as usual in it all the same."""
    s=get(name); films=episodes(name,s["order"]); ctx["threads"]=left_open(films)
    if films: ctx["levels"]=copy.deepcopy(films[-1]["levels"])  # a memory looks and sounds the same in every episode
    if s["theme"] and (f:=folder()/s["theme"]["wav"]).is_file(): film.attach(ctx,"music","",{**s["theme"],"wav":film.keep_picture(ctx,"music",f)})
    for c in ctx["cast"]:
        if had:=c.get("saved") and marks.left(films,c["saved"]):  # what has not healed since the last episode
            marks.begin(ctx,c,had)
            for x,as_usual in zip(ctx["scenes"],usual):
                if c["id"] in as_usual: x["unmarked"]=[*(x.get("unmarked") or []),c["id"]]
        l=looks.get(c.get("saved"))
        if l and c["kind"]=="person" and any(x["id"]==l for x in c.get("looks") or []):
            for n,x in enumerate(ctx["scenes"]):
                if c["id"] in x["cast"] and c["id"] not in (usual[n] if n<len(usual) else ()): x["wears"]={c["id"]:l,**(x.get("wears") or {})}
    marks.settle(ctx)
def add(name, fid, busy=lambda fid: False):
    with film.lock, lock:
        keep(name,busy); s=show(name); projects.put([fid],name); put(name,cast=s["cast"],order=list(dict.fromkeys([*s["order"],*s["episodes"],fid])))

# ---------------- the course of the story, see film.threads ----------------
def course(films):
    """For the page: {course: [{fid, tension of each scene}], threads: [{text, from, to}]}, from and to being the episodes that open and close it, "" while it is open."""
    all={}
    for ctx in films:
        for t in ctx.get("threads",[]): x=all.setdefault(t["id"],{"from":ctx["fid"]}); x.update(text=t["text"],to="" if film.still_open(ctx,t) else ctx["fid"])
    return {"course":[{"fid":ctx["fid"],"tension":[s["tension"] for s in ctx["scenes"]]} for ctx in films],"threads":list(all.values())}
def left_open(films):
    """The threads that these episodes leave open, as a next one begins with them. The same id says that it is the same thread."""
    all={}
    for ctx in films:
        for t in ctx.get("threads",[]):
            all.pop(t["id"],None)
            if film.still_open(ctx,t): all[t["id"]]={**t,"from":"","to":"","own":False}
    return list(all.values())[:film.THREADS_MAX]
def earlier(fid):
    """The threads that the episodes before this film left open; none when it is no episode."""
    name=projects.all_().get(fid)
    if name not in all_(): return []
    films=episodes(name); ids=[ctx["fid"] for ctx in films]; return left_open(films[:ids.index(fid)]) if fid in ids else []

# ---------------- what has happened so far ----------------
def told_by(ctx):
    """What the writer gets to read of an episode; [] while there is nothing in it."""
    who={c["id"]:c["name"] for c in ctx["cast"]}; return [(s["visual"],[(who.get(x["speaker"],""),x["narration"]) for x in film.turns(s)]) for s in ctx["scenes"] if not s.get("part") and (s["visual"].strip() or film.turns(s))]
def mark(x): return hashlib.sha1(json.dumps(x,ensure_ascii=False).encode()).hexdigest()[:12]
def told(s, films):
    """The story of every episode, in their order: {fid, title, text, by, fresh, here}. fresh: nobody has to write it. An episode whose film is gone still has its story, until the user empties it."""
    here={ctx["fid"]:ctx for ctx in films}; out=[]
    for i in dict.fromkeys([*(i for i in s["order"] if i in here or i in s["story"]),*here,*s["story"]]):
        x=s["story"].get(i,{}); ctx=here.get(i); read=told_by(ctx) if ctx else []
        out.append({"fid":i,"title":ctx["title"] if ctx else x.get("title",""),"text":x.get("text",""),"by":x.get("by",""),"fresh":not read or x.get("by")=="user" or x.get("of")==mark(read),"here":bool(ctx)})
    return out
def tell(name, say=lambda text: None):
    """Let the writer tell every episode that has no story yet, or has changed since. The user's words are never written over. The writer works without the lock."""
    s=get(name); films={ctx["fid"]:ctx for ctx in episodes(name,s["order"])}
    for x in told(s,films.values()):
        if x["fresh"]: continue
        ctx=films[x["fid"]]; read=told_by(ctx); say(f"Reading “{ctx['title'][:60]}”"); text=planner.recap(ctx["title"],read,config.LANG_NAMES.get(ctx["settings"]["lang"],"English"))
        with lock:
            now=get(name)["story"]
            if now.get(x["fid"],{}).get("by")!="user": put(name,story={**now,x["fid"]:{"title":ctx["title"][:200],"text":text,"by":"writer","of":mark(read)}})
def user_says(name, fid, text):
    """The user's own words about an episode. Without any, it is the writer's again."""
    with lock:
        s=get(name); text=text.strip()[:planner.STORY]; title=next((x["title"] for x in told(s,episodes(name,s["order"])) if x["fid"]==fid),None)
        if title is None: raise KeyError(fid)
        put(name,story={**{i:x for i,x in s["story"].items() if i!=fid},**({fid:{"title":title[:200],"text":text,"by":"user","of":""}} if text else {})})
def before(name, only=None):
    """The story so far for the writer, in at most WORDS words. only: the ids of the episodes that count, else all. The newest episodes stay as they are; those before them are pulled together, once."""
    s=get(name); films=episodes(name,s["order"]); all=[f"{x['title']}: {x['text']}" for x in told(s,films) if x["text"] and (only is None or x["fid"] in only)]; n=len(all); left=WORDS; waits=left_open(films)[-8:]
    if sum(len(x.split()) for x in all)>WORDS:
        left-=120
        while n and len(all[n-1].split())<=left: n-=1; left-=len(all[n].split())
        first,rest="\n".join(all[:n]),all[n:]; of=mark(first)
        if (s["older"] or {}).get("of")!=of:
            try: s["older"]={"of":of,"text":" ".join(planner.shorter(first,100).split()[:120])}
            except Exception as e: print("series: shorter:",repr(e)[:200]); s["older"]={"of":"","text":" ".join(first.split()[-120:])}  # the end of it, and asked again the next time
            with lock: put(name,older=s["older"])
        all=[s["older"]["text"],*rest]
    return "\n".join(all+["Still open, the viewer waits for an answer: "+"; ".join(t["text"] for t in waits)]*bool(waits))

# ---------------- what only the maker knows ----------------
def notes(x):
    """The maker's own notes, every field read anew: {truths: [{text: what is really true, shown: what is seen until then, ep: the episode from which the viewers may learn it, 0: nobody has said when, knows: [{id: an entry of the library, ep: since when}]}], threads}."""
    num=lambda v,low: max(low,min(999,int(v or 0))); out=[]
    for t in (x.get("truths") or [])[:TRUTHS]:
        knows={k["id"]:{"id":k["id"],"ep":num(k.get("ep"),1)} for k in reversed(t.get("knows") or []) if re.fullmatch("[0-9a-f]{12}",k["id"])}
        t={**{k:text(t.get(k) or "").strip()[:planner.STORY] for k in ("text","shown")},"ep":num(t.get("ep"),0),"knows":[*reversed(knows.values())][:MOST]}
        if t["text"] or t["shown"] or t["knows"]: out.append(t)
    return {"truths":out,"threads":text(x.get("threads") or "").strip()[:planner.STORY]}
def note(name, truths, threads):
    if len(truths)>TRUTHS: raise ValueError(f"A series holds {TRUTHS} of these notes.")
    if any(len(str(v or ""))>planner.STORY for v in (threads,*(t.get(k) for t in truths for k in ("text","shown")))): raise ValueError(f"One note holds {planner.STORY} letters.")
    try: new_=notes({"truths":truths,"threads":threads})
    except (KeyError,TypeError,AttributeError): raise ValueError("unknown note")
    with lock: get(name); put(name,notes=new_)
def told_to(name, n):
    """The notes as the writer of episode n gets them; n 0: of something that is no episode. A local model cannot keep a secret, so before its episode it does not hear it: only what is seen until then, and who keeps something back."""
    own=get(name)["notes"]; names={e["id"]:e["name"] for e in library.entries()}; out=[]
    for t in own["truths"]:
        who=lambda fits: ", ".join(names[k["id"]] for k in t["knows"] if k["id"] in names and fits(k["ep"])); know,later=who(lambda ep: ep<=n),who(lambda ep: ep>n)
        if t["ep"] and n>=t["ep"]:
            if t["text"]: out.append(f"True, and the viewers may learn it now: {t['text']}"+(f" Who knows it: {know}." if know else "")+(f" Who does not know it yet, and never speaks as if they did: {later}." if later else ""))
        else:
            if t["shown"]: out.append(f"What is seen for now: {t['shown']}")
            if know: out.append(f"Who keeps something back: {know}. It may be felt, but nobody says or shows what it is.")
    if own["threads"]: out.append(f"Questions that are still open; answer one only when the brief does: {own['threads']}")
    return "\n".join(f"- {x}" for x in out)
def hint(ctx):
    """The notes for the writer who changes a film that is there; "" when it is in no series. A version of an episode counts as that episode."""
    fid=(ctx.get("root") or {}).get("film") or ctx["fid"]; of=projects.all_(); name=of.get(fid) or of.get(ctx["fid"])
    if name not in all_(): return ""
    s=get(name); return told_to(name,next((n for n,x in enumerate(told(s,episodes(name,s["order"])),1) if x["fid"]==fid),0))

def writers(name, known, looks):
    """What the writer gets of a series beside the brief: (the story so far, [(who, how they look now)], known with these looks instead of the usual ones, the maker's notes for this episode)."""
    try: tell(name)
    except Exception as e: print("series: tell:",repr(e)[:200])  # the episode is written all the same
    now=[]; out=[]; films=episodes(name)
    for e in known:
        l=next((l for l in e["looks"] if l["id"]==looks.get(e["id"])),None) if e["kind"]=="person" else None
        if said:=[x for x in (l and (l["words"] or l["name"]),*(x["words"] for x in marks.left(films,e["id"]))) if x]: now.append((e["name"],"; ".join(said)))
        out.append({**e,"look":library.worded(e,l)} if l else e)
    s=get(name); return before(name),now,out,told_to(name,len(told(s,episodes(name,s["order"])))+1)

def rename(was, name):
    """With the name of another series, that one stays as it is and gets the episodes, the cast and the notes; its own episodes come first, so the others count on from them."""
    with lock:
        all=all_(); s=all.pop(was,None)
        if not s: return
        if t:=all.get(name): t={**new(),**t}; ids={c["id"] for c in t["cast"]}; a,b=t["notes"],{**new(),**s}["notes"]; on=len(t["order"]); b=[{**x,"ep":x["ep"] and x["ep"]+on,"knows":[{**k,"ep":k["ep"]+on} for k in x["knows"]]} for x in b["truths"]],b["threads"]; s={**t,"notes":{"truths":a["truths"]+b[0],"threads":"\n".join(filter(None,(a["threads"],b[1])))},"cast":(t["cast"]+[c for c in s["cast"] if c["id"] not in ids])[:MOST],"order":t["order"]+[i for i in s["order"] if i not in t["order"]],"story":{**s.get("story",{}),**t["story"]},"older":None,**{k:t[k] or s.get(k) or [] for k in ("opening","credits")}}
        all[name]=s; write(all)
def drop(name):
    with lock:
        all=all_(); s=all.pop(name,None)
        if s:
            let_go(media(s)); write(all)
        return s
def text(x):
    if not isinstance(x,str): raise ValueError(x)
    return x
def clean(s, there=lambda f: (folder()/f).is_file()):
    """A series from a page or a backup, every field read anew."""
    ids=lambda x: [i for i in x if re.fullmatch("[0-9a-f]{12}",i)][:1000]; t=s.get("theme")
    t=t and isinstance(t["wav"],str) and re.fullmatch(THEME,t["wav"]) and there(t["wav"]) and {"wav":t["wav"],"name":library.text(t["name"],120),"sec":max(0,min(36000,float(t["sec"]))),**({"credits":made.checked(t["credits"])} if t.get("credits") else {})}
    return {"cast":[{"id":c["id"],"look":library.text(c.get("look") or "",12),"after":library.text(c.get("after") or "",12)} for c in s["cast"] if re.fullmatch("[0-9a-f]{12}",c["id"])][:MOST],"out":ids(s.get("out") or []),
        "preset":p if re.fullmatch("[0-9a-f]{12}",p:=s.get("preset") or "") else "","theme":t or None,"order":ids(s.get("order") or []),"older":None,**{k:[entry(e,there) for e in (s.get(k) or [])[:12] if not e.get("clip") or there(e["clip"])] for k in ("opening","credits")},"notes":notes(s.get("notes") or {}),
        "story":{i:{"title":library.text(x.get("title") or "",200),"text":text(x["text"])[:planner.STORY],"by":"user" if x.get("by")=="user" else "writer","of":library.text(x.get("of") or "",12)} for i,x in list((s.get("story") or {}).items())[:1000] if re.fullmatch("[0-9a-f]{12}",i)}}
