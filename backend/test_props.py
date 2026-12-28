"""Self-check for things that change while they are handled: what the model notes in three pictures of a clip, what counts as a change, and what the film does then. A fake model answers."""
import os, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.COMFY_IN=TMP/"in"; config.OUTDIR.mkdir(); config.COMFY_IN.mkdir()
import film, planner, props, reviewer, pipeline as P

n=lambda state="closed",colour="red",seen=True,clear=True: {"seen":seen,"clear":clear,"state":state,"colour":colour}
def told(*notes, words="She holds the diary"): return props.changed("diary",notes,words)
assert told(n(),n("open"),n())=="The diary changes: closed, then open, then closed"
assert told(n(),n("open"),n(),words="She opens the diary and closes it")                    # both at once is too much for one clip
assert told(n(),n("open"),n("open")) and not told(n(),n("open"),n("open"),words="She opens the old diary slowly")
assert told(n(),n("open"),n("open"),words="She strokes the cover, the closed diary stays closed")
assert "colour" in told(n(),n(),n(colour="dark blue")) and not told(n(colour="brown"),n(colour="dark brown"),n(colour="reddish brown"))
assert told(n(),n("open"),n("open"),words="She holds the closed diary") and not told(n("open"),n(),n(),words="She shuts the diary") and not told(n(),n(),n("open"),words="The closed box is open at the end")
# noted on real clips: a small lantern, a coat in changing light, and the diary that began all this, answered in the language of its name
assert not told(n("neither","yellow"),n("neither","green"),n("neither","white")) and not told(n("closed","black"),n("neither","dark blue"),n("closed","dark blue"))
assert told(n("closed","kahverengi"),n("open","white"),n("closed","kahverengi"))=="The diary changes: closed, then open, then closed"
# a colour counts as one clean change that three clear pictures agree on; dark ones look alike, so do pale ones, and what shines has no colour of its own
hue=lambda *c,**k: told(*(n("neither",x)|k for x in c)); assert hue("red","blue","blue") and hue("red","red","blue") and not hue("red","blue","red") and not hue("red","red","") and hue("red","dark blue","dark blue")
assert not hue("dark brown","navy","navy") and not hue("dark grey","black","black") and not hue("white","light grey","cream") and hue("white","black","black") and not hue("red","dark red","dark red") and not hue("yellow","blue","blue",shines=True)
# what cannot be seen well is no change, and neither is what the model cannot say
assert not told(n(),n("open",clear=False),n()) and not told(n(),n(seen=False),n()) and not told(n(),None,n("neither","")) and not told(None,None,None) and not told(n(colour=""),n(colour="the light"),n())

ASKED=[]; ANSWERS=[]
def ask(content, form, pics=(), more=False, **k): ASKED.append((content,more)); assert len(pics)==1; a=ANSWERS.pop(0); return a and {"things":[{"name":"diary",**a}]}
reviewer._ask=ask; clip=config.OUTDIR/"c.mp4"; P.ff("-f","lavfi","-i","testsrc2=s=64x64:r=24:d=1","-pix_fmt","yuv420p",clip)
ANSWERS[:]=[n(),n("open"),n()]; assert props.look(clip,1,["diary"],"She holds the diary")=="The diary changes: closed, then open, then closed"
assert [m for _,m in ASKED]==[True,True,False] and "diary" in ASKED[0][0] and "in English" in ASKED[0][0] and [f.name for f in config.OUTDIR.iterdir()]==["c.mp4"]
ANSWERS[:]=[n(),None,n()]; assert props.look(clip,1,["diary"],"")==""

import moved
moved.path=lambda clip: WAY.pop(0) if WAY else []; reviewer.happens=lambda pics,action,moves,more=False: HAPPENS.pop(0) if HAPPENS else ""; reviewer.missing=lambda *a: []; reviewer.letters=lambda *a: ""; WAY=[]; HAPPENS=[]
# the film: a take in which a thing changes counts as weak, keeps the picture it began with, and the better take stays
def scene_of(kind="object"):
    s={**film.new_scene("aaaaaa"),**planner.normalize_scene({"visual":"Elif holds the diary","cast":["diary"]})}; s["cast"]=["d"]; s["image"]="a.png"
    s["takes"]=[{"clip":"c.mp4","thumb":"a.png","image":"a.png","sec":1,"size":[832,480],"qc":None,"follows":None}]; s["take"]=0
    return {"fid":"0"*12,"title":"x","style":"ink","mode":"film","cast":[{"id":"d","name":"diary","kind":kind,"look":"red leather","image":None}],"settings":{**film.DEFAULTS},"scenes":[s]},s
