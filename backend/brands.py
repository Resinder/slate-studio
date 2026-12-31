"""Slate Studio — brands: the logos, colours, letterings, line, voice and music that a company's films and posters share, and what their writer should know.
One folder per brand under DATA/brands, with brand.json, its logos and its voice; one that breaks never costs the others.
A logo is wide or square and made for a light ground or for a dark one (dark): one of each kind, four at most, and what wears the brand takes the one that fits.
Whatever wears a brand gets copies, so changing or deleting a brand never changes a film or a poster."""
import json, re, shutil, threading, time, uuid
import cv2, numpy as np
import config, film, library, logo, poster, titles, trash

FIELDS = {"name":60, "line":80, "music":200, "about":800}  # the words, and how many letters each may have. line: a slogan or an address; music: what its music sounds like; about: what the writer should know
LOOK = ("font","textfont",*poster.COLOURS)  # font: of the headlines; textfont: of the smaller words, "": as before there were two
START = {"line":"", **{k:poster.DEFAULTS[k] for k in poster.COLOURS}, "extra":[], "font":"Modern", "textfont":"", "sizes":[], "logos":[], "logo":None, "shape":None, "music":"", "about":"", "voice":None, "gone":[]}
EXTRA = 5  # colours beside the three with a role
UNDO = 86400  # seconds that a logo or a voice which was taken out can still come back; until then it stands in gone
lock = threading.RLock()  # taken after film.lock, never before it

def folder(bid):
    if not re.fullmatch("[0-9a-f]{12}",bid): raise KeyError(bid)
    return config.DATA/"brands"/bid

def wide(shape): return shape>1/.7  # as poster.py tells them apart
def led(b):
    """logo and shape are those of the first one of logos: what an older Slate Studio reads."""
    l=b["logos"][0] if b["logos"] else {"file":None,"shape":None}; return {**b,"logo":l["file"],"shape":l["shape"]}
def whole(b):
    """The note of a brand with all that belongs in it: an older one knows less, and has one logo; so has one that an older Slate Studio changed since."""
    b={**START,**b}; return b if b["logo"]==led(b)["logo"] else led({**b,"logos":[{"file":b["logo"],"shape":b["shape"] or 1,"dark":False}] if b["logo"] else []})
def get(bid):
    try: return whole(config.read_note(folder(bid)/"brand.json","id","name","at"))
    except (OSError,ValueError): raise KeyError(bid)

def entries():
    """All of them, the last changed first."""
    out=[]
    with lock:
        for d in (config.DATA/"brands").glob("*"):
            if not (d/"brand.json").exists(): shutil.rmtree(d,ignore_errors=True); continue  # deleted while its logo was open
            try: out.append(get(d.name))
            except KeyError: print("brands: cannot read",d)
    return sorted(out,key=lambda b:-b["at"])

def picture(b, ground="", across=True):
    """The logo as BGRA, or None: the first one, or the one that fits a ground best where there is more room across than up, or not (across)."""
    signs=[(p,l) for l in b["logos"] if (f:=folder(b["id"])/l["file"]).is_file() and (p:=cv2.imdecode(np.fromfile(f,np.uint8),cv2.IMREAD_UNCHANGED)) is not None]
    if len(signs)<2 or not ground: return signs[0][0] if signs else None
    # what can be seen as it is comes before the right shape, and that before what it was made for
    return min(signs,key=lambda s: (poster.mark(s[0])(ground) is not s[0],wide(s[1]["shape"])!=across,s[1]["dark"]!=(poster.on(ground)=="#ffffff")))[0]
def worn(b, across=True):
    """The logo that fits the brand's own ground, as that needs it: as it is, or in one colour or on a plate where it could not be seen. BGRA or None."""
    sign=picture(b,b["ground"],across); return None if sign is None else poster.mark(sign)(b["ground"])
def signs(b):
    """What a poster gets a copy of, as its colours may still change -> {"logo": the one for a light ground, "logo_dark": the one for a dark ground, or None when that is the same}; {} without a logo."""
    light,dark=picture(b,"#ffffff"),picture(b,"#101012")
    return {} if light is None else {"logo":light,"logo_dark":None if np.array_equal(light,dark) else dark}

