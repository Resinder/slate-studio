"""Scene check: does a frame of the finished clip show what the scene describes, and does what is seen in several scenes look the same in them? A vision model answers.
Local Ollama by default, changeable with SLATE_VLM_*."""
import os, re, json, base64, urllib.request
import planner
from config import ENDS, FAR, SEEN_FROM

VLM_BASE  = os.getenv("SLATE_VLM_BASE", "http://127.0.0.1:11434")  # Ollama native API
VLM_MODEL = os.getenv("SLATE_VLM_MODEL", "gemma4:12b")

def _parse_verdict(content):
    """The verdict in the model's answer: {match 0-100, depicts, issues}."""
    d=json.loads(re.search(r'\{.*\}', content, re.S).group(0))
    return {"match":max(0,min(100,int(float(d.get("match",0) or 0)))),
            "depicts":str(d.get("depicts","")).strip()[:200],
            "issues":str(d.get("issues","")).strip()[:200]}

def improve(verdict, threshold, retries, attempt):
    """Self-correct one scene: call attempt(n) -> (clip, verdict) until the score reaches threshold or retries run out.
    Returns (best_clip, best_verdict); best_clip is None when no attempt beat the original."""
    best=None
    for n in range(1,retries+1):
        if verdict.get("match") is None or verdict["match"]>=threshold: break
        try: clip,v=attempt(n)
        except Exception: continue  # a failed attempt never costs the scene we already have
        if v and (v.get("match") or 0)>verdict["match"]: best,verdict=clip,{**v,"regenerated":True}
    return best,verdict

def unload():
    try: urllib.request.urlopen(urllib.request.Request(VLM_BASE+"/api/generate",data=json.dumps({"model":VLM_MODEL,"keep_alive":0}).encode()),timeout=30).read()
    except Exception as e: print("unload:", repr(e)[:200])

LOOK = {"person":"the person: age, hair, face, build and clothes. Do not guess who it is", "place":"the place: what it is, its materials, colours, light and weather",
        "object":"the object: what it is, its shape, material, colours and size",
        "scene":"the picture: photo, drawing or painting, the place, the light and weather, then each person or thing in it with age, hair, clothes and colours, and what they do. Do not guess who anyone is"}
def describe(pic, kind, more=False):
    """What is in a picture, in the words a picture model needs to draw it again; "" when nothing of this kind is in it. A list of pictures: moments of one video. more: see verify_scene."""
    pics=pic if isinstance(pic,list) else [pic]; what=LOOK[kind]+(". The pictures are moments of ONE video, from its start to its end: say once what stays the same, and then what happens, as one action. Never write about frames, pictures or a video" if len(pics)>1 else "")
    form=kind!="scene" and {"format":_form(there={"type":"boolean"},words=_T)}  # without this question a photo without a person gets an excuse as its description
    body={"model":VLM_MODEL,"keep_alive":60 if more else 0,"think":False,**(form or {}),"messages":[{"role":"user","images":[base64.b64encode(open(p,"rb").read()).decode() for p in pics],
        "content":f"Describe {what}. It is for a picture model that has to draw it again. At most {70 if kind=="scene" else 35} English words in one phrase, no introduction, nothing about the camera or mood."+(f" there: whether the picture shows a {kind} at all, also a drawn one. words: the description, empty when it does not." if form else "")}]}
    said=planner.ollama(VLM_BASE,body)
    if form: got=json.loads(said); said=got["words"] if got["there"] else ""
    return said.strip().strip('"').rstrip(".")[:1000] or ("" if form else "a picture")

