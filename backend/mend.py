"""One moment of a finished clip, corrected by hand: mannequins lie over the people in it, the user moves a joint, and from one second to another
the people move as before with that correction in it. What comes out leads SCAIL-2, which makes only these seconds again (film.mended).
Where the people were set on the stage (moments.py) it knows how they stand; in any other clip posed.py reads it. See docs/architecture.md."""
import functools, math
from pathlib import Path
import cv2, numpy as np
import choreo, moments, posed, stage
from stage import V, ry, unit

EASE = .3      # seconds in which a correction comes and goes
LEAST = .2     # seconds that are made again, at least
AWAY = 20      # metres from the camera to somebody who was read from a clip: so far that perspective does not bend what was read without any
FAR = 2        # metres that somebody can be moved
LONG = 640     # pixels of the longer side of a picture that is read: the reader looks at 256
STEP = 4       # pictures from one look to the next on the way back to the start picture
NOSE = 12      # degrees that the nose lies below the ears of somebody who looks straight ahead. An estimate
SEES = {11:"lsho",12:"rsho",13:"lelb",14:"relb",15:"lwri",16:"rwri",23:"lhip",24:"rhip",25:"lkne",26:"rkne",27:"lank",28:"rank",31:"ltoe",32:"rtoe"}  # the reader's points that a mannequin has too
STRIPS = (.4,.7)  # how wide the strips are in which people are looked for, as shares of the height
FOUND = .97    # how sure the reader has to be of somebody new: less is often a shadow or a bag
RESTS = .04    # how far the trunk may move between two looks, in body lengths. On generated clips somebody stays within .03, a mixture of two goes .07 and more
TRUNK = [11,12,23,24]
GRIPS = ("pelvis",*stage.GRIPS)  # what can be taken hold of; the hips take the whole body along

def checked(raw, sec):
    """A correction as the page sent it: {at, from, to, people: [{id, limbs, by}]}, or None when nothing in it can be done."""
    if not isinstance(raw,dict) or not all(stage.real(raw.get(k)) for k in ("at","from","to")): return None
    at=max(0,min(sec,raw["at"])); a,b=max(0,min(at,raw["from"])),min(sec,max(at,raw["to"])); people=[]
    if b-a<LEAST: a=max(0,b-LEAST); b=min(sec,a+LEAST)
    for p in raw["people"][:stage.MOST] if isinstance(raw.get("people"),list) else []:
        if not isinstance(p,dict) or p.get("id") not in list("abcdefgh") or any(o["id"]==p["id"] for o in people): continue
        limbs=p["limbs"] if isinstance(p.get("limbs"),dict) else {}; new={k:w for k in stage.LIMBS if (w:=stage.way(limbs.get(k)))}; by=p.get("by")
        if "head" in limbs: new["head"]=stage.bowed(limbs["head"]) or [0,0,0]
        by=[round(float(max(-FAR,min(FAR,v))),3) for v in by] if isinstance(by,list) and len(by)==2 and all(map(stage.real,by)) else [0,0]
        if new or any(by): people.append({"id":p["id"],"limbs":new,"by":by})
    return {"at":round(float(at),3),"from":round(float(a),3),"to":round(float(b),3),"people":people}

# ---------------- how the people in the clip hold themselves ----------------
def person(im, mid, far, least=posed.SURE, was=None, taken=()):
    """Somebody near this place in a picture, or None. Each look is centred on what the one before saw. Where it finds no rest it was drawn between two people, although the reader is sure of itself.
    was: where the trunk was in the picture before, which saves a look; taken: looks at others, whom nobody needs twice."""
    for _ in range(4):
        sure,P,here,better,pts=posed.look(im,mid,far); size=np.linalg.norm(better[1]-better[0])
        if sure<least or size<4 or any(off(o,(P,here,better,pts))<=.3 for o in taken): return None
        if was is not None and np.linalg.norm(pts[TRUNK]-was,axis=1).mean()<RESTS*size: return (P,here,better,pts) if here[[11,12]].all() else None
        was=pts[TRUNK]; mid,far=better
    return None
def off(a, b): return np.linalg.norm(a[3][[11,12]].mean(0)-b[3][[11,12]].mean(0))/np.linalg.norm(a[2][1]-a[2][0])  # how far two looks are apart, in body lengths

def strips(im):
    """(where it begins, a strip of the picture from top to bottom): the finder is made for one person, and takes two who walk side by side for one."""
    h,w=im.shape[:2]; yield 0,im
    for share_ in STRIPS:
        wide=round(h*share_)
        if wide<w:
            for x in np.linspace(0,w-wide,math.ceil((w-wide)/(wide/2))+1).astype(int): yield int(x),im[:,x:x+wide]
