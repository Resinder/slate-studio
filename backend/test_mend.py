"""Self-check of one moment corrected by hand: a joint goes where it was pulled, only these seconds are made again, and the rest of the take stays as it was. No engines. `python test_mend.py`"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.COMFY_IN=TMP/"in"; config.OUTDIR.mkdir(); config.COMFY_IN.mkdir()
import cv2, numpy as np
import film, mend, moments, pipeline as P, planner, posed, stage

G="high guard, orthodox"; PAIR=[{"id":"a","who":"r","pose":G,"x":-.8,"turn":90,"gaze":"b"},{"id":"b","who":"e","pose":G,"x":.8,"turn":-90,"gaze":"a"}]; W,H=832,480; RATE=16
s=planner.normalize_scene({"stage":PAIR,"shot":"full","seconds":4,"visual":"a ring","moments":[{"t":2,"people":[],"blow":{"move":"jab, orthodox","from":"a","to":"b","at":"face","answer":"hit"}}]}); s["moments"]=moments.filled(s); s["motion"]="static"
T={"clip":"old.mp4","sec":4.0,"size":[W,H],"fps":24,"danced":{"moved":s}}; spot=lambda who,cam,j: np.array(stage.project(cam,stage.Body(who).J[j])[:2])/(cam["w"],cam["h"])

# whatever comes from the page, a correction is possible
assert all(mend.checked(x,4) is None for x in (None,"x",{},{"at":1,"from":0},{"at":float("nan"),"from":0,"to":1},{"at":"1","from":0,"to":2}))
m=mend.checked({"at":9,"from":-3,"to":1,"people":[{"id":"a","limbs":{"larm":[0,5,0],"tail":[1,0,0],"head":[200,0,0]},"by":[9,"x"]},{"id":"a","by":[1,1]},{"id":"z"},{"id":"b","by":[50,-.5]},{"id":"c"}]},4)
assert (m["at"],m["from"],m["to"])==(4,0,4) and m["people"]==[{"id":"a","limbs":{"larm":[0,1,0],"head":[73,0,0]},"by":[0,0]},{"id":"b","limbs":{},"by":[2,-.5]}],m
m=mend.checked({"at":2,"from":2,"to":2},4); assert m["to"]-m["from"]>=mend.LEAST-1e-6 and m["from"]<=2<=m["to"] and mend.checked(m,4)==m

# people from the stage: the joint is where it was pulled, at that moment; before and after nothing is different
now,cam=mend.staged(T,W,H); m=mend.checked({"at":2,"from":1.5,"to":2.6,"people":[]},4); who=now(2)
for id,grip,to in (("a","rwri",(.45,.3)),("a","lelb",(.42,.45)),("b","rank",(.7,.7)),("b","neck",(.6,.35)),("b","pelvis",(.66,.5))):
    n=mend.pull(who,m,cam,id,grip,*to); i="ab".index(id); then=mend.corrected(now,mend.checked(n,4),cam,4); got=spot(then(2)[i],cam,grip); was=spot(who[i],cam,grip)
    assert np.linalg.norm(got-to)<.02 or grip in ("lelb","neck") and np.linalg.norm(got-to)<np.linalg.norm(was-to),(grip,to,got,was)
    if grip!="pelvis": assert np.linalg.norm(spot(then(2)[i],cam,"pelvis")-spot(who[i],cam,"pelvis"))<.004,grip  # a lifted foot does not let the body sink
    assert then(2)[1-i]==who[1-i] and all(x==y for t in (0,1.4,2.7,4) for x,y in zip(then(t),now(t)))
    steps=[spot(then(t)[i],cam,grip)-spot(now(t)[i],cam,grip) for t in np.arange(1.5,2.61,1/RATE)]; assert max(np.linalg.norm(b-a) for a,b in zip(steps,steps[1:]))<.12,(grip,"it jumps")
n=mend.pull(who,mend.pull(who,m,cam,"a","rwri",.45,.3),cam,"a","lank",.4,.8); assert set(n["people"][0]["limbs"])=={"rarm","rfore","lthigh","lshin"} and np.linalg.norm(spot(mend.corrected(now,n,cam,4)(2)[0],cam,"rwri")-(.45,.3))<.02  # two joints of one person
near=mend.pull(who,m,cam,"a","rwri",near=.2); J=lambda q: stage.project(cam,stage.Body(mend.corrected(now,q,cam,4)(2)[0]).J["rwri"])[2]; assert J(near)<J(m)-.05
assert mend.share({"from":3,"at":3.5,"to":4},4,4)==1 and mend.share({"from":3,"at":3.5,"to":3.8},3.8,4)==0 and mend.share({"from":0,"at":0,"to":1},0,4)==1
assert mend.span({"from":1.5,"to":2.6},4,16,65)==(24,43) and mend.span({"from":3,"to":4},4,16,65)==(48,65)
p=mend.shown(who,n,cam); assert [x["id"] for x in p]==["a","b"] and set(p[0]["grips"])<=set(mend.GRIPS) and "pelvis" in p[0]["grips"] and 0<p[0]["thick"]/p[0]["joints"]["head"][2]<1
two={**T,"mended":[mend.checked(n,4)]}; assert np.linalg.norm(spot(mend.staged(two,W,H)[0](2)[0],cam,"rwri")-(.45,.3))<.02  # the next correction begins with the one before
assert mend.known(T) and not mend.known({"clip":"x"}) and not mend.known({"danced":{"moved":{**s,"motion":"zoom out"}}})

# people read from a clip. The reader is asked about a body that we know, instead of the models
class Seen:
    """Two people in a picture, as posed.py would see them: the clip's pictures carry their number in their brightness, which this codec makes 2.7 darker."""
    def __init__(self): self.gone=set()
    def bodies(self, im): self.n=int(round((float(im.mean())+2.7)/3)); return [(k,stage.Body(p)) for k,p in enumerate(now(self.n/24)) if (k,self.n) not in self.gone]
    def points(self, b, im):
        h,w=im.shape[:2]; pts=np.zeros((33,2)); P_=np.zeros((33,3)); hip=b.J["pelvis"]; mid=stage.project(cam,hip)[:2]; k=stage.project(cam,hip)
        for n_,j in mend.SEES.items(): v=b.J[j]-hip; P_[n_]=v@cam["right"],v@cam["up"],-(v@cam["f"]); pts[n_]=np.array(stage.project(cam,b.J[j])[:2])*(w/W,h/H)
        g=b.face(cam,[b]); up=stage.unit(b.J["head"]-b.J["neck"]); q=np.tan(np.radians(mend.NOSE))
        P_[0]=[(g-up*q)@cam["right"],(g-up*q)@cam["up"],-((g-up*q)@cam["f"])]; return P_,pts,np.array(mid)*(w/W,h/H)
    def people(self, im): return [(m_,m_-(0,60)) for _,b in self.bodies(im) for _,_,m_ in [self.points(b,im)]]
    def view(self, im, mid, far):
        near=sorted(((np.linalg.norm(m_-mid),P_,pts,m_) for _,b in self.bodies(im) for P_,pts,m_ in [self.points(b,im)]),key=lambda x: x[0])
        if not near or near[0][0]>40: return 0,None,np.zeros(33,bool),(mid,far),None
        _,P_,pts,m_=near[0]; here=np.zeros(33,bool); here[[0,7,8,*mend.SEES]]=True; return 1,P_,here,(m_,m_-(0,60)),pts
