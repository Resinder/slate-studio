"""Self-check for tune.py: what the composer is told, with a writer that answers, one that answers nonsense and none at all. Run: python test_tune.py"""
import json, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pipeline as P, planner, tune

none=lambda *a: None
GOOD={"caption":"A warm folk piece in D minor at 90 BPM, led by soft bağlama. It begins alone and grows into a full, airy ensemble.","tempo":84,"key":"D minor","beat":"3","sections":["Intro - soft bağlama","Main Theme - full","Verse 1","[Outro - fade out]"]}
def said(answer, **k):
    asked=[]; return tune.brief(ask=lambda *a: asked.append(a) or answer,**k),asked

def test_writer():
    b,asked=said(GOOD,words="bağlama ve ney, hüzünlü",seconds=40,ends=True)
    assert asked[0][0]=="bağlama ve ney, hüzünlü" and b["by"]=="writer" and (b["tempo"],b["key"],b["beat"])==(84,"D minor","3"),b
    assert not tune.BPM.search(b["caption"]) and "D minor" not in b["caption"] and "ney" in b["caption"]  # those have fields of their own, and what the user named is not lost
    assert b["course"]=="[Instrumental]\n\n[Intro - soft bağlama]\n\n[Main Theme - full]\n\n[Outro - fade out]",b["course"]  # nobody sings
    b,_=said(GOOD,words="bağlama",seconds=40); assert "Outro" not in b["course"]  # a film's music plays on
    # what the user set or wrote counts
    b,asked=said(GOOD,words="folk, 120 bpm in G major",seconds=40,tempo=70,key="E minor",beat="6"); assert (b["tempo"],b["key"],b["beat"])==(70,"E minor","6") and asked[0][-1]=={"tempo":70,"key":"E minor","beat":"6"} and asked[0][0]=="folk",asked
    b,_=said(GOOD,words="folk, 120 bpm in G major",seconds=40); assert (b["tempo"],b["key"])==(120,"G major")
    b,asked=said(GOOD,words="folk",fixed="Solo harp, exactly so",seconds=40,tempo=61); assert b["caption"]=="Solo harp, exactly so" and b["tempo"]==61 and not asked and b["by"]=="user"
    b,asked=said(GOOD,words="folk",lyrics="[verse]\nla la",seconds=40,ends=True); assert b["course"]=="" and asked[0][5]=="[verse]\nla la"
    for bad in ({},[],{"caption":"short"},{"caption":None},{"caption":7}): assert said(bad,words="calm piano",seconds=30)[0]["by"]=="rule",bad
    b,_=said({**GOOD,"tempo":"fast","key":"H flat","beat":[],"sections":"x"},words="calm piano",seconds=30); assert b["by"]=="writer" and 60<b["tempo"]<110 and b["key"].endswith("major") and b["beat"]=="4" and "Main Theme" in b["course"],b
    assert "Infinity" not in str(said({**GOOD,"tempo":float("inf")},words="calm piano",seconds=30)[0])

def test_rule():
    """Nobody answers."""
    b=tune.brief(words="Türk halk müziği, bağlama ve ney, ağır",seconds=60,ends=True,ask=none); assert b["caption"].startswith("Turkish folk, bağlama and ney, slow.") and b["tempo"]<=72,b
    b=tune.brief(words="hüzünlü piyano",seconds=30,ask=none); assert "Melancholic piano" in b["caption"] and b["key"].endswith("minor"),b
    # the moods of a film: an order in time, never a list, and three at the most
    b=tune.brief(parts=[("tense strings",9),("tense",9),("hopeful piano",30),("epic orchestra",9),("sad",5)],seconds=62,spoken=True,ask=none)
    assert "begins with tense strings, then turns to hopeful piano, and ends with a sad mood" in b["caption"] and "epic" not in b["caption"] and "leaves room" in b["caption"] and "[Final Theme - sad]" in b["course"],b
    b=tune.brief(parts=[("warm piano",5),("warm",5)],seconds=10,ask=none); assert "begins" not in b["caption"] and b["course"]=="[Instrumental]",b
    for w in ("cheerful, warm","calm piano, sad"): assert "begins" not in tune.brief(words=w,seconds=30,ask=none)["caption"]  # these go together
    b=tune.brief(words="calm, epic, techno",seconds=30,ask=none); assert b["caption"].startswith("Techno. It begins with a calm mood, and ends with an epic mood.") and b["tempo"]>120,b
    b=tune.brief(words="rain on a window, film music for a quiet room",seconds=30,ask=none); assert b["caption"].startswith("Rain on a window, film music for a quiet room"),b  # English stays as it is
    for k in ({},{"story":"Yaşlı bir bekçi mektup bulur."}): b=tune.brief(seconds=30,ask=none,**k); assert "film score" in b["caption"] and b["caption"].isascii(),b
    assert "vocal" in tune.brief(words="indie folk",lyrics="la la",seconds=30,ask=none)["caption"] and "vocal" not in tune.brief(words="indie folk",seconds=30,ask=none)["caption"]
    assert tune.brief(words="a slow waltz for harp",seconds=30,ask=none)["beat"]=="3"
    b=tune.brief(words="hüzünlü vals",seconds=30,ask=none); assert b["caption"].startswith("Melancholic waltz") and b["beat"]=="3",b
    # not everything is C major at 98
    many=[tune.brief(words=w,seconds=30,ask=none) for w in ("calm piano","dark strings","epic brass","happy ukulele","techno","jazz trio","lo-fi rain","rock guitar","sad cello","romantic strings")]; assert len({b["tempo"] for b in many})>=7 and len({b["key"] for b in many})>=4,[(b["tempo"],b["key"]) for b in many]
    assert tune.brief(words="calm piano",seconds=30,ask=none)==tune.brief(words="calm piano",seconds=30,ask=none)

