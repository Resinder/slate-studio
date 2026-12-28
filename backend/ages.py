"""Slate Studio — ages: the same person as a child and as a youth, for a flashback. Each is an entry of its own in the library, with its own picture, facts and voice, tied to the grown one
(young: {of, as, pic, drawn}, see library.young). It is drawn from the face in the grown one's base picture, or from words when that stays grown up. Eyes, skin, marks and the colour of the hair stay; beard, tattoos and work clothes come later in life.
Nobody but the user can judge the likeness: faces.py cannot compare a child with an adult. It only tells when a picture has hardly changed."""
import re
import faces, film, library, looks, planner
import pipeline as P

LATER = re.compile(r"tattoo|dövme|beard|sakal|m(?:o)?ustache|bıyık|wrinkl|kırışık|stubble|\b(?:grey|gray|white) hair|kır saç|make-?up|makyaj",re.I)  # nobody has these as a child
COLOUR = re.compile(r"\b(?:(?:dark|light|koyu|açık) )?(?:black|brown|blond|blonde|red|auburn|ginger|chestnut|siyah|kahverengi|kumral|sarı|sarışın|kızıl|kestane)\b",re.I)
GROWN = {True:.55,False:.72}  # a child (under 13), a youth: from this likeness on they are still grown up. By eye on 72 pictures of three adults: children up to .51 were right, wrong from .60; youths right up to .69, wrong from .78. shortcut: one bound for 13 to 19; who is 19 and hardly older today is drawn from words for nothing
BODY = {True:"A child's face and body: round cheeks, a small nose and chin, narrow shoulders, short arms and legs",False:"A teenager's face and body: a smooth young face, slim, narrow shoulders, not yet fully grown"}
CLOTHES = "a plain T-shirt and long trousers"
SEXES = (("female",re.compile(r"\b(?:woman|girl|female|lady|mother|actress|kadın|kız|kızı|anne)\b",re.I)),("male",re.compile(r"\b(?:man|boy|male|gentleman|father|actor|adam|erkek|oğlan|baba)\b",re.I)))
CALLED = {"child":{"female":"girl","male":"boy","":"child"},"youth":{"female":"teenage girl","male":"teenage boy","":"teenager"}}

def years(e): n=re.search(r"\d{1,3}",library.usual(e).get("age","")); return int(n[0]) if n else 0
def tall(n): return min(1.7,round(.8+.06*n,2))  # metres, about what most are at this age
def kept(words): return ", ".join(x for x in re.split(r"\s*[,;]\s*",words) if x and not LATER.search(x))

def checked(eid, stage, n=0):
    """(the grown one, their entry at this age or None, the years), when it can be made."""
    e=library.get(eid)
    if stage not in library.AGES: raise ValueError("unknown choice")
    if e["kind"]!="person": raise ValueError("Only a person has other ages.")
    if library.grown(e): raise ValueError("Make other ages from the grown person.")
    if not e["image"]: raise ValueError("Add a picture first. The other ages are drawn from it.")
    usual,low,high=library.AGES[stage]; old=next((x for x in library.ages(eid) if x["young"]["as"]==stage),None); n=(old and years(old)) or n or usual
    if not old and not low<=n<=high: raise ValueError(f"Choose an age from {low} to {high}.")
    if not old and 0<years(e)<=n: raise ValueError(f"{e['name']} is {years(e)} already. Choose a younger age.")
    return e,old,n
def facts(e, stage, n):
    """How they looked then -> (the fields, female, male or ""). What stays is copied word for word; the writer only says what was different."""
    known=library.usual(e); told=" ".join((known.get("who",""),e["look"])); sex=e["asks"].get("gender") or next((s for s,x in SEXES if x.search(told)),"")
    got=planner.younger(e["look"],n) if e["look"].strip() else {}; sex=got.pop("sex","") or sex; colour=COLOUR.search(known.get("hair","") or e["look"])
    hair=kept(got.get("hair","")) or (f"{colour[0].lower()} hair" if colour and not LATER.search(colour[0]) else "")
    return library.facts({"who":CALLED[stage][sex],"age":str(n),**{k:kept(known.get(k,"")) for k in ("eyes","skin","marks")},"height":f"{tall(n):.2f} m","hair":hair,"clothes":got.get("clothes") or CLOTHES},"person"),sex