film.save=lambda ctx: None; P.release=lambda *a: None; reviewer.unload=lambda: None; score=[]; reviewer.verify_scene=lambda *a: {"match":score.pop(0) if score else 95,"depicts":"x","issues":"none"}
KEPT=[]
def again(j,ctx,i,chain=True,meet=True): s=ctx["scenes"][i]; KEPT.append(s["image"]); s["image"]=s["image"] or "new.png"; s["takes"].append({**s["takes"][0],"image":s["image"],"qc":None}); s["take"]=len(s["takes"])-1
film.new_take=again; film.meets=lambda *a: False
c,s=scene_of(); ANSWERS[:]=[n(),n("open"),n()]+[n()]*3; film.check({},c,0,True); q=s["takes"][0]["qc"]
assert q["match"]<c["settings"]["qc_threshold"] and q["issues"]=="The diary changes: closed, then open, then closed" and KEPT==["a.png"] and s["take"]==1 and s["takes"][1]["qc"]["match"]==95, (q,KEPT,s["take"])
KEPT.clear(); c,s=scene_of(); score[:]=[20]; ANSWERS[:]=[n(),n("open"),n()]+[n()]*3; film.check({},c,0,True); assert KEPT==[None] and "x" not in s["takes"][0]["qc"]["issues"]  # the picture itself was weak too
c,s=scene_of("person"); ASKED.clear(); film.check({},c,0,True); assert not ASKED and s["take"]==0
c,s=scene_of(); c["settings"]["autofix"]=False; ANSWERS[:]=[n(),n("open"),n()]; film.check({},c,0,True); assert s["take"]==0 and "diary" in s["takes"][0]["qc"]["issues"]

def edited(c, s, **k): film.edit(c,{"scenes":[{**{x:s[x] for x in ("visual","action","motion","reworded","cast","seconds","ending")},"id":s["id"],"take":s["take"],**k}]}); return c["scenes"][0]
# the camera: a take that goes another way than the storyboard is weak, is made again from the same picture and told so more plainly
def camera_scene(move="dolly in",**k): c,s=scene_of("person"); s.update(motion=move,**k); KEPT.clear(); return c,s
c,s=camera_scene(); WAY[:]=[[("out",.5)],[("in",.4)]]; film.check({},c,0,True); q=s["takes"][0]["qc"]
assert q["match"]<c["settings"]["qc_threshold"] and q["picture"]==95 and q["way"]==[["out",.5]] and KEPT==["a.png"] and s["take"]==1 and s["takes"][1]["qc"]["match"]==95, (q,KEPT,s["take"])
assert film.strays(c,s) is None; s["take"]=0; assert film.strays(c,s)=={"does":"out","says":"in"}
assert moved.PLAINLY["in"] in film.prompt(c,s,plainly=True) and moved.PLAINLY["in"] not in film.prompt(c,s) and moved.PLAINLY["in"] not in film.prompt(c,s,still=True,plainly=True)
c,s=camera_scene(); WAY[:]=[[("out",.5)],[("out",.6)]]; film.check({},c,0,True); assert s["take"]==0 and len(s["takes"])==2      # both weak: the first stays, and the page says it
c,s=camera_scene("static"); c["settings"]["autofix"]=False; WAY[:]=[[("right",.5)]]; film.check({},c,0,True); assert len(s["takes"])==1 and film.strays(c,s)=={"does":"right","says":"still"}
# measured without a model: also when nobody answers
real=reviewer.verify_scene; reviewer.verify_scene=lambda *a: None
c,s=camera_scene(); WAY[:]=[[("out",.5)]]; film.check({},c,0,True); assert film.strays(c,s) and len(s["takes"])==1 and s["takes"][0]["qc"]["match"]<c["settings"]["qc_threshold"]   # but not made again: nobody could say which is better
assert film.unchecked(c,s)  # the picture was not looked at yet: the next run does it
s=edited(c,s,filmed=True); assert s["motion"]=="dolly out" and s["takes"][0]["qc"] is None and film.unchecked(c,s)   # kept: no verdict is left, and the next run looks at it against the new storyboard
c,s=camera_scene(); film.check({},c,0,True); assert s["takes"][0]["qc"] is None and len(s["takes"])==1; reviewer.verify_scene=real
# who leads the movement or sets both ends on the stage has decided it
c,s=camera_scene(); WAY[:]=[[("out",.5)]]; s["reworded"]={"camera":{"text":"The camera pulls back","of":"x"}}; film.check({},c,0,True); assert len(s["takes"])==1 and not film.strays(c,s)
# something comes out of nothing: weak, and the words say what
c,s=camera_scene("static"); HAPPENS[:]=["Out of nowhere: branches"]; film.check({},c,0,True); q=s["takes"][0]["qc"]; assert q["issues"]=="Out of nowhere: branches" and q["match"]<c["settings"]["qc_threshold"] and s["take"]==1 and KEPT==["a.png"]

