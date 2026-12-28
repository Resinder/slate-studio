"""Key moments of a scene: what the people on its stage do between its beginning and its end, second by second. A moment is either how everybody
stands then, set by hand like the beginning, or a blow: a move (choreo.py), who strikes whom, where it lands, and what the other one does.
From them comes one track per person, and from the tracks everything else: what the page plays, the words, and the video that leads SCAIL-2. See docs/architecture.md."""
import functools, json, math, re
import cv2, numpy as np
import choreo, stage
from stage import V, ry

VERSION = 1      # one more when the same moments move people in another way: then no old clip is continued
MOST = 24        # moments in a scene
APART = .1       # seconds between two of them, at least
EARLY = .3       # seconds before a blow lands in which the other one begins to get out of its way
ASIDE = (.22,.3,.38)  # metres that somebody steps aside who slips a punch: with less the fist grazes the head (measured on the card, T5178)
CLEAR = .165     # metres from the middle of a head to that of an arm that passes it without touching
BLOWS = {n:m for n,m in choreo.MOVES.items() if len(m["roles"])==2 and m.get("blows")}
DODGES = {n:p for n,p in stage.POSES.items() if "dodge" in p.get("tags",[]) and p.get("stance")}
PALETTE = ((255,0,0),(0,0,255),(0,255,0),(255,0,255))  # blue, red, green, magenta (BGR), from left to right: the colours SCAIL-2 learned to tell people apart by, SAM's order in pipeline.follow

def checked(raw):
    """The moments as the page sent them, with nothing impossible left in them, in their order."""
    out=[]
    for m in raw[:MOST] if isinstance(raw,list) else []:
        if not isinstance(m,dict) or not stage.real(m.get("t")): continue
        b=m.get("blow"); new={"t":round(float(max(APART,min(30,m["t"]))),2),"people":stage.checked(m.get("people"))}
        if isinstance(b,dict):
            if not (all(isinstance(b.get(k),str) for k in ("move","from","to")) and b["move"] in BLOWS and b["from"]!=b["to"]): continue
            new["blow"]={"move":b["move"],"from":b["from"][:1],"to":b["to"][:1],"at":b["at"] if isinstance(b.get("at"),str) and b["at"] in choreo.AIMS else BLOWS[b["move"]]["blows"][0]["at"],
                "answer":b["answer"] if isinstance(b.get("answer"),str) and (b["answer"]=="block" or b["answer"] in DODGES) else "hit"}
        out.append(new)
    return sorted(out,key=lambda m: m["t"])

def inside(scene): return [m for m in scene.get("moments") or [] if m["t"]<=scene["seconds"]-APART]  # a scene that was made shorter keeps the others for later
def staged(scene): return bool(stage.start(scene) and not scene.get("photo") and inside(scene))

# ---------------- one track per person ----------------
def key(t, body, at, turn, who, **more):
    """A moment of one person, in the form that choreo.when reads."""
    size=V(1,0,1)*who["tall"]/1.75; J=stage.joints(body)[0]; return {"t":t,"body":body,"at":at,"turn":turn,"size":size,"toes":{s:J[s+"toe"]*size for s in "lr"},"gaze":who["gaze"],"pose":who["pose"],**more}
def nearby(turn, to): return turn+(to-turn+180)%360-180  # the same direction, reached the short way round
def stand(track, who, t):
    """Somebody as they were set by hand, at a second. The foot that hardly moves on the way there stays where it is."""
    was=track[-1] if track else None; new=key(t,stage.posture(who),V(who["x"],0,who["z"]),nearby(was["turn"],who["turn"]) if was else who["turn"],who)
    if was and "thing" not in stage.POSES[who["pose"]]:
        far={s:np.linalg.norm(was["at"]+ry(was["turn"])@was["toes"][s]-new["at"]-ry(new["turn"])@new["toes"][s]) for s in "lr"}; foot=min(far,key=far.get)
        if far[foot]<.12: new["plant"]=foot
    track.append(new)