got=[(x,p.shape) for x,p in mend.strips(np.zeros((360,640,3),np.uint8))]; assert got[0]==(0,(360,640,3)) and {p[1] for _,p in got[1:]}=={144,252} and max(x+p[1] for x,p in got)==640 and len(got)<16  # two side by side are looked for one by one
eye=Seen(); posed.people,posed.look=eye.people,eye.view; mend.strips=lambda im: [(0,im)]
out=cv2.VideoWriter(str(config.OUTDIR/"old.mp4"),cv2.VideoWriter_fourcc(*"mp4v"),24,(W,H))
for n_ in range(84): out.write(np.full((H,W,3),round(n_*3),np.uint8))
out.release(); old=config.OUTDIR/"old.mp4"; R={"clip":"old.mp4","sec":3.5,"size":[W,H],"fps":24}; m=mend.checked({"at":2,"from":1.5,"to":2.6,"people":[]},3.5)
who_,cam_=mend.at_once(R,old,m,RATE); assert [w["id"] for w in who_]==["a","b"]
for a,b in zip(who_,now(2)):
    for j in mend.SEES.values(): assert np.linalg.norm(spot(a,cam_,j)-spot(b,cam,j))<.035,(a["id"],j,spot(a,cam_,j),spot(b,cam,j))  # it lies over them
    f=lambda w,c: [stage.Body(w).face(c,[])@c[k] for k in ("right","up","f")]; assert np.linalg.norm(np.subtract(f(a,cam_),f({**b,"gaze":"ahead"},cam)))<.5 or b["gaze"]!="ahead"
