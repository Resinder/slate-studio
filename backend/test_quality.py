"""Quality: what each choice sets, by the models and the memory there are, and how long it takes. Run: python test_quality.py"""
import threading, time
import test_film as t  # its engines and its own folders
import film, models, quality, times
from config import FORMATS

HW={"gpu":"Card A","vram":16*2**30,"ram":32*2**30}; models.hardware=lambda: HW
def kinds(st={}, seconds=(5,5), mode="film"): return {x["id"]:x for x in t.api("POST","/quality",{"settings":st,"mode":mode,"seconds":list(seconds)})["items"]}

def sets():
    t.HAVE.clear(); st=quality.settings("good",{}); assert st=={"upscale":"1080p","detail":False,"sfx":True},st  # without SeedVR2 it is still large
    t.HAVE.add("detail"); assert quality.settings("good",{"lang":"tr"})=={"lang":"tr","upscale":"1080p","detail":True,"sfx":True}
    assert quality.settings("quick",{"sfx":True})=={"upscale":"None","detail":False,"sfx":False} and quality.settings("",{"sfx":True})=={"sfx":True}
    wide=next(k for k,v in FORMATS.items() if v==(1280,720)); assert quality.settings("best",{})["fmt"]==wide and quality.settings("best",{"fmt":wide})["fmt"]==wide
    for k,(w,h) in FORMATS.items():
        a,b=film.frame_size({"settings":{**film.DEFAULTS,"fmt":k,**quality.settings("best",{"fmt":k})}}); assert not (a%16 or b%16) and .9*quality.HD<a*b<=quality.HD and abs(a/b/(w/h)-1)<.05,(k,a,b)
    for k,v,lacks in (("ram",16,"ram"),("vram",8,"vram"),("ram",0,"")):  # 0: nobody can tell
        was=HW[k]; HW[k]=v*2**30; assert quality.short_of()==lacks and ("fmt" in quality.settings("best",{}))==(not lacks); HW[k]=was

def time_():
    t.HAVE.add("video"); x=kinds(); assert 0<x["quick"]["seconds"]<x["good"]["seconds"]<x["best"]["seconds"] and x[""]["seconds"]==x["quick"]["seconds"] and all(y["guessed"] for y in x.values()),x
    assert kinds(seconds=[5]*8)["good"]["seconds"]>2*x["good"]["seconds"] and kinds(seconds=[])["good"]["seconds"] is None and kinds({"music":False})[""]["seconds"]<x[""]["seconds"]
    times.learn("wan",832*480,1); y=kinds(); assert not y["quick"]["guessed"] and y["good"]["guessed"] and y["quick"]["seconds"]<x["quick"]["seconds"],y  # fine detail was not measured yet
    times.learn("detail",1920*1080,.1); z=kinds(); assert not z["good"]["guessed"] and z["best"]["guessed"] and z["good"]["seconds"]<y["good"]["seconds"],z  # nor HD
    t.api("POST","/quality",{"settings":{"fps":7},"seconds":[5]},400)

def made_():
    small={"fmt":"Custom","cw":64,"ch":64}; of=lambda **b: t.api("POST","/film",{"synopsis":"a robot","settings":small,**b})["settings"]; three=lambda st: (st["upscale"],st["detail"],st["sfx"])
    assert three(of())==("None",False,False)==three(film.DEFAULTS) and three(of(quality="good"))==("1080p",True,True) and three(of(quality="good",blank=True))==("1080p",True,True)  # the API is as it was
    assert three(of(quality="best",mode="edit",blank=True))==(film.EDIT["upscale"],False,False); t.api("POST","/film",{"synopsis":"x","quality":"great"},400)
    # a render teaches how long fine detail takes here
    times.NOTE.unlink(); times._known=None; v=t.api("POST","/film",{"synopsis":"a robot","settings":small,"quality":"good"}); v=t.run(v); assert v["status"]=="done" and "large" in t.CALLS and min(t.P.ff_size(t.OUT/v["file"]))==1080 and times.per("detail",1080*1080),v

if __name__=="__main__":
    t.fake_engines(); t.stills.MP=0; threading.Thread(target=lambda: t.uvicorn.run(t.server.app,host="127.0.0.1",port=t.PORT,log_level="error"),daemon=True).start(); time.sleep(2)
    sets(); time_(); made_()
    print("ok: quality")