@functools.lru_cache(256)
def fitted(name, tall, at, other, apart): return choreo.fit(BLOWS[name],tall,at,other,apart)
def stance(pose, name): return stage.POSES[pose].get("stance") or BLOWS[name].get("stance","")

def space(a, b, hand, low=False):
    """Metres between the arm that strikes and the head of the other one, or the fist and the trunk (low); 0 or less touches."""
    p,q,h=(b.J["pelvis"],b.J["chest"],a.J[hand]) if low else (a.J[hand[0]+"elb"],a.J[hand],b.J["head"]+V(0,.03,0)*b.k)
    u=max(0,min(1,float((h-p)@(q-p)/((q-p)@(q-p))))); return float(np.linalg.norm(h-p-u*(q-p)))-CLEAR*(a.k+b.k)/2
def body_at(track, who, t):
    if "thing" in stage.POSES[who["pose"]]:
        b=next((k for k in track if k["t"]>=t),track[-1]); a=next((k for k in reversed(track) if k["t"]<=t),b); u=(t-a["t"])/((b["t"]-a["t"]) or 1); at=a["at"]+(b["at"]-a["at"])*u; return stage.Body({**who,"x":at[0],"z":at[2],"turn":a["turn"]+(b["turn"]-a["turn"])*u})
    body,at,turn=choreo.when(track,t); now=next((k for k in reversed(track) if k["t"]<=t+1e-6),track[0]); return stage.Body({**who,"pose":now["pose"],"gaze":now["gaze"],"body":body,"x":at[0],"z":at[2],"turn":turn})

