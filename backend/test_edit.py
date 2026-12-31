"""Self-check for the Edit room: own clips and photos, put together without any model. Run: python test_edit.py"""
from test_film import *

def picture(name, colour, size="1920x1080"): return media(name,"-f","lavfi","-i",f"color={colour}:s={size}:d=1","-frames:v","1")
def video(name, sec, size, *more): return media(name,"-f","lavfi","-i",f"testsrc=s={size}:r=30:d={sec},noise=alls=60",*more,"-pix_fmt","yuv420p")
def pixel(name, at, x=.5): f=TMP/"pixel.png"; P.frame_at(OUT/name,at,f); import cv2; im=cv2.imread(str(f)); return [int(x) for x in im[im.shape[0]//2,int(im.shape[1]*x)]][::-1]
def words(s): return {k:s[k] for k in ("id","visual","motion","seconds","narration","photo","continues","take","enter","enter_sec","vol","fit","text","text_at","text_size")}

def test_edit():
    fake_engines(); threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: api("GET","/films"); break
        except OSError: time.sleep(0.2)
    v=api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144}}); at=f"/film/{v['fid']}/upload"
    assert (v["mode"],v["settings"]["music"],v["settings"]["upscale"],v["settings"]["fps"],len(v["scenes"]))==("edit",False,"1080p",30,1), v
    o=api("GET","/options"); assert o["glides"]["dolly in"] and o["max_sounds"] and o["text_sizes"].keys()==set(o["lettering"]), o["text_sizes"]
    assert urllib.request.urlopen(f"http://127.0.0.1:{PORT}/lettering/Elegant.ttf").read(4)==b"\0\1\0\0"  # the quick preview writes with it

    # the first file fills the empty scene, the next ones go where they are dropped
    v=send(at,picture("red.png","red"),at=0); assert len(v["scenes"])==1 and v["scenes"][0]["photo"], v
    v=send(at,video("clip.mp4",3,"1920x1080","-f","lavfi","-i","sine=frequency=500:duration=3")); v=send(at,picture("blue.png","blue"),at=1)
    a,b,c=v["scenes"]; assert (b["photo"],c["photo"],c["takes"][0]["lines"],states(v))==(True,False,1080,["new","new","ok"]), v

    # a photo needs no model: it stands still or the camera moves over it, for any time
    v=edit(v,scenes=[{**words(a),"seconds":1.5},{**words(b),"seconds":.7,"motion":"dolly in"},words(c)]); assert [s["seconds"] for s in v["scenes"]]==[1.5,.7,5] and v["estimate"]<10, v
    v=run(v); assert v["status"]=="done" and not CALLS and v["estimate"]==0, (CALLS,v)
    assert P.ff_size(OUT/v["file"])==(1920,1080) and abs(P.ff_dur(OUT/v["file"])-5.2)<.1, P.ff_dur(OUT/v["file"])
    assert pixel(v["file"],.7)[0]>200 and pixel(v["file"],1.8)[2]>200 and loud(v["file"],2.5,5)>-40>loud(v["file"],0,2)

    # own files keep their detail in a larger film: the fine grain of the original is still there, which a clip of 144 lines cannot have
    lines=lambda f,at: float(subprocess.run([P.FFMPEG,"-ss",str(at),"-i",str(f),"-frames:v","1","-vf","sobel,signalstats,metadata=print:file=-","-f","null","-"],capture_output=True,text=True).stdout.split("YAVG=")[1].split()[0])
    whole=TMP/"scaled.mp4"; P.upscale_video(OUT/v["scenes"][2]["takes"][0]["clip"],whole,1080); assert lines(OUT/v["file"],4)>1.3*lines(whole,2), (lines(OUT/v["file"],4),lines(whole,2))

    # split at the play head: two parts of one clip, without a new render and without a lost or doubled picture
    a,b,c=v["scenes"]; two=[{**words(c),"trims":[[0,c["takes"][0]["sec"]-1]]},{**words(c),"id":"aaaaaa","like":c["id"],"trims":[[1-1/30,0]]}]
    v=edit(v,scenes=[words(a),words(b),*two]); d=v["scenes"][3]; assert states(v)==["ok"]*4 and d["takes"][0]["clip"]==c["takes"][0]["clip"] and d["takes"][0]["trim"]!=v["scenes"][2]["takes"][0]["trim"], v
    long=P.ff_dur(OUT/v["file"]); v=run(v); assert not CALLS and v["status"]=="done" and abs(P.ff_dur(OUT/v["file"])-long)<.02, (long,P.ff_dur(OUT/v["file"]))
    assert film.alike(film.load(v["fid"]))[1]==[False,False,False,True]
    v=edit(v,scenes=[words(s) for s in v["scenes"][:3]]); v=edit(v,scenes=[*map(words,v["scenes"]),{**words(c),"id":"aaaaaa","like":a["id"]}])  # undo and redo: it is still the same scene
    assert v["scenes"][3]["takes"][0]["source"]==c["takes"][0]["source"], v

    # a copy has a voice file of its own, because a new recording takes the old file away
    s=words(v["scenes"][0]); v=edit(v,settings={"narrate":True},scenes=[{**s,"narration":"Look at this."},*map(words,v["scenes"][1:])]); v=run(v,"voice",s["id"]); s=v["scenes"][0]
    v=edit(v,scenes=[*map(words,v["scenes"]),{**words(s),"id":"bbbbbb","like":s["id"]}]); one,two=v["scenes"][0],v["scenes"][-1]
    assert one["line"]["wav"]!=two["line"]["wav"] and two["line"]["fresh"], v
    v=edit(v,scenes=[{**words(one),"narration":"Something else."},*map(words,v["scenes"][1:])]); v=run(v); assert CALLS.count("voice")==1 and (OUT/two["line"]["wav"]).is_file() and v["status"]=="done", CALLS

    # brought to life: the same photo goes to the video model, and undo finds the still take again
    s=v["scenes"][1]; v=edit(v,scenes=[words(x) if x is not s else {**words(x),"photo":False,"seconds":2} for x in v["scenes"]]); assert states(v)[1]=="stale", v
    v=run(v); assert len(clips())==1 and v["status"]=="done", CALLS
    # with fine detail only what has no large original is drawn again
    HAVE.add("detail"); v=edit(v,settings={"detail":True}); CALLS.clear(); v=run(v); assert CALLS.count("large")==1 and v["estimate"]==0 and P.ff_size(OUT/v["file"])==(1920,1080), (CALLS,v["estimate"])

    # in another format nothing fits any more: the film still opens, and is made again from the same files
    v=edit(v,settings={"cw":144,"ch":256}); assert v["estimate"]>0 and v["status"]=="changed" and any(x["fid"]==v["fid"] for x in api("GET","/films")["items"]), v
    v=run(v); assert v["status"]=="done" and P.ff_size(OUT/v["file"])==(1080,1920), v
    real=film.card  # a film that cannot be shown does not hide the others
    def torn(c,*a):
        if c["fid"]==v["fid"]: raise KeyError("x")
        return real(c,*a)
    n=len(api("GET","/films")["items"]); film.card=torn; assert len(api("GET","/films")["items"])==n-1; film.card=real

    # a picture dropped in a film that a writer planned still comes to life
    v=api("POST","/film",{"synopsis":"a robot","settings":{"fmt":"Custom","cw":64,"ch":64}}); v=send(f"/film/{v['fid']}/upload",picture("green.png","green"),at=1)
    assert len(v["scenes"])==4 and v["scenes"][1]["own"] and not v["scenes"][1]["photo"], v
    send(f"/film/{v['fid']}/upload",picture("green.png","green"),404,scene="ffffff",at=1)

