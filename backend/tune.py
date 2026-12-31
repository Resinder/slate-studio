"""Slate Studio — what a music model is told: one English description with one clear idea, its tempo, key and time, and the course of the piece.
The writer makes it from the user's words or from the moods of a film; without a writer the words are sorted out here. No model is named: pipeline.g_music puts it into the graph.
What the user set always counts. Conflicting words give poor music, so moods that do not go together become an order in time."""
import re, zlib
import bars, planner

# How music of a mood is made: the words for it, tempo, keys, and instruments that go together. The first whose words come first in a text names its mood.
MOODS = {
    "tense":(r"tens(?:e|ion)|suspens\w*|dark\w*|ominous|horror|thriller|noir|myster\w*|threat\w*|eerie|danger\w*|sinister|uneasy",88,"minor","low strings, a soft pulse and deep synth bass"),
    "sad":(r"sad\w*|melanchol\w*|lonely|loneliness|grie[fv]\w*|mourn\w*|sorrow\w*|nostalg\w*|bittersweet|wistful",68,"minor","felt piano, cello and soft strings"),
    "calm":(r"calm\w*|gentle|tender\w*|dream\w*|ambient|peace\w*|quiet\w*|lullaby|serene|soothing|relax\w*|meditat\w*",74,"major","felt piano, warm pads and soft strings"),
    "hopeful":(r"hope\w*|uplift\w*|warm\w*|inspir\w*|optimis\w*|wonder\w*|roman\w*|lov(?:e|ing)|bright\w*",94,"major","piano, strings and acoustic guitar"),
    "happy":(r"happy|happiness|cheer\w*|playful|fun|funny|joy\w*|upbeat|quirky|whimsical|sunny",116,"major","ukulele, hand claps, piano and light percussion"),
    "epic":(r"epic|heroic|triumph\w*|majestic|grand|powerful|battle|storm\w*|anthemic",104,"minor","strings, brass and big drums"),
    "driving":(r"energetic|driving|action|chase|urgent|intense|aggressive|euphoric|fast\w*",128,"minor","driving percussion, synth bass and short strings")}
NEAR = {frozenset(x.split()) for x in ("calm hopeful","calm sad","hopeful happy","tense driving","epic driving")}  # these go together in one piece
STYLES = {"ambient":70,"lo-?fi":80,"hip[- ]?hop":90,"trap":140,"synth-?wave":100,"techno":130,"house":124,"dance":124,"edm":128,"punk":160,"metal":140,"rock":118,"funk":108,"disco":118,"reggae":80,"jazz":110,"swing":130,"blues":84,"waltz":100,"bossa nova":120,"folk":96,"pop":108,"r&b":84,"soul":84,"country":104,"classical":88,"orchestral":88,"cinematic":88,"film score":88,"trailer":104,"chiptune":130,"ballad":72}  # and their usual tempo
PLAYS = r"piano|guitars?|ukulele|strings?|violins?|cellos?|double bass|bass|drums?|percussion|hand claps|brass|trumpets?|horns?|saxophones?|flutes?|clarinets?|harp|organ|accordion|synths?|pads?|bells?|celesta|marimba|harmonica|banjo|oud|ney|bağlama|baglama|saz|kanun|qanun|darbuka|kemençe|kemenche|zurna|davul|daf|orchestra|quartet|trio|choir|808"
SINGS = re.compile(r"\b(?:vocals?|voices?|sing(?:s|er|ers|ing)?|sung|choir|chorus|verse|rap(?:per)?|lyrics?)\b",re.I)
STYLE = re.compile(r"\b(?:"+"|".join(STYLES)+r")\b",re.I); PLAY = re.compile(rf"\b(?:{PLAYS})\b",re.I)
# The beginnings of words that people use for music, for when nobody is there to translate.
TURKISH = {"huzurlu":"peaceful","sakin":"calm","dingin":"serene","yumuşak":"soft","hüzünlü":"melancholic","üzgün":"sad","üzücü":"sad","acıklı":"sad","melankoli":"melancholic","nostalji":"nostalgic","yalnız":"lonely","umut":"hopeful","neşeli":"cheerful","mutlu":"happy","eğlenceli":"playful","coşkulu":"uplifting","ilham":"inspiring","romantik":"romantic","sıcak":"warm","rüya":"dreamy",
    "gergin":"tense","gerilim":"tense","karanlık":"dark","gizemli":"mysterious","korku":"horror","tehdit":"threatening","destansı":"epic","epik":"epic","görkemli":"majestic","kahraman":"heroic","güçlü":"powerful","enerjik":"energetic","hareketli":"energetic","tempolu":"driving","aksiyon":"action","hızlı":"fast","yavaş":"slow","ağır":"slow","dramatik":"dramatic","duygusal":"emotional",
    "piyano":"piano","gitar":"guitar","akustik":"acoustic","elektronik":"electronic","elektro":"electric","keman":"violin","çello":"cello","viyolonsel":"cello","yaylı":"strings","davul":"drums","bateri":"drums","vurmalı":"percussion","trompet":"trumpet","saksafon":"saxophone","flüt":"flute","ud":"oud","ney":"ney","bağlama":"bağlama","saz":"bağlama","kanun":"qanun","darbuka":"darbuka","bas":"bass","orkestra":"orchestral","senfoni":"symphonic","caz":"jazz","rock":"rock","pop":"pop","türk":"Turkish","halk":"folk","türkü":"Turkish folk","anadolu":"Anatolian","klasik":"classical","film":"film score","sinema":"cinematic","ninni":"lullaby","dans":"dance","vals":"waltz"}