def everybody(im):
    """Who is in a picture: {id: look}, from left to right."""
    out=[]
    for x,part in strips(im):
        for mid,far in posed.people(part)[:3]:
            got=person(im,mid+(x,0),far+(x,0),FOUND,taken=out)
            if got: out.append(got)
    out=sorted(out,key=lambda g: -np.linalg.norm(g[2][1]-g[2][0]))[:stage.MOST]; return dict(zip("abcdefgh",sorted(out,key=lambda g: g[3][[11,12],0].mean())))
def again(im, was):
    """The same people in a picture right before or after. Who was lost is looked for near where they were seen last."""
    out={}; lost=[]
    for i,g in was.items():
        got=person(im,*g[2],was=g[3][TRUNK])
        if got and off(g,got)<.5 and all(off(o,got)>.15 for o in out.values()): out[i]=got
        else: lost.append(i)
    others=[g for g in everybody(im).values() if all(off(o,g)>.15 for o in out.values())] if lost else []
    for i in lost:
        if others and off(was[i],best:=min(others,key=lambda g: off(was[i],g)))<.6: out[i]=best; others=[g for g in others if g is not best]
    return out

def told(g):
    """A look as a mannequin: {body, turn, s: pixels of one of its metres, at: where its hips are on the ground, in pixels}."""
    P,here,_,pts=g; limbs,turn=posed.limbs_of(P,here); body=choreo.between(b:=stage.posture({"pose":"stand","limbs":limbs}),b,0); J,ahead=stage.joints(body); back=ry(-turn)
    if here[[0,7,8]].all():
        d=unit(back@(P[0]-(P[7]+P[8])/2)); side=unit(np.cross(J["chest"]-J["pelvis"],ahead)); up=np.cross(ahead,side)
        if head:=stage.bowed([math.degrees(math.asin(max(-1,min(1,d@side)))),0,math.degrees(math.atan2(-d@up,d@ahead))-NOSE]): body["head"]=head
    use=[n for n in SEES if here[n]]; X=np.array([(ry(turn)@J[SEES[n]])[:2]*(1,-1) for n in use]); x=pts[use]; a,b=X.mean(0),x.mean(0)
    s=max(1e-3,float(((X-a)*(x-b)).sum()/((X-a)**2).sum())); return {"body":body,"turn":turn,"s":s,"at":b-s*a}
def halfway(a, b, u): return {"body":choreo.between(a["body"],b["body"],u),"turn":a["turn"]+(moments.nearby(a["turn"],b["turn"])-a["turn"])*u,"s":a["s"]+(b["s"]-a["s"])*u,"at":a["at"]+(b["at"]-a["at"])*u}

def set_up(rows, w, h):
    """({number of a picture: who is where}, the camera) from what was read: {number: {id: told}}. Everybody is put where the camera sees them as large as they are, over a ground that is under all of them."""
    all_=[p for r in rows.values() for p in r.values()]; k=AWAY*max(p["s"] for p in all_); high=-min((h/2-p["at"][1])/p["s"] for p in all_)
    who=lambda i,p: {"id":i,"who":"","pose":"stand","gaze":"ahead","tall":1.75,"turn":p["turn"],"x":float((p["at"][0]-w/2)/p["s"]),"z":float(-k/p["s"]),"body":{**p["body"],"lift":float((h/2-p["at"][1])/p["s"]+high)}}
    return {n:[who(i,p) for i,p in r.items()] for n,r in rows.items()},{"pos":V(0,high,0),"f":V(0,0,-1),"right":V(1,0,0),"up":V(0,1,0),"k":k,"w":w,"h":h,"cx":w/2,"cy":h/2}

def pictures(clip, rate, last):
    """The pictures 0..last of a clip at this rate, small."""
    c=cv2.VideoCapture(str(clip)); fps=c.get(cv2.CAP_PROP_FPS) or 24; out=[]; n=-1; im=None
    try:
        for i in range(last+1):
            while n<round(i/rate*fps):
                ok,new=c.read(); n+=1
                if ok: im=new; k=min(1,LONG/max(im.shape[:2])); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<1 else im
                elif im is None: raise RuntimeError("This video cannot be read.")
                else: break  # its last picture stays
            out.append(im)
    finally: c.release()
    return out

@functools.lru_cache(8)
def one(clip, stamp, i, rate):
    """(who is where, the camera) in one picture of a clip. stamp: when it was written."""
    with posed.lock: im=pictures(clip,rate,i)[-1]; got={k:told(g) for k,g in everybody(im).items()}
    if not got: return [],None
    rows,cam=set_up({i:got},im.shape[1],im.shape[0]); return rows[i],cam