def test_format():
    """Another format of a film of the user's own videos: they are fitted when the film is finished. Until then they keep their length and what was cut, and nothing asks for a video model."""
    v=api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144,"upscale":"None"}}); at=f"/film/{v['fid']}/upload"
    v=send(at,video("own.mp4",4,"640x360","-f","lavfi","-i","sine=frequency=500:duration=4"),at=0); v=send(at,video("fast.mp4",8,"640x360"),at=1); v=run(v,"speed",v["scenes"][1]["id"],"2")
    a,b=v["scenes"]; v=edit(v,scenes=[{**words(a),"trims":[[.5,2]]},{**words(a),"id":"aaaaaa","like":a["id"],"trims":[[2,0]]},{**words(b),"trims":[x.get("trim") for x in b["takes"][:-1]]+[[1,0]]}])
    v=run(v); assert v["status"]=="done" and states(v)==["ok"]*3, v; was=P.ff_dur(OUT/v["file"]); assert abs(was-6.5)<.2, was
    spans=lambda v: [round(y-x,2) for x,y in film.spans(film.load(v["fid"])).values()]; long=spans(v); trims=lambda v: [s["takes"][s["take"]].get("trim") for s in v["scenes"]]; cut=trims(v)
    v=edit(v,settings={"cw":144,"ch":256}); assert states(v)==["stale"]*3 and all(s["refit"] for s in v["scenes"]) and v["status"]=="changed" and (spans(v),trims(v))==(long,cut), (v["status"],states(v),spans(v),long)
    ctx=film.load(v["fid"]); s=ctx["scenes"][0]; film.clip_of(ctx,s); import captions; assert captions.can_hear(ctx,s) and not film.take(ctx,s) and v["estimate"]<20, v["estimate"]
    v=edit(v,scenes=[{**words(v["scenes"][0]),"trims":[[1,2]]},*map(words,v["scenes"][1:])]); assert spans(v)[0]==round(long[0]-.5,2), "it can be cut before it is fitted"
    from web import films as rooms; had=rooms.can_animate
    def no(model): raise rooms.HTTPException(400,"no video model")
    rooms.can_animate=no
    try: v=run(v); x=send(f"/film/{api('POST','/film',{'blank':True,'mode':'edit','settings':{'fmt':'Custom','cw':256,'ch':144,'upscale':'None'}})['fid']}/upload",picture("still.png","green"),at=0); x=run(x); assert x["status"]=="done" and x["scenes"][0]["photo"], "a photo needs no video model either"
    finally: rooms.can_animate=had
    assert v["status"]=="done" and states(v)==["ok"]*3 and not any(s["refit"] for s in v["scenes"]) and P.ff_size(OUT/v["file"])==(144,256) and abs(P.ff_dur(OUT/v["file"])-was+.5)<.1, (P.ff_dur(OUT/v["file"]),was)
    v=edit(v,settings={"cw":256,"ch":144}); assert states(v)==["stale"]*3; v=run(v,"pace",v["scenes"][0]["id"],json.dumps({"points":[[0,2,0]]})); v=run(v); assert v["status"]=="done" and P.ff_size(OUT/v["file"])==(256,144), v
