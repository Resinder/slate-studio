"""Self-check for levels.py and for doubles: a boxing film with now, memories and a fight that is only imagined, and a shadow that boxes beside its owner. Real ffmpeg, fake engines. Run: python test_levels.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import filmfile, finish, levels, series
SMALL={"fmt":"Custom","cw":64,"ch":64,"fps":30,"music":False,"sfx":True,"narrate":True,"match":False,"qc_check":False,"finish":"none"}
def boxing(n=3, **settings): return film.create("x","film","",{**SMALL,**settings},{"title":"Ring","style":"photo","scenes":[{"visual":f"round {i}"} for i in range(n)]})
def scenes(ctx, **more): return [{**s,**more.get(f"s{i}",{})} for i,s in enumerate(ctx["scenes"])]
def colours(f):
    """The mean colour of every frame."""
    v=cv2.VideoCapture(str(f)); out=[]
    while (got:=v.read())[0]: out.append(got[1].reshape(-1,3).mean(0))
    return out

def test_entries():
    """They are the user's: named, added and removed, and a scene cannot be in one that is not there."""
    ctx=boxing(); assert [l["name"] for l in ctx["levels"]]==["Memory","Imagined"] and levels.key(ctx) is None and "levels" not in film.signature(ctx).__repr__()
    mine={"id":"abcdef","name":"  The  ring ","style":" anime ","finish":"nothing like it","sound":"telephone","more":1}
    film.edit(ctx,{"levels":[*ctx["levels"],mine,{"id":"../x"},{**mine,"name":"twice"}],"scenes":scenes(ctx,s1={"level":"abcdef"},s2={"level":"gone"})})
    assert ctx["levels"][2:]==[{"id":"abcdef","name":"The ring","style":"anime","finish":"","sound":"telephone"}] and [s["level"] for s in ctx["scenes"]]==["","abcdef",""],ctx["levels"]
    old=json.loads(json.dumps(ctx)); del old["levels"]; [s.pop("level") for s in old["scenes"]]; film.complete(old); assert old["levels"]==levels.START and levels.of(old,old["scenes"][0])=={}  # a film from before
    gone=film.new_member("cccccc",name="Gone"); del gone["double"]; old["removed_cast"]=[gone]; film.edit(film.complete(old),{"cast":[{"id":"cccccc","kind":"person","name":"Gone","look":""}]}); assert old["cast"][0]["double"]==""  # brought back by undo
    film.edit(ctx,{"levels":[],"scenes":scenes(ctx)}); assert [s["level"] for s in ctx["scenes"]]==["","",""]
    try: film.edit(ctx,{"levels":{}}); assert False,"no list"
    except ValueError: pass
    film.edit(ctx,{"levels":[]}); assert film.view(ctx)["levels"]==[]  # all of them can go

def test_style():
    """Another style draws only its own scenes again, and going back brings the takes back; tone and sound draw nothing again."""
    ctx=boxing(); pic=lambda s: f"{s['id']}.png"
    for s in ctx["scenes"]: (OUT/pic(s)).touch(); (OUT/f"{s['id']}.mp4").touch(); s.update(image=pic(s),takes=[{"clip":f"{s['id']}.mp4","size":[64,64],"sec":4,"fps":32,"image":pic(s),"follows":None}],take=0)
    states=lambda: [bool(s["stale"]) for s in ctx["scenes"]]; m=ctx["levels"][0]["id"]
    film.edit(ctx,{"scenes":scenes(ctx,s1={"level":m})}); assert states()==[False]*3 and levels.key(ctx)
    change=lambda **k: film.edit(ctx,{"levels":[{**ctx["levels"][0],**k},ctx["levels"][1]]})
    change(finish="black and white",sound="old radio",name="Before"); assert states()==[False]*3
    change(style="watercolour"); assert states()==[False,True,False]; assert "watercolour" in film.prompt(ctx,ctx["scenes"][1]) and "photo" not in film.prompt(ctx,ctx["scenes"][1]) and "photo" in film.prompt(ctx,ctx["scenes"][0])
    film.edit(ctx,{"style":"ink"}); assert states()==[True]*3  # the film's own style is everywhere else