def strike(tracks, people, m):
    """Puts a blow into the tracks of the two; what is wrong with it, in words, or ""."""
    b=m["blow"]; name,T=b["move"],m["t"]; one,two=(people[b[k]] for k in ("from","to")); A,B=tracks[one["id"]],tracks[two["id"]]; dodge=DODGES.get(b["answer"]); at="glove" if b["answer"]=="block" else b["at"]
    last=max(k["t"] for k in A+B if not k.get("after")); a,b_=(body_at(x,w,max(last,T-EARLY)) for x,w in ((A,one),(B,two))); gap=(b_.at-a.at)*V(1,0,1); apart=float(np.linalg.norm(gap)); other=stance(next(k["pose"] for k in reversed(B) if not k.get("after")),name)
    move,why=fitted(name,(one["tall"],two["tall"]),at,other,round(max(apart,.3),2)); blow=move["blows"][0]; roles=[move["roles"][blow[k]] for k in ("from","to")]; hand,c=blow["by"],blow["t"]
    lead=max(c,EARLY if dodge else 0); room=T-last-.02; pace=min(1,room/lead)
    if pace<1 and lead-room>.02: why=why or f"It comes too soon: this blow needs {lead:.1f} s after the moment before it, and has {max(room,0):.1f}."
    begin=T-lead*pace; when=lambda t: round(T+(t-c)*(pace if t<c else 1),4)
    # the move is told in metres of its own: laid so that who is hit stays where they stand and the blow comes from where the other one is
    own=V(roles[1]["at"][0]-roles[0]["at"][0],0,roles[1]["at"][1]-roles[0]["at"][1]); round_=math.degrees(math.atan2(gap[0],gap[2])-math.atan2(own[0],own[2])) if apart>.01 else 0; R=ry(round_); shift=b_.at*V(1,0,1)-R@V(roles[1]["at"][0],0,roles[1]["at"][1])
    if dodge and dodge["stance"]!=other: dodge=stage.POSES[stage.mirrored({"name":dodge["name"]})["name"]]
    def laid(role, who, sight):
        keys=choreo.track(role); return [key(when(k["t"]),k["body"],R@k["at"]+shift,k["turn"]+round_,{**who,"gaze":sight,"pose":k.get("pose") or next(x["pose"] for x in reversed(keys) if x["t"]<=k["t"] and x.get("pose"))},**{n:k[n] for n in ("plant","ease") if k.get(n)}) for k in keys]
    def away(step):
        """The keys of somebody who gets out of the way: down or aside just before the fist arrives, and back when it is gone."""
        guard=next(k["pose"] for k in roles[1]["keys"] if k.get("pose")); side=dodge.get("spine",[0])[0]; go=0 if abs(side)<.1 else math.copysign(step,side)
        return {**roles[1],"keys":[{"t":0,"pose":guard},*([{"t":c-.25,"pose":guard}] if c>.26 else []),{"t":c-.08,"pose":dodge["name"],"plant":"r","ease":"out","go":[go,0]},{"t":c+.21,"pose":dodge["name"],"plant":"r"},{"t":c+.49,"pose":guard,"plant":"r","go":[-go,0]}]}
    def put(track, new, who):
        del_=[k for k in track if k["t"]>begin]; held,where,turn=choreo.when(track,begin); track[:]=[k for k in track if k["t"]<=begin]; t0=track[-1]["t"]
        if del_: track.append(key(begin,held,where,turn,{**who,"gaze":track[-1]["gaze"],"pose":track[-1]["pose"]}))  # the way back of the blow before is cut off here
        elif begin-t0>.05: track.append({**new[0],"t":begin,"after":True,"plant":None})
        for k in new[1:]:
            k["turn"]=nearby(track[-1]["turn"],k["turn"]); k["after"]=k["t"]>T
            if k["t"]>track[-1]["t"]: track.append(k)
    hits=laid(roles[0],one,two["id"]); seconds=[T+x for x in np.arange(-.12,.16,.02)]
    if dodge:
        for step in ASIDE:
            tries=laid(away(step),two,one["id"]); air=min(space(body_at(hits,one,t),body_at(tries,two,t),hand,at in ("body","stomach","liver")) for t in seconds)
            if air>0: break
        if air<=0: why=why or "It still lands: this way of getting out of the way does not help against this blow."
        answer=tries
    else: answer=laid(roles[1],two,one["id"])
    for track,new,who in ((A,hits,one),(B,answer,two)):
        put(track,new,who); mine=next((p for p in m["people"] if p["id"]==who["id"]),{}).get("limbs")
        if mine and (n:=min(range(len(track)),key=lambda n: abs(track[n]["t"]-T))) is not None: k=track[n]; track[n]=k|{x:v for x,v in key(k["t"],k["body"]|mine,k["at"],k["turn"],who).items() if x in ("body","toes")}  # corrected by hand
    if not dodge and not why:
        a,b_=(body_at(x,w,T) for x,w in ((A,one),(B,two))); far=np.linalg.norm(a.J[hand]-choreo.AIMS[at](b_,hand))
        if far>choreo.NEAR: why=f"The fist misses by {far*100:.0f} cm."
    return why

def tracks(scene):
    """({id: track}, {number of the moment: what is wrong with it}) of a scene whose people are on the stage at its beginning. They are shared: nobody changes them."""
    return tracked(json.dumps({k:scene.get(k) for k in ("stage","stage_end","moments","seconds","continues","photo")},sort_keys=True))
@functools.lru_cache(16)
def tracked(said):
    scene=json.loads(said)
    people={p["id"]:p for p in stage.start(scene)}; out={i:[] for i in people}; wrong={}
    for i,p in people.items(): stand(out[i],p,0)
    for n,m in enumerate(scene.get("moments") or []):
        if m not in inside(scene): wrong[n]="The scene is over by then."; continue
        blow=m.get("blow"); two=(blow["from"],blow["to"]) if blow else ()
        if blow and not all(i in people and "thing" not in stage.POSES[people[i]["pose"]] for i in two): wrong[n]="One of the two is not on the stage any more."; continue
        for p in m["people"]:
            if p["id"] in people and p["id"] not in two: settle(out[p["id"]],m["t"]); stand(out[p["id"]],{**p,**{k:people[p["id"]][k] for k in ("who","tall")}},m["t"])
        if blow and (why:=strike(out,people,m)): wrong[n]=why
    for p in scene.get("stage_end") or []:
        if p["id"] in people and out[p["id"]][-1]["t"]<scene["seconds"] or p["id"] in people and settle(out[p["id"]],scene["seconds"]): stand(out[p["id"]],{**p,"tall":people[p["id"]]["tall"]},scene["seconds"])
    return out,wrong
