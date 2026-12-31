"""Text and logo on the film: captions, the opening title and the end card. The text is one ASS script that ffmpeg (libass) draws
in the last pass, after enlarging, so that letters are sharp in every size. film.py says what is spoken when."""
import re, tempfile, uuid
from pathlib import Path
import cv2
import numpy as np
import finish as finishing, pipeline as P, typefaces
from config import rid

# size, outline, shadow: parts of the short side of the picture. wide: a letter beside the size. words: that many at a time, else as many as fit in two lines
CAPTIONS = {
    "Clean": {"font":"Barlow SemiBold","size":.085,"wide":.41,"outline":.002,"shadow":.005,"about":"White with a soft shadow. Fits everything."},
    "Box": {"font":"Barlow SemiBold","size":.078,"wide":.41,"box":.016,"about":"On a dark plate. Readable on any picture."},
    "Cinema": {"font":"Instrument Serif","size":.1,"wide":.34,"italic":True,"outline":.0015,"shadow":.005,"colour":"#fff4d6","about":"Slim italics, like a subtitled film."},
    "Pop": {"font":"Archivo Black","size":.125,"wide":.56,"outline":.012,"shadow":.004,"words":3,"upper":True,"about":"A few big words at a time. The spoken one lights up."},
    "Sing-along": {"font":"Archivo Black","size":.08,"wide":.52,"outline":.007,"shadow":.004,"sweep":True,"about":"Colour runs through the line with the voice."},
}
PLACES = ("bottom","middle","top"); CORNERS = ("","top left","top right","bottom left","bottom right")
DEFAULTS = {"captions":"","captions_font":"","captions_at":"bottom","captions_size":100,"captions_lang":"","accent":"#ffcb3d","title_text":"","lettering":"Elegant","textfont":"",
    "logo_at":"","logo_size":16,"card":False,"card_sec":3,"card_text":"","card_color":"#101012","card_qr":"","ai_label":""}
TEXTS = {"small":.05,"medium":.085,"large":.15}  # words on one scene: their size, as a part of the short side
LABEL = {"en":"Made with AI","tr":"Yapay zekâ ile yapıldı","es":"Hecho con IA","de":"Mit KI erstellt","fr":"Créé avec l’IA","it":"Creato con l’IA","pt":"Feito com IA","ru":"Создано с помощью ИИ","ja":"AIで作成","zh":"由AI生成","ar":"صُنع بالذكاء الاصطناعي","hi":"एआई से बनाया गया"}
LABELS = ("","corner","ends"); LABEL_SEC = 4  # seconds at each end
TITLE = (0.4,3.6)  # seconds: from, to

def bound(st):
    """Bring a film's settings within bounds; ValueError for a choice that does not exist."""
    if st["captions"] not in ("",*CAPTIONS) or st["captions_at"] not in PLACES or st["logo_at"] not in CORNERS or not typefaces.named(st["lettering"]) or st["captions_font"] and not typefaces.named(st["captions_font"]) or st["textfont"] and not typefaces.named(st["textfont"]) or st["ai_label"] not in LABELS: raise ValueError("unknown choice")
    if not all(re.fullmatch("#[0-9a-fA-F]{6}",st[k]) for k in ("accent","card_color")): raise ValueError("a colour is #rrggbb")
    for k,lo,hi in (("captions_size",60,160),("logo_size",5,50),("card_sec",1,10)): st[k]=max(lo,min(hi,st[k]))
    for k in ("title_text","card_text"): st[k]=st[k][:300]
    import poster  # here and below: poster.py draws with logo.py, which takes from this file
    st["card_qr"]=st["card_qr"][:poster.QR].strip(); st["card_qr"] and poster.cells(st["card_qr"])
def card_sec(st): return st["card_sec"] if st["card"] else 0
def key(st, logo, written=()):
    """Everything that is to be seen, or None: then the film needs none of this."""
    k={}
    if st["captions"]: k|={x:st[x] for x in ("captions","captions_at","captions_size","captions_lang","accent")}|({"captions_font":st["captions_font"]} if st["captions_font"] else {})
    if st["title_text"].strip(): k|={x:st[x] for x in ("title_text","lettering")}
    if st["card"]: k|={x:st[x] for x in ("card_sec","card_text","card_color","lettering")}|({"card_qr":st["card_qr"]} if st.get("card_qr") else {})|{"logo":logo}
    if st["textfont"] and "lettering" in k: k["textfont"]=st["textfont"]
    if logo and st["logo_at"]: k|={x:st[x] for x in ("logo_at","logo_size")}|{"logo":logo}
    if any(w[0] for w in written): k|={"words":written,"lettering":st["lettering"]}
    if st["ai_label"]: k|={"ai_label":st["ai_label"],"lang":st["lang"]}
    if gone:=[x for x in ("lettering","textfont","captions_font") if typefaces.missing(k.get(x))]: k["gone"]=gone  # drawn with another font: when it is back, the film is to be made again
    return k or None