def test_tone():
    """Every clip gets the tone of its level when they are joined, also in a long film that is joined in parts; with one tone for all, it is the join there always was."""
    clip=TMP/"red.mp4"; P.ff("-f","lavfi","-i","color=0xb04030:s=64x64:r=30:d=0.5","-pix_fmt","yuv420p",clip); n=P.GROUP+2; looks=["none"]*n; looks[1]=looks[n-1]="black and white"
    P.concat_clips([clip]*n,TMP/"mixed.mp4",30,look=looks); mixed=colours(TMP/"mixed.mp4"); grey=[np.ptp(mixed[14*i+7])<8 for i in range(n)]  # a later clip begins one frame late
    assert grey==[k!="none" for k in looks],grey
    P.concat_clips([clip]*n,TMP/"plain.mp4",30); assert len(mixed)==len(colours(TMP/"plain.mp4"))
    P.concat_clips([clip]*3,TMP/"list.mp4",30,look=["vintage"]*3); P.concat_clips([clip]*3,TMP/"one.mp4",30,look="vintage"); assert np.allclose(colours(TMP/"list.mp4"),colours(TMP/"one.mp4"),atol=1)
    P.concat_clips([clip]*3,TMP/"cross.mp4",30,["","dissolve",""],look=["none","black and white","none"],long=[0,.2,0]); assert np.ptp(colours(TMP/"cross.mp4")[25])<8
    # their colours are not matched with those of another level
    a,b=np.zeros(3),np.full(3,.4); one=film.grade.gains([a,b],[4,4],["",""],[False,False],1); two=film.grade.gains([a,b],[4,4],["",""],[False,False],1,worlds=["","x"]); assert one[0]!=one[1] and all(abs(g-1)<1e-6 for t in two for g in t),(one,two)

def test_sound():
    """What is said in a level is heard through its sound when the film is mixed; the recording stays as it is, so nobody speaks again and lips stay right."""
    P.ff("-f","lavfi","-i","sine=frequency=100:duration=2","-f","lavfi","-i","sine=frequency=1000:duration=2","-filter_complex","amix=2","-ar","48000",OUT/"said.wav"); was=(OUT/"said.wav").read_bytes()
    ctx=boxing(2); m=ctx["levels"][0]; film.edit(ctx,{"levels":[{**m,"sound":"telephone"}],"cast":[{"id":"aaaaaa","kind":"person","name":"Kaya","look":"a boxer"}],"scenes":scenes(ctx,s1={"level":m["id"],"speaker":"aaaaaa","narration":"Again."})})
    for s in ctx["scenes"]: t={"clip":f"{s['id']}.mp4","size":[64,64],"sec":2,"fps":30,"image":None,"follows":None}; (OUT/t["clip"]).touch(); s.update(takes=[t],take=0)
    before=[film.narr_key(ctx,s) for s in ctx["scenes"]]; takes=[film.take(ctx,s) for s in ctx["scenes"]]
    voice,_=film.tracks(ctx,takes,[2,2],[(OUT/"said.wav",2)]*2,[(0,0)]*2,4,lambda name: TMP/name); x=P.read_wav(voice)
    def part(hz,a): y=x[int(a*48000):int((a+1)*48000)]; return abs(np.mean(y*np.exp(-2j*np.pi*hz*np.arange(len(y))/48000)))
    assert part(100,.5)>.5*part(1000,.5) and part(100,2.5)<.1*part(1000,2.5), "the telephone is not heard, or everywhere"
    assert (OUT/"said.wav").read_bytes()==was and [film.narr_key(ctx,s) for s in ctx["scenes"]]==before
    for name,how in config.VOICE_EFFECTS.items():
        f=P.through(OUT/"said.wav",how,TMP/"how.wav"); a,b=(np.sqrt(np.mean(P.read_wav(w)**2)) for w in (OUT/"said.wav",f)); assert .5<b/a<2,(name,a,b)