def for_dark(sign): put=poster.mark(sign); return put("#101012") is sign and put("#ffffff") is not sign
def kind(l): return wide(l["shape"]),l["dark"]
def put(bid="", sign=None, hue="", voice=None, logos=None, **more):
    """Create a brand (without bid), or change one. sign: a logo as a picture, which takes the place of the one of its kind; False removes them all.
    A brand whose colours nobody has chosen yet takes them from its logo, or from hue (#rrggbb) when that is black, white or grey. voice: the entry of the library whose voice it gets a copy of; "" removes it.
    logos: [{file, dark}], the ones it has from now on. A file here, and as voice, may also be one that was taken out before (gone): that is how the page undoes."""
    more={k:v for k,v in more.items() if v is not None and k in ("extra","sizes",*FIELDS,*LOOK)}
    for k,n in FIELDS.items():
        if k in more: more[k]="\n".join(" ".join(l.split()) for l in more[k].strip().split("\n"))[:n] if k=="about" else " ".join(more[k].split())[:n]
    poster.bound({k:v for k,v in more.items() if k in LOOK}|({"accent":hue} if hue else {}))  # ValueError for what does not exist
    if more.get("sizes"): more["sizes"]=poster.bound({"sizes":more["sizes"]})["sizes"]
    elif "sizes" in more: more["sizes"]=[]  # none of its own: a poster keeps those it has
    if "extra" in more and not (isinstance(more["extra"],list) and len(more["extra"])<=EXTRA and all(re.fullmatch("#[0-9a-fA-F]{6}",str(c)) for c in more["extra"])): raise ValueError(f"A brand has up to {EXTRA} more colours, each #rrggbb.")
    with lock:
        b=get(bid) if bid else {"id":uuid.uuid4().hex[:12],**START}; was=b; b={**b,**more}; now=time.time(); gone=[g for g in b["gone"] if now-g["at"]<UNDO]
        back=next((v for v in [b["voice"],*gone] if voice and v and v.get("wav")==voice),None); said=library.get(voice.removeprefix("lib:")) if voice and not back else None
        if said and not said["sample"]: raise ValueError("There is no voice in this entry.")
        if not b.get("name"): raise ValueError("Give the brand a name.")
        if logos is not None:
            known={l["file"]:l for l in [*gone,*b["logos"]] if "file" in l}
            if any(l["file"] not in known for l in logos): raise ValueError("This logo is not there any more.")
            b["logos"]=[{**{k:known[l["file"]][k] for k in ("file","shape")},"dark":l["dark"] is True} for l in logos]
            if len({kind(l) for l in b["logos"]})<len(logos): raise ValueError("unknown choice")
        if sign is False: b["logos"]=[]
        drawn=poster.cleared(sign) if sign is not None and sign is not False else None
        if drawn is not None:
            new={"file":f"{uuid.uuid4().hex[:8]}.png","shape":drawn.shape[1]/drawn.shape[0],"dark":for_dark(drawn)}  # a new name, so that no browser shows the old one
            at=next((i for i,l in enumerate(b["logos"]) if kind(l)==kind(new)),len(b["logos"])); b["logos"]=[*b["logos"][:at],new,*b["logos"][at+1:]]
        if (drawn is not None or hue) and all(b[k]==START[k] for k in poster.COLOURS): b.update(poster.palettes(np.full((64,64,3),poster.bgr(hue),np.uint8) if hue else None,drawn)[0])
        d=folder(b["id"]); d.mkdir(parents=True,exist_ok=True); b["at"]=now
        if voice is not None: b["voice"]={k:back[k] for k in ("wav","name","sec")} if back else None
        if said:
            src=library.folder(said["id"])/said["sample"]["wav"]; b["voice"]={"wav":f"{uuid.uuid4().hex[:8]}{src.suffix}","name":said["name"],"sec":said["sample"]["sec"]}; shutil.copy(src,d/b["voice"]["wav"])
        if drawn is not None: (d/new["file"]).write_bytes(logo.coded(drawn))
        own=lambda x: x.get("file") or x["wav"]; named=lambda b: [*b["logos"],*([b["voice"]] if b["voice"] else [])]; here={own(x) for x in named(b)}
        b["gone"]=[x for x in [*gone,*({**x,"at":now} for x in named(was))] if own(x) not in here]; b=led(b); keeps=here|{own(x) for x in b["gone"]}
        config.put(d/"brand.json",json.dumps(b).encode())
        for f in d.iterdir():
            if f.name!="brand.json" and f.name not in keeps:
                try: f.unlink()
                except OSError: pass  # still being sent or played; gone with the next change
        return b

def delete(bid):
    """To "Recently deleted". False while a file of it is open."""
    with lock: return trash.take(folder(bid))
def restore(bid):
    with lock: return trash.give(bid,folder(bid))
def copy(bid):
    with lock: return library.twin(folder(bid),"brand.json",get(bid))

def settable(b, **words):
    """The words that the brand's letterings have the letters for; the others are left out."""
    out={}
    for k,v in words.items():
        try: poster.bound({"font":b["font"],"textfont":b["textfont"],k:v}); out[k]=v
        except ValueError: pass
    return out