def test_studio():
    """Speed, volume, words and frame of a clip, and sounds laid anywhere under the film."""
    v=api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144,"upscale":"None"}}); at=f"/film/{v['fid']}/upload"; todo=f"/film/{v['fid']}/render"; CALLS.clear()

    # an upright photo or video is seen whole in a wide film, unless the user wants it to fill the frame
    media("wide.mp4","-f","lavfi","-i","color=white:s=640x360:r=30:d=1","-pix_fmt","yuv420p"); P.ff("-display_rotation","90","-i",TMP/"wide.mp4","-c","copy",TMP/"phone.mp4"); assert P.ff_size(TMP/"phone.mp4")==(360,640)
    v=send(at,picture("tall.png","white","360x640")); v=send(at,(TMP/"phone.mp4").read_bytes()); assert [s["whole"] for s in v["scenes"]]==[True,True], v
    v=edit(v,scenes=[{**words(v["scenes"][0]),"seconds":1},words(v["scenes"][1])]); v=run(v); assert all(min(pixel(v["file"],t))>240>max(pixel(v["file"],t,.02)) for t in (.5,1.5)), v
    a,b=v["scenes"]; v=edit(v,scenes=[{**words(a),"fit":"fill"},words(b)]); assert states(v)==["stale","ok"]; v=run(v,"fit",b["id"],"fill"); v=run(v)
    assert all(min(pixel(v["file"],t,.02))>240 for t in (.5,1.5)) and v["status"]=="done" and not CALLS, v

    # twice as fast: half as long, with its sound and what was trimmed off; the take from before is still there
    v=send(at,video("tone.mp4",4,"256x144","-f","lavfi","-i","sine=frequency=500:duration=4")); c=v["scenes"][2]; long=c["takes"][0]["sec"]
    v=edit(v,scenes=[words(a),words(b),{**words(c),"trims":[[1,0]]}]); v=run(v,"speed",c["id"],"2"); c=v["scenes"][2]; t=c["takes"][1]
    assert (c["take"],t["speed"])==(1,2) and abs(t["sec"]-long/2)<.05 and abs(P.ff_dur(OUT/t["sound"])-2)<.05 and abs(t["trim"][0]-.5)<.02 and v["status"]=="changed", v
    v=run(v,"speed",c["id"],"1"); assert v["scenes"][2]["take"]==0 and len(v["scenes"][2]["takes"])==2, v
    v=run(v,"speed",c["id"],"0.25"); assert abs(P.ff_dur(OUT/v["scenes"][2]["takes"][2]["sound"])-16)<.1; v=run(v,"speed",c["id"],"2")
    for what,text in (("speed","0"),("speed","nan"),("speed","9"),("fit","x")): api("POST",todo,{"what":what,"scene":c["id"],"text":text},400)
    api("POST",todo,{"what":"speed","scene":a["id"],"text":"2"},400)

    # how loud a clip is, and words on it
    v=run(v); before=loud(v["file"],2.2,3); s=[words(x) for x in v["scenes"]]; v=edit(v,scenes=[*s[:2],{**s[2],"vol":0}]); assert v["status"]=="changed"; v=run(v); assert before>-40>loud(v["file"],2.2,3), before
    dark=lambda x: {**words(x),"text":"MM MM","text_at":"middle","text_size":"large"}; one=words(v["scenes"][0]); v=edit(v,settings={"lettering":"Heavy"},scenes=[one,dark(v["scenes"][1]),words(v["scenes"][2])]); f=v["file"]; assert v["status"]=="changed"; v=run(v)
    grey=lambda f,at: float(subprocess.run([P.FFMPEG,"-ss",str(at),"-i",str(OUT/f),"-frames:v","1","-vf","sobel,signalstats,metadata=print:file=-","-f","null","-"],capture_output=True,text=True).stdout.split("YAVG=")[1].split()[0])
    assert grey(v["file"],1.5)>grey(v["file"],.5)+2 and max(abs(a-b) for a,b in zip(film.load(v["fid"])["words"][0],[v["scenes"][0]["takes"][-1]["sec"],v["scenes"][1]["takes"][-1]["sec"]-1/30]))<.01, (grey(v["file"],1.5),grey(v["file"],.5),film.load(v["fid"])["words"])

    # a sound lies anywhere under the film; it can be cut, moved, made louder, taken away and brought back
    beep=media("beep.wav","-f","lavfi","-i","sine=frequency=800:duration=2"); v=send(at,beep,use="sound",at=1.5); [x]=v["sounds"]; assert (x["name"],x["at"],x["len"],x["vol"],x["talk"])==("mine",1.5,2,100,False), x
    v=run(v); assert loud(v["file"],1.6,2.9)>-40>loud(v["file"],0,1.4), v["sounds"]
    v=edit(v,sounds=[{**x,"at":0,"len":.5,"wav":"other.wav"},{"id":"abcdef","like":x["id"],"at":2,"from":.5,"len":9,"talk":True,"fade":True}]); p,q=v["sounds"]; assert (p["wav"],q["wav"],q["from"],q["len"],q["fade"])==(x["wav"],x["wav"],.5,1.5,True) and v["status"]=="changed", v["sounds"]
    v=run(v); assert loud(v["file"],0,.5)>-40>loud(v["file"],.6,1.9) and loud(v["file"],2.3,2.9)>-40 and v["status"]=="done"
    v=edit(v,sounds=[]); v=edit(v,sounds=[p]); assert v["sounds"]==[p] and v["fid"]; v=edit(v,sounds=[{**p,"vol":0}]); v=run(v); assert loud(v["file"],0,.5)<-40 and not CALLS, CALLS
    send(at,picture("no.png","red"),400,use="sound",at=0)

    # it lasts longer than its file, comes and goes slowly, plays slower, and undo knows the way back
    v=edit(v,sounds=[{**p,"at":0,"from":0,"len":2,"vol":100}]); url=f"/film/{v['fid']}/sound/{p['id']}"; w=api("POST",url,{"upto":2.8}); [x]=w["sounds"]; assert x["len"]==2.8 and x["base"]["wav"]==p["wav"]!=x["wav"] and 0<w["seam"]<2 and abs(P.ff_dur(OUT/x["wav"])-2.8)<.01, w
    w=run(w); assert loud(w["file"],2.2,2.7)>-40 and w["status"]=="done"; w=edit(w,sounds=[{**x,"fade_in":1.5,"fade_out":0}]); assert w["status"]=="changed" and w["sounds"][0]["fade_in"]==1.5, w["sounds"]
    w=run(w); assert loud(w["file"],0,.3)<loud(w["file"],1.6,2.7)-6, (loud(w["file"],0,.3),loud(w["file"],1.6,2.7))
    old=edit(w,sounds=[{**w["sounds"][0],"fade_in":None,"fade_out":None}]); assert "fade_in" not in old["sounds"][0], old["sounds"]; w=edit(old,sounds=[{**x,"fade_in":1.5,"fade_out":0}])  # undo
    w=api("POST",url,{"speed":.8}); assert (w["sounds"][0]["speed"],w["sounds"][0]["len"])==(.8,2.8), w["sounds"]; w=api("POST",url,{"speed":1}); assert w["sounds"][0]["len"]==2.8
    v=edit(w,sounds=[{**p,"id":"abcde1","like":p["id"],"at":0,"from":0,"len":1}]); v=api("POST",f"/film/{v['fid']}/sound/abcde1",{"speed":1.25}); assert abs(v["sounds"][0]["len"]-.8)<.01, v["sounds"]
    api("POST",f"/film/{v['fid']}/sound/ffffff",{"upto":3},404); api("POST",url,{"upto":-1},400)

    # the picture under the play head stands still for a moment: exactly that picture, at the size of the user's own video
    v=api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144,"upscale":"None"}}); at=f"/film/{v['fid']}/upload"
    v=send(at,media("steps.mp4","-f","lavfi","-i","color=black:s=640x360:r=30:d=2,geq=lum='16+3*N':cb=128:cr=128","-pix_fmt","yuv420p","-crf","1")); a=v["scenes"][0]; grey=lambda f,t=0: pixel(f,t)[0]; level=lambda n: 3*n*255/219
    for n in (0,1,31,59):
        w=send(at,None,of=a["id"],frame=n/30+.01,at=1); [x]=[s for s in w["scenes"] if s["id"] not in [y["id"] for y in v["scenes"]]]; v=w; f=film.load(v["fid"])["scenes"][1]
        assert (x["photo"],x["seconds"],w["scenes"][1]["id"])==(True,2,x["id"]) and P.ff_size(OUT/f["image"])==(640,360) and abs(grey(f["image"])-level(n))<2,(n,grey(f["image"]),level(n))
    v=run(edit(v,scenes=[words(a)])); v=run(v,"speed",a["id"],"2"); v=send(at,None,of=a["id"],frame=.5,at=1); f=film.load(v["fid"])["scenes"][1]; assert abs(grey(f["image"])-level(30))<5,(grey(f["image"]),level(30))
    a,b=v["scenes"]; v=edit(v,scenes=[words(b),{**words(a),"enter":"dissolve"}]); v=send(at,None,of=a["id"],frame=0,at=1); assert [s["enter"] for s in v["scenes"]]==["","dissolve",""]  # before the clip: what it starts with is where the still picture starts
    v=run(v); assert v["status"]=="done" and not CALLS, v
    send(at,None,404,of="nobody",at=0); send(at,None,422,at=0); send(at,None,422,of=a["id"],use="music"); send(at,None,400,of=a["id"],frame="nan")

    # a transition takes as long as the user wants; the clip before it is heard on under it, and the film stays as long as it was
    v=api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144,"upscale":"None"}}); at=f"/film/{v['fid']}/upload"
    v=send(at,video("tone.mp4",4,"256x144","-f","lavfi","-i","sine=frequency=500:duration=4")); v=send(at,picture("blue.png","blue")); a,b=map(words,v["scenes"]); assert b["enter_sec"]==.6
    a["trims"]=[[0,2]]; b["seconds"]=2; v=run(edit(v,scenes=[a,{**b,"enter":"dissolve"}])); assert loud(v["file"],2,2.3)>-40>loud(v["file"],2.7,3.9), v
    assert "enter_sec" not in film.load(v["fid"])["built"][-1]
    for sec,kept in ((99,3),(.01,.2),(1.234,1.23)): v=edit(v,scenes=[a,{**b,"enter":"dissolve","enter_sec":sec}]); assert v["scenes"][1]["enter_sec"]==kept and v["status"]=="changed", v
    v=run(v); assert abs(P.ff_dur(OUT/v["file"])-4)<.1 and loud(v["file"],2.6,2.9)>-40>loud(v["file"],3.3,3.9) and not CALLS, P.ff_dur(OUT/v["file"])
    v=edit(v,scenes=[a,{**b,"enter":"","enter_sec":2}]); v=run(v); assert loud(v["file"],2.1,3.9)<-40; v=edit(v,scenes=[a,b]); assert v["status"]=="done", "the length of no transition changes nothing"