def whole(clip, rate, i, a, b, check=lambda: None):
    """({number: who is where} for the pictures a..b, the camera, {id: how far to the left} in the first picture, or None when somebody is not in it yet). They are followed from picture i, where the page showed them, so they keep their names.
    shortcut: who is only seen in other pictures than i has no mannequin; read more than one picture for the page when crowds need it."""
    with posed.lock:
        pics=pictures(clip,rate,b); looks={i:everybody(pics[i])}; ids=list(looks[i])
        if not ids: raise RuntimeError("Nobody is found in this picture any more.")
        for way_ in (range(i+1,b+1),range(i-1,a-1,-1)):
            was=looks[i]
            for n in way_: check(); looks[n]=now=again(pics[n],was); was={**was,**now}
        first={**looks[i],**looks[a]}
        for n in [*range(a-STEP,0,-STEP),0] if a else []: check(); now=again(pics[n],first); first={**first,**now}; looks[0]=now  # the last one is picture 0
        start={k:float(g[3][[11,12],0].mean()) for k,g in looks[0].items()} if set(looks[0])==set(ids) else None
    row={n:{k:told(g) for k,g in looks[n].items()} for n in range(a,b+1)}; done={n:{} for n in row}
    for k in ids:
        have=[n for n in row if k in row[n]]
        def there(n):
            x,y=max((m for m in have if m<=n),default=have[0]),min((m for m in have if m>=n),default=have[-1]); return row[x][k] if x==y else halfway(row[x][k],row[y][k],max(0,min(1,(n-x)/(y-x))))
        full={n:there(n) for n in row}
        for n in row: p,q=full.get(n-1,full[n]),full.get(n+1,full[n]); done[n][k]=halfway(full[n],halfway(p,q,.5),.5)  # a reader's hand shakes from picture to picture
    h,w=pics[0].shape[:2]; return (*set_up(done,w,h),start)

def known(t):
    """The scene as its people were set on the stage, when that is what this take shows; else None. A camera that moves was made to move over the finished clip, so its people are read; so are those of a clip in which time runs otherwise."""
    d=(t.get("danced") or {}).get("moved"); return d if d and d["motion"]=="static" and not t.get("pace") else None
def staged(t, w, h):
    """(who is where at a second, the camera) in a take whose people were set on the stage, with what was corrected before."""
    s=known(t); all_,_=moments.tracks(s); cam=moments.camera(s,w,h); now=lambda sec: [b.who for b in moments.bodies(s,all_,max(0,min(sec,s["seconds"])))]
    for m in t.get("mended") or []: now=corrected(now,m,cam,t["sec"])
    return now,cam

# ---------------- the correction ----------------
def wanted(who, mine):
    """What turns this body into the corrected one: {turns: {limb: axis times angle}, head: degrees more, by: metres}. A hand goes along with its forearm. Told as a difference, so that everybody goes on moving with it."""
    turns={}; body=who.get("body")
    if body:
        for k,to in mine["limbs"].items():
            if k=="head": continue
            x,y=unit(V(*choreo.limb(body,k))),unit(V(*to)); c=np.cross(x,y); n=np.linalg.norm(c); turns[k]=(c/n if n>1e-6 else unit(np.cross(x,V(.3,.5,.8))))*math.atan2(n,x@y)
        for s in "lr":
            if s+"fore" in turns: turns.setdefault(s+"hand",turns[s+"fore"])
    return {"turns":turns,"head":np.subtract(mine["limbs"]["head"],body.get("head") or (0,0,0)) if body and "head" in mine["limbs"] else None,"by":mine["by"]}
def put(who, d, u, cam):
    """The body with a share u of the correction. The hips stay where they are, unless they were moved: a mannequin stands on its lowest point, and would sink when a foot is lifted."""
    if not u: return who
    go=(cam["right"]*d["by"][0]+cam["up"]*d["by"][1])*u; new={**who,"x":who["x"]+float(go[0]),"z":who["z"]+float(go[2])}
    if "body" not in who: return new
    body=new["body"]=dict(who["body"]); high=lambda b: stage.joints(b)[0]["pelvis"][1]
    for k,v in d["turns"].items(): body[k]=(cv2.Rodrigues(v*u)[0]@unit(V(*choreo.limb(who["body"],k)))).tolist()
    if d["head"] is not None: body["head"]=[float(max(a,min(b,x))) for x,(a,b) in zip(np.add(body.get("head") or (0,0,0),d["head"]*u),stage.NECK)]
    body["lift"]=body.get("lift",0)+high(who["body"])-high(body)+float(go[1])*1.75/who["tall"]; return new
def share(m, t, sec):
    """How much of a correction there is at a second: it comes and goes softly, and stays when it goes on to the end of the clip."""
    if not m["from"]<=t<=m["to"]: return 0
    soft=lambda x: x*x*(3-2*x); up,down=min(EASE,m["at"]-m["from"]),min(EASE,m["to"]-m["at"]); at_end=m["to"]>=sec-.05
    return min(soft(min(1,(t-m["from"])/up)) if up>1e-6 else 1,1 if at_end or down<=1e-6 else soft(min(1,(m["to"]-t)/down)))