n=mend.pull(who_,m,cam_,"a","rwri",.45,.3); assert np.linalg.norm(spot(mend.corrected(lambda t: who_,n,cam_,3.5)(2)[0],cam_,"rwri")-(.45,.3))<.02
eye.gone={(1,k) for k in range(44,52)}; rows,c,start=mend.whole(old,RATE,38,20,45); eye.gone=set()  # one of them is not seen for a few pictures: they are on their way
assert set(rows)==set(range(20,46)) and all([w["id"] for w in r]==["a","b"] for r in rows.values()) and start["a"]<start["b"]
assert max(np.linalg.norm(spot(rows[k][1],c,"chest")-spot(now(k/RATE)[1],cam,"chest")) for k in rows)<.06
posed.people=lambda im: []; mend.one.cache_clear(); assert mend.at_once(R,old,m,RATE)==([],None); posed.people=eye.people; mend.one.cache_clear()

# the two videos for SCAIL-2: another movement in these seconds only, and everybody keeps the colour of their place in the start picture
def read(f):
    c=cv2.VideoCapture(str(f)); out=[]
    while (x:=c.read())[0]: out.append(x[1])
    return out
real=moments.draw; DRAWN=[]
def drawn(at,cam,n,rate,out,check,order): files=[out.with_name(f"{out.name}_{k}.avi") for k in ("lead","masks")]; [f.touch() for f in files]; DRAWN[:]=[(order,n,[at(i) for i in range(n)],cam)]; return files
moments.draw=drawn; J=lambda bodies: np.concatenate([v for b in bodies for v in b.J.values()])
for t in (T,R):
    w0,c0=mend.at_once(t,old,m,RATE); right=mend.checked(mend.pull(w0,m,c0,"a","rwri",.45,.15),t["sec"]); all_=moments.frames({"seconds":t["sec"]},RATE); a,b=mend.span(right,t["sec"],RATE,all_); need=(a-5,b+8); go=lambda q: mend.film(t,old,q,RATE,(104,60),all_,need,TMP/"x")
    x=go(right); (order,n_,l,small),=DRAWN; go({**right,"people":[]}); l0=DRAWN[0][2]; assert n_==all_+4 and order==[0,1] and x[2]==0 and (small["w"],small["h"])==(104,60)
    other=[i for i,(p,q) in enumerate(zip(l,l0)) if p is not None and not np.allclose(J(p),J(q))]; assert a<=other[0] and other[-1]<=b and 32 in other and l[0] is not None and l[1] is None and all(l[i] is not None for i in range(a-4,b+8)),(a,b,other)
moments.draw=real; k=read(moments.draw(lambda i: l[32] if i<2 else None,small,4,RATE,TMP/"y",order=[1,0])[1]); at=lambda f,c: np.nonzero((f==c).all(2))[1].mean()
assert len(k)==4 and {tuple(map(int,c)) for f in k for c in np.unique(f.reshape(-1,3),axis=0)}=={(0,0,0),(255,0,0),(0,0,255)} and at(k[3],(255,0,0))>at(k[3],(0,0,255))  # by their place in the start picture, not in this one
moments.draw=drawn