# writing that the video model painted (T5576: the spoken line as a false subtitle): weak, and made again from the same picture; not when the scene asks for writing or the picture has it already
PIC,CLIP=[],[]; reviewer.letters=lambda pic,more=False: (PIC if Path(pic).name=="a.png" else CLIP).pop(0)
def lettered(clip="Be youn omow", picture="", **k): c,s=camera_scene("static",**k); CLIP[:]=[clip]; PIC[:]=[picture]; film.check({},c,0,False); return c,s["takes"][0]["qc"]
c,q=lettered(); assert q["issues"]=="Letters that nobody asked for: Be youn omow" and q["match"]<c["settings"]["qc_threshold"],q
assert "Be youn" in lettered(picture=reviewer.UNREAD)[1]["issues"] and "Be youn" in lettered(picture="CAFE")[1]["issues"]  # a tattoo or a shop sign in the picture does not hide a subtitle
for k in ({"clip":""},{"clip":reviewer.UNREAD},{"clip":"Cafe Milano","picture":"CAFE"},{"visual":"Elif reads the sign"},{"action":"She holds up a poster"},{"ending":"a headline fills the picture"}): assert lettered(**k)[1]["issues"]=="none",k
c,s=camera_scene("static"); CLIP[:]=["Be youn omow",""]; PIC[:]=[""]; film.check({},c,0,True); assert KEPT==["a.png"] and s["take"]==1 and s["takes"][1]["qc"]["match"]==95 and not CLIP,(KEPT,s["take"])
reviewer.letters=lambda *a: ""

# kept, and written into the storyboard: the take fits, and undo brings the note back
c,s=camera_scene(); c["settings"]["autofix"]=False; WAY[:]=[[("out",.5)]]; film.check({},c,0,True); s=edited(c,s,filmed=True)
assert s["motion"]=="dolly out" and not s["stale"] and not film.strays(c,s) and s["takes"][0]["qc"]["match"]==95, s
s=edited(c,s,motion="dolly in"); assert film.strays(c,s)=={"does":"out","says":"in"} and not s["stale"]
c,s=camera_scene("static"); c["settings"]["autofix"]=False; WAY[:]=[[("out",.5),("in",.4)]]; film.check({},c,0,True); s=edited(c,s,filmed=True)
assert s["reworded"]["camera"]=={"text":"The camera pulls back, then it moves closer.","of":config.MOTION_EN["dolly out"]} and not s["stale"] and not film.strays(c,s) and "then it moves closer" in film.prompt(c,s)