# Instruments that the user does not want: "no drums", "without drums or bass", "davulsuz", "davul ve gitar olmasın".
_IN = rf"(?:(?:any|an?|the|big|loud|heavy|hard|soft|live|real|electric|acoustic|distorted|deep)\s+)*(?:{PLAYS})\b(?!\s+solo)"
_TR = "(?:"+"|".join([k+(r"\w{0,5}" if len(k)>3 else "") for k,v in TURKISH.items() if re.fullmatch(PLAYS,v)]+[PLAYS])+")"
NOT = re.compile("|".join((
    rf"(?:\b(?:but|and|with)\s+)?\b(?:without|no|not|never|avoid|skip|minus|except|(?:do\s+not|don['’]?t)\s+(?:want|use|add|like|need))\s+{_IN}(?:(?:\s*,\s*{_IN})*\s*,?\s*\bn?or\s+{_IN})?(?:\s+(?:kit|beat|sound|track|machine)s?\b)?",
    rf"\b(?:{PLAYS})(?:less|[- ]free)\b",
    rf"\b(?:{'|'.join(k for k,v in TURKISH.items() if re.fullmatch(PLAYS,v))}|{PLAYS})s[ıiuü]z\b",
    rf"\bne\s+{_TR}(?:\s+ne\s+(?:de\s+)?{_TR})+\b(?:\s+ols?un\b)?",
    rf"(?:\bhiç\s+)?\b{_TR}(?:\s+(?:ve|veya|ya\s+da)\s+{_TR})*\s+(?:(?:sesi|hiç|da|de)\s+)*(?:olmas[ıi]n|olmadan|yok|istemiyorum|istemem|kullanma\w*|hari[cç]|de[gğ]il)\b")),re.I)
KEY = re.compile(r"(?:\b(?:in|the key of)\s+)*\b(C#|C|Db|D#|D|Eb|E|F#|F|Gb|G#|G|Ab|A#|A|Bb|B)[ -]?([Mm]ajor|[Mm]inor)\b"); BPM = re.compile(r"(?:\b(?:at|around|about)\s+)*\b(\d{2,3})\s?bpm\b",re.I)

def tidy(text): return re.sub(r"\s+([,.;])",r"\1",re.sub(r"([,;])(?:\s*[,;.])+",r"\1"," ".join(text.split()))).strip(" ,;")
def named(text):
    """(the words without tempo and key, the tempo they name or 0, the key or ""): a model has fields of its own for these."""
    t,k=BPM.search(text),KEY.search(text); return tidy(KEY.sub(" ",BPM.sub(" ",text))),max(40,min(220,int(t[1]))) if t else 0,f"{k[1]} {k[2].lower()}" if k else ""
def mood(text):
    """The mood that a text names first, or ""."""
    return min(((m.start(),k) for k,(rx,*_) in MOODS.items() if (m:=re.search(rf"\b(?:{rx})\b",text,re.I))),default=(0,""))[1]
def tempo(text):
    """Beats per minute for a description that may not name them."""
    if got:=named(text)[1]: return got
    style=next((v for k,v in STYLES.items() if re.search(rf"\b{k}\b",text,re.I)),0); has=mood(text); pace=style if style and (not has or style not in (88,96)) else MOODS[has][1] if has else 98
    if re.search(r"\b(?:slow\w*|lullaby)\b",text,re.I): return min(pace,72)
    return max(pace,126) if re.search(r"\b(?:fast\w*|upbeat|driving|energetic)\b",text,re.I) else pace+zlib.crc32(text.encode())%5-2  # not every calm piece has the same beat
def key(text):
    """A key that suits the mood. The same words always get the same one."""
    if got:=named(text)[2]: return got
    minor=MOODS[has][2]=="minor" if (has:=mood(text)) else False
    return f"{('ADEB' if minor else 'CGDF')[zlib.crc32(text.encode())%4]} {'minor' if minor else 'major'}"