def test_in_place():
    """Another file where one of the user's own is shown: everything that lies on the clip stays, and the one before is a take."""
    CALLS.clear(); v=api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144,"upscale":"None"}}); at=f"/film/{v['fid']}/upload"
    plain=lambda name,colour,sec,tone=0: media(name,"-f","lavfi","-i",f"color={colour}:s=256x144:r=30:d={sec}",*(["-f","lavfi","-i",f"sine=frequency={tone}:duration={sec}"] if tone else []),"-pix_fmt","yuv420p")
    shown=lambda s: s["takes"][s["take"]]; plays=lambda s: round(shown(s)["sec"]-sum(shown(s).get("trim") or [0,0]),1)
    v=send(at,plain("first.mp4","red",4)); v=send(at,plain("last.mp4","white",1)); a,b=map(words,v["scenes"])
    a.update(trims=[[1,1]],text="Now open",vol=60); v=run(edit(v,scenes=[a,{**b,"enter":"dissolve"}])); a,b=v["scenes"]; assert plays(a)==2 and v["status"]=="done"
    said=lambda s: {k:s[k] for k in ("id","text","vol","enter","enter_sec","narration","fit")}

    # long enough: the same second of it, the same length; too short for that: its end; shorter than the piece: all of it
    for sec,trim,long in ((6,[1,3],2),(2.5,[.5,0],2),(1.5,[0,0],1.5)):
        w=send(at,plain(f"new{sec}.mp4","blue",sec,500),scene=a["id"]); s=w["scenes"][0]
        assert said(s)==said(a) and said(w["scenes"][1])==said(b) and len(w["scenes"])==2 and [round(x,1) for x in shown(s).get("trim") or [0,0]]==trim and plays(s)==long, (sec,s)
        assert len(s["takes"])==2 and s["take"]==1 and not s["photo"] and states(w)==["ok","ok"] and w["status"]=="changed", s
        w=run(w); assert pixel(w["file"],.5)[2]>200>60>pixel(w["file"],.5)[0] and loud(w["file"],.2,.9)>-40 and not CALLS, (sec,pixel(w["file"],.5))
        w=edit(w,scenes=[{**words(s),"take":0},words(w["scenes"][1])]); s=w["scenes"][0]; assert plays(s)==2 and s["image"]==a["image"] and w["status"]=="changed", s  # the one before is still there, cut as it was
        v=edit(w,scenes=[words(s),words(w["scenes"][1])]); film_=film.load(v["fid"])
        with film.lock: film_["scenes"][0]["takes"]=film_["scenes"][0]["takes"][:1]; film.save(film_)
        v=api("GET",f"/film/{v['fid']}")

    # its speed and its frame stay, and how time runs in it when there is enough of it
    v=run(v,"speed",a["id"],"2"); v=run(v,"fit",a["id"],"whole"); s=v["scenes"][0]; had=plays(s)
    w=send(at,plain("fast.mp4","blue",9,500),scene=a["id"]); s=w["scenes"][0]; t=shown(s); assert (t["speed"],t["fit"],plays(s))==(2,"whole",had) and abs(t["sec"]-4.5)<.1 and abs(P.ff_dur(OUT/t["sound"])-4.5)<.1, t
    x=json.dumps({"points":[[0,2,0]],"sync":True}); w=run(w,"pace",a["id"],x); s=w["scenes"][0]; had=plays(s)
    w=send(at,plain("paced.mp4","lime",12,500),scene=a["id"]); s=w["scenes"][0]; t=shown(s); assert t["pace"] and t["speed"]==2 and plays(s)==had and abs(t["plain"]["sec"]-6)<.1 and P.ff_dur(OUT/t["sound"])<t["plain"]["sec"], t
    w=run(w); assert pixel(w["file"],.3)[1]>150 and w["status"]=="done"
    w=send(at,plain("brief.mp4","blue",3),scene=a["id"]); s=w["scenes"][0]; t=shown(s); assert not t.get("pace") and "plain" not in t and t["speed"]==2, t

    # a photo in the place of a video, a video in the place of a photo, and back
    v=run(v,"speed",a["id"],"1"); long=plays(v["scenes"][0]); v=send(at,picture("still.png","lime","256x144"),scene=a["id"]); s=v["scenes"][0]
    assert s["photo"] and s["take"] is None and s["seconds"]==long and said(s)|{"fit":0}==said(a)|{"fit":0} and v["scenes"][1]["enter"]=="dissolve", s
    v=run(v); s=v["scenes"][0]; assert pixel(v["file"],.5)[1]>200 and not CALLS and v["status"]=="done"; still=s["take"]
    n=len(s["takes"]); v=send(at,plain("moves.mp4","blue",5),scene=a["id"]); s=v["scenes"][0]; assert not s["photo"] and len(s["takes"])==n+1 and plays(s)==long, s
    v=edit(v,scenes=[{**words(s),"take":still},words(v["scenes"][1])]); s=v["scenes"][0]; f=film.load(v["fid"])["scenes"][0]; assert s["photo"] and f["image"]==s["takes"][still]["photo"] and states(v)[0]=="ok" and v["status"]=="done", (s,f["image"])
    v=edit(v,scenes=[{**words(s),"take":0},words(v["scenes"][1])]); s=v["scenes"][0]; assert not s["photo"] and states(v)[0]=="ok", s

    # the pieces of a split clip: only the one, or all that are asked for; another clip is never touched
    v=run(edit(v,scenes=[{**words(v["scenes"][1]),"trims":[[0,.5]],"enter":""},{**words(v["scenes"][1]),"id":"cccccc","like":b["id"],"trims":[[.5,0]],"enter":""},words(v["scenes"][0])])); one,two,other=v["scenes"]
    w=send(at,plain("grey.mp4","blue",1),scene=one["id"]); assert [len(s["takes"]) for s in w["scenes"]]==[len(one["takes"])+1,len(two["takes"]),len(other["takes"])]
    w=send(at,plain("both.mp4","lime",1),scene=one["id"],also="cccccc,nobody"); x,y,z=w["scenes"]; assert shown(x)["clip"]==shown(y)["clip"] and [plays(x),plays(y)]==[.5,.5] and shown(z)==shown(other), (x,y)
    w=run(w); assert pixel(w["file"],.2)[1]>200 and pixel(w["file"],.8)[1]>200

    # a sound of the user's own: where it lies, how loud and how fast it is stays
    hum=lambda name,sec,hz: media(name,"-f","lavfi","-i",f"sine=frequency={hz}:duration={sec}")
    w=send(at,hum("hum.wav",4,300),use="sound",at=.25); [x]=w["sounds"]; w=edit(w,sounds=[{**x,"from":1,"len":1,"vol":50,"fade_in":.2}]); w=api("POST",f"/film/{w['fid']}/sound/{x['id']}",{"speed":2}); [x]=w["sounds"]
    kept=lambda x: {k:x.get(k) for k in ("id","at","vol","fade_in","speed")}
    w=send(at,hum("better.wav",6,600),use="sound",scene=x["id"],_name="better.wav"); [y]=w["sounds"]; assert kept(y)==kept(x) and y["name"]!=x["name"] and (y["from"],y["len"])==(x["from"],x["len"]) and abs(y["sec"]-4.8)<.1, (x,y)
    w=run(w); assert w["status"]=="done" and not CALLS
    w=send(at,hum("short.wav",.6,600),use="sound",scene=x["id"]); [y]=w["sounds"]; assert kept(y)==kept(x) and y["from"]==0 and abs(y["len"]-.48)<.05, y
    send(at,hum("none.wav",1,600),404,use="sound",scene="ffffff"); send(at,plain("none.mp4","blue",1),404,scene="nobody"); assert not CALLS