# ---------------- words in time ----------------
NO_SPACES = "[฀-๿぀-ヿ一-鿿]"  # Thai, Japanese, Chinese
def words(text):
    """The words of a text, each with the space after it. Where a script writes no spaces, every character is one."""
    out=[]
    for part in text.split():
        p=re.findall(r".[ะ-ฺ็-๎\W]*",part) if re.search(NO_SPACES,part) else [part]
        out+=p[:-1]+[p[-1]+" "]
    return out
def timed(text, start, sec, letters, most=0, times=None):
    """A spoken text as cues, each a list of (word, from, to). letters, most: how much fits in a cue, in letters and words.
    times: [(from, to)] of each word, from captions.py; without them a word takes as long as it is written, with pauses at the punctuation."""
    ws=words(text)
    if not ws: return []
    long=[len(w)+(6 if re.search(r"[.!?…。！？]\W*$",w) else 3 if re.search(r"[,;:–—、，]\W*$",w) else 0) for w in ws]; long[-1]=len(ws[-1])
    at=start; timing=[]
    for w,l in zip(ws,long): d=sec*l/sum(long); timing.append((w,at,at+d)); at+=d
    if times and len(times)==len(ws): timing=[(w,a,b) for w,(a,b) in zip(ws,times)]
    parts=[[]]  # sentences; short ones stay together
    for t in timing:
        if parts[-1] and re.search(r"[.!?…。！？]\W*$",parts[-1][-1][0]) and sum(len(x[0]) for x in parts[-1])+len(t[0])>letters/2: parts.append([])
        parts[-1].append(t)
    cues=[]
    for p in parts:  # cut into pieces of about the same length
        total=sum(len(t[0]) for t in p); n=max(-(-total//letters), -(-len(p)//most) if most else 1); done=0; pieces=[[] for _ in range(n)]
        for i,t in enumerate(p): pieces[int(i*n/len(p)) if most else min(n-1,int((done+len(t[0])/2)*n/total))].append(t); done+=len(t[0])
        cues+=[x for x in pieces if x]
    return cues
HOLD = .3  # seconds that words stay after they are spoken, when no others come
def srt(said):
    """said: [(start, seconds, text) and perhaps the times of its words] of the film, as a subtitle file."""
    def clock(t): ms=round(t*1000); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    cues=[c for at,sec,text,*times in said for c in timed(text,at,sec,80,0,*times)]
    ends=[min(c[-1][2]+HOLD,max(c[-1][2],nxt[0][1])) for c,nxt in zip(cues,cues[1:])]+[c[-1][2]+HOLD for c in cues[-1:]]
    return "\n".join(f"{n}\n{clock(c[0][1])} --> {clock(end)}\n{''.join(w for w,_,_ in c).strip()}\n" for n,(c,end) in enumerate(zip(cues,ends),1))

# ---------------- the script ----------------
def plain(text): return text.translate({123:"(",125:")",92:"/"})  # { } \ are commands in ASS
def capitals(text, lang): return (text.replace("i","İ") if lang in ("tr","az") else text).upper()
def colour(c, alpha=0): return f"&H{alpha:02X}{c[5:7]}{c[3:5]}{c[1:3]}".upper()
def dark(c): return sum(k*int(c[i:i+2],16) for k,i in ((.299,1),(.587,3),(.114,5)))<140
SAFE = {"top":.155,"bottom":.225,"side":.115}  # parts of an upright picture, a little more than any of the apps covers: ZONES in frontend/captions.js
def room(w, h, at):
    """(the part of the width that stays free on each side of a caption, the part of the height under or over it). In an upright film the apps have their buttons there."""
    return (SAFE["side"],SAFE.get(at,0)) if h>1.6*w else (.07,.2 if h>w and at=="bottom" else .1 if h>w else .07)
def sweep(q):
    """A cue in which the colour runs through each word while it is said, and waits in the rests."""
    out=""; now=q[0][1]
    for x,a,b in q: out+=(rf"{{\k{wait}}}" if (wait:=round((a-now)*100))>0 else "")+rf"{{\kf{round((b-a)*100)}}}{x}"; now=max(now,b)
    return out.strip()
def card_code(w, h, st):
    """Where the QR code of the end card stands -> (its side, its top), or None. It is at the bottom, above what the apps cover, and the rest of the card moves up."""
    if not (st["card"] and st.get("card_qr")): return None
    import poster
    side=poster.code_side(st["card_qr"],4,.22*min(w,h)); return side,round(h*(1-(SAFE["bottom"] if h>1.6*w else .06)))-side
def script(w, h, dur, st, lang, said, logo=False, words=()):
    """The ASS script for a film of dur seconds, end card included. words: [(start, seconds, text, place, size)] of single scenes."""
    u=min(w,h); end=dur-card_sec(st); font,scale,_=typefaces.face(st["lettering"]); font2,scale2,_=typefaces.face(st["textfont"] or st["lettering"]); styles=[]; events=[]
    def clock(t): cs=max(0,round(t*100)); return f"{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}"
    def style(name, font, size, main, *, second="#ffffff", outline=0, shadow=0, italic=False, box=0, align=5, margin=0, side=.07):
        styles.append(f"Style: {name},{font},{size*u:.1f},{colour(main)},{colour(second)},&H30000000,{'&H48000000' if box else '&H60000000'},0,{-int(italic)},0,0,100,100,0,0,{4 if box else 1},{outline*u:.1f},{(box or shadow)*u:.1f},{align},{w*side:.0f},{w*side:.0f},{margin:.0f},1")
    def event(name, a, b, text, layer=0): events.append(f"Dialogue: {layer},{clock(a)},{clock(b)},{name},,0,0,0,,{text}")
    def lines(text, big, small):  # the first line large, the others small, and in the font for text when there is one
        first,*more=[plain(x.strip()) for x in text.strip().splitlines()] or [""]
        return rf"{{\fs{big*u*scale:.1f}}}{first}"+"".join(rf"\N{{{rf'\fn{font2}' if st['textfont'] else ''}\fs{small*u*scale2:.1f}}}{x}" for x in more)
    if st["captions"] and said:
        c=CAPTIONS[st["captions"]]; size=c["size"]*st["captions_size"]/100; most=c.get("words",0); accent=colour(st["accent"]); side,low=room(w,h,st["captions_at"])
        family,wide,slant=c["font"],c["wide"],c.get("italic",False)
        if st["captions_font"]:  # capitals as high as in the font of the style, and as many letters in a line as fit now
            (big,broad),(usual,narrow)=typefaces.size(st["captions_font"]),typefaces.size(next(k for k,x in typefaces.LETTERING.items() if x[0]==family)); family=typefaces.face(st["captions_font"])[0]; wide*=broad/narrow*usual/big; size*=big/usual; slant=False
        letters=max(8,min(80,int((1 if most else 2)*(1-2*side)*w/(wide*size*u))))
        style("Caption",family,size,c.get("colour","#ffffff") if not c.get("sweep") else st["accent"],outline=c.get("outline",0),shadow=c.get("shadow",0),italic=slant,
              box=c.get("box",0),align={"bottom":2,"middle":5,"top":8}[st["captions_at"]],margin=h*low,side=side)
        cues=[q for at,sec,text,*times in said for q in timed(plain(capitals(text,lang) if c.get("upper") else text),at,sec,letters,most,*times)]
        for n,q in enumerate(cues):
            stop=min(q[-1][2]+HOLD, end, cues[n+1][0][1] if n+1<len(cues) else end); joined="".join(x for x,_,_ in q).strip()
            if re.search("[֐-ࣿ]",joined): event("Caption",q[0][1],stop,joined)  # right to left: colours inside a line would break it up
            elif c.get("sweep"): event("Caption",q[0][1],stop,sweep(q))
            elif most:
                for i,(_,a,_) in enumerate(q):
                    grow=r"{\fscx86\fscy86\t(0,90,\fscx100\fscy100)}" if not i else ""
                    event("Caption",a,q[i+1][1] if i+1<len(q) else stop,grow+"".join(rf"{{\c{accent}&}}{x.strip()}{{\r}} " if k==i else x for k,(x,_,_) in enumerate(q)).strip())
            else: event("Caption",q[0][1],stop,joined)
    if words: style("Words",font,.085,"#ffffff",shadow=.004,outline=.0025,margin=h*.08)
    for at,sec,text,place,size in words:
        if place=="roll":  # end credits: from under the picture to over it while the scene lasts. How high they are is a guess where a line is too long and goes on in the next
            big=TEXTS[size]*u*scale; many=sum(max(1,-(-len(x)*big*.5//(w*.86))) for x in text.splitlines()); event("Words",at,min(at+sec,end),rf"{{\an8\move({w/2:.0f},{h},{w/2:.0f},{-many*big:.0f})\fs{big:.1f}}}"+r"\N".join(plain(x.strip()) for x in text.splitlines())); continue
        # on the layer of the captions: libass moves one of them when they would meet
        put={"bottom":2,"middle":5,"top":8}[place]
        event("Words",at,min(at+sec,end),rf"{{\an{put}\fs{TEXTS[size]*u*scale:.1f}\fad(300,300)}}"+r"\N".join(plain(x.strip()) for x in text.splitlines()))
    if st["title_text"].strip():
        style("Title",font,.16,"#ffffff",shadow=.004,outline=.0015); at=st.get("title_from",0); event("Title",at+TITLE[0],min(at+TITLE[1],end),r"{\fad(600,500)}"+lines(st["title_text"],.17,.075),2)
    if st["card"]:
        ink="#ffffff" if dark(st["card_color"]) else "#111111"; style("Card",font,.14,ink)
        code=card_code(w,h,st); free=code[1]/h if code else 1; small_=min(1,free/.75)  # the words make room when the code is large
        event("Card",end,dur+1,rf"{{\an7\pos(0,0)\fad(350,0)\c{colour(st['card_color'])}&\p1}}m 0 0 l {w} 0 {w} {h} 0 {h}",5)
        if st["card_text"].strip(): event("Card",end+.25,dur+1,r"{\fad(450,0)"+(rf"\an8\pos({w/2:.0f},{h*(.56 if not code else .58*free):.0f})" if logo else rf"\an5\pos({w/2:.0f},{h*free/2:.0f})" if code else "")+"}"+lines(st["card_text"],.13*small_,.065*small_),6)
    if st["ai_label"]:  # in the corner where people look for it, or the other one when the logo is there; over the end card too
        left=logo and st["logo_at"]=="top right"; style("Label","Barlow SemiBold",.036,"#ffffff",box=.009,align=7 if left else 9,margin=h*(SAFE["top"] if h>1.6*w else .05),side=.05)
        for a,b in [(0,dur+1)] if st["ai_label"]=="corner" or dur<=2*LABEL_SEC else [(0,LABEL_SEC),(max(LABEL_SEC,min(end,dur-LABEL_SEC)),dur+1)]: event("Label",a,b,LABEL.get(st["lang"],LABEL["en"]),7)
    return "\n".join(["[Script Info]","ScriptType: v4.00+",f"PlayResX: {w}",f"PlayResY: {h}","WrapStyle: 0","ScaledBorderAndShadow: yes","","[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        *styles,"","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",*events,""])

# ---------------- drawing ----------------
def quoted(path): return re.sub(r"([\\'\[\],;])",r"\\\1",re.sub(r"([\\':])",r"\\\1",Path(path).as_posix()))  # for a filter inside a filter graph
def draw(source, out, before, encode, w, h, dur, st, lang, said, logo, fps=25, fade=False, words=()):
    """source: ffmpeg's input arguments. before: filters that bring it to w x h. logo: a picture file, or None."""
    st={**st,"lettering":typefaces.here(st["lettering"]),**{k:st[k] and typefaces.here(st[k]) for k in ("captions_font","textfont")}}
    f=Path(out).with_name(f"{Path(out).stem}_{uuid.uuid4().hex[:6]}.ass"); f.write_text(script(w,h,dur,st,lang,said,bool(logo),words),encoding="utf-8")
    u=min(w,h); end=dur-card_sec(st); gap=round(u*.05); parts=[]; now="[t]"  # [t]: the picture with the words
    if logo and st["logo_at"]:
        side=round(u*st["logo_size"]/100/2)*2; y,x=st["logo_at"].split(); low=round(h*.08) if h>w else gap
        parts.append(f"[1:v]scale={side*2}:{side}:force_original_aspect_ratio=decrease,format=rgba[l];{now}[l]overlay=x={gap if x=='left' else f'W-w-{gap}'}:y={low if y=='top' else f'H-h-{low}'}:enable='lt(t,{end:.3f})'[a]"); now="[a]"
    code=card_code(w,h,st)
    if logo and st["card"]:
        mid,tall=(.36,.26) if st["card_text"].strip() else (.5,.4)
        if code: free=code[1]/h; mid,tall=((.3,.4) if st["card_text"].strip() else (.5,.7)); mid,tall=mid*free,tall*free
        parts.append(f"[1:v]scale={round(w*.5)}:{round(h*tall)}:force_original_aspect_ratio=decrease,format=rgba,loop=loop=-1:size=1,setpts=N/{fps}/TB,fade=t=in:st={end+.15:.3f}:d=0.45:alpha=1[c];{now}[c]overlay=x=(W-w)/2:y=H*{mid}-h/2:shortest=1:enable='gte(t,{end:.3f})'[b]"); now="[b]"
    png=None
    if code:
        import poster
        png=f.with_suffix(".qr.png"); png.write_bytes(cv2.imencode(".png",poster.code_picture(st["card_qr"],code[0]))[1].tobytes()); n=2 if logo else 1
        parts.append(f"[{n}:v]format=rgba,loop=loop=-1:size=1,setpts=N/{fps}/TB,fade=t=in:st={end+.15:.3f}:d=0.45:alpha=1[q];{now}[q]overlay=x=(W-w)/2:y={code[1]}:shortest=1:enable='gte(t,{end:.3f})'[r]"); now="[r]"
    if fade and st["card"]: parts.append(f"{now}fade=t=out:st={max(0,dur-1):.3f}:d=1[z]"); now="[z]"
    try:
        with typefaces.ready([st["lettering"],st["textfont"],st["captions_font"]]) as fonts: P.ff(*source,*(["-i",logo] if logo else []),*(["-i",png] if png else []),"-filter_complex",";".join([f"[0:v]{before},ass=filename={quoted(f)}:fontsdir={quoted(fonts)}[t]",*parts]),"-map",now,*encode,out)
    finally: rid(f); png and rid(png)
    return out

def finish(video, out, short, st, lang, said, logo, fps, fade, words=()):
    """The last pass: enlarge the film until its short side has that many lines (0: leave it), then draw on it. Its last card_sec(st) seconds become the end card."""
    w,h=P.ff_size(video); up=short/min(w,h) if short else 1; w,h=(round(x*up/2)*2 for x in (w,h))
    return draw(["-i",video],out,f"scale={w}:{h}:flags=lanczos,setsar=1",["-map","0:a?","-c:a","copy",*finishing.encode(was=17)],w,h,P.ff_dur(video),st,lang,said,logo,fps,fade,words)

def letters(w, h, at, dur, st, lang, said, logo, words=()):
    """Only what finish() draws at this second, on nothing: a PNG that lies over any picture. Drawn once on black and once on white: what differs between them is seen through."""
    with tempfile.TemporaryDirectory(prefix="slate_",ignore_cleanup_errors=True) as tmp:
        on=[cv2.imread(str(draw(["-f","lavfi","-i",f"color=c={c}:s={w}x{h}"],Path(tmp)/f"{c}.png",f"format=gbrp,setpts=PTS+{at}/TB",["-frames:v","1"],w,h,dur,st,lang,said,logo,words=words))).astype(np.float32) for c in ("black","white")]
    alpha=np.clip(255-(on[1]-on[0]).mean(2,keepdims=True),0,255); return cv2.imencode(".png",np.dstack([np.clip(on[0]*255/np.maximum(alpha,1),0,255),alpha]).round().astype(np.uint8))[1].tobytes()

SAMPLE = "This is how your words look on the film."
def sample(part, picture, out, w, h, st, lang, text, logo):
    """What a part (caption, title, card) looks like, on a picture of the film (or None)."""
    st={**st,"captions":st["captions"] if part=="caption" else "","title_text":st["title_text"] if part=="title" else "","card":part=="card","logo_at":st["logo_at"] if part!="card" else "","ai_label":""}
    at,dur={"caption":(1.2,9),"title":(1.8,9),"card":(8.5,8.6)}[part]; dur=max(dur,card_sec(st)+.1); at=dur-.1 if part=="card" else at
    source=["-i",picture] if picture else ["-f","lavfi","-i",f"color=c=0x3a3d42:s={w}x{h}"]
    return draw(source,out,P.fill(w,h)+f",setpts=PTS+{at}/TB",["-frames:v","1","-q:v","3"],w,h,dur,st,lang,[(0,3,text or SAMPLE)],logo)