def test_told():
    """Who tells the film is outside of its levels: the narrator is as clear in a memory as anywhere, also between people who speak in it."""
    P.ff("-f","lavfi","-i","sine=frequency=100:duration=2","-f","lavfi","-i","sine=frequency=1000:duration=2","-filter_complex","amix=2","-ar","48000",OUT/"both.wav"); K="aaaaaa"
    ctx=boxing(2); m=ctx["levels"][0]; said={"level":m["id"],"narration":"Again."}
    film.edit(ctx,{"levels":[{**m,"sound":"telephone"}],"cast":[{"id":K,"kind":"person","name":"Kaya","look":"a boxer"}],"scenes":scenes(ctx,s0={**said,"speaker":K},s1=said)})
    for s in ctx["scenes"]: t={"clip":f"{s['id']}.mp4","size":[64,64],"sec":2,"fps":30,"image":None,"follows":None}; (OUT/t["clip"]).touch(); s.update(takes=[t],take=0)
    def clear(start=(0,0)):
        """Of each half second of the film, whether its low tone is still there."""
        voice,_=film.tracks(ctx,[film.take(ctx,s) for s in ctx["scenes"]],[2,2],[(OUT/"both.wav",2)]*2,[start]*2,4,lambda name: TMP/name); x=P.read_wav(voice)
        part=lambda hz,a: abs(np.mean((y:=x[int(a*48000):int((a+.3)*48000)])*np.exp(-2j*np.pi*hz*np.arange(len(y))/48000))); return [bool(part(100,a)>.3*part(1000,a)) for a in np.arange(.1,4,.5)]
    assert clear()==[False]*4+[True]*4,clear()
    ctx["settings"]["told_by"]=K; assert clear()==[False]*4+[True]*4,"somebody of the cast tells the film"
    was=film.signature(ctx); ctx["scenes"][1]["speaker"]=K; assert film.signature(ctx)!=was and clear()==[False]*8; ctx["scenes"][1]["speaker"]=""  # the same voice, but now they are in the scene
    s=ctx["scenes"][1]; s["replies"]=[{"speaker":K,"narration":"No.","how":""}]; s["narr"]={"wav":"both.wav","sec":2,"parts":[{"at":0},{"at":1}]}
    assert clear()==[False]*4+[True,True,False,False],clear()
    assert clear((0,.5))[4:7]==[True,False,False],"the start of the file is trimmed away"

def test_double():
    """The shadow is drawn from its owner's picture, speaks with their voice, and is made again when they look different."""
    fake_engines(); ctx=boxing(2); K,S="aaaaaa","bbbbbb"; row=lambda i,**k: {"id":i,"kind":"person","name":i,"look":"a boxer",**k}
    film.edit(ctx,{"cast":[row(S,double=K,look="a black silhouette"),row(K)],"scenes":scenes(ctx,s0={"cast":[K,S],"speaker":S,"narration":"Again."})}); s=ctx["scenes"][0]; shadow,kaya=ctx["cast"]
    assert film.owner(ctx,shadow) is kaya and film.says(ctx,s) is kaya
    ASKED.clear(); film.portrait({"step":""},ctx,shadow); assert kaya["image"] and [r for _,r in ASKED]==[[],[kaya["image"]]] and "same body" in ASKED[1][0] and "black silhouette" in ASKED[1][0],ASKED
    kaya["sample"]={"wav":"k.wav","name":"k","sec":3}; assert film.says(ctx,s)["sample"]["wav"]=="k.wav"; shadow["sample"]={"wav":"s.wav","name":"s","sec":3}; assert film.says(ctx,s) is shadow; shadow["sample"]=None
    film.redrawn(ctx,kaya); assert shadow["image"] is None
    again=lambda **k: film.edit(ctx,{"cast":[{**row(S,double=K,look="a black silhouette"),**k},row(K,double=S)]}); again(); assert [c["double"] for c in ctx["cast"]]==["",""]  # each other's
    film.edit(ctx,{"cast":[row(S,double=K),row(K)]}); assert ctx["cast"][0]["double"]==K; film.edit(ctx,{"cast":[row(S,double=K)]}); assert ctx["cast"][0]["double"]==""  # the owner is gone
    # the library keeps the tie, whichever of the two comes first
    ctx=boxing(1); film.edit(ctx,{"cast":[row(K),row(S,double=K)]}); kaya,shadow=ctx["cast"]
    for c in ctx["cast"]: film.portrait({"step":""},ctx,c)
    ids=[library.from_film(ctx,c["id"])["id"] for c in (shadow,kaya)]; assert library.get(ids[0])["double"]==ids[1] and not library.get(ids[1])["double"]
    for order in (ids,ids[::-1]):
        other=boxing(1)
        for e in order: library.to_film(other,e)
        by={c["saved"]:c for c in other["cast"]}; assert by[ids[0]]["double"]==by[ids[1]]["id"] and by[ids[1]]["double"]=="",order

def test_series():
    """The next episode begins with the levels of the one before."""
    a,b=boxing(1),boxing(1); a["levels"]=[{"id":"abcdef","name":"The ring","style":"anime","finish":"","sound":""}]; film.save(a)
    projects.put([a["fid"]],"Boxer"); series.start("Boxer"); series.begin(b,"Boxer",{}); assert b["levels"]==a["levels"] and b["levels"] is not a["levels"]

if __name__=="__main__":
    for name,f in list(globals().items()):
        if name.startswith("test_") and f.__module__=="__main__": f(); print("ok:",name)  # not those of test_film.py