def quarters(name, w=256, h=144):
    """A picture whose corners tell how it lies: red, green / blue, white."""
    import cv2; im=np.zeros((h,w,3),np.uint8); im[:h//2,:w//2]=0,0,255; im[:h//2,w//2:]=0,255,0; im[h//2:,:w//2]=255,0,0; im[h//2:,w//2:]=255; cv2.imwrite(str(TMP/name),im); return (TMP/name).read_bytes()
def corners(name, at=.5, near=.2):
    """What is seen near the corners of a film: "rg/bw" is as it was drawn."""
    import cv2; f=TMP/"corners.png"; P.frame_at(OUT/name,at,f); im=cv2.imread(str(f)); h,w=im.shape[:2]
    one=lambda x,y: {(0,0,1):"r",(0,1,0):"g",(1,0,0):"b",(1,1,1):"w"}.get(tuple(int(c>128) for c in im[int(h*y),int(w*x)]),"?")
    far=1-near; return one(near,near)+one(far,near)+"/"+one(near,far)+one(far,far)

def test_placed():
    """A photo or video of the user's own turned, mirrored and moved in the frame, until the last step: the film."""
    CALLS.clear(); new=lambda: api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144,"upscale":"None"}}); v=new(); at=f"/film/{v['fid']}/upload"
    def moving(name, sec=2, **size): quarters(f"{name}.png",**size); return media(f"{name}.mp4","-loop","1","-i",TMP/f"{name}.png","-t",str(sec),"-r","30","-pix_fmt","yuv420p")
    shown=lambda v: (s:=v["scenes"][0])["takes"][s["take"]]
    def lies(v, **how): v=run(v,"place",v["scenes"][0]["id"],json.dumps(how)); assert v["status"]=="changed" and states(v)==["ok"], v; return run(v)
    ways=[({},"rg/bw"),({"mirror":True},"gr/wb"),({"turn":1},"br/wg"),({"turn":2},"wb/gr"),({"turn":3},"gw/rb"),({"turn":1,"mirror":True},"rb/gw"),({"turn":3,"mirror":True},"wg/br")]

    # a video: each way it can lie; one that was made before is used again; the file stays as it is
    v=send(at,moving("four")); sid=v["scenes"][0]["id"]; source=OUT/film.load(v["fid"])["scenes"][0]["takes"][0]["source"]; file=source.read_bytes(); v=run(v)
    for how,seen in ways[1:]: v=lies(v,**how); assert corners(v["file"])==seen and {k:shown(v)[k] for k in how}==how, (how,corners(v["file"]))
    n=len(v["scenes"][0]["takes"]); v=lies(v); assert corners(v["file"])=="rg/bw" and len(v["scenes"][0]["takes"])==n==len(ways) and v["scenes"][0]["take"]==0
    v=lies(v,turn=1); assert len(v["scenes"][0]["takes"])==n and corners(v["file"])=="br/wg" and source.read_bytes()==file and not CALLS
    v=lies(v,turn=1,fit="whole"); assert shown(v)["blur"] and corners(v["file"],near=.4)=="br/wg", corners(v["file"],near=.4)   # an upright picture now, all of it, with the blurred one beside it
    v=run(v,"fit",sid,"fill"); assert shown(v)["turn"]==1 and not shown(v)["blur"]; v=run(v,"speed",sid,"2"); assert shown(v)["turn"]==1 and corners(shown(v)["clip"],.2)=="br/wg"
    for bad in ("","[]","7","{","null"): api("POST",f"/film/{v['fid']}/render",{"what":"place","scene":sid,"text":bad},400)
    w=run(v,"place",sid,json.dumps({"turn":9,"mirror":"yes","aim":[2,"0,movie=x"],"fit":"x"})); assert not {"turn","mirror","aim"}&{*shown(w)} and shown(w)["fit"]==""

    # larger, the clip is cut from the user's file once more; and a picture of it goes on as a photo that lies the same
    big=f"/film/{(b:=new())['fid']}/upload"; b=send(big,moving("big",w=512,h=288)); b=run(edit(b,settings={"upscale":"1080p"})); b=run(b,"place",b["scenes"][0]["id"],json.dumps({"turn":3,"mirror":True})); b=run(b); assert min(P.ff_size(OUT/b["file"]))==1080 and corners(b["file"])=="wg/br"
    b=send(big,quarters("bigger.png",512,288),scene=b["scenes"][0]["id"]); s=b["scenes"][0]; assert s["placed"][s["image"]]=={"turn":3,"mirror":True}; b=run(b); assert min(P.ff_size(OUT/b["file"]))==1080 and corners(b["file"])=="wg/br" and not CALLS

    # which part fills the frame: of a picture that is too wide, or too high; seen larger it is still the part that was chosen
    v=new(); at=f"/film/{v['fid']}/upload"; v=run(send(at,moving("wide",w=512)))
    for x,seen in ((0,"rr/bb"),(1,"gg/ww"),(.5,"rg/bw")): v=lies(v,fit="fill",aim=[x,.5]); assert corners(v["file"])==seen, (x,corners(v["file"]))
    v=lies(v,fit="fill",aim=[1,1],turn=1); assert corners(v["file"])=="wg/wg" and shown(v)["aim"]==[1,1], corners(v["file"])   # turned it is upright: its lower end
    v=run(edit(v,scenes=[{**words(v["scenes"][0]),"closer":50}]))
    for y,red in ((0,True),(1,False)): v=lies(v,fit="fill",aim=[0,y]); a,b=pixel(v["file"],.5,.9)[::2]; assert (a>128)==red==(b<128), (y,a,b)   # half way down: above or below the middle of the picture
    v=edit(v,scenes=[{**words(v["scenes"][0]),"closer":0}])

    # all of the video as it came, for choosing
    get=lambda sid,at=0: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/film/{v['fid']}/uncut/{sid}?at={at}")
    import cv2; r=get(v["scenes"][0]["id"],.5); im=cv2.imdecode(np.frombuffer(r.read(),np.uint8),1); assert r.headers["Content-Type"]=="image/jpeg" and im.shape==(144,512,3) and not list(OUT.glob("*_uncut*"))
    for odd in (99,-5,"nan","inf"): assert get(v["scenes"][0]["id"],odd).status==200, odd
    api("GET",f"/film/{v['fid']}/uncut/ffffff",fail=404)

    # another file in its place lies the same when it has the same shape, else as it came
    v=lies(v,fit="fill",turn=3,aim=[.5,0]); w=send(at,moving("again",w=512),scene=v["scenes"][0]["id"]); assert (shown(w)["turn"],shown(w)["aim"])==(3,[.5,0]), shown(w)
    w=send(at,moving("other"),scene=v["scenes"][0]["id"]); assert not {"turn","aim"}&{*shown(w)}, shown(w)
    w=send(at,quarters("still.png",512),scene=v["scenes"][0]["id"]); assert not any(w["scenes"][0]["placed"].values()); v=lies(edit(w,scenes=[{**words(w["scenes"][0]),"take":0}]),fit="fill",turn=2,aim=[1,0]); w=send(at,quarters("still2.png",512),scene=v["scenes"][0]["id"]); s=w["scenes"][0]
    assert s["photo"] and s["placed"][s["image"]]=={"turn":2,"aim":[1,0]}, s; w=run(w); assert corners(w["file"])=="bb/rr", corners(w["file"])

    # a photo: the page says it, the next render shows it, and each photo keeps its own
    v=new(); at=f"/film/{v['fid']}/upload"; v=run(send(at,quarters("photo.png"))); s=v["scenes"][0]; name=s["image"]; keep=lambda v: {k:x for k,x in v["scenes"][0].items() if k in (*words(v["scenes"][0]),"placed","closer")}
    for how,seen in ways[1:]:
        v=edit(v,scenes=[{**keep(v),"placed":{name:how}}]); assert states(v)!=["ok"] and v["scenes"][0]["placed"]=={name:how}, v["scenes"][0]; v=run(v); assert corners(v["file"])==seen and v["status"]=="done" and not CALLS, (how,corners(v["file"]))
    assert edit(v,scenes=[{k:x for k,x in keep(v).items() if k!="placed"}])["scenes"][0]["placed"]=={name:how} and api("GET",f"/film/{v['fid']}")["status"]=="done"   # one that says nothing about it changes nothing
    w=edit(v,scenes=[{**keep(v),"take":0}]); s=w["scenes"][0]; assert not s["placed"][name] and s["state"]=="ok" and corners(s["takes"][0]["clip"])=="rg/bw", s   # the first take: the page says how that one lies
    w=edit(w,scenes=[{**keep(w),"placed":{name:{"turn":1},"../x.png":{"turn":1},"a b.png":{"turn":2},"c.png":{"turn":7,"mirror":1,"aim":[3,0]}}}]); assert w["scenes"][0]["placed"]=={name:{"turn":1}}, w["scenes"][0]["placed"]
    assert not CALLS

if __name__=="__main__":
    try: test_edit(); test_format(); test_studio(); test_in_place(); test_placed(); print("edit self-check OK")
    finally: shutil.rmtree(TMP,ignore_errors=True)