def settle(track, t):
    """Leaves out what of a blow would come after this second, or right before it."""
    track[:]=[k for k in track if not (k.get("after") and k["t"]>t-.05)] or track[:1]; return True

def bodies(scene, all_, t): return [body_at(all_[p["id"]],p,t) for p in stage.start(scene)]
def people(scene, all_, t):
    """Everybody at a second, as a stage holds them: what the page shows for a moment, and where the next one begins."""
    out=[]
    for p,b in zip(stage.start(scene),bodies(scene,all_,t)):
        w=b.who; new={**p,**{k:w[k] for k in ("pose","gaze")},"x":float(w["x"]),"z":float(w["z"]),"turn":float(w["turn"])}
        if "body" in w:
            pose=stage.POSES[w["pose"]]; new.pop("limbs",None); way=lambda p,k: stage.unit(V(*choreo.limb(p,k))); differs=lambda k: way(pose,k)@way(w["body"],k)<.9998  # one degree
            limbs={k:choreo.limb(w["body"],k) for k in stage.LIMBS if differs(k)}|{k:w["body"][k] for k in ("twist","hips") if abs(w["body"].get(k,0)-pose.get(k,0))>.5}
            for k,d in choreo.HEAD.items():
                if not np.allclose(w["body"].get(k,d),pose.get(k,d),atol=.01): limbs[k]=list(w["body"].get(k,d))
            if limbs: new["limbs"]=limbs
        out.append(new)
    return stage.checked(out)
def filled(scene):
    """The moments with everybody in them: who was not set is on the way there. Of a blow only what was corrected by hand is kept."""
    if not stage.start(scene): return scene.get("moments") or []
    out=[]
    for m in scene.get("moments") or []:
        if "blow" not in m and m in inside(scene):
            have={p["id"]:p for p in m["people"]}; ids=[p["id"] for p in stage.start(scene)]
            if set(have)!=set(ids): now={p["id"]:p for p in people(scene,tracks({**scene,"moments":out+[x for x in scene["moments"] if x["t"]>m["t"]]})[0],m["t"])}; m={**m,"people":[have.get(i) or now[i] for i in ids]}
        out.append(m)
    return out

# ---------------- what becomes of them ----------------
def camera(scene, w, h): return stage.setting(scene,w,h)[1]  # that of the beginning: it stands still, so that a changed moment leaves the first picture as it is
def played(scene, w, h, fps=24):
    """What the page plays: for each picture, for each person, where the joints are (shares of the width and height, metres from the camera)."""
    all_,_=tracks(scene); cam=camera(scene,w,h); ids=[p["id"] for p in stage.start(scene)]
    see=lambda b: {k:[round(x/w,4),round(y/h,4),round(z,2)] for k,v in b.J.items() for x,y,z in (stage.project(cam,v),)}
    return {"fps":fps,"ids":ids,"thick":round(cam["k"]/h,4),"pictures":[[see(b) for b in bodies(scene,all_,n/fps)] for n in range(int(scene["seconds"]*fps)+1)]}