def show(b):
    sign=picture(b); at=f"/brands/{b['id']}/"
    return {**{k:v for k,v in b.items() if k!="gone"},"logo":b["logo"] and at+b["logo"],"logos":[{**l,"wide":wide(l["shape"])} for l in b["logos"]],"voice":b["voice"] and {**b["voice"],"wav":at+b["voice"]["wav"]},"readable":poster.contrast(b["ink"],b["ground"])>=4.5,
            "lacks":len(settable(b,head=b["name"],small=b["line"]))<2,"palettes":poster.palettes(None,sign) if sign is not None else []}

def listed(): return [{**{k:b[k] for k in ("id","name","at","extra",*LOOK)},"voice":b["voice"] and {"name":b["voice"]["name"]}} for b in entries()]

# ---------------- what wears it ----------------
def on_film(ctx, b, new=False):
    """Dress a film: the logo, the colours and lettering of its titles and its end card, the brand's line on that card, the narrator's voice and
    the kind of music. What another brand brought goes. new: the film was just made, so a voice or music it has is what the user chose for it."""
    st=dict(ctx["settings"]); was=ctx.get("brand") or {}; old=was.get("line"); lines=[l for l in st["card_text"].splitlines() if l.strip()!=old] if old else st["card_text"].splitlines()
    st.update(accent=b["accent"],card_color=b["ground"],lettering=b["font"],textfont=b["textfont"])
    if st["card"]:
        if not lines and not b["logo"]: lines=[b["name"]]
        if b["line"] and b["line"] not in map(str.strip,lines): lines.append(b["line"])
    if b["music"] and not (new and st["musicstyle"].strip()): st["musicstyle"]=b["music"]
    elif was.get("music") and st["musicstyle"]==was["music"]: st["musicstyle"]=""
    st["card_text"]="\n".join(lines); titles.bound(st); ctx["settings"].update(st); w,h=film.frame_size(ctx); sign=worn(b,wide(1.9*w/h))  # the room for it on the end card, see titles.draw. shortcut: another format later keeps this logo, until the brand is chosen again
    if sign is not None:
        f=film.OUTDIR/f"{ctx['fid']}_logo_{uuid.uuid4().hex[:6]}.png"; f.write_bytes(logo.coded(sign))
        film.attach(ctx,"logo","",{"image":f.name,"name":b["name"],"shape":sign.shape[1]/sign.shape[0],"of":b["id"]})
    elif (ctx.get("logo") or {}).get("of"): ctx["logo"]=None
    v,now=b["voice"],ctx.get("narrator") or {}  # of: the brand's file it was copied from
    if v and not (new and (now or ctx["settings"]["voice"])):
        if ctx["settings"]["voice"] or now.get("of")!=v["wav"]:  # the same voice again would mean saying everything again
            film.attach(ctx,"voice","",{**v,"wav":film.keep_picture(ctx,"voice",folder(b["id"])/v["wav"]),"of":v["wav"]})
    elif now.get("of"): film.narrate(ctx,None)
    ctx["brand"]={k:b[k] for k in ("id",*FIELDS)}

def on_poster(d, b):
    """The design in the brand's colours, and in its lettering when that has the letters; its line only where nothing is written, and its sizes only where none were chosen."""
    d={**d,**{k:b[k] for k in poster.COLOURS},"logo":True}
    if b["sizes"] and d["sizes"]==[*poster.FIRST]: d["sizes"]=b["sizes"]
    for f in ({"font":b["font"],"textfont":b["textfont"]},{"font":b["font"],"textfont":""}):
        try: poster.bound({**d,**f}); d.update(f); break
        except ValueError: pass
    return d if d["small"].strip() else {**d,**settable(d,small=b["line"])}

# ---------------- how it looks ----------------
def poster_sample(b, wide):
    """A poster with the name and the line -> BGR, that many pixels wide."""
    sign=picture(b,b["ground"]); words=settable(b,head=b["name"],small=b["line"],call="Find out more")
    return poster.draw({**poster.DEFAULTS,**{k:b[k] for k in LOOK},**words,"style":"words","mark":poster.mark(sign) if sign is not None else None},"portrait",scale=wide/poster.SIZES["portrait"][1])

def card_sample(b, w=960, h=540):
    """The end card of an ad -> the bytes of a jpg."""
    sign=worn(b); tag=film.OUTDIR/f"brand_{uuid.uuid4().hex[:12]}"; pic,out=tag.with_suffix(".png"),tag.with_suffix(".jpg")
    try:
        if sign is not None: pic.write_bytes(logo.coded(sign))
        st={**titles.DEFAULTS,"card_color":b["ground"],"lettering":b["font"],"textfont":b["textfont"],"card_text":"\n".join(([] if b["logo"] else [b["name"]])+([b["line"]] if b["line"] else []))}
        titles.sample("card",None,out,w,h,st,"en","",pic if sign is not None else None); return out.read_bytes()
    finally: [f.unlink(missing_ok=True) for f in (pic,out)]