def wanted(text):
    """(the words without the instruments that the user refuses, those instruments in English)."""
    no=set()
    for m in NOT.finditer(text):
        for w in re.findall(r"\w+",m[0].lower()):
            stem=max((k for k,v in TURKISH.items() if PLAY.fullmatch(v) and w.startswith(k) and (len(k)>3 or re.fullmatch("(?:s[ıiuü]z)?",w[len(k):]))),key=len,default="")
            if e:=TURKISH.get(stem) or (x[0] if (x:=re.match(PLAYS,w)) else ""): no.add(e.rstrip("s"))
    if "drum" in no: no|={"percussion","hand clap"}
    return tidy(NOT.sub(" ",text)),no
def foreign(text): return not re.search(r"\b(?:and|with|the|of|for)\b",text,re.I) and (not text.isascii() or not (mood(text) or STYLE.search(text) or PLAY.search(text)) or any(w in TURKISH and w!="film" and w not in TURKISH.values() for w in re.findall(r"\w+",text.lower())))
def by_table(text):
    """Turkish words for music in English. What the table does not know goes when it knows anything at all, for a model makes nothing of it."""
    if not foreign(text): return text
    out=[]
    for part in re.split(r"[,;.\n]",text.replace("İ","i").replace("I","ı").lower() if re.search("[ığşİĞŞ]",text) else text.lower()):
        got=[]
        for w in re.findall(r"\w+",part):
            stem=max((k for k in TURKISH if w==k or len(k)>3 and w.startswith(k)),key=len,default=None); e=TURKISH[stem] if stem else w if mood(w) or STYLE.fullmatch(w) or PLAY.fullmatch(w) or re.fullmatch(r"\d+|bpm",w) else ""
            if w=="ve" and got: e="and"
            if e and e not in got: got.append(e)
        if got: out.append(" ".join(got).removesuffix(" and"))
    return ", ".join(out) or text

def clash(a, b): return bool(a and b) and a!=b and frozenset((a,b)) not in NEAR
def stages(parts):
    """[(words, seconds)] in order -> at most three [(words, mood, seconds)], neighbours that go together as one: the beginning, the longest between, and the end."""
    out=[]
    for words,sec in parts:
        m=mood(words)
        if out and not clash(m,out[-1][1]) and out[-1][1]: a=out[-1]; out[-1]=(a[0],a[1],a[2]+sec)
        else: out.append((words,m,sec))
    if len(out)>3: out=[out[0],max(out[1:-1],key=lambda x:x[2]),out[-1]]
    return out if len(out)<2 or out[0][1] else [(out[1][0],out[1][1],out[0][2]+out[1][2]),*out[2:]]
def course(steps, seconds, ends):
    """The sections of a piece without words, as the tags that music models read. A film's music has no end of its own: it is faded out with the picture."""
    if seconds<20: return ["Instrumental"]
    feel=[m for _,m,_ in steps if m]; a,b,c=(feel+["","",""])[:3] if len(feel)>2 else (feel[0],"",feel[1]) if len(feel)==2 else ((feel or [""])[0],"","")
    tag=lambda name,m: f"{name} - {m}" if m else name
    return ["Instrumental",tag("Intro",a),tag("Main Theme",b or a),*(["Build"] if seconds>=45 else []),*([tag("Climax" if c in ("","epic","driving","hopeful","happy","tense") else "Final Theme",c)] if c or seconds>=60 else []),*(["Outro"] if ends else [])]
FILM = re.compile(r"\b(?:cinematic|film score|orchestral|classical)\b",re.I)  # styles that leave open what plays
def by_rule(words, parts, seconds, spoken, sung, ends, no=()):
    """The description without a writer. no: instruments that must not play."""
    tags=[x.strip() for x in words.split(",") if x.strip()]
    if any(clash(mood(a),mood(b)) for a in tags for b in tags) and all(len(x.split())<5 for x in tags):  # clashing tags: one after the other, and what names no mood holds for all
        parts=[(x,seconds/len(tags)) for x in tags if mood(x)]; words=", ".join(x for x in tags if not mood(x))
    elif words: parts=[]
    steps=stages(parts); main=max(steps,key=lambda x:x[2],default=("","",0)); alone=steps[0][0] if len(steps)==1 else ""
    base=[x for x in (alone,words) if x]; known=", ".join(base)
    if not STYLE.search(known) and not (words and PLAY.search(known)): base.append("cinematic film score")
    if not PLAY.search(known) and not STYLE.search(FILM.sub("",known)): base+=[", ".join(play[:-1])+" and "*(len(play)>1)+play[-1]] if (play:=[x for x in re.split(", | and ",MOODS[main[1] or mood(words) or "hopeful"][3]) if not any(n in x for n in no)]) else []
    if sung and not SINGS.search(known): base.append("expressive lead vocal")
    base=[", ".join(base)]; a_=lambda x: x if PLAY.search(x) or STYLE.search(x) else f"{'an' if x[:1].lower() in 'aeiou' else 'a'} {x} mood"
    if len(steps)>1: base.append("It begins with "+", then turns to ".join(a_(x) for x,*_ in steps[:-1])+f", and ends with {a_(steps[-1][0])}. One theme carries through")
    base.append("Sparse, understated arrangement that leaves room in the middle" if spoken else "Polished studio production")
    return {"caption":". ".join(x[:1].upper()+x[1:] for x in base)+".","tempo":0,"key":"","beat":"","sections":course(steps or [("",mood(words),seconds)],seconds,ends),"for":f"{words} {main[0]}".strip()}