def words(scene, names=()):
    """What the people do between the beginning and the end, one after the other, in words for the models."""
    if not staged(scene): return stage.moves(scene,names)
    all_,_=tracks(scene); first=stage.start(scene); said=[]; before=first; called=stage.called([stage.Body(p) for p in first],names)
    def went(now):
        t=stage.moves({**scene,"stage":before,"stage_end":now},names)
        if t: said.append(t)
    for m in inside(scene):
        now=people(scene,all_,m["t"])
        if b:=m.get("blow"):
            if not {b["from"],b["to"]}<=set(called): continue
            one,two=called[b["from"]],called[b["to"]]; does=re.split(r" (?:at|up under|under) the |, ",BLOWS[b["move"]]["words"])[0]; dodge=DODGES.get(b["answer"]); at={"glove":"gloves"}.get(b["at"],b["at"])
            said.append(f"{one} {does}"+(f" at {two}, who {dodge['words'].split(',')[0]}: the fist passes and misses" if dodge else f", and {two} takes it on the gloves" if "block" in (b["answer"],) or b["at"]=="glove" else f" that lands on the {at} of {two}, who is shaken by it"))
            now=people(scene,all_,min(m["t"]+.5,scene["seconds"]))
        else: went(now)
        before=now
    if scene.get("stage_end"): went(scene["stage_end"])
    return ". Then ".join(said)

def frames(scene, rate): return max(5,math.ceil((scene["seconds"]*rate-1)/4)*4+1)  # as pipeline.follow counts
def changed(old, new, rate, w, h):
    """(from, to): the pictures in which the people of these two versions of a scene are not the same; None when they are everywhere. None for what cannot be compared, too: another camera or other people."""
    a,b=(camera(s,w,h) for s in (old,new)); n=frames(new,rate)
    if frames(old,rate)!=n or not all(np.allclose(a[k],b[k]) for k in ("pos","f","up","k","cx","cy")) or [p["id"] for p in stage.start(old)]!=[p["id"] for p in stage.start(new)]: return None
    x,y=tracks(old)[0],tracks(new)[0]; same=lambda p,q: p.who["gaze"]==q.who["gaze"] and all(np.allclose(p.J[k],q.J[k],atol=.003) for k in p.J)
    off=[i for i in range(n) if not all(same(p,q) for p,q in zip(bodies(old,x,i/rate),bodies(new,y,i/rate)))]; return (off[0],off[-1]+1) if off else None

def film(scene, w, h, rate, out, sec=0, check=lambda: None):
    """Draws the two videos that lead SCAIL-2 through a scene -> (lead, masks). out: a path without its ending."""
    all_,_=tracks(scene); last=scene["seconds"]
    return draw(lambda i: bodies(scene,all_,min(i/rate,last)) if (i-1)/rate<last else None,camera(scene,w,h),max(frames(scene,rate),math.ceil(sec*rate))+4,rate,out,check)
def draw(at, cam, n, rate, out, check=lambda: None, order=None):
    """Two videos of n pictures: the mannequins, and one flat colour for each of them. at(i): the bodies in picture i, or None when it is the one before again. order: the numbers of the people as the start picture has them, from left to right.
    Lossless: a blurred edge between two colours is a third person."""
    w,h=cam["w"],cam["h"]; files=[out.with_name(f"{out.name}_{k}.avi") for k in ("lead","masks")]; videos=[cv2.VideoWriter(str(f),cv2.VideoWriter_fourcc(*"FFV1"),rate,(w,h)) for f in files]; last=None
    if not all(v.isOpened() for v in videos): raise RuntimeError("The movement of the mannequins could not be written.")
    try:
        for i in range(n):
            check(); now=at(i)
            if now is not None or last is None:
                ids=np.zeros((h,w),np.uint8); pic=stage.picture(now,cam,ids)
                if order is None:  # from left to right as they are seen first; who is not in the first picture comes after them
                    men=[k for k,b in enumerate(now) if not b.box]; x=lambda k: np.mean(np.nonzero(ids==k+1)[1]) if (ids==k+1).any() else w+k; order=sorted(men,key=x)
                mask=np.zeros((h,w,3),np.uint8)
                for c,k in zip(PALETTE,order): mask[ids==k+1]=c
                last=(pic,mask)
            for v,x_ in zip(videos,last): v.write(x_)
    finally:
        for v in videos: v.release()
    return files