# the first picture: what the action touches and it does not show is drawn into it, before anything is animated
TWICE=[]; WHO=[]; reviewer.twice=lambda pic,who,more=False: WHO.append((who,more)) or (TWICE.pop(0) if TWICE else []); LOOKED=[]; MISS=[]; reviewer.missing=lambda pic,action,more=False: LOOKED.append(action) or (MISS.pop(0) if MISS else [])
DRAWN=[]; film.draw=lambda j,c,s: DRAWN.append(film.prompt(c,s,still=True)) or (config.OUTDIR/f"p{len(DRAWN)}.png").write_bytes(b"x") and f"p{len(DRAWN)}.png"; film.to_english=lambda *a: None
def picture_scene(): c,s=scene_of("person"); s.update(image=None,action="She turns the iron crank"); DRAWN.clear(); return c,s
c,s=picture_scene(); MISS[:]=[["iron crank"]]; film.stills({},c,[s],vet=True); assert len(DRAWN)==2 and "iron crank" not in DRAWN[0] and "iron crank" in DRAWN[1] and s["image"]=="p2.png", (DRAWN,s["image"])
assert "In the picture as well" not in film.prompt(c,s) and "iron crank" not in film.prompt(c,{**s,"action":"She sits down"},still=True)      # the video sees it, and another action needs other things
c,s=picture_scene(); film.stills({},c,[s],vet=True); assert len(DRAWN)==1
c,s=picture_scene(); MISS[:]=[["iron crank"]]*2; film.stills({},c,[s],vet=True); assert len(DRAWN)==2 and s["image"]=="p1.png"

# an answer nobody can read: no further question follows, so the checker leaves the card before the animation, and stays for the next picture
FREED=[]; reviewer.unload=lambda: FREED.append(1); real=reviewer.verify_scene; reviewer.verify_scene=lambda *a: None
c,s=picture_scene(); film.stills({},c,[s],vet=True); assert len(FREED)==1,FREED
FREED.clear(); c,s=picture_scene(); t=picture_scene()[1]; t["id"]="second"; c["scenes"].append(t); film.stills({},c,[s,t],vet=True); assert len(FREED)==1,FREED
reviewer.verify_scene=real; reviewer.unload=lambda: None

# somebody who is in the first picture twice: it is weak and drawn again, whatever its score, and what is missing does not hide why. The checker stays for this question
WHO.clear(); [name]=[x["name"] for x in picture_scene()[0]["cast"]]
c,s=picture_scene(); TWICE[:]=[[name]]; film.stills({},c,[s],vet=True); assert len(DRAWN)==2 and s["image"]=="p2.png" and s["vet"]["first"]["issues"].startswith(f"In the picture more than once: {name}") and s["vet"]["first"]["match"]<c["settings"]["qc_threshold"],(DRAWN,s)
assert [x[0] for x in WHO[0][0]]==[name] and WHO[0][1],WHO
c,s=picture_scene(); TWICE[:]=[[name]]; MISS[:]=[["iron crank"]]; film.stills({},c,[s],vet=True); assert all(x in s["vet"]["first"]["issues"] for x in ("more than once","iron crank")),s["vet"]
# nobody is asked where the words show somebody a second time, or cannot be read; and only about people with a name
for words,asks in (("Elif looks into the mirror",0),("Two shadows on the wall, Elif sleeps",0),("Elif bakıyor",0),("Elif stands in the shadow of the house",1)):
    c,s=picture_scene(); s["visual"]=words; WHO.clear(); film.look({},c,s,"p1.png","",still=True); assert len(WHO)==asks,(words,WHO)
WHO.clear(); film.look({},c,s,"p1.png",""); c["cast"][0]["kind"]="object"; film.look({},c,s,"p1.png","",still=True); assert not WHO,WHO  # a clip's picture, a thing
c["cast"][0]["kind"]="person"; FREED.clear(); reviewer.unload=lambda: FREED.append(1); reviewer.verify_scene=lambda *a: None; film.look({},c,s,"p1.png","",still=True); assert FREED==[1] and not WHO,FREED; reviewer.verify_scene=real; reviewer.unload=lambda: None

assert "than two hands can, and say what each does" in planner.SCENE
assert "from the first picture on" in planner.SCENE
assert all(w in planner.SCENE for w in ("one action","stays closed","age and sex"))
print("ok: notes, changes, the second try, the writer's rules")
