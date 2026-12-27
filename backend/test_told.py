"""Self-check of what the models are told, part by part: the page shows what is sent, and the user can say a part differently. `python test_told.py`"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, scratch; TMP=scratch.folder(); config.DATA=TMP/"data"; config.OUTDIR=TMP/"out"; config.COMFY_IN=TMP/"in"; config.OUTDIR.mkdir(); config.COMFY_IN.mkdir()
import film, motion, planner, pipeline as P

film.models.has=lambda sid: False
KAYA={**film.new_member(kind="person",name="Kaya",look="a boxer in red shorts."),"id":"aaaaaa"}
def ctx(*scenes, **st): return {"fid":"0"*12,"style":"ink","cast":[KAYA],"mode":"film","settings":{**film.DEFAULTS,**st},"scenes":list(scenes)}
def scene(sid="bbbbbb", **k): return {**film.new_scene(sid),**planner.normalize_scene({"visual":"Kaya in the ring.","cast":["aaaaaa"],"light":"neon","ending":"he falls",**k})}
def parts(c, k, i=0): return {x["part"]:x for x in film.tells(c,i)[k]["parts"]}
def own(**k): return {p:{"text":t,"of":of} for p,(t,of) in k.items()}

# every part that is sent is on the list, in the order in which it is said, and nothing on it is not sent
for more in ({},{"action":"He punches"},{"shot":"medium","angle":"low","lens":"macro","motion":"dolly in"},{"stage":[{"id":"a","who":"aaaaaa","pose":"fight"}],"stage_end":[{"id":"a","who":"aaaaaa","pose":"sit"}]}):
    s=scene(**more); c=ctx(s)
    for k,text in (("picture",film.prompt(c,s,still=True)),("movement",film.prompt(c,s))):
        said=[x["text"] for x in parts(c,k).values() if x["text"]]; at=[text.find(x.rstrip(" .")) for x in said]; assert min(at)>=0 and at==sorted(at),(k,at,said,text)
        left=text
        for x in sorted(said,key=len,reverse=True): left=left.replace(x.rstrip(" ."),"",1)
        assert not left.replace("in the end:","").replace("In the end:","").strip(" .,"),(k,left)
c=ctx(scene()); got=film.tells(c,0); assert got["picture"]["after"]==P.FINE.strip(" ,") and got["movement"]["after"]==motion.TAIL.strip(" ,")
# what is on Automatic is on the list without words: the model decides
assert parts(c,"picture")["lens"]["slate"]=="" and parts(c,"picture")["light"]["text"]

# somebody who speaks: word for word what kept its picture on the card in 4 of 4 clips (12-27). With words about the face, the light or the look LTX-2 cut to a close-up of its own
MAN='a 56 year old Turkish man, stout with a round belly, 1.72 m, round jolly face, thick salt and pepper moustache, balding with short grey hair at the sides, warm brown eyes with laugh lines, wearing a white shirt with rolled up sleeves, a dark burgundy vest, beige trousers, a small cloth over the shoulder'
def says(**k): s=scene(**{"speaker":"aaaaaa","narration":"Seni bekliyordum kızım. Baban sana bir şey bıraktı.","ending":"","blocking":"at a table",**k}); return film.spoken({**ctx(s),"cast":[{**KAYA,"look":MAN}]},s),film.rests(s)
assert says(how="moved, soft and slow")==(MAN+'. This person speaks (moved, soft and slow), the lips clearly forming the words: "Seni bekliyordum kızım. Baban sana bir şey bıraktı."',True)
t,back=says(ending="he falls."); assert not back and t.endswith("In the end: he falls"),t
assert says(reworded=own(spoken=("Kaya sings.","x")))==("Kaya sings",False)

# said differently, left out, and what it stood in for has changed since
s=scene(reworded=own(visual=("Kaya lands a punch on the chin.","Kaya in the ring"),look_aaaaaa=("","x"))); c=ctx(s)
for still in (True,False): t=film.prompt(c,s,still=still); assert "lands a punch on the chin" in t and "in the ring" not in t and "red shorts" not in t and ".." not in t and ".," not in t,t
p=parts(c,"picture"); assert p["visual"]["mine"] and not p["visual"]["moved"] and p["look_aaaaaa"]["moved"] and p["look_aaaaaa"]["text"]=="" and "red shorts" in p["look_aaaaaa"]["slate"]
s=scene(action="He punches",reworded=own(camera=("The camera shakes",""),action=("","He punches"))); t=film.prompt(ctx(s),s); assert t.startswith("The camera shakes. ") and "in the ring" in t and film.tail(ctx(s),s)==motion.TAIL,t  # nothing moves by words: the whole scene is told again
# words for something that is not said say nothing
s=scene(reworded=own(lens=("fisheye",""))); assert "fisheye" not in film.prompt(ctx(s),s)

# only what the server knows is kept
assert planner.reworded({"visual":{"text":" a ","of":3},"look_zzz":{"text":"a"},"no":{"text":"a"},"light":"x","lens":{"text":None}})=={"visual":{"text":"a","of":"3"}} and planner.reworded([1])=={} and scene()["reworded"]=={}

# the picture, or only the movement, is out of date; a page or a tool from before that does not know of it changes nothing
def edited(s, **k): c=ctx(s); s.update(image="a.png",takes=[{"clip":"a.mp4","image":"a.png"}],take=0); film.edit(c,{"scenes":[{**s,**k}]}); return c["scenes"][0]
x=edited(scene(),reworded=own(visual=("a","b"))); assert x["stale"] and x["image"] is None
x=edited(scene(),reworded=own(camera=("a","b"))); assert x["stale"] and x["image"]=="a.png"
x=edited(scene()); assert not x["stale"] and x["image"]=="a.png"
s=scene(reworded=own(visual=("a","b"))); c=ctx(s); film.edit(c,{"scenes":[{k:v for k,v in s.items() if k!="reworded"}]}); assert c["scenes"][0]["reworded"]==own(visual=("a","b"))
# where no model is asked, the page says why
assert film.tells(ctx(scene(photo=True)),0)["movement"]=={"none":"photo"} and film.tells(ctx(scene(),{**scene("cccccc"),"continues":True}),1)["picture"]=={"none":"before"} and film.tells(ctx({**scene(),"own":True}),0)["picture"]=={"none":"own"}

# a picture is drawn from English words, whatever language the film is written in
import json
P.release=lambda engine: LOG.append("release"); LOG=[]; ASKED=[]; WORDS={"Kaya ip atlıyor":"Kaya is skipping rope","kırmızı şortlu boksör":"a boxer in red shorts","ringin ortasında":"in the middle of the ring","mürekkep":"ink","Kaya yere düşer":"Kaya falls down","Kaya torbaya vuruyor":"Kaya punches the bag"}
GONE=[]; planner.unload=lambda: GONE.append(len(ASKED))
def writer(texts,names,more=False): assert more; LOG.append(list(texts)); ASKED.append(names); return {x:WORDS[x] for x in texts if x in WORDS}
def first(words,model,w,h,tag,*lora): LOG.append(words); f=config.COMFY_IN/f"{tag}.png"; f.write_bytes(b"x"); return f.name
real,planner.seen_in_english=planner.seen_in_english,writer; P.first_frame=first; P.image_models=lambda lora="":["m"]
def turkish(sid="bbbbbb",**k): return scene(sid,**{"visual":"Kaya ip atlıyor.","blocking":"ringin ortasında","ending":"Kaya yere düşer",**k})
def film_of(*s): return {**ctx(*s),"fid":"1"*12,"auto_model":"m","style":"mürekkep","cast":[{**KAYA,"look":"kırmızı şortlu boksör."}]}
c=film_of(turkish(),turkish("cccccc",visual="Kaya torbaya vuruyor.")); a,b=c["scenes"]; was=[film.told(c,s) for s in (a,b)],film.same_key(c); video=film.prompt(c,a); seen=film.describe(c,a)
assert film.tells(c,0)["picture"]["later"] and "ip atlıyor" in parts(c,"picture")["visual"]["text"]
film.stills({},c,[a,b]); asked=[x for x in LOG if isinstance(x,list)]; assert [len(x) for x in asked]==[4,1] and LOG[2:4]==asked and ASKED==[["Kaya"],[]] and GONE==[2],(LOG,ASKED,GONE)  # the scenes, then the look, before the first picture; nothing twice, and the writer leaves the memory once, after the last
one,two=LOG[4:]; assert all(x in one for x in ("ink","Kaya is skipping rope. in the middle of the ring. Kaya: a boxer in red shorts",film.LIGHTS["neon"])) and "punches the bag" in two and "atlıyor" not in one+two,LOG
p=parts(c,"picture"); assert p["visual"]["text"]=="Kaya is skipping rope" and p["visual"]["slate"]=="Kaya ip atlıyor" and not p["visual"]["mine"] and p["look_aaaaaa"]["text"]=="Kaya: a boxer in red shorts" and not film.tells(c,0)["picture"]["later"]
# nothing is out of date by it, the video and the checker get the words as before, and it is kept with the film
assert was==([film.told(c,s) for s in (a,b)],film.same_key(c)) and film.mark(c)==film.mark({**c,"english":{}}) and film.prompt(c,a)==video and film.describe(c,a)==seen and film.load(c["fid"])["english"]["mürekkep"]=="ink"
LOG.clear(); a["image"]=None; film.stills({},c,[a]); assert LOG==[one],LOG
# words the user said differently stay as they are, and nobody is asked about what they stand in for
s=turkish(reworded=own(visual=("Kaya dans ediyor","Kaya ip atlıyor"))); c=film_of(s); LOG.clear(); film.stills({},c,[s]); assert "Kaya ip atlıyor" not in LOG[2]+LOG[3] and "Kaya dans ediyor" in LOG[4] and "red shorts" in LOG[4],LOG
# a name that is new in the cast has to be in the English too
c=film_of(turkish()); c["english"]={"Kaya ip atlıyor":"the boxer is skipping rope"}; assert film.english(c,"Kaya ip atlıyor") is None
# a name that is a plain word as well: in its own look it is that word, in the look of somebody else it stays only with a capital, and in a scene it stays
who=[{**film.new_member(kind=k,name=n,look=l),"id":i} for i,k,n,l in (("aaaaaa","person","Kaya","ring kenarında, Gölge gibi zayıf"),("dddddd","person","Gölge","Kaya'nın canlanmış gölgesi"),("eeeeee","place","Ev","Ev, masa, iki sandalye"),("ffffff","place","Ring","ring ışıkları"))]
s=scene(visual="Gölge ringe giriyor",blocking="",ending="",cast=[x["id"] for x in who]); c={**film_of(s),"cast":who}; ASKED.clear(); LOG.clear()
WORDS.update({"Gölge ringe giriyor":"Gölge enters the ring","ring kenarında, Gölge gibi zayıf":"at the ringside, thin like Gölge","Kaya'nın canlanmış gölgesi":"Kaya's shadow come alive","Ev, masa, iki sandalye":"a small house, table, two chairs","ring ışıkları":"ring lights"})
c["english"]={"Ev, masa, iki sandalye":"Ev, table, two chairs"}  # from before: with the name in it
skies=[]; was,planner.skies=planner.skies,lambda scenes: skies.extend(scenes) or [None]*len(scenes); film.stills({},c,[s]); planner.skies=was; assert ASKED==[["Kaya","Gölge","Ev","Ring"],["Gölge"],["Kaya"],[]],ASKED
assert all(x in LOG[-1] for x in ("Gölge enters the ring","Kaya: at the ringside, thin like Gölge","Gölge: Kaya's shadow come alive","the place: a small house, table, two chairs","the place: ring lights")) and not film.tells(c,0)["picture"]["later"],LOG[-1]
assert skies[0][2]=={"eeeeee":"a small house, table, two chairs","ffffff":"ring lights"},skies  # who reads the weather out of a place gets its English too
c["english"]["Kaya: ring kenarında, Gölge gibi zayıf"]="thin like a shadow"; assert film.english(c,who[0]["look"],"aaaaaa") is None and film.english(c,"Gölge","dddddd") is None and film.english(c,"Gölge")=="Gölge"
# the last picture: its key is the user's words, so one from before stays
c=film_of(turkish()); s=c["scenes"][0]; drew=[]; film.models.has=lambda sid: sid=="references"; film.drawn=lambda draw,w,h: draw(w,h); P.klein=lambda words,refs,w,h: drew.append(words) or config.COMFY_IN/"a.png"; (config.COMFY_IN/"a.png").write_bytes(b"x")
film.end_picture({},c,s,config.COMFY_IN/"a.png"); assert "Now: Kaya falls down." in drew[0] and s["endkey"][0]=="Kaya yere düşer.".rstrip("."),(drew,s["endkey"]); film.end_picture({},c,s,config.COMFY_IN/"a.png"); assert len(drew)==1
film.portrait({},c,c["cast"][0]); assert drew[1].startswith("ink, a boxer in red shorts seen from head to knees"),drew; film.models.has=lambda sid: False
# English is not asked about, nor what is only a name. No writer: the words as they are, and one question for the whole job
assert film.english(c,"A man with a glove.")=="A man with a glove" and film.english(c,"Kaya")=="Kaya" and film.english(c,"Kaya ring kenarinda") is None
planner.seen_in_english=lambda texts,names,more=False: LOG.append(list(texts)) or {}; c=film_of(turkish(),turkish("cccccc")); LOG.clear(); j={}
for s in c["scenes"]: film.stills(j,c,[s])
assert sum(isinstance(x,list) for x in LOG)==1 and "Kaya ip atlıyor" in LOG[-1] and film.tells(c,0)["picture"]["later"],LOG
# the writer leaves the memory too when a question fails or the job is stopped in one
def broken(error):
    def ask(*a,**k): raise error
    return ask
for error in (RuntimeError("x"),P.Cancelled()):
    planner.seen_in_english=broken(error); GONE.clear()
    try: film.to_english({},film_of(turkish()),[("ip","")])
    except type(error): assert len(GONE)==1
    else: assert False
# the writer: what it leaves out, or loses the name of, is asked about once more
said=[]; answers=[{"0":"The boxer jumps.","1":" red   gloves. "},{"0":"Kaya jumps"}]; chat=planner._llm_chat; planner._llm_chat=lambda m,**k: said.append(m[1]["content"]) or "Here: "+json.dumps(answers.pop(0))
assert real(["Kaya'nın ipi","kırmızı eldiven"],["Kaya","Gölge"])=={"Kaya'nın ipi":"Kaya jumps","kırmızı eldiven":"red gloves"} and "eldiven" not in said[1] and "Gölge" in said[0],said
answers=[[1],{"0":5}]; assert real(["ip"],[])=={} and "names of people" not in said[-1]
def nobody(*a,**k): said.append(1); raise OSError("refused")
said.clear(); planner._llm_chat=nobody; assert real(["ip"],[])=={} and said==[1]; planner._llm_chat=chat; planner.seen_in_english=real
# the time of day and the weather are the scene's, not those of the place in the library: its picture and its words are of a dawn, the scene plays in a snowy night
PIER={**film.new_member(kind="place",name="Pier",look="a wooden pier at dawn, a red lighthouse"),"id":"dddddd","image":"pier.png"}; (config.OUTDIR/"pier.png").write_bytes(b"x")
def night(sid="bbbbbb",**k): return {**scene(sid,**{"visual":"At night in heavy snowfall, the lamp of the Pier.","cast":["dddddd"],"ending":"","light":"",**k})}
def at_pier(*s): return {**ctx(*s,qc_retries=1),"fid":"2"*12,"cast":[KAYA,dict(PIER)]}
NIGHT="It is night: the whole sky is black. Dense snow is falling"; asked=[]; answer={"plain":{"dddddd":"a wooden pier, a red lighthouse"},"sky":NIGHT}
real,planner.skies=planner.skies,lambda scenes: asked.append(scenes) or [dict(answer) for _ in scenes]; film.models.has=lambda sid: sid=="references"; P.klein=lambda words,refs,w,h: drew.append((words,[r.name for r in refs])) or config.COMFY_IN/"a.png"
drew=[]; c=at_pier(night(),night("cccccc",visual="A snowy night on the Pier"),scene("eeeeee")); film.stills({},c,c["scenes"]); assert len(asked)==1 and len(asked[0])==2 and asked[0][0]==("At night in heavy snowfall, the lamp of the Pier","",{"dddddd":"a wooden pier at dawn, a red lighthouse"}),asked  # one question, and none about a scene without a place
assert len(drew)==4 and "dawn" not in drew[0][0] and "the place from image 1: a wooden pier, a red lighthouse" in drew[0][0] and drew[0][1]==["pier.png"],drew  # each is drawn once; the fourth is the portrait of Kaya
assert "dawn" in parts(c,"picture")["look_dddddd"]["slate"] and "dawn" not in parts(c,"picture")["look_dddddd"]["text"]
# the checker is asked for it as well, and is not told the dawn; other words for the scene, the light or the place ask anew
import reviewer; saw=[]; was,reviewer.verify_scene=reviewer.verify_scene,lambda f,meant,*a: saw.append(meant) and None; film.look({},c,c["scenes"][0],"a.png","",still=True); reviewer.verify_scene=was; assert NIGHT in saw[0] and "dawn" not in saw[0],saw
for k,v in (("visual","The Pier at noon"),("light","midday sun")): assert film.sky(c,{**c["scenes"][0],k:v})=={}
asked.clear(); c["scenes"][0]["image"]=None; film.stills({},c,c["scenes"]); assert not asked and film.load(c["fid"])["skies"]
# a writer who does not answer: drawn as before
planner.skies=lambda scenes: [None]*len(scenes); drew.clear(); c=at_pier(night()); film.stills({},c,c["scenes"]); assert len(drew)==1 and "at dawn" in drew[0][0],drew; planner.skies=real
# the writer only names what is taken out of the place, so nothing else can go or come; a scene that leaves the time open keeps the place whole; what is no answer is None
chat=planner._llm_chat
PLACES={"p":"a pier with a lighthouse at its end at dawn, pink sky, a small blue boat tied to a post","q":"a kitchen in bright morning sunlight, blue cupboards"}
def ask(got): planner._llm_chat=lambda m,**k: json.dumps(got); return planner.skies([("At night","",PLACES)])
assert ask({"scenes":{"1":{"sky":" Night,  snow. ","cut":[["At dawn","pink sky.","a black sea","post office",5],["in bright morning sunlight","cup"]]}}})==[{"sky":"Night, snow","plain":{"p":"a pier with a lighthouse at its end, a small blue boat tied to a post","q":"a kitchen, blue cupboards"}}]
assert ask({"scenes":{"1":{"sky":"","cut":[["at dawn"],[]]}}})==ask({"scenes":{"1":{"sky":"","cut":7}}})==[{"sky":"","plain":PLACES}] and ask({"scenes":{"1":{"sky":"Night"}}})==[{"sky":"Night","plain":PLACES}] and planner.without("at dawn",["at dawn"])=="at dawn"
assert ask({"scenes":{"1":5}})==[None] and ask([])==[None] and ask({"scenes":[]})==[None]
planner._llm_chat=nobody; assert planner.skies([("x","",{})])==[None]; planner._llm_chat=chat; film.models.has=lambda sid: False
# names of places and things never reach the picture model, it writes them on the wall; the video model and the checker still get them, and people keep theirs
CAFE={**film.new_member(kind="place",name="Mahalle kahvesi",look="a small old café"),"id":"cccccc","image":"b.png"}; CUP={**film.new_member(kind="object",name="Türk kahvesi fincanı",look="a white cup"),"id":"dddddd","image":"c.png"}
for f in ("a.png","b.png","c.png"): (config.OUTDIR/f).write_bytes(b"x")
def ad(**k): return scene(**{"visual":"Kaya lifts the Türk kahvesi fincanı at the Mahalle kahvesi","cast":["aaaaaa","cccccc","dddddd"],"ending":"",**k})
def cafe(*s): return {**ctx(*s,qc_retries=1),"fid":"3"*12,"cast":[{**KAYA,"image":"a.png"},CAFE,CUP]}
film.models.has=lambda sid: sid=="references"; drew=[]; P.klein=lambda words,refs,w,h: drew.append(words) or config.COMFY_IN/"a.png"; (config.COMFY_IN/"a.png").write_bytes(b"x")
c=cafe(ad()); s=c["scenes"][0]; film.stills({},c,[s]); t=drew[0]; assert "ahvesi" not in t and "Kaya is the person from image 1. The place is the one from image 2. The object is the one from image 3. " in t and "Kaya lifts the object from image 3 at the place from image 2" in t and "the place from image 2: a small old café" in t,t
got=film.tells(c,0)["picture"]; assert "ahvesi" not in "".join(x["text"] for x in got["parts"])+got["before"] and "Mahalle kahvesi" in parts(c,"picture")["visual"]["slate"] and "Mahalle kahvesi" in film.describe(c,s) and "Mahalle kahvesi" in film.prompt(c,s)
s=ad(reworded=own(visual=("Mahalle kahvesi at noon","x"))); c=cafe(s); assert parts(c,"picture")["visual"]["text"]=="Mahalle kahvesi at noon"  # the user's own words are shown as they wrote them
s=ad(reworded=own(visual=("Kaya enters the Mahalle kahvesi","x"),look_dddddd=("Türk kahvesi fincanı: a gold cup","x"))); c=cafe(s); drew.clear(); film.stills({},c,[s]); got=film.tells(c,0)["picture"]; t=drew[0]  # the page shows what the model gets, and the pen is not touched
say=lambda *of: [x["text"] for x in got["parts"] if x["text"] and x["part"].split("_")[0] in of]; assert t==got["before"]+" "+", ".join([*say("style","shot","angle"),". ".join(say("visual","where","look")),*say("light","lens")]),(t,got)
assert "Kaya enters the Mahalle kahvesi" in t and "Türk kahvesi fincanı: a gold cup" in t and "the place from image 2: a small old café" in t,t
def last(**k): s=ad(ending="Kaya leaves the Mahalle kahvesi",image="a.png",**k); drew.clear(); film.end_picture({},cafe(s),s,config.OUTDIR/"a.png"); return drew[0]
assert "Now: Kaya leaves the place." in last() and "Now: Mahalle kahvesi is empty." in last(reworded=own(ending=("Mahalle kahvesi is empty","x")))
film.models.has=lambda sid: False; LOG.clear(); c={**cafe(ad()),"auto_model":"m"}; film.stills({},c,c["scenes"]); assert "ahvesi" not in LOG[-1] and "Kaya lifts the object at the place" in LOG[-1],LOG
assert film.nameless({"cast":[{**CAFE,"name":"Ring"}]},"A ring on the finger, in the Ring. Ringing")=="A ring on the finger, in the place. Ringing"

# a logo or a slogan that the writer put into a picture goes out of its words, in English and Turkish; what is only like one stays
for a,b in (("Focus on the cup and logo","Focus on the cup"),("A steaming cup with the golden brand logo on it, morning light","A steaming cup, morning light"),("The logo and the cup on a table","the cup on a table"),("A cup steams. The slogan fades in above it","A cup steams."),
    ("Fincana ve logoya odaklan","Fincana odaklan"),("The logo","The logo"),("A man writes a text message","A man writes a text message"),("Kaya waves at the crowd with Ada","Kaya waves at the crowd with Ada")): assert planner.unlettered(a)==b,(a,planner.unlettered(a))
assert planner.unlettered("A Nova cup on a table","Nova")=="A cup on a table"
assert all(planner.LETTERED.search(x) for x in ("Sonunda logomuz görünsün","a neon sign","tabelada adı var")) and not any(planner.LETTERED.search(x) for x in ("a signal light","yazın denizde","she reads a book","a lettuce"))

# letters that nobody asked for make the first picture weak, and it is drawn again; where the scene asks for writing nobody looks
import reviewer; saw=[]; found=[]; was=(reviewer.verify_scene,reviewer.letters,reviewer._ask); reviewer.verify_scene=lambda *a: {"match":90,"depicts":"x","issues":"none"}; reviewer.letters=lambda pic,more: saw.append(more) or found.pop(0)
c={**cafe(ad(),ad(sid="ffffff")),"auto_model":"m"}; found[:]=["KAHVSI","",""]; LOG.clear(); film.stills({},c,c["scenes"],vet=True); a,b=c["scenes"]
assert saw==[True,False,False] and sum(x!="release" for x in LOG)==3 and a["vet"]["match"]==90 and a["vet"]["first"]["issues"]=="Letters that nobody asked for: KAHVSI" and "first" not in b["vet"],(saw,LOG,a["vet"])
saw.clear(); c={**cafe(ad(visual="A shop with a neon sign")),"auto_model":"m"}; film.stills({},c,c["scenes"],vet=True); assert not saw
c={**cafe(ad(reworded=own(visual=("A shop with a neon sign","x")))),"auto_model":"m"}; film.stills({},c,c["scenes"],vet=True); assert not saw  # asked for with the pen
reviewer.letters=was[1]
for answer,want in (({"there":True,"where":"front","read":" OPEN  now "},"OPEN now"),({"there":True,"where":"front","read":""},"unreadable letters"),({"there":True,"where":"background","read":"CAFE"},""),({"there":False,"where":"front","read":"x"},""),(None,""),({"there":True,"where":"front"},""),({"there":True,"read":"x"},"")): reviewer._ask=lambda *a,**k: answer; assert reviewer.letters("x.png")==want
reviewer.verify_scene,_,reviewer._ask=was
print("what the models are told self-check OK")