def asked(f, n, close=False, small=False):
    """The words for the picture model. close: image 1 is only the face. small: also how much of the picture they fill."""
    young=n<13; who=f"The person {'whose face is in' if close else 'from'} image 1 at the age of {n}, a {f.get('who') or ('child' if young else 'teenager')},"; pose=film.POSES["person"][0].format(who)
    if small and young: pose=pose.replace("from head to knees","whole, from head to feet")+", a small child: the top of the head reaches only the middle of the picture, above it is empty background"
    elif small: pose+=", not as tall as an adult: above the head is much empty background"
    return (pose+f". The same person many years earlier: the same eyes and eye colour, the same skin tone{'' if f.get('hair') else ', the same hair colour'}. "
        +BODY[young]
        +"; ".join(["",*(f[k] if k=="rest" else f"{k}: {f[k]}" for k in ("hair","build","rest") if f.get(k)),*([f"on the skin: {f['marks']}"] if f.get("marks") else []),f"fully dressed in {f.get('clothes') or CLOTHES}"])
        +f". No beard, no wrinkles, no tattoos. The change is large and easy to see: this is a {'child' if young else 'teenager'}, not an adult.")
def told(f, n):
    """The words for a picture that is drawn without another one: what is known of them, as for somebody new."""
    known={"who":"child" if n<13 else "teenager",**f,"age":str(n)}; known={k:known[k] for k in library.FACTS["person"] if known.get(k) and k not in ("height","clothes")}  # how tall they are is for the stage
    return film.POSES["person"][0].format(f"{library.said(known)}, fully dressed in {f.get('clothes') or CLOTHES},")+f". {BODY[n<13]}"
def draw(j, base, f, n):
    """A picture of them at this age. Only the face is shown to the picture model: with the whole figure a man of 27 kept his body at 8. Who still looks grown up is drawn again, and the last time from words alone:
    a man whose picture is already near what is asked (clean-shaven, short hair, a T-shirt) is copied whatever the words say, and a real child with his eyes, hair and freckles is worth more than a small man.
    shortcut: words alone make a photo; give them the style of the picture when somebody who is drawn or painted needs it."""
    _,w,h=film.POSES["person"]; up=faces.close_up(base) if faces.ready() else None
    for small in (False,True):
        P.check_stop(); j["step"]="Drawing them at this age" if not small else "Drawing it again: they were still grown up"
        pic=film._retry(lambda: P.klein(asked(f,n,bool(up),small),[up or base],w,h)); like=looks.likeness(base,pic)
        if like is None or like<GROWN[n<13]: return pic
    P.check_stop(); return film._retry(lambda: P.klein(told(f,n),[],w,h))
def voice(e, stage, sex): return {**({"gender":sex} if sex else {}),"age":"child" if stage=="child" else "teenager",**({"pitch":"high pitch"} if stage=="child" else {}),**{k:e["asks"][k] for k in ("accent",) if k in e["asks"]}}

def make(j, eid, stage, n=0, name="", text=""):
    """Make them at this age -> the entry. When it is there already, only its picture is drawn again, from the facts it has now. text: what the new voice says first."""
    e,old,n=checked(eid,stage,n)
    if old: f=library.usual(old) or {"rest":old["look"]}; sex=""
    else: e=looks.usual(j,e); j["step"]="Thinking back"; P.release("comfy"); f,sex=facts(e,stage,n)
    base=library.file(eid,e["image"]); pic=draw(j,base,f,n)
    with library.lock:
        now=library.get(eid)  # KeyError: deleted meanwhile
        if now["from"]: library.put(eid,**{"from":None})
        x=next((x for x in library.ages(eid) if x["young"]["as"]==stage),None)
        new=library.put(x["id"] if x else "",pic,own=False,**{"from":None},**({} if x else {"name":(name or f"{e['name']} as a {stage}")[:60],"kind":"person","facts":f,"tags":e["tags"]}))
        new=library.put(new["id"],young={"of":eid,"as":stage,"pic":e["image"],"drawn":new["image"]})
    if x or not text.strip(): return new
    asks=voice(e,stage,sex); j["step"]="Finding a voice"; wav=None
    try:
        P.check_stop(); wav=P.g_voice(text[:500],instruct=", ".join(asks.values()))
        return library.put(new["id"],sample={"wav":wav,"name":", ".join(asks.values()),"sec":P.ff_dur(wav),"said":text.strip()[:500]},asks=asks)
    except Exception as ex: print("ages: no voice:",repr(ex)[:200]); return new  # the picture is worth keeping; the page says that the voice is missing
    finally: wav and film.discard(wav.name)

def tie(eid, other, stage):
    """Somebody who is in the library already is this person at this age."""
    with library.lock:
        e,x=library.get(eid),library.get(other)
        if stage not in library.AGES or eid==other: raise ValueError("unknown choice")
        if not e["kind"]==x["kind"]=="person": raise ValueError("Only a person has other ages.")
        if library.grown(e) or library.grown(x) or library.ages(other): raise ValueError("One of them belongs to somebody else already.")
        if any(a["young"]["as"]==stage for a in library.ages(eid)): raise ValueError("There is an entry for this age already.")
        return library.put(other,young={"of":eid,"as":stage,"pic":"","drawn":""})