def place(pic, words):
    """What a picture of a place shows, for drawing its other side: {inside, light, far, seen, opposite}, or None. words: what is known about the place."""
    got=_ask(f"""This picture shows a place: {words[:600]}
A picture model will draw the same place in the opposite direction, so that nobody sees in it what this picture shows. In English:
inside: true when the camera stands in a room or under a closed roof, false in the open air.
light: the light and the weather in the picture, in two to four words, such as "daylight, dry".
far: what is at the far end of the picture, where the camera of the other picture will stand, in two to five words, such as "the windows", "the end of the quay".
seen: the large fixed things of this picture that must not be in the other one, at most five, such as "the windows, the door and the counter".
opposite: what stands on the other side, which this picture does not show. Invent it, and make it as rich and as lively as this picture: first the largest thing there, then five or six more that belong to such a place, each with its material and colour, then what gives light there and how dark or bright it is, with the same time of day and weather. None of the things in seen. 40 to 60 words, such as "An old wooden entrance door with glass panes in the middle of a faded green plaster wall, a black iron stove beside it, a coat rack with caps, dark wooden tables with a backgammon board and tea glasses, framed old photographs, the same patterned floor tiles, low morning sun through the door".""",_form(inside={"type":"boolean"},light=_T,far=_T,seen=_T,opposite=_T),[pic])
    try: return got and {"inside":got["inside"] is True,**{k:" ".join(got[k].split()).strip(" .") for k in ("light","far","seen","opposite")}}
    except (KeyError,TypeError,AttributeError): return None

# Several pictures in one question confuse the model. So it notes down what it sees in each picture alone, and then compares the notes, which are only words.
_T={"type":"string"}
def _form(**fields): return {"type":"object","properties":fields,"required":list(fields)}
def _list(most, **fields): return {"type":"array","maxItems":most,"items":_form(**fields)}
def _ask(content, form, pics=(), more=False, **options):
    """The model's answer in this form (a JSON schema), or None when it cannot be reached or answers nonsense."""
    msg={"role":"user","content":content}|({"images":[base64.b64encode(open(p,"rb").read()).decode() for p in pics]} if pics else {})
    body={"model":VLM_MODEL,"keep_alive":60 if more else 0,"think":False,"format":form,"options":{"temperature":0,**options},"messages":[msg]}
    try: return json.loads(planner.ollama(VLM_BASE,body))
    except Exception as e: print("same:", repr(e)[:200]); return None

def notes(pic, more=False):
    """Who and what is in a picture: [{kind, what, looks, clear}], or None. clear: large and sharp enough to say that it looks different elsewhere."""
    got=_ask("""List the main people, animals and objects in this picture and the place, at most 6, the most important first. Each one once.
what: one or two words. looks: only what does not change with light, angle, distance or pose: for a person sex, age, hair colour, length and style, beard, glasses, skin, each piece of clothing with its colour; for the others shape, material, colours, number of parts and marks. At most 30 words, only what can really be seen.
height: how much of the height of the picture it takes, in percent. clear: false when it is too small, dark, blurred or turned away to tell its look.""",
        _form(things=_list(6,kind={"type":"string","enum":["person","animal","object","place"]},what=_T,looks=_T,height={"type":"integer"},clear={"type":"boolean"})),[pic],more)
    try: return got and [{"kind":x["kind"],"what":x["what"].strip()[:60],"looks":x["looks"].strip()[:300],"height":x["height"],"clear":bool(x["clear"] and (x["kind"]=="place" or x["height"]>=(30 if x["kind"]=="person" else 20)))} for x in got["things"][:6] if x["looks"].strip()]
    except (KeyError,TypeError,AttributeError): return None

# Colours that turn into each other in warm light, in shadow or in other words share a word here; only colours that share none are a difference.
_HUES={w:set(h.split()) for h,ws in {"dark":"black charcoal","dark tan":"brown brunette","tan light":"beige tan cream white","tan green":"khaki olive","light dark":"grey gray","light":"silver","yellow":"yellow gold golden blond blonde",
    "yellow red":"amber orange ginger","red":"red crimson scarlet","red dark":"maroon burgundy","pink":"pink","pink purple":"magenta","purple":"purple violet","purple blue":"indigo","blue":"blue","blue dark":"navy","blue green":"cyan teal turquoise","green":"green"}.items() for w in ws.split()}
