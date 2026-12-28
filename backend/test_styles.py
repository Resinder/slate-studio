"""Self-check for a style of a scene's own and for turning slowly from one style into another: a boxer who trains in a photo and ends in a drawing. Real ffmpeg, fake engines. Run: python test_styles.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_film import *
import faces, filmfile, levels
HAVE.add("references"); PEOPLE=P.people  # the real one, before fake_engines()
SMALL={"fmt":"Custom","cw":64,"ch":64,"fps":30,"music":False,"sfx":False,"narrate":False,"match":False,"qc_check":False,"finish":"none"}
def boxing(n=3): return film.create("x","film","",{**SMALL},{"title":"Ring","style":"photo of a gym","scenes":[{"visual":f"the round {i} in the gym","seconds":2} for i in range(n)]})
def scenes(ctx, **more): return [{**s,**more.get(f"s{i}",{})} for i,s in enumerate(ctx["scenes"])]
def turn(a, b, first=""): return {"style":"an anime drawing","from":a,"until":b,"first":first}
def drawn_all(ctx):
    for s in ctx["scenes"]: (OUT/f"{s['id']}.png").touch(); (OUT/f"{s['id']}.mp4").touch(); s.update(image=f"{s['id']}.png",end="was.png",takes=[{"clip":f"{s['id']}.mp4","size":[64,64],"sec":2,"fps":30,"image":f"{s['id']}.png","follows":None}],take=0,stale=False)

def test_own_style():
    """The scene's words go before those of its level, and those before the film's; only that scene is drawn again, and going back brings its take back."""
    ctx=boxing(); drawn_all(ctx); m=ctx["levels"][0]["id"]; states=lambda: [bool(s["stale"]) for s in ctx["scenes"]]
    film.edit(ctx,{"levels":[{**ctx["levels"][0],"style":"watercolour"},ctx["levels"][1]],"scenes":scenes(ctx,s1={"level":m,"style":" ink "},s2={"level":m})})
    assert [levels.style(ctx,s) for s in ctx["scenes"]]==["photo of a gym","ink","watercolour"] and states()==[False,True,True]
    assert "ink" in film.prompt(ctx,ctx["scenes"][1],still=True) and len({levels.world(ctx,s) for s in ctx["scenes"]})==3 and levels.key(ctx)
    film.edit(ctx,{"style":"oil"}); assert levels.style(ctx,ctx["scenes"][1])=="ink"; film.edit(ctx,{"style":"photo of a gym"})
    film.edit(ctx,{"scenes":scenes(ctx,s1={"level":"","style":""},s2={"level":""})}); assert states()==[False]*3 and levels.key(ctx) is None and film.told(ctx,ctx["scenes"][0])[-1]!={}
    page=[{k:v for k,v in s.items() if k not in ("style","turn")} for s in scenes(ctx)]; ctx["scenes"][1]["style"]="ink"; film.edit(ctx,{"scenes":page}); assert ctx["scenes"][1]["style"]=="ink"  # an open page from before does not take it away
    assert planner.normalize_plan({"scenes":[{"visual":"a","style":"ink","turn":turn(0,100)}]})["scenes"][0]["style"]==""  # the writer cannot tie a scene to a style

def test_turn_bounds():
    assert [levels.turned(x) for x in (None,"x",{},{"from":50},{"style":" "})]==[{}]*5
    assert levels.turned({"style":" ink ","from":"30","until":10,"first":"sky","more":1})=={"style":"ink","from":25,"until":25,"first":""}
    some=lambda first: [levels.shares({"first":first},x) for x in levels.STEPS]
    assert some("")==[(0,0),(.25,.25),(.5,.5),(.75,.75),(1,1)] and some("place")==[(0,0),(.5,0),(1,0),(1,.5),(1,1)] and some("people")==[x[::-1] for x in some("place")]
    for first in levels.FIRST:  # what is laid into a picture that is on the way already takes it exactly to the share it shall have
        for was in levels.STEPS:
            for share in [x for x in levels.STEPS if x>=was]: assert all(abs(a+(1-a)*k-b)<1e-9 for a,b,k in zip(levels.shares({"first":first},was),levels.shares({"first":first},share),levels.left({"first":first},was,share)))

def test_what_is_made_again():
    """Another end makes only a new clip; another beginning a new picture too."""
    ctx=boxing(1); s=ctx["scenes"][0]; put=lambda t: (drawn_all(ctx),film.edit(ctx,{"scenes":scenes(ctx,s0={"turn":t})}))
    put(turn(0,100)); assert s["stale"] and s["image"] and s["end"] is None
    film.edit(ctx,{"scenes":scenes(ctx,s0={"turn":{}})}); assert not s["stale"]  # and back
    put(turn(0,0)); assert not s["stale"] and s["image"] and levels.world(ctx,s)==""  # where a turn over several scenes begins, nothing is seen of it
    put(turn(25,25)); assert s["stale"] and s["image"] is None
    s["turn"]=turn(25,25); put(turn(25,50)); assert s["image"] and s["stale"]

def test_steps():
    """Each step is drawn in the first style, then once more from that picture; the ends of the way need one drawing each."""
    fake_engines(); ctx=boxing(3); film.edit(ctx,{"cast":[{"id":"aaaaaa","kind":"person","name":"Kaya","look":"a boxer with a scar"}],"scenes":scenes(ctx,**{f"s{i}":{"cast":["aaaaaa"],"turn":turn(x,x)} for i,x in enumerate((0,50,100))})})
    film.portrait({"step":""},ctx,ctx["cast"][0]); face=ctx["cast"][0]["image"]
    def made(i): ASKED.clear(); s=ctx["scenes"][i]; s["image"]=film.draw({"step":""},ctx,s); return ASKED[:]
    a,b,c=(made(i) for i in range(3)); assert [len(x) for x in (a,b,c)]==[1,2,1] and "photo of a gym" in a[0][0] and "anime" not in a[0][0] and "anime" in c[0][0] and "photo" not in c[0][0]
    assert face in b[0][1] and "Draw all of it in this style: an anime drawing" in b[1][0] and "photo of a gym" not in b[1][0]; [src]=b[1][1]; assert not (OUT/src).exists() and (OUT/ctx["scenes"][1]["image"]).is_file()
    parts=film.tells(ctx,1)["picture"]["parts"]; assert parts[-1]["part"]=="turn"; film.edit(ctx,{"scenes":scenes(ctx,s1={"reworded":{"turn":{"text":"Like a poster","of":parts[-1]["slate"]}}})}); assert ctx["scenes"][1]["image"] is None and "Like a poster" in made(1)[1][0]
    had=set(HAVE); HAVE.discard("references")  # without klein nothing turns, and nothing is said about it
    try: s={**ctx["scenes"][1],"turn":turn(0,100)}; assert "turns slowly" not in film.prompt(ctx,s) and not film.melts(s)
    finally: HAVE.clear(); HAVE.update(had)

def test_shares():
    """The other style is drawn once, wholly, and laid into the picture as far as the share says; with a mask the place or the people go ahead. Whose face it is stays what was found before."""
    fake_engines(); ctx=boxing(1); s=ctx["scenes"][0]; src=OUT/"src.png"; cv2.imwrite(str(src),np.zeros((64,64,3),np.uint8)); had=set(HAVE); klein,people=P.klein,P.people; asked=[]
    def white(words,refs,w,h,**k): asked.append(words); f=TMP/f"white{len(asked)}.png"; cv2.imwrite(str(f),np.full((h,w,3),200,np.uint8)); return f
    def left(src): f=TMP/"mask.png"; m=np.zeros((64,64,3),np.uint8); m[:,:32]=255; cv2.imwrite(str(f),m); return f  # the people are on the left
    def seen(share,first="",was=0): s["turn"]=turn(share,share,first); im=cv2.imread(str(OUT/film.restyled({"step":""},ctx,s,src,share,was))); w=im.shape[1]; return [round(float(im[:,x].mean())) for x in (w//8,-w//8)]
    P.klein,P.people=white,left
    try:
        assert [seen(x) for x in (25,50,75,100)]==[[50,50],[100,100],[150,150],[200,200]] and len(asked)==4 and seen(50,was=25)==[67,67]
        assert seen(50,"place")==[100,100]; HAVE.add("follow"); assert seen(50,"place")==[0,200] and seen(75,"place")==[100,200] and seen(25,"people")==[100,0]  # without SAM 3.1 everything goes together
        film.edit(ctx,{"cast":[{"id":"aaaaaa","kind":"person","name":"Kaya","look":"a boxer"}],"scenes":scenes(ctx,s0={"cast":["aaaaaa"],"turn":turn(50,50)})}); real=film.drawn_first
        def first(j,ctx,s): img=real(j,ctx,s); s["likeness"]={"image":img,"who":{"aaaaaa":.7}}; return img
        film.drawn_first=first
        try: s["image"]=film.draw({"step":""},ctx,s); assert s["likeness"]=={"image":s["image"],"who":{"aaaaaa":.7}} and film.strangers(ctx,s)==[]
        finally: film.drawn_first=real
    finally: P.klein,P.people=klein,people; HAVE.clear(); HAVE.update(had)

def test_people():
    """Everybody of about the size of the largest is found, those on posters are not, and a clip follows the ones of its first picture. Every input of the graphs comes from a node that is there."""
    cv2.imwrite(str(OUT/"who.png"),np.zeros((64,96,3),np.uint8)); P.ff("-f","lavfi","-i","color=black:s=96x64:r=24:d=0.5","-pix_fmt","yuv420p",OUT/"who.mp4"); graphs=[]; run=P.comfy_run
    def box(name,x,y,w,h): m=np.zeros((64,96),np.uint8); m[y:y+h,x:x+w]=255; f=TMP/f"{name}.png"; cv2.imwrite(str(f),m); return f
    none=box("none",0,0,0,0); masks=[none,box("boxer",10,4,24,56),box("trainer",50,10,16,40),box("poster",80,4,8,10)]
    def answer(g, every=False): graphs.append(g); return masks if every else OUT/"followed.mp4"
    P.comfy_run=answer
    try:
        got=cv2.imread(str(PEOPLE(OUT/"who.png")),0); assert got[30,20]==got[30,55]==255 and got[8,83]==0 and got[30,40]==0 and "person:64" in str(graphs[0])
        assert PEOPLE(OUT/"who.mp4")==OUT/"followed.mp4" and len(graphs)==3 and sum(x["class_type"]=="LoadImage" for x in graphs[2].values())==2 and "initial_mask" in graphs[2]["t"]["inputs"]
        masks[1:]=[]; assert cv2.imread(str(PEOPLE(OUT/"who.mp4")),0).max()==0 and len(graphs)==4  # nobody there: all of it is the place
    finally: P.comfy_run=run
    assert all(v[0] in g for g in graphs for x in g.values() for v in x["inputs"].values() if isinstance(v,list))

def test_in_the_shot():
    """The first picture in one style, the last one in the other, and the video model goes between; what the scene ends with is kept."""
    fake_engines(); HOLD.set(); ctx=boxing(2); film.edit(ctx,{"scenes":scenes(ctx,s0={"turn":turn(0,100),"ending":"he sits down"})}); s=ctx["scenes"][0]
    ASKED.clear(); film.new_take({"step":""},ctx,0); pics=[x for x in ASKED if isinstance(x[1],list)]; [(words,end)]=[x for x in ASKED if not isinstance(x[1],list)]
    assert len(pics)==2 and "he sits down" in pics[0][0] and "Draw all of it in this style: an anime drawing" in pics[1][0] and end and "turns slowly" in words and "photo of a gym into an anime drawing" in words
    assert (OUT/s["end"]).is_file() and s["takes"][0]["ending"][2]==s["end"] and not film.ends_anew(s) and levels.world(ctx,s)!=levels.world(ctx,ctx["scenes"][1])
    ASKED.clear(); film.save(ctx); ctx=film.load(ctx["fid"]); film.new_take({"step":""},ctx,0); assert len(ASKED)==1  # the last picture is there already
    s=ctx["scenes"][0]; s["turn"]=turn(0,75); assert film.end_picture({"step":""},ctx,s,OUT/s["image"]) and len(ASKED)==3
    s["ending"]=""; ASKED.clear(); film.end_picture({"step":""},ctx,s,OUT/s["image"]); assert [r for _,r in ASKED]==[[s["image"]]]  # nothing else ends: straight from the first picture

def test_led():
    """A scene whose people follow a video is filmed twice from the same seed, and one goes over into the other."""
    fake_engines(); ctx=boxing(1); s=ctx["scenes"][0]; P.ff("-f","lavfi","-i","testsrc=s=64x64:d=2",OUT/"lead.mp4"); had=set(HAVE); HAVE.add("follow"); seeds=[]; melted=[]; follow,melt=P.follow,P.melt
    def led(start,lead,words,sec,w,h,out,fps,seed=None): seeds.append((seed,"anime" in words)); return follow(start,lead,words,sec,w,h,out,fps)
    P.follow=led; P.melt=lambda a,b,first: melted.append((a.name,b.is_file(),first)) or melt(a,b,first)
    try:
        s["follow"]={"clip":"lead.mp4"}; once=film.cost(ctx,s); s["turn"]=turn(0,100,first="place"); assert film.melts(s) and film.cost(ctx,s)>once; film.new_take({"step":""},ctx,0)
        assert len(seeds)==2 and seeds[0][0]==seeds[1][0]!=None and [x for _,x in seeds]==[False,True] and melted==[(s["takes"][0]["clip"],True,"place")],(seeds,melted)
        assert not [*OUT.glob("*_o.mp4")]
        s["turn"]={}; seeds.clear(); film.new_take({"step":""},ctx,0); assert seeds==[(None,False)] and len(melted)==1
    finally: P.follow,P.melt=follow,melt; HAVE.clear(); HAVE.update(had)

def test_melt():
    """From the first picture to the last, the place before the people, and never back."""
    def clip(name,colour): P.ff("-f","lavfi","-i",f"color={colour}:s=96x64:r=30:d=1","-pix_fmt","yuv420p",OUT/name); return OUT/name
    def pictures(f):
        v=cv2.VideoCapture(str(f)); out=[]
        while (got:=v.read())[0]: out.append(got[1].mean(2))
        return out
    black=clip("black.mp4","black"); white=clip("white.mp4","white"); P.ff("-i",black,"-vf","drawbox=0:0:48:64:white:fill",OUT/"mask.mp4"); real=P.people; P.people=lambda src: OUT/"mask.mp4"  # the people are on the left
    try:
        for first,left,right in (("",127,127),("place",0,255),("people",255,0)):
            a=OUT/"over.mp4"; shutil.copy(black,a); P.melt(a,white,first); pics=pictures(a); light=[p.mean() for p in pics]; mid=pics[15]
            assert len(pics)==30 and light[0]<3 and light[-1]>250 and all(y>=x-1 for x,y in zip(light,light[1:])),(first,light)
            assert abs(mid[:,:30].mean()-left)<14 and abs(mid[:,66:].mean()-right)<14,(first,mid[:,:30].mean(),mid[:,66:].mean())
        moving=OUT/"moving.mp4"; P.ff("-f","lavfi","-i","color=black:s=96x64:r=30:d=1","-vf","drawbox=x=0:y=0:w=96:h=64:color=white:t=fill:enable='gte(n,20)'","-pix_fmt","yuv420p",moving)
        for first in levels.FIRST: a=OUT/"over.mp4"; shutil.copy(moving,a); P.melt(a,moving,first); got=[p.mean()>127 for p in pictures(a)]; assert got==[n>=20 for n in range(30)],(first,got)  # the two stay in step
    finally: P.people=real
    assert not [*OUT.glob("over_*")]

def test_file():
    """A film with such scenes goes through a .slate file, whatever stands in the words."""
    ctx=boxing(1); film.edit(ctx,{"scenes":scenes(ctx,s0={"style":"ink & <wash>","turn":{**turn(25,75),"style":"“anime” / cel"}})}); film.save(ctx); f=TMP/"a.slate"; f.write_bytes(b"".join(filmfile.pack(ctx)))
    s=filmfile.unpack(f)["scenes"][0]; assert s["style"]=="ink & <wash>" and s["turn"]=={"style":"“anime” / cel","from":25,"until":75,"first":""}

if __name__=="__main__":
    for name,f in list(globals().items()):
        if name.startswith("test_") and f.__module__=="__main__": f(); print("ok:",name)  # not those of test_film.py
