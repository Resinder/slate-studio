"""reviewer._parse_verdict için self-check (VLM gerekmez). Çalıştır: python test_reviewer.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reviewer

def test_parse():
    v = reviewer._parse_verdict('reasoning... {"match":"150","depicts":"a robot","issues":"none"} end')
    assert v["match"] == 100, v           # 150 -> 100'e kırpılır, string->int
    assert v["depicts"] == "a robot", v
    v2 = reviewer._parse_verdict('{"match":-5,"depicts":"x","issues":"wrong subject"}')
    assert v2["match"] == 0, v2           # negatif -> 0
    assert v2["issues"] == "wrong subject", v2
    print("reviewer self-check OK")

def test_improve():
    def run(start, scores, threshold=55, retries=3):
        calls=[]
        def attempt(n):
            calls.append(n); s=scores[n-1]
            if s=="boom": raise RuntimeError("render failed")
            return f"clip{n}", None if s is None else {"match":s}
        return (*reviewer.improve({"match":start}, threshold, retries, attempt), calls)
    assert run(60,[90])==(None,{"match":60},[])                                        # good enough: untouched
    assert run(30,[80,90])==("clip1",{"match":80,"regenerated":True},[1])              # stops once above the bar
    assert run(30,[50,20,40])==("clip1",{"match":50,"regenerated":True},[1,2,3])       # keeps the best, not the last
    assert run(30,["boom",None,20])==(None,{"match":30},[1,2,3])                       # failures keep the original
    assert run(None,[90])==(None,{"match":None},[])                                    # VLM unavailable: no blind retries
    print("improve self-check OK")

def test_same():
    assert not reviewer._apart("shape","rectangular","Rectangular ") and reviewer._apart("shape","rectangular","round")
    a=reviewer._apart
    assert a("hair","long brown hair","blonde hair") and not a("clothes","beige coat","cream jacket") and not a("clothes","grey hoodie","dark coat")   # neighbours in warm light or shadow are no difference
    assert a("sex","a girl of eight","boy") and not a("sex","woman","young girl") and a("age","child","elderly man") and not a("age","teenager","man") and not a("colour","rusty","blue") and a("shape","round","square")
    note=lambda kind,what,looks,clear=True: {"kind":kind,"what":what,"looks":looks,"clear":clear}
    girl=note("person","girl","black hair, beige coat"); red=note("person","girl","black hair, red coat"); far=note("person","girl","tiny",False); man=note("person","man","bald, grey shirt"); pier=note("place","pier","stone")
    said={}; asked=[]
    def ask(content,form,pics=(),more=False,**o):
        asked.append((content,list(pics)))
        if "You check the continuity" in content: return said["people"] if "about the people" in content else {"things":[]}
        if pics: return {"looks":"a girl in a red coat"}
        return {"differences":said["differences"]}
    was=reviewer._ask,reviewer.unload; gone=[]; reviewer._ask=ask; reviewer.unload=lambda: gone.append(1); see=lambda *verdicts: {"things":[{"name":"Mina","look":"a girl, black hair, beige coat","scenes":[{"note":i+1,"clash":c,"verdict":v} for i,(v,c) in enumerate(verdicts)]}]}
    try:
        scenes=[("a","girl",girl),("b","girl",red),("c","girl",far),("d","man",man)]; scenes=[(m,[n,pier] if m=="a" else [n],f"{m}.jpg") for m,_,n in scenes]
        said.update(people=see(("same",""),("other","red coat"),("other","tiny"),("same","")),differences=[{"about":"clothes","usual":"beige coat","here":"red coat"},{"about":"hair","usual":"black hair","here":"dark hair"}])
        x,=reviewer.compare(scenes,[("Mina","person","a girl")]); assert [q["state"] for q in x["scenes"]]==["same","other","unclear","other"] and gone==[1], x
        assert x["scenes"][1]["clash"]=="red coat instead of beige coat" and x["scenes"][3]["clash"]=="man instead of girl" and all("sure" not in q for q in x["scenes"]), x
        assert [p for _,p in asked if p]==[["b.jpg"]] and not any("about the places" in c for c,_ in asked), asked   # one second look, and nothing asked about what is seen in one scene only
        said["differences"]=[{"about":"clothes","usual":"beige coat","here":"cream coat"}]; x,=reviewer.compare(scenes,more=True); assert x["scenes"][1]["state"]=="same" and gone==[1], x   # the model said "other", the code does not
        coat=[("a",[note("object","hoodie","grey")],"a.jpg"),("b",[note("object","hoodie","grey")],"b.jpg")]; named=lambda n: lambda c,f,p=(),more=False,**o: {"things":[{"name":n,"look":"grey","scenes":[{"note":1,"clash":"","verdict":"same"},{"note":2,"clash":"","verdict":"same"}]}]}
        reviewer._ask=named("young child"); assert reviewer.compare(coat,more=True)==[]; reviewer._ask=named("grey hoodie"); assert len(reviewer.compare(coat,more=True))==1; reviewer._ask=ask
        said["people"]=None; assert reviewer.compare(scenes) is None and len(gone)==2          # nobody answered
        said["people"]={"things":[{"name":"x"}]}; assert reviewer.compare(scenes) is None      # nonsense
    finally: reviewer._ask,reviewer.unload=was
    print("same self-check OK")

def test_missing():
    """What the action touches has to be in the first picture; two answers decide it, because one look overlooks things."""
    said={}; asked=[]
    def ask(content,form,pics=(),more=False,**o): asked.append((content,list(pics),more)); return said["touches" if not pics else "seen"]
    was=reviewer._ask,reviewer.unload; reviewer._ask=ask; gone=[]; reviewer.unload=lambda: gone.append(1)
    try:
        said.update(touches={"things":["iron crank","gears"]},seen={"things":[{"name":"iron crank","there":False},{"name":"gears","there":True}]})
        assert reviewer.missing("a.png","The old man turns a large iron crank")==["iron crank"] and [p for _,p,_ in asked]==[[],["a.png"]] and [m for *_,m in asked]==[True,False], asked
        said["touches"]={"things":[]}; asked.clear(); assert reviewer.missing("a.png","The old man closes his eyes")==[] and len(asked)==len(gone)==1
        asked.clear(); assert reviewer.missing("a.png","")==[] and not asked
        for nothing in (None,{"things":None}): said.update(touches={"things":["crank"]},seen=nothing); assert reviewer.missing("a.png","x")==[]   # nobody answered: no reason to draw again
        said["seen"]={"things":[{"name":"crank","there":True},{"name":"crank","there":False}]}; assert reviewer.missing("a.png","x")==[]
    finally: reviewer._ask,reviewer.unload=was
    print("missing self-check OK")

def test_twice():
    """Who is in a picture more than once: the model lists, the code counts. The answers are those of gemma4:12b about real pictures (T5577)."""
    e=lambda who,where,looks="grey hair",head="seen",body="seen": {"who":who,"where":where,"looks":looks,"head":head,"body":body}; said={}; asked=[]
    was=reviewer._ask; reviewer._ask=lambda content,form,pics=(),more=False,**o: asked.append((content,form,pics,more)) or said["all"]
    cast=[("Kaya","a boxer"),("Hoca","a trainer")]; see=lambda *all_: said.update(all={"all":list(all_)}) or reviewer.twice("a.png",cast)
    try:
        assert see(e("Kaya","left"),e("Hoca","top right",body="missing"),e("Hoca","bottom right",body="missing"))==["Hoca"]  # two heads one over the other
        assert see(e("Kaya","centre"),e("Kaya","bottom right","red gloves",head="missing"))==["Kaya"]                       # a neck without a head
        assert see(e("Kaya","on the pier","a coat and jeans"),e("Kaya","on the pier","a coat and pants"))==["Kaya"]
        assert see(e("Kaya","left"),e("Hoca","right"))==[] and see()==[]
        assert see(e("Kaya","left"),e("somebody else","behind"),e("somebody else","at the edge",head="missing"))==[]         # somebody at the edge of the picture
        assert see(*[e("Kaya","left")]*8)==[]                                                                                # one entry over and over
        said["all"]=None; assert reviewer.twice("a.png",cast)==[]; said["all"]={"all":[{"who":"Kaya"}]}; assert reviewer.twice("a.png",cast,True)==[]
        words,form,pics,more=asked[-1]; assert "Kaya: a boxer; Hoca: a trainer" in words and pics==["a.png"] and more and form["properties"]["all"]["items"]["properties"]["who"]["enum"]==["Kaya","Hoca","somebody else"]
    finally: reviewer._ask=was
    print("twice self-check OK")

def test_happens():
    """Start, middle and end of a clip: each picture alone, then code decides what counts."""
    look=lambda **k: {"there":True,"near":False,"share":30,**k}; gone=look(there=False,share=0); said={}; asked=[]
    def ask(content,form,pics=(),more=False,**o):
        asked.append(list(pics))
        if not pics: return said["compared"]
        if "things" in form["properties"]: return {"things":[{"kind":"object","what":"x","looks":"y","height":50,"clear":True}]}
        return said["second"][("a","b","c").index(pics[0])]
    was=reviewer._ask,reviewer.unload; reviewer._ask=ask; reviewer.unload=lambda: None; pics=["a","b","c"]
    try:
        see=lambda odd=(),done=True: {"done":done,"odd":[{"what":w,"change":c} for w,c in odd]}
        said["compared"]=see(); assert reviewer.happens(pics,"He walks",False)=="" and asked==[["a"],["b"],["c"],[]], asked
        said.update(compared=see([("branches","appears")]),second=[gone,look(near=True),look(near=True)]); assert reviewer.happens(pics,"He walks",True)=="Out of nowhere: branches"
        said["second"]=[gone,look(),look()]; assert reviewer.happens(pics,"He walks",True)=="" and reviewer.happens(pics,"He walks",False)=="Out of nowhere: branches"   # a camera that moves shows more of the place
        said["second"]=[look(share=2),look(near=True),look(near=True)]; assert reviewer.happens(pics,"He walks",True)==""                 # it was there from the start
        said["second"]=[gone,look(share=3,near=True),look(share=4,near=True)]; assert reviewer.happens(pics,"He walks",True)==""           # too small to matter
        said.update(compared=see([("tree","appears")]),second=[gone,look(near=True,share=15),look(share=1)]); assert reviewer.happens(pics,"He walks",True)=="Out of nowhere: tree"   # answered about a real clip: branches grew in front of the picture
        said["compared"]=see([("branches","appears")])
        said["second"]=[gone,look(near=True),gone]; assert reviewer.happens(pics,"He walks",True)==""                                       # seen once: nobody can tell
        said.update(compared=see([("lamp","vanishes")]),second=[look(),look(),gone]); assert reviewer.happens(pics,"He walks",False)=="Suddenly gone: lamp" and reviewer.happens(pics,"He walks",True)==""
        said.update(compared=see(done=False)); assert reviewer.happens(pics,"He turns the crank.",False)=="This does not happen: He turns the crank"
        said["compared"]=None; assert reviewer.happens(pics,"He walks",False)==""
    finally: reviewer._ask,reviewer.unload=was
    print("happens self-check OK")

if __name__ == "__main__":
    test_parse(); test_improve(); test_same(); test_missing(); test_twice(); test_happens()