_SEX={w:{s} for s,ws in {"m":"male man boy","f":"female woman girl"}.items() for w in ws.split()}
_AGE={w:{s} for s,ws in {"young":"child girl boy kid baby toddler","grown":"adult man woman elderly old","both":"young teenage teenager"}.items() for w in ws.split()}
def _apart(about, usual, here):
    """Is this difference one that a viewer sees? The model finds differences well and weighs them badly."""
    if usual.strip().lower()==here.strip().lower(): return False
    known={"sex":_SEX,"age":_AGE,"hair":_HUES,"clothes":_HUES,"colour":_HUES}.get(about)
    if known is None: return about=="shape"
    a,b=([known[w] for w in re.findall(r"[a-z]+",t.lower()) if w in known] for t in (usual,here))
    return bool(a and b) and any(not any(x&y for x in a) for y in b) and not (about=="age" and {"both"} in a+b)

def _differs(pic, kind, name, look):
    """A second look at one picture, without telling what was noted: what is different from the look, in words, or "". None when the model cannot say."""
    seen=_ask(f"""Look at the {kind} called "{name}" in this picture, or at whoever or whatever is in its place. What does it look like? For a person: sex, age, hair, clothes with their colours. For the others: colours, shape, parts. Judge the colours as they would be in white daylight. At most 20 words.""",_form(looks=_T),[pic],True)
    got=seen and _ask(f"""Usual look of "{name}": {look}
In one scene: {seen.get('looks')}
Which differences between the two cannot be true of the same {kind} on the same day? At most 3, the strongest first, or none. Something only one of them mentions is no difference, and neither are other words for the same.
about: what it is about. usual: the words of the usual look for it, with its part ("grey jacket", "pink petals"). here: the words of the scene for the same part.""",_form(differences=_list(3,about={"type":"string","enum":["sex","age","hair","clothes","colour","shape"]},usual=_T,here=_T)),more=True)
    try: return got and ", ".join(f"{x['here'].strip()} instead of {x['usual'].strip()}" for x in got["differences"] if _apart(x["about"],x["usual"],x["here"]))[:200]
    except (KeyError,TypeError,AttributeError): return None

_GROUPS={"person":(("person",),"people"),"object":(("animal","object"),"animals and things"),"place":(("place",),"places")}
def compare(scenes, cast=(), more=False):
    """Who and what has to look the same in several scenes, and where it does not: [{name, kind, look, scenes: [{scene, noted, clash, state}]}], or None.
    scenes: [(what was meant, notes(), the picture)]. cast: [(name, kind, look)]. scene: its place in the list. state: same, other (clash says what is different) or unclear."""
    try: got=[_same(k,scenes,[c for c in cast if c[1]==k]) for k in _GROUPS]  # asked for all at once, the model forgets the people over the things
    finally:
        if not more: unload()
    return None if None in got else sum(got,[])

