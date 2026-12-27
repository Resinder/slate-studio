"""Slate Studio — typefaces: every font that words are drawn in, the letterings that Slate brings along and the fonts that the user added.
A design, a brand or a film names one: a key of LETTERING, or <family>_<face> for an own one. here() says what is drawn for a name, so one that was deleted, or is on another computer, breaks nothing.
One folder per family under DATA/fonts, with font.json and the files as they came. A file may come from a stranger: read() believes nothing in it, and libass gets a copy under a name that we made up (renamed)."""
import contextlib, hashlib, json, re, shutil, struct, tempfile, threading, time, uuid, zipfile
from functools import lru_cache
from pathlib import Path
import uharfbuzz as hb
import config, trash

FONTS = Path(__file__).parent/"fonts"  # scripts they lack (Cyrillic, Arabic, Japanese, ...) are drawn with the fonts of the system
LETTERING = {  # the font as libass names it, its size beside the others, its file
    "Elegant":("Instrument Serif",1.25,"InstrumentSerif-Regular.ttf"), "Modern":("Barlow SemiBold",1.0,"Barlow-SemiBold.ttf"), "Heavy":("Archivo Black",.8,"ArchivoBlack-Regular.ttf"), "Poster":("Anton",1.15,"Anton-Regular.ttf"),
    "Geometric":("Poppins SemiBold",.9,"Poppins-SemiBold.ttf"), "Soft":("Varela Round",.95,"VarelaRound-Regular.ttf"), "Classic":("Marcellus",1.05,"Marcellus-Regular.ttf"), "Fashion":("Abril Fatface",1.0,"AbrilFatface-Regular.ttf"),
    "Fine":("Poiret One",1.1,"PoiretOne-Regular.ttf"), "Retro":("Righteous",1.0,"Righteous-Regular.ttf"), "Wide":("Michroma",.7,"Michroma-Regular.ttf"), "Typewriter":("Space Mono",.85,"SpaceMono-Bold.ttf"),
    "Slab":("Alfa Slab One",.85,"AlfaSlabOne-Regular.ttf"), "Handwritten":("Pacifico",.95,"Pacifico-Regular.ttf")}
QUIET = {"Elegant","Geometric","Soft","Classic","Typewriter"}  # letterings that can also be read when they are small; an own font is what the user wanted, so it is taken too
USUAL = "Modern"  # what is drawn for a font that is not here
OWN = re.compile(r"([0-9a-f]{12})_([0-9a-f]{8})")
LARGEST,MOST,FACES,UNPACKED = 40_000_000,200,80,600_000_000  # bytes of one font (a Chinese one has 20 MB), fonts added at once, faces of a family, bytes that a ZIP may hold
ALPHABETS = {"tr":"çğıöşüÇĞİÖŞÜ","en":"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789","de":"äöüßÄÖÜ","fr":"àâçèéêëîïôùûœÀÇÉÊ","es":"áéíñóúü¿¡ÁÉÍÑÓÚ","it":"àèéìòùÀÈÉ","pt":"ãáâàçéêíóôõúÃÁÇÉÓÕ","ru":"абвгдежзийклмнопрстуфхцчшщъыьэюяЖЩЮЯ","ja":"あいアイ日本","zh":"的是中国我","ar":"ابتثجحخدر","hi":"अआकखगचज"}
MOVES = ("fvar","gvar","avar","cvar","HVAR","VVAR","MVAR","STAT")  # what makes a font variable
lock = threading.RLock()  # taken after film.lock, never before it

class Problem(ValueError):
    """What is wrong with a file, in words for the user."""

# ---------------- one font file ----------------
def tables(data):
    """{tag: bytes} of a TTF or OTF; a Problem for anything else."""
    if data[:4]==b"ttcf": raise Problem("This file holds several fonts in one (TTC). Add them as single TTF or OTF files.")
    if data[:3]==b"wOF": raise Problem("This is a font for web pages (WOFF). Add it as TTF or OTF.")
    if data[:4] not in (b"\0\1\0\0",b"OTTO",b"true"): raise Problem("This is not a TTF or OTF font.")
    out={}; n=int.from_bytes(data[4:6],"big")
    if n>100 or len(data)<12+16*n: raise Problem("This font is damaged.")
    for i in range(n):
        tag,_,at,size=struct.unpack_from(">4sLLL",data,12+16*i)
        if at+size>len(data): raise Problem("This font is damaged.")
        out[tag.decode("latin-1")]=data[at:at+size]
    return out