def checked(got, words):
    """The writer's answer, as far as it holds: without tempo and key in the description, with every instrument the user named, and with sections that a model does not sing. None when it is no use."""
    if not isinstance(got,dict): return None
    text=named(" ".join(str(got.get("caption") or "").split()))[0]
    if len(text)>700: text=text[:700].rsplit(". ",1)[0]
    if len(text)<20: return None
    if lost:=[x for x in dict.fromkeys(m.lower() for m in PLAY.findall(words)) if x.rstrip("s") not in text.lower()]: text=text.rstrip(".")+", with "+", ".join(lost)
    try: bpm=int(float(got.get("tempo") or 0))
    except (TypeError,ValueError,OverflowError): bpm=0
    beat=str(got.get("beat") or "")[:1]; tags=[t for x in (got["sections"] if isinstance(got.get("sections"),list) else [])[:8] if (t:=" ".join(str(x).strip(" []").split())) and re.fullmatch(r"[A-Za-z][\w ,/-]{2,44}",t) and not SINGS.search(t)]
    return {"caption":text.rstrip(".")+".","tempo":bpm if 40<=bpm<=220 else 0,"key":named(str(got.get("key") or "").strip().replace("maj ","major").replace("min ","minor"))[2],"beat":beat if beat in ("2","3","4","6") else "","sections":tags}

def brief(words="", parts=(), story="", seconds=30, spoken=False, ends=False, fixed="", ask=None, whole=0, **said):
    """What the composer is told: {caption, tempo, key, beat, course, by: "user", "writer" or "rule"}. words: what the user wishes; without them parts, a film's moods as [(words, seconds)], or its story.
    spoken: somebody talks over it. ends: a piece of its own. fixed: a description that the user wrote, used as it is. whole: seconds that whole bars should fill, by a tempo next to the one chosen here; one that the user set stays. said: tempo, key, beat and lyrics as the user set them, which count before all else."""
    words=tidy(words); parts=[(tidy(w),s) for w,s in parts if w.strip()]; sung=bool(said.get("lyrics","").strip()); set_={k:v for k,v in said.items() if k in ("tempo","key","beat") and v}
    _,bpm,tone=named(words); set_={**({"tempo":bpm} if bpm else {}),**({"key":tone} if tone else {}),**set_}; plain=named(words)[0]
    if m:=re.search(r"\b([2346])/[48]\b|\b(?:waltz|vals)\b",words,re.I): set_={"beat":m[1] or "3",**set_}
    if fixed.strip(): got={"caption":" ".join(fixed.split()),"tempo":0,"key":"","beat":"","sections":course([("",mood(fixed),seconds)],seconds,ends),"for":fixed}; by="user"
    else:
        kept,no=wanted(plain); english=by_table(kept) if kept else ""; got=checked((ask or planner.music)(plain,[] if plain else parts,"" if plain or parts else story,seconds,spoken,said.get("lyrics","").strip(),ends,set_),english); by="writer" if got else "rule"
        if not got: got=by_rule(english or ("" if parts else by_table(story) if mood(by_table(story)) and len(story)<80 else ""),[(by_table(k),s) for w,s in parts if (k:=wanted(w)[0])],seconds,spoken,sung,ends,no.union(*(wanted(w)[1] for w,_ in parts)))
    feel=got.pop("for",got["caption"]); sections=got.pop("sections") or course([("",mood(feel),seconds)],seconds,ends)
    if sections[0].lower()!="instrumental": sections=["Instrumental",*sections]
    if not ends: sections=[x for x in sections if not re.match("outro|fade|end",x,re.I)]
    beat=str(set_.get("beat") or got["beat"] or "4"); own=int(got["tempo"] or tempo(feel))
    return {"caption":got["caption"],"tempo":int(set_.get("tempo") or (bars.fitted(own,beat,whole) if whole else own)),"key":set_.get("key") or got["key"] or key(feel),"beat":beat,"course":"" if sung else "\n\n".join(f"[{x}]" for x in sections),"by":by}