def _same(kind, scenes, cast):
    kinds,them=_GROUPS[kind]; scenes=[(m,[x for x in seen if x["kind"] in kinds],pic) for m,seen,pic in scenes]
    if sum(bool(seen) for _,seen,_ in scenes)<2: return []
    lines=[]; at={}
    for i,(meant,seen,_) in enumerate(scenes):
        lines.append(f"\nScene {i+1}\nMeant: {meant}\nSeen:")
        for x in seen: n=len(at)+1; at[n]=(i,x); lines.append(f"  note {n}, {x['what']}: {x['looks']}"+("" if x["clear"] else " (NOT CLEAR)"))
    who="The cast, whose look is fixed:\n"+"\n".join(f"- {n}: {l}" for n,_,l in cast)+"\n" if cast else ""
    got=_ask(f"""You check the continuity of a film. For each scene: what the writer meant, and what somebody who saw only that one picture noted down about the {them} in it.
{who}"""+"\n".join(lines)+f"""

Which {them} does the viewer follow through this film, so that they have to look the SAME in every scene they are seen in? Only those noted in two or more scenes, at most 4, the most important first. No sky, light, water or background, no parts or clothes of somebody already named.
name: two or three words; for one of the cast exactly the name given there. look: how it looks in most of the scenes, in concrete words from the clear notes: sex, age, hair, clothes, colours. Say which part has which colour ("a girl of about eight, short black hair, grey hooded jacket"; "pink petals, yellow center"). Where the notes differ take what most scenes have, never both ("grey/red").
scenes: each scene in which it was noted, or somebody else was noted in its place. note: the number of that note.
clash: the words of that note that cannot be true of the same one, against the look ("red jacket, not grey"), or "". No clash: other words for the same (grey, beige; yellow, orange; bee, bumblebee; short, tied back; coat, hoodie), what one note leaves out, what a screen shows, what the writer meant to change. Warm or coloured light makes brown hair look blond and yellow look orange: no clash either.
verdict: "same" without a clash; "unclear" when the note is NOT CLEAR; "other" with a clash; "somebody else" when another one was noted in its place.""",
        _form(things=_list(4,name=_T,look=_T,scenes=_list(len(scenes),note={"type":"integer"},clash=_T,verdict={"type":"string","enum":["same","unclear","other","somebody else"]}))),more=True,num_ctx=16384)
    try:
        out=[]
        for x in (got or {})["things"][:4]:
            if kind!="person" and x["name"].lower().split()[-1:] and x["name"].lower().split()[-1] in _SEX|_AGE: continue  # a coat, noted as a thing, under the name of its wearer
            here={}
            for y in x["scenes"]:
                if y["note"] not in at: continue
                i,note=at.pop(y["note"]); noted=f"{note['what']}: {note['looks']}"  # one note is about one thing
                odd=y["verdict"]=="somebody else" or y["verdict"]=="other" and y["clash"].strip() or kind=="person" and _apart("sex",x["look"],noted)
                here.setdefault(i,{"scene":i,"noted":noted,"clash":"","state":"unclear" if not note["clear"] else "other" if odd else "same",
                    "sure":bool(odd and kind=="person" and note["what"].lower() in ("man","woman") and _apart("sex",x["look"],note["what"]))})  # the second look is told the name, and that can lead it to see the woman it asks for
            fixed=x["name"].strip() in [n for n,_,_ in cast]
            for q in here.values():
                if q.pop("sure") and q["state"]=="other": q["clash"]=q["noted"].split(":")[0]+" instead of "+next(w for w in re.findall(r"[a-z]+",x["look"].lower()) if w in _SEX)
                elif q["state"]=="other": q["clash"]=_differs(scenes[q["scene"]][2],kind,x["name"].strip(),x["look"]); q["state"]={"":"same",None:"unclear"}.get(q["clash"],"other")
                if q["state"]!="other": q["clash"]=""
                q["clash"]=re.sub(r"instead of (fe)?male\b",lambda m:"instead of a "+("girl or woman" if m[1] else "boy or man"),q["clash"])
            states=[q["state"] for q in here.values()]
            # what looks different in most of its scenes is not one thing, but several under one name (lights, stars); with a person it is worth telling
            if len(here)>1 and x["name"].strip() and (fixed or states.count("same")>=(1 if kind=="person" else max(1,states.count("other")))): out.append({"name":x["name"].strip()[:60],"kind":kind,"look":x["look"].strip()[:300],"scenes":[here[i] for i in sorted(here)]})
        return out
    except (KeyError,TypeError,AttributeError): return None

def missing(pic, action, more=False):
    """What somebody has to touch or use in this action and the scene's first picture does not show, by name. The video model would move the camera to bring it in. more: see verify_scene."""
    if not action.strip(): return []
    got=_ask(f"""What moves in a scene of a film: {action[:600]}
things: the objects that somebody touches, holds, opens or uses in it, or that move by themselves, at most 4, each in one to three words, in English. Only what is named there. No people, no animals, no parts of a body, no clothes that are worn, no light, water, air, smoke or sound. Empty when there is none.""",_form(things={"type":"array","maxItems":4,"items":_T}),more=True)
    try: things=list(dict.fromkeys(x.strip() for x in got["things"] if x.strip())) if got else []
    except (KeyError,TypeError,AttributeError): things=[]
    if not things:
        if not more: unload()  # the next thing is an animation, which needs the whole card
        return []
    got=_ask(f"""Look for these things in the picture: {", ".join(things)}.
there: true when it can be seen, also in part, small, in the dark or as something of the same kind; false when it is not in the picture at all.""",_form(things=_list(len(things),name={"type":"string","enum":things},there={"type":"boolean"})),[pic],more)
    try: seen={x["name"] for x in got["things"] if x["there"]}; return [x for x in things if x not in seen]
    except (KeyError,TypeError,AttributeError): return []

