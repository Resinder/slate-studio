"""Self-check for brands: making, changing and wearing them through the HTTP API with the fake engines of test_film.py. Run: python test_brands.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import cv2, numpy as np
import brands, film, filmfile, planner, poster, titles, webpage, writer
from test_library import fetch, form
from test_logo import done, drawn, picture
from test_poster import WORDS, cup, cv, many

def sign(bgr):
    p=np.full((120,300,3),255,np.uint8); cv2.rectangle(p,(20,20),(280,100),bgr,-1); return cv(p)
look=lambda b: cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
hue=lambda c: int(np.argmax(poster.bgr(c)))  # 0 blue, 1 green, 2 red
colours=lambda b: {k:b[k] for k in poster.COLOURS}

def late(do):
    """As if it were tomorrow: what was taken out of a brand cannot come back any more."""
    was=brands.UNDO; brands.UNDO=0
    try: return do()
    finally: brands.UNDO=was

def test_more_than_one():
    """Several logos, more colours and a second lettering: which logo is worn where, and what is from before. Without the server."""
    config.DATA=TMP/"more"; made=lambda w,h,bgr: np.dstack([np.full((h,w,3),bgr,np.uint8),np.pad(np.full((h-20,w-20),255,np.uint8),10)])
    red,white,square=(30,30,200),(255,255,255),(20,20,20); b=brands.put(name="Kahve",sign=made(400,100,red)); assert [l["dark"] for l in b["logos"]]==[False] and b["textfont"]=="" and b["extra"]==[],b
    ink=lambda p: tuple(int(v) for v in p[p.shape[0]//2,p.shape[1]//2,:3]); id=b["id"]; put=lambda **k: brands.put(id,**k); one=b["logo"]
    b=put(sign=made(400,100,white)); b=put(sign=made(200,200,square)); assert [(l["shape"]>2,l["dark"]) for l in b["logos"]]==[(True,False),(True,True),(False,False)] and b["logo"]==one,b
    assert ink(brands.picture(b,"#ffffff"))==red and ink(brands.picture(b,"#101012"))!=square and ink(brands.picture(b,"#ffffff",False))==square and ink(brands.picture(b,"#101012",False))!=square,"what can be seen comes first, then the shape"
    b=put(sign=made(200,200,white)); assert len(b["logos"])==4 and ink(brands.picture(b,"#101012",False))==white and brands.picture(b,"#101012",False).shape[:2]==(180,180) and ink(brands.picture(b,"#101012"))==white and brands.picture(b,"#101012").shape[1]==380
    s=brands.signs(b); assert ink(s["logo"])==red and ink(s["logo_dark"])==white and s["logo"].shape[1]==380; again=put(sign=made(420,100,red)); assert len(again["logos"])==4 and again["logo"]!=one,"one of each kind"
    names=lambda b: [{k:l[k] for k in ("file","dark")} for l in b["logos"]]; back=put(logos=names(b)); assert back["logos"]==b["logos"] and back["logo"]==one,"undo"
    for wrong in ({"logos":[{"file":"../x.png","dark":False}]},{"logos":[{**names(b)[0]},{**names(b)[0]}]},{"extra":["red"]},{"extra":["#ffffff"]*6},{"textfont":"Comic"}):
        try: put(**wrong); raise SystemExit(f"taken: {wrong}")
        except ValueError: pass
    b=put(logos=names(b)[2:],extra=["#aabbcc","#112233"],textfont="Classic"); assert len(b["logos"])==2 and brands.signs(b)["logo"].shape[0]==180 and brands.listed()[0]["extra"]==["#aabbcc","#112233"]
    only=put(logos=names(b)[:1]); assert brands.signs(only)["logo_dark"] is None
    was={k:b[k] for k in ("extra","textfont","sizes")}|{"logos":names(b)}; b=put(sizes=["a5","600x300px"],textfont="",logos=[]); assert b["sizes"]==["a5","600x300px"] and put(line="x")["sizes"]==b["sizes"]
    b=put(**was); assert b["sizes"]==[] and b["textfont"]=="Classic" and len(b["logos"])==2 and put(sizes=["a5"],**{k:v for k,v in was.items() if k!="sizes"})["sizes"]==["a5"]; b=put(**was)  # a step back brings the sizes back with the rest
    import backup; y=backup.a_brand({**b,"sizes":["a5"]},lambda n: True); assert y["sizes"]==["a5"] and len(y["logos"])==2 and y["textfont"]=="Classic" and backup.a_brand(b,lambda n: True)["sizes"]==[]  # and so does a backup

    # a poster wears both letterings, and one without a second looks as it always did
    d=poster.bound({**poster.DEFAULTS,"font":"Heavy","small":"kahve.com","head":"Tea","style":"words"}); on=brands.on_poster(d,{**b,"font":"Heavy"}); assert (on["font"],on["textfont"])==("Heavy","Classic")
    old={k:v for k,v in d.items() if k!="textfont"}; same=poster.draw({**old,"textfont":""},"square",scale=.3); assert np.array_equal(same,poster.draw(d,"square",scale=.3)) and not np.array_equal(same,poster.draw({**d,"textfont":"Classic"},"square",scale=.3))
    assert brands.on_poster({**d,"head":"","small":"Кофе"},{**b,"font":"Modern","textfont":"Classic"})["textfont"]!="Classic","a lettering without the letters is not taken"

    # the end card and the title of a film: the small lines in the second one; a film of today keeps its key, so it is not made again
    st={**titles.DEFAULTS,"title_text":"Big\nsmall","lang":"en"}; assert "textfont" not in titles.key(st,None) and r"\fn" not in titles.script(640,360,9,st,"en",[])
    st["textfont"]="Classic"; assert titles.key(st,None)["textfont"]=="Classic" and r"\N{\fnMarcellus\fs" in titles.script(640,360,9,st,"en",[]); titles.bound(st)

    # a brand from before, also one that an older Slate Studio changed since
    f=brands.folder(id)/"brand.json"; n=json.loads(f.read_text(encoding="utf-8")); n["logo"]=n["logos"][0]["file"]; before={k:v for k,v in n.items() if k not in ("logos","textfont","extra","gone")}
    f.write_text(json.dumps(before),encoding="utf-8"); x=brands.get(id); assert [l["file"] for l in x["logos"]]==[n["logo"]] and x["textfont"]=="" and x["gone"]==[],x
    f.write_text(json.dumps({**n,"logo":"12345678.png","shape":3}),encoding="utf-8"); assert [l["file"] for l in brands.get(id)["logos"]]==["12345678.png"]
    f.write_text(json.dumps({**n,"logo":None,"shape":None}),encoding="utf-8"); assert brands.get(id)["logos"]==[]; brands.delete(id)

def test_brands():
    config.DATA=TMP/"data"; fake_engines(); HAVE.add("references"); nobody="0"*12; new=lambda fail=None,**f: many("/brands",{},fail,**f); change=lambda b,**k: api("POST","/brands/"+b["id"],k); listed=lambda: api("GET","/brands")["items"]
    P.klein=lambda *a,**k: picture("new.png",cv(cup())); P.picture=P.klein; planner.poster=lambda brief,lang,pages: {**WORDS,"picture":"a red cup","pages":[]}
    threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: assert listed()==[]; break
        except OSError: time.sleep(0.2)

    # making and changing: what cannot be is refused and changes nothing
    new(400,name="  "); a=new(name="  Kadıköy   Kahve "); id=a["id"]; to=f"/brands/{id}"; assert a["name"]=="Kadıköy Kahve" and a["logo"] is None and a["readable"] and not a["lacks"] and a["palettes"]==[],a
    for wrong in ({"font":"Comic"},{"ink":"red"},{"name":" "},{"name":5},{"ink":None,"font":["Classic"]}): api("POST",to,wrong,400)
    assert listed()==[a]; api("POST","/brands/"+nobody,{"name":"x"},404); fetch("/brands/nope/card.jpg",404)

    # the first logo brings the colours; colours somebody has chosen stay when the logo changes
    many(to+"/logo",{"file":b"no"},400); b=many(to+"/logo",{"file":sign((30,150,20))}); assert hue(b["accent"])==1 and len(b["palettes"])==5 and look(fetch(b["logo"])).shape[2]==4 and colours(b)!=colours(a),b
    c=api("POST",to,{"accent":"#c02010","line":"kadikoykahve.com","evil":1}); assert c["line"] and "evil" not in c
    d=many(to+"/logo",{"file":sign((200,60,20))}); assert colours(d)==colours(c) and d["logo"]!=b["logo"] and len(d["logos"])==1,d; assert api("POST",to,{"logos":[{"file":Path(b["logo"]).name,"dark":False}]})["logo"]==b["logo"],"a wrong drop can be undone"; assert api("POST",to,{"logos":[{"file":Path(d["logo"]).name,"dark":False}]})["logo"]==d["logo"]; fetch(f"{to}/..%5Cbrand.json",404)
    assert api("POST",to,{"ink":d["ground"]})["readable"] is False; api("POST",to,{"ink":c["ink"]})
    for name,shape in (("card.jpg",(360,640,3)),("poster.jpg",(800,640,3))): assert look(fetch(f"{to}/{name}?w=640")).shape==shape,name
    russian=new(name="Кофе"); r=f"/brands/{russian['id']}"; got=change(russian,font="Fashion",line="утром"); assert got["lacks"] and got["name"]=="Кофе"; fetch(r+"/poster.jpg"); fetch(r+"/card.jpg")
    assert [x["id"] for x in listed()]==[russian["id"],id] and {x["name"] for x in api("GET","/models")["brands"]}=={"Кофе","Kadıköy Kahve"}
    assert not list(OUT.glob("*_logo*")) and not list(OUT.glob("brand_*")),list(OUT.iterdir())

    # in one go, from a web page: the colour of the page counts only when the logo has none
    e=many("/brands",{"file":sign((30,150,20))},name="Yol",line="yol.com",hue="#c02010"); assert hue(e["accent"])==1 and e["line"]=="yol.com" and e["logo"],e
    g=many("/brands",{"file":sign((20,20,20))},name="Kara",hue="#c02010"); assert hue(g["accent"])==2 and g["readable"],g; w=new(name="Ak",hue="#c02010"); assert hue(w["accent"])==2 and w["logo"] is None,w
    n=len(listed()); new(400,name="x",hue="red"); many("/brands",{"file":b"no"},400,name="x"); assert len(listed())==n; [api("DELETE","/brands/"+x["id"]) for x in (e,g,w)]
    was=webpage.owner; webpage.owner=lambda url: {"url":url,"logos":[]}; assert api("POST","/brands/page",{"url":"a.com"})["url"]=="a.com"; webpage.owner=was; api("POST","/brands/page",{"url":"http://127.0.0.1/"},400)

    # an ad in the brand: its own copy of everything, and another brand takes the place of the first
    api("POST","/film",{"synopsis":"x","blank":True,"brand":nobody},404)
    v=api("POST","/film",{"synopsis":"coffee","mode":"ad","blank":True,"brand":id}); st=v["settings"]; f="/film/"+v["fid"]
    assert st["card"] and st["accent"]=="#c02010" and st["card_color"]==c["ground"] and st["lettering"]==c["font"] and st["card_text"].splitlines()[-1]=="kadikoykahve.com" and v["brand"]["id"]==id,v
    pic=v["logo"]["image"]; assert (OUT/pic).is_file(); m=change(new(name="Mor"),line="mor.com",accent="#8020a0")
    v=api("POST",f+"/brand",{"brand":m["id"]}); assert v["settings"]["accent"]=="#8020a0" and "mor.com" in v["settings"]["card_text"] and "kadikoy" not in v["settings"]["card_text"] and v["brand"]["id"]==m["id"],v
    api("POST",f+"/brand",{"brand":nobody},404); v=api("POST",f+"/brand",{"brand":id}); api("DELETE",to); fetch(to+"/card.jpg",404)
    assert api("GET",f)["settings"]==v["settings"] and (OUT/v["logo"]["image"]).is_file(),"a film keeps what it wears"

    # the sizes of its posters: for new ones, and for one whose sizes nobody has chosen
    z=new(name="Boy"); assert z["sizes"]==[]; z=change(z,sizes=["a5","600x300px"]); assert z["sizes"]==["a5","600x300px"] and change(z,line="x")["sizes"]==z["sizes"]; six={**poster.DEFAULTS}
    for wrong in (["round"],["9999x9999mm"],"a5",[5],5): api("POST","/brands/"+z["id"],{"sizes":wrong},400)
    assert brands.on_poster(six,z)["sizes"]==z["sizes"] and brands.on_poster({**six,"sizes":["card"]},z)["sizes"]==["card"] and brands.on_poster(six,change(z,sizes=[]))["sizes"]==[*poster.FIRST]==poster.DEFAULTS["sizes"]; api("DELETE","/brands/"+z["id"])

    # what the writer should know goes with the brief, and stays with the film for later changes
    real=planner.plan_ad; heard=[]; named=[]; told=planner.tongue; planner.tongue=lambda text: "tr"; planner.plan_ad=lambda brief,n,ln,*a,**k: named.append(ln) or heard.append(brief) or planner.normalize_plan({"scenes":[{"visual":"a cup"}]}); w=new(name="Kahve",about="  We roast  on Mondays.\n\nNever say <cheap>. "); assert w["about"]=="We roast on Mondays.\n\nNever say <cheap>.",w
    v=api("POST","/film",{"synopsis":"a cup","mode":"ad","brand":w["id"]}); assert heard[0].endswith(": a cup") and '"Kahve"' in heard[0] and "on Mondays" in heard[0] and v["synopsis"]=="a cup" and v["settings"]["lang"]=="tr",(heard,v["settings"])
    ctx=film.load(v["fid"]); assert "on Mondays" in writer.about(ctx) and "Kahve" not in writer.about({**ctx,"brand":{"id":w["id"],"line":""}}); filmfile.checked({k:v for k,v in ctx.items() if k not in filmfile.BY})
    api("POST","/film",{"synopsis":"a cup","mode":"ad"}); assert heard[1]=="a cup" and named==["Turkish",planner.SAME] and planner.for_brand("",{"name":"x"}).endswith(planner.NO_WORDS); planner.plan_ad,planner.tongue=real,told; api("DELETE","/brands/"+w["id"])

    # its voice is a copy of one from the library, and its music is told in words; in a film both are the narrator's and the film's
    speech=media("me.wav","-f","lavfi","-i","sine=300:d=6"); e=form({"name":"Ayşe","kind":"voice"},recording=("me.wav",speech)); mute=form({"name":"Bo"}); h=new(name="Ses"); to="/brands/"+h["id"]; assert h["voice"] is None and h["music"]==""
    api("POST",to,{"voice":"lib:"+nobody},404); api("POST",to,{"voice":mute["id"]},400); api("POST",to,{"voice":5},400); h=change(h,voice="lib:"+e["id"],music=" solo   piano ")
    assert h["voice"]["name"]=="Ayşe" and h["music"]=="solo piano" and fetch(h["voice"]["wav"])[:4]==b"RIFF" and change(h,line="ses.com")["voice"]==h["voice"],h
    api("DELETE","/library/"+e["id"]); fetch(h["voice"]["wav"]); assert next(b for b in api("GET","/models")["brands"] if b["id"]==h["id"])["voice"]=={"name":"Ayşe"}
    film_=lambda **s: api("POST","/film",{"synopsis":"x","blank":True,"brand":h["id"],"settings":s}); wear=lambda v,b: api("POST",f"/film/{v['fid']}/brand",{"brand":b["id"]})
    v=film_(); wav=v["narrator_file"]; assert v["narrator"]=="Ayşe" and (OUT/wav).read_bytes()==fetch(h["voice"]["wav"]) and v["settings"]["musicstyle"]=="solo piano" and not v["settings"]["voice"],v
    assert wear(v,h)["narrator_file"]==wav,"the same voice again must not cost the narration"; bare=new(name="Boş"); x=wear(v,bare); assert not x["narrator"] and x["settings"]["musicstyle"]=="",x
    x=wear(x,g:=many(f"/brands/{bare['id']}/logo",{"file":sign((30,150,20))})); assert x["logo"]; x=wear(x,h); assert not x["logo"] and x["narrator"]=="Ayşe","the logo of another company goes"
    own=form({"name":"Can","kind":"voice"},recording=("me.wav",speech)); v=film_(voice="lib:"+own["id"],musicstyle="jazz trio"); assert v["narrator"]=="Can" and v["settings"]["musicstyle"]=="jazz trio","what was chosen for this film comes first"
    x=wear(v,bare); assert x["narrator"]=="Can" and x["settings"]["musicstyle"]=="jazz trio","only what a brand brought goes with it"
    x=wear(x,h); c=api("POST",f"/film/{x['fid']}/copy",{}); assert api("GET","/film/"+c["fid"])["narrator"]=="Ayşe",c
    n=change(h,voice=""); assert n["voice"] is None; back=change(h,voice=Path(h["voice"]["wav"]).name); assert back["voice"]==h["voice"],"undo"; change(h,voice=""); late(lambda: change(h,line="x")); assert [f.name for f in (config.DATA/"brands"/h["id"]).iterdir()]==["brand.json"]; api("POST",to,{"voice":Path(h["voice"]["wav"]).name},404)
    f=config.DATA/"brands"/h["id"]/"brand.json"; old=json.loads(f.read_text(encoding="utf-8")); [old.pop(k) for k in ("voice","music")]; f.write_text(json.dumps(old),encoding="utf-8"); assert next(b for b in listed() if b["id"]==h["id"])["music"]=="","one from before voices"
    old=next(b for b in listed() if b["id"]==h["id"]); api("DELETE","/brands/"+h["id"]); x=next(x for x in api("GET","/deleted")["items"] if x["id"]==h["id"]); assert (x["kind"],x["title"])==("brand",old["name"]),x
    api("POST",f"/deleted/{h['id']}/restore",{}); assert next(b for b in listed() if b["id"]==h["id"])==old
    b=next(b for b in listed() if b["id"]==bare["id"]); k=api("POST",f"/brands/{b['id']}/copy",{}); assert k["name"]=="Boş copy" and k["id"]!=b["id"] and k["logo"]!=b["logo"] and fetch(k["logo"])==fetch(b["logo"]),k; api("DELETE","/brands/"+k["id"])
    [api("DELETE","/brands/"+b["id"]) for b in (h,bare)]

    # posters: a new one, and an open one
    many(to+"/logo",{"file":sign((30,150,20))},404); g=new(name="Yeşil"); many(f"/brands/{g['id']}/logo",{"file":sign((30,150,20))}); g=change(g,font="Classic",line="yesil.com")
    many("/poster",{},404,topic="tea",brand=nobody); p,j=done(many("/poster",{},topic="tea",small="",brand=g["id"])); x=api("GET","/poster/"+p); assert j["status"]=="done" and colours(x)==colours(g) and x["font"]=="Classic" and "logo" in x["has"],(j,x)
    q,_=done(many("/poster",{},head="Sale",style="words")); assert "logo" not in api("GET","/poster/"+q)["has"]; x=api("POST",f"/poster/{q}/brand",{"brand":g["id"]})
    assert colours(x)==colours(g) and x["has"]==["logo"] and x["logo"] and x["head"]=="Sale" and x["small"]=="yesil.com" and api("GET","/poster/"+q)["ink"]==g["ink"],x
    q,_=done(many("/poster",{},head="Кофе",style="words",font="Fine")); change(g,font="Fashion"); x=api("POST",f"/poster/{q}/brand",{"brand":g["id"]}); assert x["font"]=="Fine" and x["textfont"]=="" and x["head"]=="Кофе","a lettering without the letters is not taken"

    # what was made for a brand is found by it: by the one it wears now, also in posters from before the note had it
    of=lambda: {x["id"]:x["brand"] for x in api("GET","/gallery")["items"]}; assert of()[p]==of()[q]==g["id"]
    z,_=done(many("/poster",{},head="Tea",style="words",brand=g["id"])); y=new(name="Mavi"); assert of()[z]==g["id"]; api("POST",f"/poster/{z}/brand",{"brand":y["id"]}); assert of()[z]==y["id"]
    f=api("POST","/film",{"synopsis":"x","blank":True,"brand":g["id"]})["fid"]; bare=api("POST","/film",{"synopsis":"x","blank":True})["fid"]; card={x["fid"]:x["brand"] for x in api("GET","/films")["items"]}; assert card[f]==g["id"] and card[bare]==""

    # from a logo of the Logo room, and through the public API
    l,j=done(many("/logo",{"file":cv(drawn())},name="Fener",tagline="Since 1921",keep="true")); assert j["status"]=="done",j; k=new(made=l); assert k["name"]=="Fener" and k["line"]=="Since 1921" and k["logo"] and k["palettes"],k; new(404,made=nobody)
    alone,j=done(many("/logo",{"file":cv(drawn())},name="Fener",keep="true")); assert abs(new(made=alone)["shape"]-k["shape"])<.01,"its line is not written twice, in the logo and under it"
    assert k["id"] in [x["id"] for x in api("GET","/api/v1/options")["brands"]]; api("POST","/api/v1/jobs",{"kind":"poster","prompt":"x","brand":nobody},400); api("POST","/api/v1/jobs",{"kind":"film","synopsis":"x","brand":nobody},400)
    r=api("POST","/api/v1/jobs",{"kind":"poster","prompt":"a lighthouse","brand":k["id"]}); s=api("GET",f"/api/v1/jobs/{r['id']}?wait=30"); assert s["status"]=="done" and colours(api("GET","/poster/"+r["id"]))==colours(k),s
    n=change(k,logo=False); assert n["logo"] is None and n["logos"]==[]; late(lambda: change(k,line="x")); assert len(list((config.DATA/"brands"/k["id"]).iterdir()))==1
    (config.DATA/"brands"/k["id"]/"brand.json").write_text("{"); assert k["id"] not in [x["id"] for x in listed()],"a broken one never costs the others"

if __name__=="__main__":
    for t in (test_more_than_one,test_brands): t(); print("ok:",t.__name__,flush=True)
    P.STOP.set(); shutil.rmtree(TMP,ignore_errors=True); os._exit(0)
