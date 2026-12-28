"""Self-check for the user's own fonts: reading a file that nobody vouches for, THIS font in film, poster and logo, what happens when it is gone, and how it travels. Through the HTTP API with the fake engines of test_film.py. Run: python test_typefaces.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import io, re, struct, zipfile
import cv2, numpy as np
import backup, brands, filmfile, logo, poster, titles, typefaces as T
from filmfile import Problem
from test_library import fetch

BUILT=lambda name: (T.FONTS/T.LETTERING[name][2]).read_bytes()
def rebuilt(data, **new):
    """A font with other tables in it."""
    real=T.tables; T.tables=lambda d: {**real(d),**{k.replace("_","/"):v for k,v in new.items()}}
    try: return T.renamed(data,T.names(real(data)["name"]).get(1,"x"))
    finally: T.tables=real
def only(data, letters):
    """A font that knows no other letters."""
    f=T.loaded(data); rows=b"".join(struct.pack(">3L",ord(c),ord(c),f.get_nominal_glyph(ord(c))) for c in sorted(letters))
    sub=struct.pack(">HHLLL",12,0,16+len(rows),0,len(rows)//12)+rows; return rebuilt(data,cmap=struct.pack(">HHHHL",0,1,3,10,12)+sub)
def rights(data, n): o=bytearray(T.tables(data)["OS/2"]); o[8:10]=struct.pack(">H",n); return rebuilt(data,OS_2=bytes(o))
def zipped(**files):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for n,d in files.items(): z.writestr(n,d)
    return out.getvalue()
def add(*files): return T.add([(n,io.BytesIO(d)) for n,d in files])
def refused(data, why):
    got=add(("x.ttf",data)); assert not got["came"] and len(got["left"])==1 and why in got["left"][0]["why"],(why,got)
def pixels(font, words="HMg ığş", part="title"):
    """Those words on a grey picture, as the film has them."""
    f=TMP/"sample.png"; titles.sample(part,None,f,960,540,{**titles.DEFAULTS,"title_text":words,"lettering":font,"captions":"Clean","captions_font":font},"tr",words,None); return cv2.imread(str(f)).min(2)>190
def shape(ink): y,x=np.where(ink); return (np.ptp(x)+1)/(np.ptp(y)+1),np.ptp(y)+1

def test_reading():
    for n in T.LETTERING:
        d=BUILT(n); r=T.read(d); assert not set(r["lacks"])&{"tr","en","de","fr","es","it","pt"} and .2<r["scale"]<4 and T.read(T.renamed(d,"Slate x"))["family"]=="Slate x",(n,r)
    assert T.read(BUILT("Modern"))["scale"]==1 and T.read(BUILT("Modern"))["weight"]==600 and T.read(BUILT("Modern"))["may"]
    poor=T.read(only(BUILT("Modern"),"HAbcdeçöü")); assert set(poor["lacks"]["tr"])==set("ğışĞİÖŞÜÇ") and list(poor["lacks"])[0]=="tr",poor["lacks"]
    assert [T.read(rights(BUILT("Modern"),n))["may"] for n in (0,2,4,8,0x100)]==[True,False,False,False,True]
    # nothing that is no font gets in, and nothing of it makes Slate fall over
    d=BUILT("Modern"); refused(b"",  "not a TTF"); refused(b"MZ"+b"\0"*500,"not a TTF"); refused(b"ttcf"+d[4:],"TTC"); refused(b"wOF2"+d[4:],"WOFF"); refused(d[:900],"damaged"); refused(d[:4]+b"\xff\xff"+d[6:],"damaged"); refused(rebuilt(d,glyf=b"\0"*len(T.tables(d)["glyf"])),"no letters")
    refused(rebuilt(d,cmap=b"\0\0\0\0"),"no letters"); refused(rebuilt(d,hhea=b"",OS_2=b""),"damaged"); rng=np.random.default_rng(3)
    for _ in range(150):  # broken anywhere: kept or refused in words, never an error
        x=bytearray(d)
        for i in rng.integers(0,len(x) if _%2 else 2000,20): x[i]=int(rng.integers(256))
        try: T.read(bytes(x)); T.renamed(bytes(x),"a")
        except T.Problem: pass
    was=T.LARGEST; T.LARGEST=1000; refused(d,"larger"); T.LARGEST=was; assert not T.entries(),"what is refused leaves nothing"

def test_zip():
    a,b,c=(BUILT(n) for n in ("Modern","Retro","Fine")); regular=T.renamed(a,"Kahve"); bold=bytearray(T.tables(regular)["OS/2"]); bold[4:6]=struct.pack(">H",700); variable=T.renamed(c,"Kahve")
    got=add(("Kahve.zip",zipped(**{"OFL.txt":b"x","../../evil.ttf":T.renamed(b,"Evil"),"__MACOSX/._a.ttf":b"x","Kahve[wght].ttf":variable,"static/Kahve-Regular.ttf":regular,"static/broken.otf":b"no"})))
    assert [T.called(x) for x in got["came"]]==["Evil","Kahve"] and [x["name"] for x in got["left"]]==["broken.otf"],"beside static fonts the variable one is left out"
    assert not list(TMP.rglob("evil*")) and all(re.fullmatch(r"[0-9a-f]{8}\.ttf|font\.json",f.name) for f in (config.DATA/"fonts").rglob("*") if f.is_file())
    again=add(("k.ttf",regular),("k2.ttf",regular)); assert again["had"]==2 and len(again["came"])==1 and len(T.entries())==2,"the same file twice is one font"
    d=T.tables(regular); more=add(("b.ttf",rebuilt(regular,OS_2=bytes(bold)))); [k]=[x for x in T.listed() if x["name"]=="Kahve"]; assert more["had"]==0 and [f["weight"] for f in k["faces"]]==[600,700],k  # a further weight goes to its family
    refused(zipped(**{"a.txt":b"x"}),"no TTF"); refused(b"PK\3\4 no zip","ZIP"); was=T.MOST,T.UNPACKED; T.MOST=2; refused(zipped(**{f"{i}.ttf":b"x" for i in range(3)}),"3 fonts"); T.MOST=was[0]; T.UNPACKED=1000; refused(zipped(**{"a.ttf":a}),"too much"); T.UNPACKED=was[1]
    big=T.LARGEST; T.LARGEST=len(a)-1; refused(zipped(**{"a.ttf":a}),"larger"); T.LARGEST=big
    for e in T.entries(): assert T.delete(e["id"])

def test_this_font():
    """The words are drawn in the added font, not in one of the system or a built-in one, whatever it calls itself."""
    evil="Arial, 9{\\b1}\\N;:'[x]"; [n]=add(("a.ttf",T.renamed(BUILT("Poster"),evil)))["came"]; [m]=add(("b.ttf",T.renamed(BUILT("Wide"),"Barlow SemiBold")))["came"]  # the names of a system font and of a built-in one
    assert T.called(n)==evil and T.face(n)[0]=="Slate "+n; st={**titles.DEFAULTS,"title_text":"x","lettering":n}; text=titles.script(640,360,9,st,"en",[]); assert evil not in text and "Style: Title,Slate "+n+"," in text
    for own,like in ((n,"Poster"),(m,"Wide")):
        for part in ("title","caption"):
            a,b,c=pixels(own,part=part),pixels(like,part=part),pixels("Modern",part=part); assert abs(shape(a)[0]/shape(b)[0]-1)<.03 and abs(shape(a)[0]/shape(c)[0]-1)>.1,(own,part,shape(a),shape(b),shape(c))
        h=[shape(pixels(x,"HHH"))[1] for x in (own,"Modern")]; assert abs(h[0]/h[1]-1)<.09,("capitals as high as those of Modern",h)
        assert logo.svg(logo.new(None,name="Kuzey",font=own))==logo.svg(logo.new(None,name="Kuzey",font=like))  # and the outlines of logos and posters are its own
        d=lambda f: poster.draw(poster.bound({"head":"Kuzey","style":"words","font":f}),"square",scale=.3); assert (d(own)==d(like)).all() and (d(own)!=d("Modern")).any()
        p=logo.png(logo.new(None,name="HMg ığş",font=own),900)[...,3]>128; assert abs(shape(p)[0]/shape(pixels(own))[0]-1)<.06,"what is shown for choosing is what the film has"
    # captions: as the style by default, and an older film stays as it was
    st={**titles.DEFAULTS,"captions":"Cinema"}; said=[(0,3,"Merhaba")]; assert "captions_font" not in titles.key(st,None) and "Caption,Instrument Serif," in titles.script(640,360,9,st,"tr",said); own=titles.script(640,360,9,{**st,"captions_font":n},"tr",said); assert "Caption,Slate "+n in own
    for bad in ("Comic","../x",n+"x","x{\\b1}"):
        try: titles.bound({**titles.DEFAULTS,"lettering":bad}); assert 0,bad
        except ValueError: pass
    # deleted: everything opens and is drawn in Modern
    old=logo.svg(logo.new(None,name="Kuzey",font="Modern")); k=titles.key({**titles.DEFAULTS,"title_text":"x","lettering":n},None); assert T.delete(n.split("_")[0]) and T.here(n)=="Modern" and T.missing(n)
    titles.bound({**titles.DEFAULTS,"lettering":n}); assert (pixels(n)==pixels("Modern")).all() and logo.svg(logo.new(None,name="Kuzey",font=n))==old and poster.bound({"head":"x","font":n})["font"]==n and (d(n)==d("Modern")).all()
    assert titles.key({**titles.DEFAULTS,"title_text":"x","lettering":n},None)!=k and T.restore(n.split("_")[0]) and T.here(n)==n; T.delete(n.split("_")[0]); T.delete(m.split("_")[0]); trash_=T.trash; trash_.drop(n.split("_")[0]); trash_.drop(m.split("_")[0])

def test_pages():
    fake_engines(); threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: assert api("GET","/options")["fonts"]==[]; break
        except OSError: time.sleep(.2)
    font=T.renamed(BUILT("Poster"),"Kahve & Co"); shut=rights(T.renamed(BUILT("Retro"),"Closed"),2); lacks=T.renamed(only(BUILT("Slab"),"HAabcdefghijklmnopqrstuvwxyz"),"Poor")
    got=send("/fonts",font,_field="files",_name="kahve.ttf"); [n]=got["came"]; [q]=send("/fonts",shut,_field="files",_name="c.ttf")["came"]; [p]=send("/fonts",lacks,_field="files",_name="p.ttf")["came"]; assert [x["name"] for x in api("GET","/fonts")["items"]]==["Closed","Kahve & Co","Poor"]==[x["name"] for x in api("GET","/options")["fonts"]]
    assert send("/fonts",b"nothing",_field="files",_name="n.ttf")["left"][0]["name"]=="n.ttf"
    fid=n.split("_")[0]; assert api("POST","/fonts/"+fid,{"name":" Kahve  Evi "})["name"]=="Kahve Evi" and T.called(n)=="Kahve Evi"; api("POST","/fonts/"+fid,{"name":" "},400); api("POST","/fonts/"+"0"*12,{"name":"x"},404); api("DELETE","/fonts/x",fail=404)
    assert b"<path" in fetch(f"/lettering/{n}.svg?text=Kuzey") and fetch(f"/lettering/{n}.ttf")==font; fetch(f"/lettering/{p}.svg?text=%C4%9F",404); fetch("/lettering/"+"0"*12+"_00000000.svg",404); fetch("/lettering/..%2Fx.ttf",404)
    # in a film: title, card, words and captions; the finished file has it
    f=api("POST","/film",{"synopsis":"x","settings":{"fmt":"Custom","cw":320,"ch":192}}); f=wait(f["fid"]); f=edit(f,settings={"title_text":"Kuzey","lettering":n,"captions":"Clean","captions_font":q}); assert f["settings"]["lettering"]==n and f["settings"]["captions_font"]==q; edit_=lambda **e: api("POST",f"/film/{f['fid']}",e,400); edit_(settings={"lettering":"Comic"})
    api("POST",f"/film/{f['fid']}/render",{"what":"film"}); f=wait(f["fid"]); assert f["status"]=="done"
    b=brands.put(name="Kuzey",font=n); assert api("GET","/brands")["items"][0]["font"]==n
    # as a file: the one that may goes along, of the other one only the name does
    data=fetch(f"/film/{f['fid']}/file"); z=zipfile.ZipFile(io.BytesIO(data)); top=json.loads(z.read("film.json")); assert [x for x in z.namelist() if x.startswith("fonts/")]==[f"fonts/{n}.ttf"] and top["fonts"]=={n:"Kahve Evi",q:"Closed"} and top["slate"]==2
    kept=b"".join(backup.pack(backup.kept())); assert json.loads(zipfile.ZipFile(io.BytesIO(kept)).read("kept.json"))["backup"]==2
    # deleted: the film says that it is out of date and is made in Modern; brought back, it is made again
    assert api("DELETE","/fonts/"+fid)["ok"] and [(x["kind"],x["title"]) for x in api("GET","/deleted")["items"] if x["id"]==fid]==[("font","Kahve Evi")]; assert api("GET",f"/film/{f['fid']}")["status"]=="changed"; api("POST",f"/film/{f['fid']}/render",{"what":"film"}); assert wait(f["fid"])["status"]=="done" and fetch(f"/brands/{b['id']}/card.jpg")[:2]==b"\xff\xd8"
    api("POST",f"/deleted/{fid}/restore",{}); assert T.here(n)==n and api("GET",f"/film/{f['fid']}")["status"]=="changed"
    # another computer: nothing of it is there
    config.DATA=TMP/"other"; assert T.entries()==[]; g=filmfile.unpack(io.BytesIO(data)); new=g["settings"]["lettering"]; assert new!=n and T.here(new)==new and T.called(new)=="Kahve & Co" and g["fonts"]=={q:"Closed"} and g["settings"]["captions_font"]==q; v=api("GET",f"/film/{g['fid']}"); assert v["fonts"]=={q:"Closed"}
    assert filmfile.fonts(g)=={new:"Kahve & Co",q:"Closed"},"saved again it still knows the name"
    def forged(change):
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as w:
            for i in z.namelist(): w.writestr(*change(i,z.read(i)))
        out.seek(0); return out
    g=filmfile.unpack(forged(lambda k,d: (k,b"\0\1\0\0 no font" if k.startswith("fonts/") else d))); assert T.missing(g["settings"]["lettering"]) and g["fonts"][n]=="Kahve Evi","a font that is none: the film comes all the same"
    for bad in (f"fonts/../{n}.ttf","fonts/x.ttf",f"fonts/{n}.exe"):
        try: filmfile.unpack(forged(lambda k,d: (bad if k.startswith("fonts/") else k,d))); assert 0,bad
        except Problem: pass
    config.DATA=TMP/"third"; got=backup.unpack(io.BytesIO(kept)); assert got["fonts"]==[3,0] and got["brands"]==[1,0] and T.called(n)=="Kahve Evi" and T.file(n).read_bytes()==font and T.here(brands.get(b["id"])["font"])==n; assert backup.unpack(io.BytesIO(kept))["fonts"]==[0,3]
    T.file(q).unlink(); less=b"".join(backup.pack(backup.kept())); config.DATA=TMP/"fifth"; got=backup.unpack(io.BytesIO(less)); assert got["fonts"]==[2,0] and got["brands"]==[1,0] and T.here(n)==n and T.missing(q),"a font whose file is gone does not keep the rest from coming back"
    config.DATA=TMP/"fourth"; z2=zipfile.ZipFile(io.BytesIO(kept)); out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as w:
        for i in z2.namelist(): w.writestr(i,b"\0\1\0\0 no" if i.startswith("fonts/") else z2.read(i))
    try: backup.unpack(io.BytesIO(out.getvalue())); assert 0
    except Problem: assert T.entries()==[] and brands.entries()==[]

if __name__=="__main__":
    test_reading(); test_zip(); test_this_font(); test_pages(); print("typefaces ok")