UNREAD = "unreadable letters"
def twice(pic, who, more=False):
    """The names of those who are in a picture more than once, also as a second head or a body without one. who: [(name, look)]. more: see verify_scene.
    The model only lists whom it sees and the code counts: asked whether somebody is there twice, it said so of 27 good pictures out of 63, see docs/architecture.md."""
    got=_ask("The people of this scene: "+"; ".join(f"{n}: {l}" for n,l in who)+""".
List everybody who can be seen in this picture, going from the left to the right, each head and each body once. A head and the body under it are one entry; a second head is an entry of its own, also when it looks like the same person, touches the first one or is above or behind it. A crowd in the background is not listed.
where: where in the picture, in at most six words. looks: hair and clothes, in at most eight words. who: which of the people it is, or looks like. head: seen, also from behind or the side; covered when something stands in front of it or it is outside of the picture; missing when there is a neck or a body and no head on it. body: seen, or missing when there is only a head.""",
        _form(all=_list(8,where=_T,looks=_T,who={"type":"string","enum":[n for n,_ in who]+["somebody else"]},head={"type":"string","enum":["seen","covered","missing"]},body={"type":"string","enum":["seen","missing"]})),[pic],more)
    try: seen=[n for n,_,_ in {(x["who"],x["where"],x["looks"]) for x in got["all"]}] if got else []  # it sometimes says one entry over and over
    except (KeyError,TypeError): return []
    return [n for n,_ in who if seen.count(n)>1]

def letters(pic, more=False):
    """The writing that catches the eye in a picture, as far as it can be read, or "". more: see verify_scene."""
    got=_ask("""Is there writing in this picture: words, letters, a logo or signs that look like letters, also invented or garbled ones?
on: what the writing that catches the eye most stands on, such as "the cup" or "a shop across the street"; "nothing" when there is none, or only a pattern.
where: front when it floats in the picture, or stands on a person, on the thing the picture shows or on something close to it. background when it is behind a window, across a street, far away, small or blurred. none when there is none.
read: what stands there, as far as it can be read, at most eight words, else "unreadable letters".
there: true only when it is in front and catches the eye.""",_form(on=_T,where={"type":"string","enum":["front","background","none"]},read=_T,there={"type":"boolean"}),[pic],more)  # first where, then whether: asked the other way round a blurred shop front behind a window counted
    try: return (" ".join(got["read"].split())[:80] or UNREAD) if got and got["there"] is True and got["where"]=="front" else ""
    except (KeyError,TypeError,AttributeError): return ""

def happens(pics, action, moves, more=False):
    """What is wrong with what happens between these pictures, the start, the middle and the end of a clip, in words, or "". moves: the camera moves, so more of the place comes into view or leaves it."""
    seen=[notes(p,True) for p in pics]
    if None in seen:
        if not more: unload()
        return ""
    got=_ask(f"""Three pictures of one short clip of a film, and what somebody who saw each picture alone noted down. What should happen in it: {action[:600] or "nothing special"}
"""+"\n".join(f"{when}: "+"; ".join(f"{x['what']}: {x['looks']}" for x in n) for when,n in zip(("Start","Middle","End"),seen))+"""
done: false only when the notes show that something else happens or that nothing of it can have happened; true when they fit it or cannot tell.
odd: large things that are there at the end and not at the start (appears), or the other way round (vanishes), and that what should happen does not explain, at most 3. what: one to three words. Other words for the same thing, light, weather and people who walk in or out as told are not odd.""",
        _form(done={"type":"boolean"},odd=_list(3,what=_T,change={"type":"string","enum":["appears","vanishes"]})),more=True)
    out=[]
    try:
        for x in (got or {}).get("odd",[])[:3]:  # the notes leave things out, so each picture is asked about it once more
            what=" ".join(x["what"].split())[:60]
            if not what: continue
            look=[_ask(f"""Look for this in the picture: {what}.
there: whether it can be seen, also in part or small. near: true when it is in front of the people and the place, close to the camera. share: how much of the picture it takes, in percent.""",_form(there={"type":"boolean"},near={"type":"boolean"},share={"type":"integer"}),[p],True) for p in pics]
            if None in look: continue
            comes=x["change"]=="appears"; none,mid,full=look if comes else look[::-1]
            if none["there"] or not (mid["there"] and full["there"]) or max(mid["share"],full["share"])<10 or moves and not (comes and (mid["near"] or full["near"])): continue  # one of the two may show it badly
            out.append(("Out of nowhere: " if comes else "Suddenly gone: ")+what)
        if action.strip() and got and got["done"] is False: out.append("This does not happen: "+action.strip(" .")[:120])
    except (KeyError,TypeError,AttributeError): pass
    finally:
        if not more: unload()
    return ". ".join(out)