def names(table):
    """{number: text} of a name table, the English ones before the others."""
    out={}; n,at=struct.unpack_from(">HH",table,2)
    for i in range(min(n,2000)):
        if len(table)<18+12*i: break
        platform,_,lang,what,size,off=struct.unpack_from(">6H",table,6+12*i); rank=(platform==3 and lang==0x409,platform!=1,-i)
        if what in (1,2,16,17) and platform in (0,1,3) and rank>out.get(what,((),))[0]:
            text=table[at+off:at+off+size].decode("latin-1" if platform==1 else "utf-16-be","replace"); text=" ".join(re.sub(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\ufffd]"," ",text).split())[:60]
            if text: out[what]=(rank,text)
    return {k:v[1] for k,v in out.items()}
def high(t):
    """The height of a line, in units of the font: libass takes these numbers for the size of the letters."""
    up,down=struct.unpack_from(">HH",t["OS/2"],74) if len(t.get("OS/2",b""))>=78 else (0,0)
    if not 0<up+down<65536 or not up+down: up,down=struct.unpack_from(">hh",t["hhea"],4); down=-down
    return up+down
def loaded(data): return hb.Font(hb.Face(hb.Blob(data)))  # from memory: on Windows an open file could not be deleted
def drawn(font, glyph):
    """How high a glyph reaches; 0 when nothing is drawn."""
    got=[]; d=hb.DrawFuncs(); d.set_move_to_func(lambda a,b,o:o.append(b)); d.set_line_to_func(lambda a,b,o:o.append(b)); d.set_quadratic_to_func(lambda a,b,c,e,o:o.append(e)); d.set_cubic_to_func(lambda a,b,c,e,g,h,o:o.append(h)); d.set_close_path_func(lambda o:None)
    font.draw_glyph(glyph,d,got); return max(got,default=0)
def cap(font):
    """The height of a capital H. A font without one (Arabic, Japanese) is measured by its em."""
    g=font.get_nominal_glyph(ord("H")); return (drawn(font,g) if g else 0) or font.face.upem*.7
def measured(data):
    """(its size beside the others, so that its capitals are as high as those of Modern; its height of a line in ems; how wide a letter is, in heights of a capital)"""
    t=tables(data); f=loaded(data); c=cap(f); line=high(t); told=[f.get_glyph_h_advance(g) for x in "etaoinsrhldcumEASTN  " if (g:=f.get_nominal_glyph(ord(x)))]
    return max(.2,min(4,.5143*line/c)),line/f.face.upem,sum(told)/len(told)/c if told else 1.
def read(data):
    """What a font file is -> {family, style, weight, italic, scale, high, lacks, may, variable}, or a Problem. Everything is measured or cut to size here, so nothing of it can hurt later."""
    try:
        t=tables(data)
        if missing:=[k for k in ("cmap","head","hhea","hmtx","maxp","name") if k not in t]: raise Problem(f"This font is damaged: it has no table “{missing[0]}”.")
        n=names(t["name"]); f=loaded(data); own=set(f.face.unicodes)
        if not any(k in t for k in ("glyf","CFF ","CFF2")) or not any(drawn(f,f.get_nominal_glyph(c)) for c in [ord("H"),*sorted(own)[:400]] if c in own): raise Problem("There are no letters in this font that Slate Studio can draw. A font of coloured pictures does not work.")
        o=t.get("OS/2",b""); weight,_,rights=struct.unpack_from(">3H",o,4) if len(o)>=10 else (400,5,2); mac=struct.unpack_from(">H",t["head"],44)[0]; line=high(t)
        if not 0<line<=20*f.face.upem: raise Problem("This font is damaged.")
        scale,tall,_=measured(data)
    except Problem: raise
    except Exception as e: print("fonts:",repr(e)[:200]); raise Problem("This font is damaged.")
    return {"family":n.get(16) or n.get(1) or "Font","style":n.get(17) or n.get(2) or "Regular","weight":max(1,min(1000,weight)),"italic":bool(mac&2 or len(o)>=64 and struct.unpack_from(">H",o,62)[0]&0x201),"scale":round(scale,3),"high":round(tall,4),
            "lacks":{k:x for k,v in ALPHABETS.items() if (x:="".join(c for c in v if ord(c) not in own))},"may":len(o)>=10 and not rights&0xE,"variable":"fvar" in t}  # may: its maker lets the file go along with a document and be installed (fsType 0)
def renamed(data, family):
    """The font under another name and no other, for libass, which finds a font by its name: one that the system has too, one with a comma or two of the same family would be mixed up. A variable one becomes the one it is without a choice."""
    t=tables(data); t={k:v for k,v in t.items() if k!="DSIG" and (k not in MOVES or "CFF2" in t)}  # the outlines of CFF2 cannot be read without them
    said=[(k,s.encode("utf-16-be")) for k,s in ((1,family),(2,"Regular"),(4,family),(6,family.replace(" ","")))]; at=0; rows=b""
    for k,s in said: rows+=struct.pack(">6H",3,1,0x409,k,len(s),at); at+=len(s)
    t["name"]=struct.pack(">3H",0,len(said),6+len(rows))+rows+b"".join(s for _,s in said); at=12+16*len(t); head=body=b""; near=1<<(len(t).bit_length()-1)
    parts=[]
    for k in sorted(t): head+=struct.pack(">4sLLL",k.encode("latin-1"),0,at,len(t[k])); parts.append(t[k]+b"\0"*(-len(t[k])%4)); at+=len(parts[-1])  # no checksums: FreeType does not look at them
    return data[:4]+struct.pack(">4H",len(t),near*16,near.bit_length()-1,len(t)*16-near*16)+head+b"".join(parts)

# ---------------- what is kept ----------------
def folder(fid):
    if not re.fullmatch("[0-9a-f]{12}",fid): raise KeyError(fid)
    return config.DATA/"fonts"/fid
def get(fid):
    try: return config.read_note(folder(fid)/"font.json","id","name","at","faces")
    except (OSError,ValueError): raise KeyError(fid)
def entries():
    """All families, by name."""
    out=[]
    with lock:
        for d in (config.DATA/"fonts").glob("*"):
            if not re.fullmatch("[0-9a-f]{12}",d.name): continue
            if not (d/"font.json").exists(): shutil.rmtree(d,ignore_errors=True); continue  # deleted while a file of it was open
            try: out.append(get(d.name))
            except KeyError: print("fonts: cannot read",d)
    return sorted(out,key=lambda e: (e["name"].casefold(),e["at"]))
def show(e):
    """A family for the page. id of a face: what a design keeps."""
    return {k:e[k] for k in ("id","name","at")}|{"faces":[{"id":f"{e['id']}_{f['id']}",**{k:f[k] for k in ("style","weight","italic","scale","high","lacks","may","variable")}} for f in sorted(e["faces"],key=lambda f: (f["weight"],f["italic"],f["style"]))]}
def listed(): return [show(e) for e in entries()]

def file(name):
    """The file of an own font, or None."""
    if not (m:=OWN.fullmatch(str(name))): return None
    return next((f for end in ("ttf","otf") if (f:=folder(m[1])/f"{m[2]}.{end}").is_file()),None)
def named(name):
    """Can a design name it? Also one that is not here any more."""
    return name in LETTERING or bool(OWN.fullmatch(str(name)))
def here(name): return name if name in LETTERING or file(name) else USUAL
def small(name):
    """The font for small words beside a headline in this one."""
    return name if name in QUIET or OWN.fullmatch(name) else USUAL
def missing(name): return bool(name) and here(name)!=name
def of(name):
    """(its family, the face) of an own font that is here, else (None, None)."""
    if m:=OWN.fullmatch(str(name)):
        with contextlib.suppress(KeyError): e=get(m[1]); return e,next((f for f in e["faces"] if f["id"]==m[2]),None)
    return None,None
def called(name):
    """The name that the user knows it by; "" for one that nobody knows here."""
    if name in LETTERING: return name
    e,f=of(name); return "" if not f else e["name"] if len(e["faces"])==1 else f"{e['name']} {f['style']}"
def face(name):
    """THE lookup: a name -> (the font as libass names it, its size beside the others, its file)."""
    name=here(name)
    if name in LETTERING: family,scale,f=LETTERING[name]; return family,scale,FONTS/f
    _,f=of(name); return ("Slate "+name,f["scale"],file(name)) if f else face(USUAL)
@lru_cache(60)
def beside(path): return measured(Path(path).read_bytes())
def size(name):
    """(size beside Modern, width of a letter in heights of a capital), measured for the built-in ones too."""
    scale,_,wide=beside(str(face(name)[2])); return scale,wide
@contextlib.contextmanager
def ready(names_):
    """The folder with the fonts that libass may take for these names."""
    own=[n for n in dict.fromkeys(names_) if n and n not in LETTERING and here(n)==n]
    if not own: yield FONTS; return
    with tempfile.TemporaryDirectory(prefix="slate_fonts_",ignore_cleanup_errors=True) as d:
        for f in FONTS.glob("*.ttf"): shutil.copy(f,d)
        for n in own: (Path(d)/f"{n}.ttf").write_bytes(renamed(face(n)[2].read_bytes(),face(n)[0]))
        yield Path(d)

# ---------------- adding, renaming, deleting ----------------
def inside(name, src):
    """The fonts in an upload: (name, bytes or a Problem) one after the other. A ZIP is never unpacked onto the disk, so no path in it matters."""
    def whole(f):
        data=f.read(LARGEST+1); return data if len(data)<=LARGEST else Problem(f"This font is larger than {LARGEST//10**6} MB.")
    start=src.read(4); src.seek(0)
    if start[:2]!=b"PK": yield name,whole(src); return
    try:
        with zipfile.ZipFile(src) as z:
            fonts=[i for i in z.infolist() if re.search(r"\.(ttf|otf)$",i.filename,re.I) and not re.search(r"(^|/)(__MACOSX/|\._)",i.filename)]; paths=[i.filename for i in fonts]
            # Google Fonts gives a variable font and, beside it, a folder "static" with every weight of it as a font of its own: those can be chosen by name
            fonts=[i for i in fonts if "/static/" in "/"+i.filename or not any(p.startswith(i.filename.rpartition("/")[0]+"/static/" if "/" in i.filename else "static/") for p in paths)]
            if not fonts: raise Problem("There is no TTF or OTF font in this ZIP.")
            if len(fonts)>MOST: raise Problem(f"There are {len(fonts)} fonts in this ZIP. Add up to {MOST} at once.")
            left=UNPACKED
            for i in fonts:
                short=i.filename.rpartition("/")[2]
                with z.open(i) as f: data=whole(f)
                left-=len(data) if isinstance(data,bytes) else LARGEST
                if left<0: raise Problem("There is too much in this ZIP.")
                yield short,data
    except Problem as e: yield name,e
    except Exception as e: print("fonts:",repr(e)[:200]); yield name,Problem("This ZIP cannot be read: it is damaged or has a password.")
def keep(data, told=None):
    """Keep one font -> (its name for a design, whether it is new). The same file twice is one font; a further weight goes to its family."""
    told=told or read(data); mark=hashlib.sha256(data).hexdigest()
    with lock:
        all_=entries()
        for e in all_:
            for f in e["faces"]:
                if f["sum"]==mark: return f"{e['id']}_{f['id']}",False
        e=next((e for e in all_ if e["family"]==told["family"] and len(e["faces"])<FACES),None) or {"id":uuid.uuid4().hex[:12],"name":told["family"],"family":told["family"],"faces":[]}
        f={"id":uuid.uuid4().hex[:8],"sum":mark,**{k:v for k,v in told.items() if k!="family"}}; d=folder(e["id"]); d.mkdir(parents=True,exist_ok=True)
        config.put(d/f"{f['id']}.{'otf' if data[:4]==b'OTTO' else 'ttf'}",data); config.put(d/"font.json",json.dumps({**e,"at":time.time(),"faces":[*e["faces"],f]}).encode()); return f"{e['id']}_{f['id']}",True
def add(uploads):
    """uploads: [(name, open file)] -> {came: [names for a design], had: how many were here already, left: [{name, why}]}"""
    came=[]; had=0; left=[]; n=0
    for name,src in uploads:
        for short,data in inside(name,src):
            n+=1
            try:
                if n>MOST: raise Problem(f"Add up to {MOST} fonts at once.")
                if isinstance(data,Problem): raise data
                id,new=keep(data); came.append(id); had+=not new
            except Problem as e: left.append({"name":short[:100],"why":str(e)})
            if n>MOST: break
    return {"came":list(dict.fromkeys(came)),"had":had,"left":left[:20]}
def rename(fid, name):
    with lock:
        e=get(fid); name=" ".join(str(name).split())[:60]
        if not name: raise ValueError("Give it a name.")
        config.put(folder(fid)/"font.json",json.dumps({**e,"name":name}).encode()); return show(get(fid))
def delete(fid):
    """To "Recently deleted". False while a file of it is open."""
    with lock: return trash.take(folder(fid))
def restore(fid):
    with lock: return trash.give(fid,folder(fid))
def brought(e, d):
    """The note of a family out of a backup, read anew from the files that came with it in folder d: nothing but the name is believed."""
    faces=[]
    for f in e["faces"][:FACES]:
        p=next((p for end in ("ttf","otf") if (p:=d/f"{f['id']}.{end}").is_file()),None)
        if p: told=read(p.read_bytes()); faces.append({"id":f["id"],"sum":hashlib.sha256(p.read_bytes()).hexdigest(),**{k:v for k,v in told.items() if k!="family"}}); e={**e,"family":told["family"]}
    if not faces: raise ValueError("fonts")
    return {**{k:e[k] for k in ("id","name","at","family")},"faces":faces}