def corrected(now, m, cam, sec):
    """now(second) with the correction m in it."""
    there={w["id"]:w for w in now(m["at"])}; by={p["id"]:wanted(there[p["id"]],p) for p in m["people"] if p["id"] in there}
    def then(t): u=share(m,t,sec); return [put(w,by[w["id"]],u,cam) if u and w["id"] in by else w for w in now(t)]
    return then

# ---------------- for the page ----------------
def at_once(t, clip, m, rate):
    """(who is where at the moment of the correction, before it; the camera)."""
    if known(t): now,cam=staged(t,*t["size"]); return now(m["at"]),cam
    return one(str(clip),Path(clip).stat().st_mtime,round(m["at"]*rate),rate)
def shown(who, m, cam):
    """The people with their correction, as the page draws them over the picture: where the joints are (shares of its width and height, metres from the camera), how thick a metre is, and what can be taken hold of."""
    out=[]; mine={p["id"]:p for p in m["people"]}
    for w in who:
        if "body" not in w: continue  # a thing: SCAIL-2 moves only people
        b=stage.Body(put(w,wanted(w,mine[w["id"]]),1,cam) if w["id"] in mine else w); at={k:stage.project(cam,v) for k,v in b.J.items()}
        out.append({"id":w["id"],"who":w["who"],"joints":{k:[round(x/cam["w"],4),round(y/cam["h"],4),round(z,3)] for k,(x,y,z) in at.items()},"thick":round(cam["k"]*b.k/cam["h"],4),"grips":[g for g in GRIPS if 0<=at[g][0]<=cam["w"] and 0<=at[g][1]<=cam["h"]]})
    return out
def pull(who, m, cam, id, grip, x=None, y=None, near=0):
    """The correction after somebody's joint was taken to a point of the picture, or nearer to the camera."""
    w=next(w for w in who if w["id"]==id); mine=next((p for p in m["people"] if p["id"]==id),{"id":id,"limbs":{},"by":[0,0]}); now=put(w,wanted(w,mine),1,cam)
    if grip=="pelvis":
        if x is None: return m
        px,py,z=stage.project(cam,stage.Body(now).J["pelvis"]); new={**mine,"by":[mine["by"][0]+(x*cam["w"]-px)*z/cam["k"],mine["by"][1]-(y*cam["h"]-py)*z/cam["k"]]}
    else:
        body=now["body"]; got=stage.pull({**{k:v for k,v in now.items() if k!="body"},"pose":"stand","limbs":body},cam,grip,x,y,near)
        new={**mine,"limbs":{**mine["limbs"],**{k:v for k,v in got.items() if k in stage.LIMBS and v!=body.get(k)},**({"head":got.get("head") or [0,0,0]} if grip=="head" else {})}}
    return {**m,"people":[p for p in m["people"] if p["id"]!=id]+[new]}

# ---------------- for SCAIL-2 ----------------
def span(m, sec, rate, all_):
    """(from, to): the pictures that are made again, of all_."""
    a=max(0,math.floor(m["from"]*rate)); return a,all_ if m["to"]>=sec-.05 else min(all_,math.ceil(m["to"]*rate)+1)
def film(t, clip, m, rate, size, all_, need, out, check=lambda: None):
    """Draws the videos that lead SCAIL-2 through the corrected pictures -> (lead, masks, the second of the clip that shows it who is who). need: (from, to), the pictures it looks at; the others only fill up."""
    w,h=size; a,b=need; b=min(b,round(t["sec"]*rate)); i=max(a,min(b,round(m["at"]*rate)))
    if known(t): now,cam=staged(t,w,h); start={p["id"]:stage.project(cam,V(p["x"],1,p["z"]))[0] for p in now(0) if "body" in p}
    else:
        rows,cam,start=whole(clip,rate,i,a,b,check); now=lambda sec: rows[max(a,min(b,round(sec*rate)))]; k=max(w/cam["w"],h/cam["h"]); cam={**cam,"k":cam["k"]*k,"w":w,"h":h,"cx":w/2,"cy":h/2}  # as pipeline.fill cuts the clip to this shape
    then=corrected(now,m,cam,t["sec"]); first=now(m["at"]); at=0 if start else i/rate; start=start or {p["id"]:stage.project(cam,V(p["x"],1,p["z"]))[0] for p in first}
    order=sorted((n for n,p in enumerate(first) if "body" in p),key=lambda n: start[first[n]["id"]])
    pic=lambda n: [stage.Body(p) for p in then(max(a,min(b,n))/rate)] if n==0 or a<n<=b else None
    return (*moments.draw(pic,cam,all_+4,rate,out,check,order),at)