def arrived(first, last, move, more=False):
    """What is wrong with the last picture of a scene, which was drawn from its first one for a camera move, in words, or "" (also when nobody answers). move: one of config.ENDS.
    The model answers small questions and the code weighs them: asked for a verdict it refused good pictures, and called people somebody else who were too small to be told, see docs/needs-analysis.md."""
    try:
        seen=[notes(p,True) for p in (first,last)]; odd=[]
        if None in seen: return ""
        before,after=([x for x in n if x["kind"]=="person" and x["clear"]] for n in seen); tall=[max((x["height"] for x in n if x["kind"]=="person"),default=0) for n in seen]
        if move in SEEN_FROM:
            view=_ask("""Where does the camera of this picture stand, and where does it point?
high above: from the air, a roof or a crane, the ground lies below like a map or a plain. eye level: it stands on the ground and looks straight ahead. low: it is near the ground and looks straight ahead. looking up: it points up, the sky or the ceiling fills most of the picture.""",
                _form(camera={"type":"string","enum":["high above","eye level","low","looking up"]}),[last],True)
            if isinstance(view,dict) and view.get("camera") not in (None,*SEEN_FROM[move]): odd.append("The camera is not where it should arrive")
        elif tall[0] and tall[1]>.7*tall[0]: odd.append("The camera is not where it should arrive")
        if move not in FAR and before and not after: odd.append("Nobody is left of the people")
        line=lambda n: "; ".join(f"{x['kind']}, {x['what']}: {x['looks']}" for x in n if x["clear"]) or "nothing"
        who=bool(before and after) and move not in FAR
        got=_ask(f"""Two pictures of one short clip of a film, its start and its end, and what somebody who saw each picture alone noted down. Between them only the camera moved: {ENDS[move]}. So things may be small, seen from another side or out of the picture at the end, and more of the place may be seen.
Start: {line(seen[0])}
End: {line(seen[1])}
place: false only when the end cannot be the same place at the same time of day.
people: false only when a person at the end cannot be one from the start, by sex, age, hair or clothes. Other words for the same are no difference (grey, silver; middle-aged, elderly), and neither is the colour of the skin, which changes with the light.""",_form(place={"type":"boolean"},**({"people":{"type":"boolean"}} if who else {})),more=True)
        return ". ".join(odd+[words for k,words in (("place","It is another place"),("people","It is somebody else")) if isinstance(got,dict) and got.get(k) is False])
    finally:
        if not more: unload()

def verify_scene(frame_path, intended_visual, narration="", more=False):
    """Does the frame show what was meant? {match 0-100, depicts, issues}, or None when the model cannot be reached.
    more: another picture follows, so the model stays loaded for it."""
    try:
        img=base64.b64encode(open(frame_path,"rb").read()).decode()
        prompt=("Intended scene: "+intended_visual
                +("\nNarration (context for this scene): "+narration if narration else "")
                +'\nThe image is ONE still frame from the middle of this scene\'s video clip: judge subject, setting, framing and style, '
                 'and do not lower the score for camera movement or action over time, which a still cannot show.'
                 '\nDoes the image match the intended scene and its context? Reply ONLY JSON '
                 '{"match":0-100,"depicts":"what you actually see, short","issues":"mismatch vs intended, or none"}')
        body={"model":VLM_MODEL,"keep_alive":60 if more else 0,
              "messages":[{"role":"user","content":prompt,"images":[img]}]}
        return _parse_verdict(planner.ollama(VLM_BASE,body))
    except Exception:
        return None