def test_refused():
    """An instrument that the user does not want is neither put back as lost nor listed as playing."""
    calm={**GOOD,"caption":"A calm solo guitar piece, warm and close, that opens slowly."}
    for w in ("no drums","without drums","without any drums","but no drums","with no heavy drums","no drums or percussion","don't want drums","drumless","drum-free","davulsuz","DAVULSUZ","davul olmasın","davul olmasin","davul yok","hiç davul olmasın","davul istemiyorum","davul ve bateri olmadan","ne davul ne bateri"):
        for lead in ("calm guitar","sakin gitar"):
            words=f"{lead}, {w}"; b,asked=said(calm,words=words,seconds=30); assert b["caption"]==calm["caption"] and asked[0][0]==words,(words,b["caption"])  # the writer reads all of it
            got=tune.brief(words=words,seconds=30,ask=none)["caption"]; assert got=="Calm guitar. Polished studio production.",(words,got)
    # nor does it come in with the mood
    for w in ("epic, no drums","destansı, davulsuz"): got=tune.brief(words=w,seconds=30,ask=none)["caption"]; assert "strings and brass" in got and "drum" not in got,got
    got=tune.brief(parts=[("epic, no drums",20)],seconds=20,ask=none)["caption"]; assert "strings and brass" in got and "drum" not in got,got
    # the others still count, and what only looks like a refusal does not
    b,_=said(calm,words="calm guitar and cello, no drums",seconds=30); assert b["caption"].endswith("with cello."),b
    assert "Violin" in tune.brief(words="no drums, bass or guitar, violin",seconds=30,ask=none)["caption"]
    for w,play in (("piano, davul yok","piano"),("piyano, davul yok","piano"),("davul ve gitar","drums"),("not too loud, drums","drums"),("electric guitar, no acoustic guitar","guitar"),("basit değil, piyano","piano")): got=tune.brief(words=w,seconds=30,ask=none)["caption"].lower(); assert play in got,(w,got)
    assert tune.wanted("davul ve gitar olmasın")==("",{"drum","guitar","percussion","hand clap"}) and tune.wanted("basit değil")==("basit değil",set())

def test_asked():
    """What the writer is asked, and that it is asked once for several versions."""
    real=planner._llm_chat,P.release; seen=[]; P.release=lambda e: None
    try:
        planner._llm_chat=lambda m,**k: seen.append(m[1]["content"]) or "Here: "+json.dumps(GOOD)
        a=P.music_brief(parts=[("tense",10),("hopeful",20)],seconds=30,spoken=True,tempo=90); b=P.music_brief(parts=[("tense",10),("hopeful",20)],seconds=30,spoken=True,tempo=90)
        assert a==b and a["by"]=="writer" and len(seen)==1 and "0 to 10 s: tense\n10 to 30 s: hopeful" in seen[0] and "Somebody speaks" in seen[0] and "tempo 90" in seen[0],seen
        P.music_brief(words="caz",seconds=30,lyrics="la la"); assert "It is sung" in seen[1] and "caz" in seen[1]
        def down(*a,**k): raise OSError("nobody there")
        planner._llm_chat=down; assert P.music_brief(words="umutlu piyano",seconds=30)["by"]=="rule"
        planner._llm_chat=lambda m,**k: json.dumps(GOOD); assert P.music_brief(words="umutlu piyano",seconds=30)["by"]=="writer"  # asked again when it is back
    finally: planner._llm_chat,P.release=real

def test_whole():
    """A piece of its own: whole bars fill its length, but a tempo that the user set stays."""
    b=tune.brief(words="folk guitar",seconds=30,ends=True,whole=28,ask=lambda *a: None); n=28/tune.bars.long(b["tempo"],b["beat"]); assert abs(n-round(n))<.15,b
    assert [tune.brief(words=w,seconds=30,whole=28,ask=lambda *a: None,**k)["tempo"] for w,k in (("folk guitar",{"tempo":97}),("folk guitar 97 bpm",{}))]==[97,97]

test_writer(); test_rule(); test_refused(); test_asked(); test_whole(); print("ok: the writer's words, the rules without it, and what the user set")
