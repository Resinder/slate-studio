"""Self-check of the key moments of a scene: a blow lands, a dodge gets away, and a changed moment is all that is made again. No engines. `python test_moments.py`"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.COMFY_IN=TMP/"in"; config.OUTDIR.mkdir(); config.COMFY_IN.mkdir()
import cv2, numpy as np
import choreo, film, moments as M, pipeline as P, planner, stage

G="high guard, orthodox"; PAIR=[{"id":"a","who":"r","pose":G,"x":-.8,"turn":90,"gaze":"b"},{"id":"b","who":"e","pose":G,"x":.8,"turn":-90,"gaze":"a"}]; NAMES={"r":"Riza","e":"Emre"}
def blow(t, move="jab, orthodox", one="a", two="b", at="face", answer="hit", people=()): return {"t":t,"people":list(people),"blow":{"move":move,"from":one,"to":two,"at":at,"answer":answer}}
def scene(*ms, stage=PAIR, **k): s=planner.normalize_scene({"stage":stage,"shot":"full","seconds":4,"visual":"a ring",**k,"moments":list(ms)}); s["moments"]=M.filled(s); return s
def at(s, t): return M.bodies(s,M.tracks(s)[0],t)
def far(s, t, aim="face", hand="lhan", one=0, two=1): b=at(s,t); return np.linalg.norm(b[one].J[hand]-choreo.AIMS[aim](b[two],hand))

# whatever comes from the page, the moments are possible, and in their order
assert M.checked(None)==M.checked("x")==M.checked([3,{"t":"x"},{"t":float("nan")},{"t":1,"blow":{"move":"kick","from":"a","to":"b"}},{"t":1,"blow":{"move":"jab, orthodox","from":"a","to":"a"}},{"t":1,"blow":{"move":["x"],"from":"a","to":"b"}}])==[]
got=M.checked([{"t":99},{**blow(2,at="nose",answer="fly"),"t":2},{"t":-1,"people":[{"pose":"fly"}]}]); assert [m["t"] for m in got]==[.1,2,30] and got[1]["blow"]["at"]=="face" and got[1]["blow"]["answer"]=="hit" and got[0]["people"][0]["pose"]=="stand" and M.checked(got)==got
assert not M.staged(scene()) and not M.staged(scene(blow(1),stage=[])) and not M.staged(scene(blow(1),photo=True)) and not M.staged({**scene(blow(1)),"continues":True}) and M.staged(scene(blow(1)))
assert len(M.inside(scene(blow(1),{"t":3.95,"people":[]},seconds=4)))==1  # too late for this scene, but kept
assert len(scene(blow(1),{"t":3.95,"people":[]},seconds=4)["moments"])==2

# a blow lands where and when it is meant to, from any distance, for any two heights; it is as fast as its file says, and nobody jumps
for apart_,tall,aim in ((1.6,(1.75,1.75),"face"),(2.6,(1.75,1.75),"chin"),(.7,(1.9,1.75),"stomach"),(1.2,(1.7,1.85),"chin")):
    s=scene(blow(2,at=aim),stage=[{**PAIR[0],"x":-apart_/2,"tall":tall[0]},{**PAIR[1],"x":apart_/2,"tall":tall[1]}]); all_,wrong=M.tracks(s); assert not wrong,(apart_,tall,aim,wrong); assert far(s,2,aim)<choreo.NEAR,(apart_,tall,aim,far(s,2,aim))
    b=[M.bodies(s,all_,i/48) for i in range(2*48-8,2*48+12)]; speed=[max(np.linalg.norm(p.J[k]-q.J[k]) for p,q in zip(x,y) for k in p.J)*48 for x,y in zip(b,b[1:])]; assert 5<max(speed)<14,(apart_,speed)
    slow=[M.bodies(s,all_,i/8) for i in range(13)]; assert max(np.linalg.norm(p.J["pelvis"]-q.J["pelvis"]) for x,y in zip(slow,slow[1:]) for p,q in zip(x,y))*8<3.5
    assert np.allclose(slow[0][0].J["pelvis"],stage.Body(s["stage"][0]).J["pelvis"],atol=.005)
# from any direction on the stage
for turn in (0,130,-75):
    r=stage.ry(turn); put=lambda p,x: {**p,"x":float((r@stage.V(x,0,0))[0]),"z":float((r@stage.V(x,0,0))[2]),"turn":p["turn"]+turn}
    s=scene(blow(2),stage=[put(PAIR[0],-.8),put(PAIR[1],.8)]); assert not M.tracks(s)[1] and far(s,2)<choreo.NEAR,turn

# who gets out of the way is not touched, by any blow the page offers with it; who blocks has the fist on the gloves
for d in M.DODGES:
    s=scene(blow(2,answer=d)); assert not M.tracks(s)[1],d; assert min(M.space(*at(s,2+x),"lhan") for x in np.arange(-.08,.1,.04))>0 and far(s,2)>choreo.NEAR,d
s=scene(blow(2,answer="block")); assert not M.tracks(s)[1] and far(s,2,"glove")<choreo.NEAR
# slip and counter
s=scene(blow(1.5,answer="slip right, orthodox"),blow(2.2,"cross, orthodox","b","a")); assert not M.tracks(s)[1] and far(s,2.2,"face","rhan",1,0)<choreo.NEAR
t=M.words(s,NAMES); assert t=="Riza throws a straight left jab at Emre, who slips a punch to the right: the fist passes and misses. Then Emre throws a straight right cross that lands on the face of Riza, who is shaken by it",t
# what does not work is said, and there is a movement all the same
s=scene(blow(.3)); assert "too soon" in M.tracks(s)[1][0] and at(s,.3)
s=scene(blow(1,one="c")); assert "not on the stage" in M.tracks(s)[1][0]
s=scene(blow(2,people=[{"id":"a","pose":"stand","limbs":{"larm":[0,-1,0],"lfore":[0,-1,0],"lhand":[0,-1,0]}}])); assert "misses by" in M.tracks(s)[1][0]  # the arm that strikes was pulled down by hand
assert "too soon" not in str(M.tracks(scene(blow(1.5),blow(2.6,"cross, orthodox")))[1])

# moments set by hand: exactly so at their second; a foot that stays does not slide; who was not set is on the way
sit={"id":"a","pose":"kneel","x":-.8,"turn":90}; s=scene({"t":2,"people":[{**PAIR[1],"x":1.5}]},{"t":1,"people":[]}); assert [p["id"] for m in s["moments"] for p in m["people"]]==["a","b"]*2
assert abs(s["moments"][0]["people"][1]["x"]-1.15)<.02 and abs(at(s,2)[1].at[0]-1.5)<1e-6
one=scene({"t":2,"people":[{**PAIR[0],"pose":"jab, orthodox"},PAIR[1]]}); x=at(one,2)[0].J; y=stage.Body(one["moments"][0]["people"][0]).J; assert all(np.allclose(x[k],y[k],atol=.005) for k in x)
back=M.people(s:=scene(blow(2)),M.tracks(s)[0],2); assert all(np.allclose(p.J[k],stage.Body(q).J[k],atol=.012) for p,q in zip(at(s,2),back) for k in p.J)  # a stage says it as the move does
assert planner.normalize_scene({"stage":PAIR,"moments":s["moments"]})["moments"]==s["moments"] and film.new_scene()["moments"]==[]
assert M.words(scene(),NAMES)=="" and "Riza" in M.words(scene({"t":2,"people":[{**PAIR[0],"pose":"kneel"},PAIR[1]]}),NAMES)
assert M.tracks(scene(blow(1),stage=[*PAIR,{"id":"c","pose":next(n for n,p in stage.POSES.items() if "thing" in p),"z":-2}]))[1]=={}

# a changed moment changes only its part
a,b=scene(blow(1),blow(2.5)),scene(blow(1),blow(2.5,answer="duck under, orthodox")); part=M.changed(a,b,16,832,480); assert 28<part[0]<part[1]<=56,part
assert M.changed(a,a,16,832,480) is None and M.changed(a,scene(blow(1),blow(2.5),angle="low"),16,832,480) is None and M.changed(a,scene(blow(1),blow(2.5),seconds=5),16,832,480) is None
assert M.changed(a,{**b,"aim":[.1,0,1]},16,832,480) is None  # the frame was moved: everything stands elsewhere
# the page plays it: joints inside the picture for a full shot, and it says who is who
p=M.played(a,832,480); assert len(p["pictures"])==4*p["fps"]+1 and p["ids"]==["a","b"] and all(0<x<1 and 0<y<1 for J in p["pictures"][0] for x,y,_ in J.values())

# the two videos for SCAIL-2: as many pictures as it asks for and a few more, one flat colour a person, blue on the left
short=scene(blow(1),seconds=2); lead,masks=M.film(short,96,64,16,TMP/"v")
def read(f):
    c=cv2.VideoCapture(str(f)); out=[]
    while (x:=c.read())[0]: out.append(x[1])
    return out
l,m=read(lead),read(masks); assert len(l)==len(m)==M.frames(short,16)+4 and l[0].shape==(64,96,3)
colours={tuple(map(int,c)) for f in m for c in np.unique(f.reshape(-1,3),axis=0)}; assert colours=={(0,0,0),(255,0,0),(0,0,255)},colours
xs=lambda f,c: np.nonzero((f==c).all(2))[1].mean(); assert all(xs(f,(255,0,0))<xs(f,(0,0,255)) for f in m)

# what ComfyUI is asked for: our masks and nobody searched for in the lead; a part goes on from the pictures before it, in lengths the model knows
GRAPH={}; clip=lambda name,sec,colour: (P.ff("-f","lavfi","-i",f"color=c={colour}:s=64x64:r=24:d={sec}","-pix_fmt","yuv420p",TMP/name),TMP/name)[1]; old=clip("old.mp4",4,"red"); green=clip("new.mp4",4.5,"green")
P.only=lambda *x: None; P.filmed=lambda g,images,fps: GRAPH.clear() or GRAPH.update(g) or green; kinds=lambda: [n["class_type"] for n in GRAPH.values()]; (config.COMFY_IN/"s.png").touch()
P.follow("s.png",lead,"x",4,64,64,TMP/"whole.mp4",24,masks); w=[n["inputs"] for n in GRAPH.values() if n["class_type"]=="WanSCAILToVideo"]
assert kinds().count("SAM3_VideoTrack")==1 and len(w)==1 and w[0]["length"]==65 and w[0]["pose_video_mask"]==["mc",0] and "previous_frames" not in w[0]
P.follow("s.png",lead,"x",4,64,64,TMP/"led.mp4",24); assert kinds().count("SAM3_VideoTrack")==2 and next(n["inputs"] for n in GRAPH.values() if n["class_type"]=="WanSCAILToVideo")["pose_video_mask"]==["mk",0]  # a video of the user as before
def look(f): return ["red" if x[32,32,2]>x[32,32,1] and x[32,32,2]>150 else "green" if x[32,32,1]>90 and x[32,32,2]<40 else "between" for x in read(f)]
for a_,b_ in ((20,33),(2,30),(30,64),(41,42)):
    out=P.follow("s.png",lead,"x",4,64,64,TMP/f"part{a_}.mp4",24,masks,(old,a_,b_)); w=[n["inputs"] for n in GRAPH.values() if n["class_type"]=="WanSCAILToVideo"]; whole=a_<P.FOLLOW_LAP
    assert w[0]["video_frame_offset"]==(0 if whole else a_) and ("previous_frames" in w[0])!=whole and all(x["length"]%4==1 for x in w),(a_,w)
    seen=look(out); assert len(seen)==len(look(old)),(len(seen),a_); first=0 if whole else round(a_/16*24); assert all(x=="red" for x in seen[:max(0,first-1)]) and all(x=="green" for x in seen[first+1:int(b_/16*24)-1]),(a_,b_,seen)
    assert b_>=60 or all(x=="red" for x in seen[int((b_+9)/16*24):]),(a_,b_,seen)

# in a film: the first take whole, the next one only where it changed, the third whole again because something else is different, and a scene without the model is told in words
CALLS=[]; film.models.has=lambda sid: sid=="follow"; film.times.learn=lambda *x: None
real=P.follow; P.follow=lambda start,lead,words,sec,w,h,out,fps,masks=None,kept=None: CALLS.append((words,kept and kept[1:])) or shutil.copy(old,out)
s={**film.new_scene("bbbbbb"),**scene(blow(1),blow(2.5),motion="static"),"image":"i.png"}; c={"fid":"0"*12,"style":"ink","cast":[],"mode":"film","settings":{**film.DEFAULTS},"scenes":[s]}
def drawn(s,w,h,rate,out,sec,check): files=[out.with_name(f"{out.name}_{k}.avi") for k in ("lead","masks")]; [f.touch() for f in files]; return files
M.film=drawn
def dance(name, sec=4):
    clip_,more=film.dance(c,s,lambda x: None,"s.png",s["image"],sec,name,64,64,24); s["takes"].append({"clip":os.path.basename(clip_),"size":film.frame_size(c),**more}); s["take"]=len(s["takes"])-1; return CALLS[-1]
assert film.danced(s) and film.filmed(c,s)[0]=="SCAIL-2" and film.timed(c,s)=="scail-2" and not film.end_picture.__defaults__[0]
out_={**s,"motion":"zoom out"}; film.models.has=lambda sid: sid in ("follow","references"); assert not film.may_land(c,out_) and film.may_land(c,{**out_,"moments":[]})  # SCAIL-2 takes no last picture, so none is counted or offered
film.models.has=lambda sid: sid=="follow"
said,kept=dance("t0"); assert kept is None and "straight left jab" in said and "ink" in said,said
s["moments"]=b["moments"]; assert dance("t1")[1]==part and s["takes"][1]["part"]==part
assert dance("t2")[1] is None  # the same once more: the user wants another take
# a change that lasts to the end of the scene goes to the end of the clip, also when the narration is longer: the old clip has them standing elsewhere there
ENDS=[]; joined,P.rejoined=P.rejoined,lambda old,new,a,b,*r: ENDS.append(b)
late=scene(blow(1),blow(3.6))["moments"]
for sec,last in ((4,65),(6,97)):
    s["moments"]=a["moments"]; dance(f"u{sec}",sec); s["moments"]=late; got=dance(f"v{sec}",sec)[1]; assert got and got[0]>0 and got[1]==last,(sec,got)
    real("s.png",lead,"x",sec,64,64,TMP/"end.mp4",24,masks,(old,*got)); assert ENDS.pop() is None,(sec,got)
s["moments"]=a["moments"]; dance("u",6); s["moments"]=b["moments"]; assert dance("v",6)[1]==part; real("s.png",lead,"x",6,64,64,TMP/"end.mp4",24,masks,(old,*part)); assert ENDS.pop()  # one that ends before that still goes over into the old clip
P.rejoined=joined
s["visual"]="a street"; s["moments"]=a["moments"]; assert dance("t3")[1] is None and not list(config.OUTDIR.glob("*_stage_*"))
film.models.has=lambda sid: False; assert not film.danced(s) and "straight left jab" in film.prompt(c,s)
parts=film.tells(c,0)["movement"]["parts"]; assert any("jab" in x["text"] for x in parts if x["part"]=="moves")
# an edit: the clip is out of date, its first picture is not
e=film.edit({**c,"scenes":[{**s,"stale":False}]},{"scenes":[{**{k:v for k,v in s.items() if k!="takes"},"moments":b["moments"]}]})["scenes"][0]; assert e["stale"] and e["image"]=="i.png" and e["moments"]==b["moments"]
print("key moments self-check OK")