# in a film: a take like the one before, but for these seconds
CALLS=[]; film.models.has=lambda sid: sid in ("follow","pose"); film.times.per=lambda *a: None
P.follow=lambda start,lead,words,sec,w,h,out,fps,masks=None,kept=None: CALLS.append(((config.COMFY_IN/start).is_file(),lead.is_file(),masks.is_file(),sec,kept)) or shutil.copy(old,out)
P.ff("-f","lavfi","-i","color=c=red:s=64x64:r=24:d=3.5","-pix_fmt","yuv420p",config.OUTDIR/"next.mp4")
one={**film.new_scene("bbbbbb"),"visual":"a ring","seconds":3,"motion":"static"}; two={**film.new_scene("cccccc"),"visual":"on","continues":True}; base={"thumb":"x.jpg","image":None,"follows":None,"qc":{"match":80},"said":None,"lead":0,"small":False}
c={"fid":"0"*12,"style":"ink","cast":[],"mode":"film","settings":{**film.DEFAULTS,"fps":24,"fmt":"Custom","cw":W,"ch":H},"scenes":[one,two]}; assert film.frame_size(c)==[W,H]
one.update(takes=[{**base,**R,"trim":[.5,0],"sound":"x.wav","flaws":[]}],take=0); two.update(takes=[{**base,"clip":"next.mp4","size":[W,H],"sec":3.5,"fps":24,"follows":"old.mp4"}],take=0); assert not film.jumps(c,1)
w0,c0=mend.at_once(R,old,m,RATE); fix=lambda **k: mend.checked({**mend.pull(w0,m,c0,"a","rwri",.45,.15),**k},3.5)
film.mended({},c,one,fix()); new=one["takes"][1]; assert one["take"]==1 and CALLS[-1][:4]==(True,True,True,3.5) and CALLS[-1][4]==(old,24,43),CALLS
assert new["trim"]==[.5,0] and new["sound"]=="x.wav" and new["qc"] is None and "flaws" not in new and new["mended"]==[fix()] and (config.OUTDIR/new["clip"]).is_file() and one["takes"][0]["clip"]=="old.mp4" and "mended" not in one["takes"][0]
assert not film.jumps(c,1) and not list(config.OUTDIR.glob("*_stage_*")) and not list(config.COMFY_IN.glob("*.png"))  # its last picture is the same one
film.mended({},c,one,fix()); assert not film.jumps(c,1); film.mended({},c,one,fix(to=3.5)); assert film.jumps(c,1) and CALLS[-1][4][2]==moments.frames({"seconds":3.5},RATE)  # now it ends otherwise
# a slowed take: what is corrected is the slow clip, and the scene after it still fits
slow={**base,**R,"clip":"slow.mp4","pace":[[1,.5,0]],"sync":True,"plain":{"clip":"old.mp4","sec":3.5},"danced":{"moved":s}}; shutil.copy(old,config.OUTDIR/"slow.mp4"); assert mend.known({**slow,"pace":None}) and not mend.known(slow)
keep=one["takes"],one["take"]; one.update(takes=[slow],take=0); assert not film.jumps(c,1); film.mended({},c,one,fix()); new=one["takes"][1]; assert not {"pace","plain","danced"}&{*new} and {"old.mp4","slow.mp4"}<={*new["edges"]["end"]} and not film.jumps(c,1),new; one.update(takes=keep[0],take=keep[1])
assert "old.mp4" not in film.shows([one["takes"][-1]])  # the clip from before is only named: it can be cleared away
SEEN=[]; film.look=lambda *a,**k: SEEN.append(1) or {"match":10,"depicts":"","issues":"none"}; film.new_take=lambda *a,**k: 1/0; film.camera_way=lambda t: []; film.proof.picture=lambda *a: []; film.reviewer.unload=lambda: None
film.check({"step":""},c,0,fix=True); assert SEEN and one["takes"][-1]["qc"]["match"]==10  # it is judged, and never made again by itself
one["takes"].append({**base,**R,"source":"mine.mp4","speed":2,"fit":"whole","blur":True}); one["take"]=4; shutil.copy(old,config.OUTDIR/"mine.mp4"); film.mended({},c,one,fix()); new=one["takes"][-1]
assert new["source"]==new["clip"] and new["length"]==new["sec"] and "speed" not in new and "blur" not in new and film.seen_from(c,one,new)>={"ai"}
# somebody stops it: the film shows what it showed
def stopped(*a): raise P.Cancelled() if hasattr(P,"Cancelled") else KeyboardInterrupt()
P.follow=stopped; had=(len(one["takes"]),one["take"])
try: film.mended({},c,one,fix()); raise AssertionError("not stopped")
except AssertionError: raise
except BaseException: pass
assert (len(one["takes"]),one["take"])==had and not list(config.OUTDIR.glob("*_stage_*")) and not list(config.COMFY_IN.glob("*.png"))
print("mend self-check OK")
